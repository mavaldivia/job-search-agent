import json
import sys
from datetime import date
from pathlib import Path

from agente0 import (
    autonomia,
    avances,
    bloques_cv,
    busquedas,
    carriles,
    chiletrabajos,
    configuracion,
    consumo,
    cv_ids,
    fuentes,
    getonboard,
    himalayas,
    listados,
    medicion,
    mercado,
    navegador,
    oportunidades,
    planilla,
    postulaciones,
    prechequeo,
    privacidad,
    ranking,
    recordatorios,
    renta,
    respuestas,
    resumen,
    revisiones_semanales,
    simulacion,
    takealuk,
)
from agente0.cv_limites import calibrar, cargar_limites, verificar
from agente0.datos import REPO, DatosError, cargar_configuracion, crear_estructura, datos_dir
from agente0.revisiones import Revision, fecha_ultima_revision, registrar_revision

# Fuentes con búsqueda por código: mismo trío de acciones.
PORTALES = {
    "getonboard": getonboard,
    "chiletrabajos": chiletrabajos,
    "himalayas": himalayas,
    "takealuk": takealuk,
}

USO = (
    "uso: python -m agente0 init | configuracion ver [--seccion <campo>] | revision ultima | revision registrar (JSON por stdin)"
    " | recordatorio pendientes | recordatorio preguntado|operacion|ultima <experiencia|cv_base|configuracion|terminos>"
    " | cv calibrar <archivo.tex> <paginas> | cv verificar <archivo.tex> <limites.json> | cv id <carpeta del CV adaptado> (ID numérico)"
    " | cv bloque-guardar (JSON por stdin) | cv bloques <familia> <es|en> [--referencias] | cv resolver-bloques <familia> <es|en> (TeX por stdin, piloto)"
    " | postulacion crear | postulacion ver|intentar|confirmar|fallido|evento|recompensar|finalizar <id> (JSON por stdin salvo ver y recompensar)"
    " | postulacion guardar-avance <id> (JSON por stdin) | postulacion reanudar <id>"
    " | planilla sync (agrega a postulaciones.csv las postulaciones confirmadas que falten)"
    " | planilla accionables <id> (texto por stdin; vacío la limpia)"
    " | privacidad [--hook] [<repo>] (busca datos del usuario en lo versionado; sale con error si los hay)"
    " | respuestas listar [--indice] | respuestas pendientes | respuestas ver|versiones <categoria> [<variante>]"
    " | respuestas ver <id> --version <numero>"
    " | respuestas guardar|revisar (JSON por stdin)"
    " | oportunidad registrar (JSON por stdin) | oportunidad listar [ESTADO] [--resumen] | oportunidad ver <id>"
    " | oportunidad evaluar|estado|renta <id> (JSON por stdin)"
    " | ranking generar|ultimo [--compacto] | ranking revisar-descartes | fuentes listar | fuentes guardar|agregar (JSON por stdin)"
    " | busqueda resumen | busqueda vistas | busqueda consulta|vista|pendiente|cupo|conocida|conocida-lote (JSON por stdin)"
    " | busqueda listados|registrar-listados (JSON por stdin)"
    " | navegador script formulario|verificar|confirmacion|listado (JSON por stdin)"
    " | busqueda terminos | busqueda terminos-guardar (JSON por stdin: lista de términos)"
    " | getonboard|chiletrabajos|himalayas|takealuk listar | ... leer <n>... | ... registrar (JSON por stdin: evaluaciones, descartadas)"
    " | autonomia evaluar <id> (JSON por stdin: portal, juicios) | autonomia matriz [nivel] | autonomia aviso <nivel>"
    " | configuracion editar (JSON por stdin: cambios, confirmacion)"
    " | simulacion (JSON por stdin: cambios; no modifica la configuración)"
    " | carriles (plan de carriles por portal para postular en paralelo)"
    " | carriles prechequeo [--rentas|--observaciones] (con opción: JSON por stdin)"
    " | consumo [N] (gasto de las últimas N sesiones, por etapa; 1 si no se indica) | consumo procesos (costo por tipo) | consumo envios (principal por envío, sesión limpia contra larga)"
    " | resumen semanal [desde hasta] | resumen revisado (JSON por stdin: horas_esfuerzo, nota, desde y hasta opcionales)"
    " | medicion ventanas | medicion respuestas | medicion rendimiento"
    " | mercado listar | mercado guardar (JSON por stdin) | mercado evaluar <id> (JSON por stdin: rol, seniority, mercado, presencialidad, evidencia)"
    " | renta factor ver <pais> <liquido> | renta factor guardar (JSON por stdin: pais, factor)"
    " | renta convertir (JSON por stdin: liquido, pais, a_bruto, tasa)"
)
ACCIONES_POSTULACION = (
    "crear", "ver", "intentar", "confirmar", "fallido", "evento", "recompensar", "finalizar",
    "guardar-avance", "reanudar",
)


