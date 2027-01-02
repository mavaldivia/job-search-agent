from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from agente0 import busquedas, consumo, oportunidades, postulaciones, ranking, revisiones_semanales
from agente0.datos import cargar_configuracion
from agente0.esquemas import Medicion, Priorizacion
from agente0.ids import normalizar

NOTA = (
    "Asociación, no causalidad: el mercado, la estacionalidad y los cambios de CV, de autonomía o de portales "
    "se mezclan con cualquier efecto de las respuestas (D17)."
)


class Ventana(BaseModel):
    """Los envíos confirmados en un tramo de fechas (cohorte) y cuántos llegaron a un primer contacto (D17)."""

    model_config = ConfigDict(extra="forbid")

    numero: int
    desde: date
    hasta: date
    completa: bool
    # Los contactos de una cohorte siguen llegando: antes de `dias_para_resolver` desde su último envío, la cifra sube.
    madura: bool
    envios: int
    contactos: int
    tasa_contacto: float | None
    horas_esfuerzo: float | None
    contactos_por_hora: float | None
    conclusion: Literal["sin_conclusion", "con_datos"]


class Comparacion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ventana: int
    tasa_contacto_dif: float | None
    contactos_por_hora_dif: float | None
    lectura: str


class ReporteVentanas(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ventana_semanas: int
    minimo_contactos: int
    # Línea base: la primera ventana, de cuando aún no había recomendaciones (D17).
    linea_base: int | None
    ventanas: list[Ventana]
    comparaciones: list[Comparacion]
    nota: str = NOTA


class UsoRespuesta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    respuesta_id: str
    version: str
    usos: int
    contactos: int
    tasa_suavizada: float | None
    marca: Literal["pocos_datos", "sobre_la_base", "bajo_la_base"]
    recomendar: bool


class ReporteRespuestas(BaseModel):
    model_config = ConfigDict(extra="forbid")

    usos_totales: int
    contactos_totales: int
    tasa_base: float | None
    respuestas: list[UsoRespuesta]
    nota: str = NOTA


class _Envio(BaseModel):
    id: str
    fecha: date
    contacto: bool
    resuelta: bool
    pares: list[tuple[str, str]]


def _envios(raiz: Path, config: Medicion, hoy: date) -> list[_Envio]:
    """Cada postulación con envío confirmado: su fecha, si llegó a primer contacto y las respuestas de la biblioteca."""
    envios = []
    for p in postulaciones.listar(raiz):
        if p.fecha_postulacion is None:
            continue
        eventos = postulaciones.eventos_de(raiz, p.id)
        resuelta = p.estado in ("EN_PROCESO", "FINALIZADA") or (
            hoy - p.fecha_postulacion >= timedelta(days=config.dias_para_resolver)
        )
        pares = [
            (r.respuesta_id, r.version)
            for r in postulaciones.instantanea(raiz, p.id).respuestas
            if r.respuesta_id and r.version
        ]
        envios.append(
            _Envio(
                id=p.id,
                fecha=p.fecha_postulacion,
                contacto=any(e.tipo == "PRIMER_CONTACTO_ENTREVISTA" for e in eventos),
                resuelta=resuelta,
                pares=pares,
            )
        )
    return envios


def ventanas(raiz: Path, hoy: date | None = None) -> ReporteVentanas:
    hoy = hoy or date.today()
    config = cargar_configuracion(raiz).medicion
    envios = _envios(raiz, config, hoy)
    horas = revisiones_semanales.revisiones(raiz)
    if not envios:
        return ReporteVentanas(
            ventana_semanas=config.ventana_semanas,
            minimo_contactos=config.minimo_contactos,
            linea_base=None,
            ventanas=[],
            comparaciones=[],
        )
    largo = timedelta(weeks=config.ventana_semanas)
    inicio = min(e.fecha for e in envios)
    resultado: list[Ventana] = []
    numero = 1
    while inicio + (numero - 1) * largo <= hoy:
        desde = inicio + (numero - 1) * largo
        hasta = desde + largo - timedelta(days=1)
        cohorte = [e for e in envios if desde <= e.fecha <= hasta]
        contactos = sum(e.contacto for e in cohorte)
        del_periodo = [r for r in horas if desde <= r.hasta <= hasta]
        total_horas = sum(r.horas_esfuerzo for r in del_periodo) if del_periodo else None
        resultado.append(
            Ventana(
                numero=numero,
                desde=desde,
                hasta=hasta,
                completa=hasta < hoy,
                madura=hoy - hasta >= timedelta(days=config.dias_para_resolver),
                envios=len(cohorte),
                contactos=contactos,
                tasa_contacto=round(contactos / len(cohorte), 4) if cohorte else None,
                horas_esfuerzo=total_horas,
                contactos_por_hora=round(contactos / total_horas, 4) if total_horas else None,
                conclusion="con_datos" if contactos >= config.minimo_contactos else "sin_conclusion",
            )
        )
        numero += 1
    return ReporteVentanas(
        ventana_semanas=config.ventana_semanas,
        minimo_contactos=config.minimo_contactos,
        linea_base=1,
        ventanas=resultado,
        comparaciones=[_comparar(resultado[0], v, config) for v in resultado[1:]],
    )


def _comparar(base: Ventana, ventana: Ventana, config: Medicion) -> Comparacion:
    if base.conclusion == "sin_conclusion" or ventana.conclusion == "sin_conclusion":
        return Comparacion(
            ventana=ventana.numero,
            tasa_contacto_dif=None,
            contactos_por_hora_dif=None,
            lectura=(
                f"sin conclusión: la línea base tiene {base.contactos} contactos y la ventana {ventana.numero} "
                f"tiene {ventana.contactos}; se piden al menos {config.minimo_contactos} en cada una."
            ),
        )

    def dif(a: float | None, b: float | None) -> float | None:
        return round(a - b, 4) if a is not None and b is not None else None

    return Comparacion(
        ventana=ventana.numero,
        tasa_contacto_dif=dif(ventana.tasa_contacto, base.tasa_contacto),
        contactos_por_hora_dif=dif(ventana.contactos_por_hora, base.contactos_por_hora),
        lectura="tendencia asociada frente a la línea base; no prueba que una respuesta o un cambio la causara.",
    )


def respuestas(raiz: Path, hoy: date | None = None) -> ReporteRespuestas:
    """D16: tasa de contacto por versión de respuesta, suavizada hacia la tasa base del usuario."""
    hoy = hoy or date.today()
    config = cargar_configuracion(raiz).medicion
    usadas = [e for e in _envios(raiz, config, hoy) if e.resuelta]
    usos_totales, contactos_totales = len(usadas), sum(e.contacto for e in usadas)
    base = contactos_totales / usos_totales if usos_totales else None
    por_par: dict[tuple[str, str], list[_Envio]] = {}
    for e in usadas:
        for par in set(e.pares):
            por_par.setdefault(par, []).append(e)
    filas = []
    for (respuesta_id, version), grupo in por_par.items():
        usos, contactos = len(grupo), sum(e.contacto for e in grupo)
        suavizada = (contactos + config.usos_virtuales * base) / (usos + config.usos_virtuales)
        suficiente = usos >= config.usos_para_recomendar
        filas.append(
            UsoRespuesta(
                respuesta_id=respuesta_id,
                version=version,
                usos=usos,
                contactos=contactos,
                tasa_suavizada=round(suavizada, 4),
                marca="pocos_datos" if not suficiente else ("sobre_la_base" if suavizada > base else "bajo_la_base"),
                recomendar=suficiente and suavizada > base,
            )
        )
    return ReporteRespuestas(
        usos_totales=usos_totales,
        contactos_totales=contactos_totales,
        tasa_base=round(base, 4) if base is not None else None,
        respuestas=sorted(filas, key=lambda f: (-f.usos, f.respuesta_id, f.version)),
    )


class FamiliasMedicion(BaseModel):
    """Clasificaciones explícitas para registros históricos o términos de búsqueda."""

    model_config = ConfigDict(extra="forbid")
    oportunidades: dict[str, str] = Field(default_factory=dict)
    consultas: dict[str, str] = Field(default_factory=dict)
    metodo: str | None = None


def _registro_oportunidad(raiz: Path, o: oportunidades.Oportunidad) -> date | None:
    archivo = raiz / "oportunidades" / o.id / "eventos.jsonl"
    if archivo.is_file():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            evento = oportunidades.Evento.model_validate_json(linea)
            if evento.tipo == "REGISTRADA":
                return evento.fecha.astimezone().date()
    return None


def _calificada(o: oportunidades.Oportunidad, config: Priorizacion) -> bool | None:
    e = o.evaluacion
    if ranking.motivo_de_descarte(o, config):
        return False
    if not e or set(e.criterios) != set(config.criterios):
        return None
    filtros_requeridos = set(config.filtros_activos) - oportunidades.FILTROS_DEL_CODIGO
    if not filtros_requeridos.issubset(e.filtros):
        return None
    quiero, tengo, _, _ = ranking.puntuar(o, config)
    return tengo >= config.umbrales.tengo and quiero >= config.umbrales.quiero


def _tokens(gasto: dict) -> int:
    return sum(gasto["tokens"].values())


def _fila_rendimiento(altas: list, envios: list, consultas: list, lotes: list, config: Medicion, madura: bool) -> dict:
    calificadas = sum(a["calificada"] is True for a in altas)
    sin_calificar = sum(a["calificada"] is None for a in altas)
    contactos = sum(e["contacto"] for e in envios)
    medidos = [e for e in envios if e["consumo"] is not None]
    tokens_envios = sum(_tokens(e["consumo"]) for e in medidos) if medidos else None
    tokens_busqueda = sum(_tokens(l["consumo"]) for l in lotes) if lotes else None
    enlazadas = set().union(*(set(l["consultas"]) for l in lotes))
    cubiertas = len(set(consultas) & enlazadas)
    busqueda_completa = bool(consultas) and cubiertas == len(consultas) and all(l["consultas"] for l in lotes)
    envio_completo = bool(envios) and len(medidos) == len(envios)

    def tasa(numerador, denominador):
        return round(numerador / denominador, 2) if numerador is not None and denominador else None

    return {
        "oportunidades_unicas": len(altas),
        "calificadas": calificadas,
        "sin_evaluacion_comparable": sin_calificar,
        "consultas": len(consultas),
        "consultas_con_consumo": cubiertas,
        "lotes_busqueda_medidos": len(lotes),
        "tokens_busqueda_observados": tokens_busqueda,
        "tokens_observados_por_calificada": tasa(tokens_busqueda, calificadas),
        "tokens_por_calificada": tasa(tokens_busqueda, calificadas) if busqueda_completa and not sin_calificar else None,
        "envios_confirmados": len(envios),
        "envios_con_consumo": len(medidos),
        "tokens_envios_atribuidos": tokens_envios,
        "tokens_por_envio_medido": tasa(tokens_envios, len(medidos)),
        "tokens_por_envio": tasa(tokens_envios, len(envios)) if envio_completo else None,
        "primeros_contactos": contactos,
        "tasa_contacto": round(contactos / len(envios), 4) if envios else None,
        "tokens_envios_por_primer_contacto": tasa(tokens_envios, contactos) if envio_completo else None,
        "tokens_por_primer_contacto": tasa(tokens_busqueda + tokens_envios, contactos)
        if busqueda_completa and envio_completo else None,
        "conclusion": "con_datos" if madura and contactos >= config.minimo_contactos else "sin_conclusion",
    }


def rendimiento(repo: Path, raiz: Path, hoy: date | None = None, familias: FamiliasMedicion | None = None) -> dict:
    """B52: cohortes de alta y envío, costos observados y esfuerzo declarado por ventana."""
    hoy = hoy or date.today()
    configuracion = cargar_configuracion(raiz)
    config = configuracion.medicion
    if familias is None:
        archivo = raiz / "medicion" / "familias.json"
        familias = FamiliasMedicion.model_validate_json(archivo.read_text(encoding="utf-8")) if archivo.is_file() else FamiliasMedicion()
    familia_consulta = {normalizar(k): v for k, v in familias.consultas.items()}
    sin_fuente, sin_familia = "sin fuente inicial", "sin familia registrada"
    altas, por_id = [], {}
    for o in oportunidades.listar(raiz):
        fila = {
            "fecha": _registro_oportunidad(raiz, o),
            "fuente": o.fuentes[0].nombre if o.fuentes else sin_fuente,
            "familia": (o.evaluacion.familia if o.evaluacion else None) or familias.oportunidades.get(o.id) or sin_familia,
            "calificada": _calificada(o, configuracion.priorizacion),
        }
        por_id[o.id] = fila
        altas.append(fila)
    consultas = busquedas.consultas(raiz)
    confirmadas, lotes = consumo.para_rendimiento(repo, raiz, consultas)
    envios = []
    for envio in confirmadas:
        fila = por_id.get(envio["id"], {})
        contacto = any(e.tipo == "PRIMER_CONTACTO_ENTREVISTA" and e.fecha.astimezone().date() <= hoy
                       for e in postulaciones.eventos_de(raiz, envio["id"]))
        envios.append({
            "fecha": date.fromisoformat(envio["dia"]),
            "fuente": fila.get("fuente", sin_fuente),
            "familia": fila.get("familia", familias.oportunidades.get(envio["id"], sin_familia)),
            "portal": envio["portal"], "contacto": contacto, "consumo": envio["consumo"],
        })
    datos_consultas = [{"fecha": c.fecha.astimezone().date(), "fuente": c.fuente,
                       "familia": c.familia or familia_consulta.get(normalizar(c.consulta), sin_familia)} for c in consultas]
    for lote in lotes:
        for campo in ("fuente", "familia"):
            valores = {datos_consultas[i][campo] for i in lote["consultas"]}
            lote[campo] = next(iter(valores)) if len(valores) == 1 else "búsqueda sin atribución única"
    revisiones = revisiones_semanales.revisiones(raiz)
    fechas = [f["fecha"] for f in altas + envios + datos_consultas + lotes if f["fecha"] is not None and f["fecha"] <= hoy]
    fechas.extend(r.desde for r in revisiones if r.hasta <= hoy)
    if not fechas:
        fechas = [hoy]

    def periodo(desde: date, hasta: date) -> dict:
        madura = hoy - hasta >= timedelta(days=config.dias_para_resolver)

        def dentro(fila):
            return fila["fecha"] is not None and desde <= fila["fecha"] <= min(hasta, hoy)

        a = [f for f in altas if dentro(f)]
        e = [f for f in envios if dentro(f)]
        c = [i for i, f in enumerate(datos_consultas) if dentro(f)]
        l = [f for f in lotes if dentro(f)]

        def agrupar(campo):
            grupos = defaultdict(lambda: ([], [], [], []))
            for fila in a if campo != "portal" else []:
                grupos[fila[campo]][0].append(fila)
            for fila in e:
                grupos[fila[campo]][1].append(fila)
            if campo != "portal":
                for i in c:
                    grupos[datos_consultas[i][campo]][2].append(i)
                for fila in l:
                    grupos[fila[campo]][3].append(fila)
            return {nombre: _fila_rendimiento(*filas, config, madura) for nombre, filas in sorted(grupos.items())}

        horas = [r for r in revisiones if desde <= r.desde <= r.hasta <= min(hasta, hoy)]
        total = _fila_rendimiento(a, e, c, l, config, madura)
        total_horas = sum(r.horas_esfuerzo for r in horas) if horas else None
        return {
            "desde": desde.isoformat(), "hasta": hasta.isoformat(), "completa": hasta < hoy, "madura": madura,
            "total": total,
            "horas_esfuerzo_declaradas": total_horas,
            "contactos_por_hora_declarada": round(total["primeros_contactos"] / total_horas, 4) if total_horas else None,
            "dias_con_esfuerzo_declarado": sum((r.hasta - r.desde).days + 1 for r in horas),
            "revisiones_en_limites": sum(r.desde <= min(hasta, hoy) and desde <= r.hasta and r not in horas for r in revisiones),
            "por_fuente": agrupar("fuente"), "por_familia": agrupar("familia"), "por_portal_envio": agrupar("portal"),
        }

    inicio = min(fechas)
    largo = timedelta(weeks=config.ventana_semanas)
    periodos = []
    desde = inicio
    while desde <= hoy:
        periodos.append(periodo(desde, desde + largo - timedelta(days=1)))
        desde += largo
    return {
        "ventana_semanas": config.ventana_semanas,
        "minimo_contactos": config.minimo_contactos,
        "oportunidades_sin_fecha_de_alta": sum(a["fecha"] is None for a in altas),
        "metodo_clasificacion_historica": familias.metodo,
        "acumulado": periodo(inicio, hoy), "ventanas": periodos,
        "nota": "Altas por registro, umbrales y filtros actuales; cada ID cuenta una vez por primera fuente registrada. "
                "Envíos y contactos por fecha de confirmación con evidencia, y portal efectivo por separado. "
                "Tokens de búsqueda observados en subagentes con consulta registrada; gasto de envío atribuido por B44. "
                "Las horas se declaran globalmente; las revisiones que cruzan límites no se prorratean. " + NOTA,
    }