def main(argv: list[str]) -> int:
    if argv[:2] == ["navegador", "script"] and len(argv) == 3:
        try:
            print(navegador.script(argv[2], navegador.Lectura.model_validate_json(sys.stdin.read())))
        except (ValueError, TypeError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        return 0
    if argv[:3] == ["configuracion", "ver", "--seccion"] and len(argv) == 4:
        return _datos(argv)
    if argv in (["init"], ["configuracion", "ver"], ["revision", "ultima"], ["revision", "registrar"]):
        return _datos(argv)
    if argv[:1] == ["recordatorio"]:
        return _recordatorio(argv[1:])
    if argv[:1] == ["postulacion"] and len(argv) in (2, 3) and argv[1] in ACCIONES_POSTULACION:
        return _postulacion(argv[1], argv[2:])
    if argv == ["planilla", "sync"]:
        return _planilla()
    if argv[:2] == ["planilla", "accionables"] and len(argv) == 3:
        return _planilla_accionables(argv[2])
    if argv[:1] == ["privacidad"] and len([a for a in argv[1:] if a != "--hook"]) <= 1:
        otros = [a for a in argv[1:] if a != "--hook"]
        return privacidad.ejecutar(Path(otros[0]) if otros else REPO, "--hook" in argv)
    if argv[:1] == ["respuestas"] and len(argv) >= 2:
        return _respuestas(argv[1], argv[2:])
    if argv[:1] == ["oportunidad"] and len(argv) >= 2:
        return _oportunidad(argv[1], argv[2:])
    if argv[:2] == ["autonomia", "evaluar"] and len(argv) == 3:
        return _autonomia_evaluar(argv[2])
    if argv[:1] == ["busqueda"] and len(argv) == 2:
        return _busqueda(argv[1])
    if argv[:1] and argv[0] in PORTALES and len(argv) >= 2:
        return _portal(PORTALES[argv[0]], argv[1], argv[2:])
    if argv[:2] in (["autonomia", "matriz"], ["autonomia", "aviso"]) and len(argv) <= 3:
        return _autonomia_texto(argv[1], argv[2:])
    if argv == ["configuracion", "editar"]:
        return _configuracion_editar()
    if argv == ["simulacion"]:
        return _simulacion()
    if argv == ["carriles"]:
        return _carriles()
    if argv[:2] == ["carriles", "prechequeo"] and argv[2:] in ([], ["--rentas"], ["--observaciones"]):
        return _carriles(argv[1:])
    if argv == ["consumo", "procesos"]:
        return _consumo_procesos()
    if argv == ["consumo", "envios"]:
        return _consumo_envios()
    if argv[:1] == ["consumo"] and len(argv) <= 2 and all(a.isdigit() and int(a) for a in argv[1:]):
        return _consumo(int(argv[1]) if argv[1:] else 1)
    if argv[:1] == ["resumen"]:
        return _resumen(argv[1:])
    if argv[:1] == ["medicion"] and len(argv) == 2:
        return _medicion(argv[1])
    if argv[:1] == ["renta"]:
        return _renta(argv[1:])
    if argv[:1] == ["mercado"]:
        return _mercado(argv[1:])
    if len(argv) == 3 and argv[0] == "ranking" and argv[1] in ("generar", "ultimo") and argv[2] == "--compacto":
        return _ranking_o_fuentes(argv[0], argv[1], compacto=True)
    if argv[:1] in (["ranking"], ["fuentes"]) and len(argv) == 2:
        return _ranking_o_fuentes(argv[0], argv[1])
    if argv == ["cv", "bloque-guardar"]:
        return _bloques_cv(argv[1:])
    if argv[:2] == ["cv", "bloques"] and (len(argv) == 4 or (len(argv) == 5 and argv[-1] == "--referencias")):
        return _bloques_cv(argv[1:])
    if argv[:2] == ["cv", "resolver-bloques"] and len(argv) == 4:
        return _bloques_cv(argv[1:])
    if len(argv) == 4 and argv[:2] == ["cv", "calibrar"] and argv[3].isdigit():
        print(calibrar(Path(argv[2]).read_text(encoding="utf-8"), int(argv[3])).model_dump_json(indent=2))
        return 0
    if len(argv) == 3 and argv[:2] == ["cv", "id"]:
        print(cv_ids.asignar(datos_dir(), Path(argv[2])))
        return 0
    if len(argv) == 4 and argv[:2] == ["cv", "verificar"]:
        problemas = verificar(Path(argv[2]), cargar_limites(Path(argv[3])))
        for problema in problemas:
            print(problema)
        return 1 if problemas else 0
    print(USO, file=sys.stderr)
    return 2


def _consumo(cantidad: int) -> int:
    try:
        sesiones = consumo.ultimas_sesiones(REPO, cantidad)
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(sesiones, ensure_ascii=False, indent=1))
    return 0


def _consumo_procesos() -> int:
    try:
        datos = datos_dir()
    except DatosError:
        datos = None  # sin datos del usuario no se pueden cruzar las postulaciones
    try:
        resultado = consumo.por_proceso(REPO, datos)
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    return 0


def _consumo_envios() -> int:
    try:
        resultado = consumo.por_envios(REPO, datos_dir())
    except (DatosError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    return 0


def _datos(argv: list[str]) -> int:
    try:
        if argv == ["init"]:
            raiz = datos_dir(debe_existir=False)
            crear_estructura(raiz)
            cargar_configuracion(raiz)
            print(raiz)
        elif argv[:2] == ["configuracion", "ver"]:
            config = cargar_configuracion(datos_dir())
            if len(argv) == 2:
                print(config.model_dump_json(indent=2))
            elif argv[3] in type(config).model_fields:
                print(config.model_dump_json(include={argv[3]}))
            else:
                raise ValueError(f"sección de configuración desconocida: {argv[3]}")
        elif argv == ["revision", "ultima"]:
            print(fecha_ultima_revision(datos_dir()) or "sin_revision")
        else:
            registrar_revision(datos_dir(), Revision.model_validate_json(sys.stdin.read()))
    except (DatosError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _recordatorio(resto: list[str]) -> int:
    try:
        raiz = datos_dir()
        if resto == ["pendientes"]:
            vencidos = [p.model_dump(mode="json") for p in recordatorios.pendientes(raiz)]
            print(json.dumps(vencidos, ensure_ascii=False, indent=2))
        elif len(resto) == 2 and resto[0] == "preguntado" and resto[1] in recordatorios.CASOS:
            recordatorios.registrar_pregunta(raiz, resto[1])
        elif len(resto) == 2 and resto[0] == "operacion" and resto[1] in recordatorios.CASOS:
            recordatorios.registrar_operacion(raiz, resto[1])
        elif len(resto) == 2 and resto[0] == "ultima" and resto[1] in recordatorios.CASOS:
            print(recordatorios.fecha_ultima_operacion(raiz, resto[1]) or "sin_registro")
        else:
            print(USO, file=sys.stderr)
            return 2
    except (DatosError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _postulacion(accion: str, resto: list[str]) -> int:
    try:
        raiz = datos_dir()
        if (accion == "crear") != (not resto):
            raise ValueError("`crear` no lleva ID; las demás acciones sí.")
        if accion == "ver":
            resultado = postulaciones.cargar(raiz, resto[0])
        elif accion == "reanudar":
            resultado = avances.reanudar(raiz, resto[0])
        elif accion == "recompensar":
            resultado = postulaciones.recompensar(raiz, resto[0], cargar_configuracion(raiz).recompensa_primer_contacto)
        else:
            datos = json.loads(sys.stdin.read())
            if accion == "crear":
                resultado = postulaciones.crear(raiz, **datos)
            elif accion == "guardar-avance":
                resultado = avances.guardar(raiz, resto[0], avances.Avance.model_validate(datos))
            elif accion == "intentar":
                solicitud = autonomia.SolicitudEnvio.model_validate(datos)
                resultado = postulaciones.intentar_envio(
                    raiz, resto[0], autonomia.preparar_envio(raiz, resto[0], solicitud)
                )
            elif accion == "confirmar":
                resultado = postulaciones.confirmar_envio(raiz, resto[0], postulaciones.Evidencia.model_validate(datos))
                planilla.sincronizar(raiz)
            elif accion == "fallido":
                resultado = postulaciones.envio_fallido(raiz, resto[0], **datos)
            elif accion == "evento":
                if isinstance(datos, dict) and datos.get("tipo") == "PRIMER_CONTACTO_ENTREVISTA":
                    datos["valor_recompensa"] = cargar_configuracion(raiz).recompensa_primer_contacto
                resultado = postulaciones.registrar_evento(raiz, resto[0], **datos)
            else:
                resultado = postulaciones.finalizar(raiz, resto[0], **datos)
        print(resultado.model_dump_json(indent=2))
    except (DatosError, ValueError, TypeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _bloques_cv(argv: list[str]) -> int:
    try:
        raiz = datos_dir()
        if argv[0] == "bloque-guardar":
            resultado = bloques_cv.guardar(raiz, bloques_cv.Bloque.model_validate_json(sys.stdin.read()))
            print(resultado.model_dump_json(indent=2))
        elif argv[0] == "resolver-bloques":
            sys.stdout.write(bloques_cv.resolver(raiz, argv[1], argv[2], sys.stdin.read()))
        elif len(argv) == 4 and argv[3] == "--referencias":
            print(json.dumps(bloques_cv.referencias(raiz, argv[1], argv[2]), ensure_ascii=False, separators=(",", ":")))
        else:
            resultados = bloques_cv.listar(raiz, argv[1], argv[2])
            print(json.dumps([r.model_dump(mode="json") for r in resultados], ensure_ascii=False, indent=2))
    except (DatosError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _planilla() -> int:
    try:
        agregadas = planilla.sincronizar(datos_dir())
    except (DatosError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(agregadas, ensure_ascii=False))
    return 0


def _planilla_accionables(id_: str) -> int:
    try:
        planilla.poner_accionables(datos_dir(), id_, sys.stdin.read())
    except (DatosError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _respuestas(accion: str, resto: list[str]) -> int:
    try:
        raiz = datos_dir()
        if accion == "listar" and resto == ["--indice"]:
            _compacto(respuestas.listar(raiz), {"id", "version", "tipo", "aprobada_por"})
            return 0
        if accion == "ver" and len(resto) == 3 and resto[1] == "--version":
            respuesta, vigente = respuestas.por_version(raiz, resto[0], int(resto[2]))
            _compacto(respuesta.model_dump(mode="json") | {"vigente": vigente})
            return 0
        if accion in ("listar", "pendientes") and not resto:
            resultado = respuestas.listar(raiz) if accion == "listar" else respuestas.pendientes(raiz)
        elif accion in ("ver", "versiones") and len(resto) in (1, 2):
            if accion == "ver":
                resultado = respuestas.vigente(raiz, *resto)
            else:
                resultado = respuestas.versiones(raiz, *resto)
        elif accion in ("guardar", "revisar") and not resto:
            datos = json.loads(sys.stdin.read())
            if accion == "guardar":
                resultado = respuestas.guardar(raiz, **datos)
            else:
                respuestas.revisar(raiz, **datos)
                resultado = None
        else:
            print(USO, file=sys.stderr)
            return 2
        _imprimir(resultado)
    except (DatosError, ValueError, TypeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _compacto(resultado, campos: set[str] | None = None) -> None:
    if isinstance(resultado, list):
        resultado = [fila.model_dump(mode="json", include=campos) if fila is not None else None for fila in resultado]
    print(json.dumps(resultado, ensure_ascii=False, separators=(",", ":")))


def _imprimir(resultado) -> None:
    if isinstance(resultado, list):
        print(json.dumps([r.model_dump(mode="json") for r in resultado], ensure_ascii=False, indent=2))
    elif resultado is not None:
        print(resultado.model_dump_json(indent=2))


def _oportunidad(accion: str, resto: list[str]) -> int:
    try:
        raiz = datos_dir()
        if accion == "listar" and "--resumen" in resto and len(resto) <= 2:
            resto.remove("--resumen")
            _compacto(oportunidades.listar(raiz, *resto), {"id", "empresa", "cargo", "estado", "url"})
            return 0
        if accion == "listar" and len(resto) <= 1:
            resultado = oportunidades.listar(raiz, *resto)
        elif accion == "ver" and len(resto) == 1:
            resultado = oportunidades.cargar(raiz, resto[0])
        elif accion == "registrar" and not resto:
            resultado = oportunidades.registrar(raiz, **json.loads(sys.stdin.read()))
        elif accion == "evaluar" and len(resto) == 1:
            resultado = oportunidades.evaluar(raiz, resto[0], **json.loads(sys.stdin.read()))
        elif accion == "renta" and len(resto) == 1:
            resultado = oportunidades.observar_renta(raiz, resto[0], **json.loads(sys.stdin.read()))
        elif accion == "estado" and len(resto) == 1:
            resultado = oportunidades.cambiar_estado(raiz, resto[0], **json.loads(sys.stdin.read()))
        else:
            print(USO, file=sys.stderr)
            return 2
        _imprimir(resultado)
    except (DatosError, ValueError, TypeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _busqueda(accion: str) -> int:
    try:
        raiz = datos_dir()
        if accion == "resumen":
            resultado = busquedas.resumen(raiz)
        elif accion == "vistas":
            resultado = busquedas.vistas(raiz)
        elif accion in ("terminos", "terminos-guardar"):
            terminos = (
                busquedas.terminos(raiz)
                if accion == "terminos"
                else busquedas.guardar_terminos(raiz, json.loads(sys.stdin.read()))
            )
            print(json.dumps(terminos, ensure_ascii=False))
            return 0
        elif accion == "conocida-lote":
            _compacto(busquedas.conocida_lote(raiz, json.loads(sys.stdin.read())))
            return 0
        elif accion in ("listados", "registrar-listados"):
            lote = listados.Lote.model_validate_json(sys.stdin.read())
            _compacto(listados.procesar(raiz, lote, registrar=accion == "registrar-listados"))
            return 0
        elif accion in ("consulta", "vista", "pendiente", "cupo", "conocida"):
            entrada = json.loads(sys.stdin.read())
            funcion = {
                "consulta": busquedas.registrar_consulta,
                "vista": busquedas.registrar_vista,
                "pendiente": busquedas.pendiente,
                "cupo": busquedas.cupo,
                "conocida": busquedas.conocida,
            }[accion]
            resultado = funcion(raiz, **entrada)
            if resultado is None:
                print("no_conocida")
                return 0
        else:
            print(USO, file=sys.stderr)
            return 2
        _imprimir(resultado)
    except (DatosError, ValueError, TypeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _portal(modulo, accion: str, resto: list[str]) -> int:
    try:
        raiz = datos_dir()
        if accion == "listar" and not resto:
            print(modulo.listar(raiz))
        elif accion == "leer" and resto and all(n.isdigit() for n in resto):
            print(modulo.leer(raiz, [int(n) for n in resto]))
        elif accion == "registrar" and not resto:
            resultado = modulo.registrar(raiz, **json.loads(sys.stdin.read()))
            print(json.dumps(resultado, ensure_ascii=False, indent=1))
        else:
            print(USO, file=sys.stderr)
            return 2
    except (DatosError, ValueError, TypeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _autonomia_evaluar(id_: str) -> int:
    try:
        datos = json.loads(sys.stdin.read())
        juicios = autonomia.Juicios.model_validate(datos.get("juicios") or {})
        _imprimir(autonomia.evaluar(datos_dir(), id_, datos["portal"], juicios))
    except (DatosError, ValueError, TypeError, KeyError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _autonomia_texto(accion: str, resto: list[str]) -> int:
    try:
        if resto and not resto[0].isdigit():
            raise ValueError(f"el nivel debe ser un número, no {resto[0]!r}.")
        nivel = int(resto[0]) if resto else None
        if accion == "aviso":
            if nivel is None:
                raise ValueError("`aviso` exige el nivel.")
            lineas = autonomia.aviso(datos_dir(), nivel)
        else:
            lineas = autonomia.vista_previa(nivel)
        print("\n".join(lineas))
    except (DatosError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _configuracion_editar() -> int:
    try:
        datos = json.loads(sys.stdin.read())
        nueva, advertencias = configuracion.editar(datos_dir(), datos["cambios"], datos.get("confirmacion"))
        print(
            json.dumps(
                {"configuracion": nueva.model_dump(mode="json"), "advertencias": advertencias},
                ensure_ascii=False,
                indent=2,
            )
        )
    except (DatosError, ValueError, TypeError, KeyError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _simulacion() -> int:
    try:
        _imprimir(simulacion.simular(datos_dir(), json.loads(sys.stdin.read())["cambios"]))
    except (DatosError, ValueError, TypeError, KeyError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _carriles(opciones: list[str] | None = None) -> int:
    try:
        raiz = datos_dir()
        if not opciones:
            _imprimir(carriles.planear(raiz))
            return 0
        lote = prechequeo.Lote.model_validate_json(sys.stdin.read()) if len(opciones) > 1 else prechequeo.Lote()
        if "--rentas" in opciones and any(v.web for v in lote.vacantes.values()):
            raise ValueError("usa --observaciones para incluir la lectura del portal")
        _compacto(prechequeo.revisar(raiz, lote).model_dump(mode="json", exclude_none=True))
    except (DatosError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _resumen(resto: list[str]) -> int:
    try:
        raiz = datos_dir()
        if resto[:1] == ["semanal"] and len(resto) in (1, 3):
            fechas = [date.fromisoformat(f) for f in resto[1:]]
            resultado = resumen.resumir(raiz, *fechas)
        elif resto == ["revisado"]:
            datos = json.loads(sys.stdin.read())
            desde, hasta = revisiones_semanales.periodo_pendiente(raiz)
            datos["desde"] = date.fromisoformat(datos["desde"]) if "desde" in datos else desde
            datos["hasta"] = date.fromisoformat(datos["hasta"]) if "hasta" in datos else hasta
            resultado = revisiones_semanales.registrar(raiz, **datos)
        else:
            print(USO, file=sys.stderr)
            return 2
        _imprimir(resultado)
    except (DatosError, ValueError, TypeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _medicion(accion: str) -> int:
    try:
        if accion not in ("ventanas", "respuestas", "rendimiento"):
            print(USO, file=sys.stderr)
            return 2
        raiz = datos_dir()
        if accion == "rendimiento":
            _compacto(medicion.rendimiento(REPO, raiz))
            return 0
        _imprimir(medicion.ventanas(raiz) if accion == "ventanas" else medicion.respuestas(raiz))
    except (DatosError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _renta(resto: list[str]) -> int:
    try:
        raiz = datos_dir()
        if len(resto) == 4 and resto[:2] == ["factor", "ver"]:
            resultado = renta.factor_vigente(raiz, resto[2], float(resto[3]))
        elif resto == ["factor", "guardar"]:
            datos = json.loads(sys.stdin.read())
            resultado = renta.FactorBruto.model_validate(datos["factor"])
            renta.guardar_factor(raiz, datos["pais"], resultado)
        elif resto == ["convertir"]:
            resultado = renta.convertir(raiz, **json.loads(sys.stdin.read()))
        else:
            print(USO, file=sys.stderr)
            return 2
        _imprimir(resultado)
    except (DatosError, ValueError, TypeError, KeyError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _mercado(resto: list[str]) -> int:
    try:
        raiz = datos_dir()
        if resto == ["listar"]:
            resultado = mercado.listar(raiz)
        elif resto == ["guardar"]:
            resultado = mercado.RangoMercado.model_validate(json.loads(sys.stdin.read()))
            mercado.guardar(raiz, resultado)
        elif len(resto) == 2 and resto[0] == "evaluar":
            resultado = mercado.evaluar(raiz, resto[1], **json.loads(sys.stdin.read()))
        else:
            print(USO, file=sys.stderr)
            return 2
        _imprimir(resultado)
    except (DatosError, ValueError, TypeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _ranking_o_fuentes(grupo: str, accion: str, compacto: bool = False) -> int:
    try:
        raiz = datos_dir()
        if (grupo, accion) == ("ranking", "generar"):
            resultado = ranking.generar(raiz)
        elif (grupo, accion) == ("ranking", "revisar-descartes"):
            resultado = ranking.revisar_descartes(raiz)
        elif (grupo, accion) == ("ranking", "ultimo"):
            resultado = ranking.ultimo(raiz)
            if resultado is None:
                print("sin_ranking")
                return 0
        elif (grupo, accion) == ("fuentes", "listar"):
            resultado = fuentes.cargar(raiz)
        elif (grupo, accion) == ("fuentes", "guardar"):
            resultado = fuentes.guardar(raiz, json.loads(sys.stdin.read()))
        elif (grupo, accion) == ("fuentes", "agregar"):
            resultado = fuentes.agregar(raiz, **json.loads(sys.stdin.read()))
        else:
            print(USO, file=sys.stderr)
            return 2
        if compacto:
            excluir = {
                "top": {"__all__": {"contribuciones": True, "fuentes": {"__all__": {"url"}}}},
                "fuera_del_top": {"__all__": {"url", "brecha_principal"}},
            }
            print(resultado.model_dump_json(exclude=excluir))
        else:
            _imprimir(resultado)
    except (DatosError, ValueError, TypeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
