"""Gasto por sesión, etapa y tipo de proceso, desde los transcripts locales de Claude Code."""

import json
import os
import re
from collections import Counter, defaultdict
from collections.abc import Set
from datetime import datetime
from pathlib import Path
from statistics import median

from agente0 import busquedas, oportunidades, postulaciones
from agente0.ids import normalizar

SIN_ETAPA = "sin skill"
COMANDOS_DEL_CLI = {"clear", "compact", "config", "context", "effort", "exit", "fast", "model", "resume", "usage"}
COMANDO = re.compile(r"\s*(?:<command-message>.{0,60}?</command-message>\s*)?<command-name>/?([\w:-]+)<", re.S)
# USD de lista por millón de tokens: entrada, escritura de caché 5 min, escritura 1 h, lectura de caché, salida.
# No es lo que descuenta el plan; sirve para comparar procesos y modelos.
PRECIOS = {
    "claude-sonnet-5-5": (2, 2.5, 4, 0.10, 10),
    "claude-opus-5-5": (4, 5, 8, 0.20, 20),
    "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),
}
HAIKU_SOBRE_100K = (0.50, 0.625, 1, 0.05, 2.50)
# Por la descripción con que se lanza cada subagente.
PROCESOS = (
    ("buscar vacantes (1 fuente)", r"^(Búsqueda|Buscar)"),
    ("sueldos (1 rol y mercado)", r"^(Sueldos|Investigar sueldos)"),
    ("revisar correo", r"^Correo"),
    ("revisar CV", r"Revisor|Revisión|Revisar"),
    ("adaptar CV", r"CV adaptado|Adaptar CV"),
    ("preparar postulación", r"Carril|Preparar post|Reconocer"),
)
PRECHEQUEO = re.compile(r"\bagente0\s+carriles\s+prechequeo\b(?:\s+(--[\w-]+))?")
CONFIRMACION = re.compile(r"\bconfirmar(?:_envio)?\b")
OPERACION = re.compile(
    r"/cv/|/postulaciones/|autonomia evaluar|mercado evaluar|postulacion\b|confirmar_envio|adaptar_cv|postular"
)
IDENTIFICADOR = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)+")
COMPARTIDO = "compartido"
SIN_ATRIBUIR = "sin_atribuir"
ESCALA_USD = 100_000_000
MARGEN_CONFIRMACION_SEGUNDOS = 300
MARGEN_CIERRE_SEGUNDOS = 60
# CV adaptado por el propio agente principal: sus turnos se agrupan en tramos y cada tramo debe verificar un CV.
MARCA_CV = re.compile(r'cv_ats\.tex|base_ats|agente0 cv verificar|"adaptar_cv"|/cv/[\w-]+/(auditoria|resumen)\.md')
VERIFICACION_CV = re.compile(r"^Bash .*agente0 cv verificar", re.S)
TURNOS_DE_HUECO = 3
# B35: una sesión es limpia si su primera postulación parte con este contexto o menos (tras `/clear`).
CONTEXTO_LIMPIO = 80_000
ENVIOS_LIMPIOS_MINIMOS = 5
AHORRO_MINIMO = 0.25


def carpeta_transcripts(repo: Path) -> Path:
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    return base / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo))


def costo(uso: dict, modelo: str | None) -> float:
    entrada, lectura = uso.get("input_tokens", 0), uso.get("cache_read_input_tokens", 0)
    escritura = uso.get("cache_creation_input_tokens", 0)
    una_hora = (uso.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
    precio = PRECIOS.get(modelo, PRECIOS["claude-sonnet-5-5"])
    if modelo == "claude-haiku-5-5" and entrada + escritura + lectura > 100_000:
        precio = HAIKU_SOBRE_100K
    cantidades = (entrada, escritura - una_hora, una_hora, lectura, uso.get("output_tokens", 0))
    return sum(c * p for c, p in zip(cantidades, precio)) / 1e6


def _dia(marca: str) -> str:
    return datetime.fromisoformat(marca).astimezone().date().isoformat()


def _lineas(archivo: Path):
    with archivo.open(encoding="utf-8", errors="ignore") as contenido:
        for linea in contenido:
            try:
                yield json.loads(linea)
            except json.JSONDecodeError:
                continue  # la sesión en curso puede tener la última línea a medio escribir


def _recorrer(archivo: Path, skills: set[str], etapa: str):
    """Devuelve los turnos y, por cada subagente lanzado, la etapa y el turno que lo lanzó."""
    turnos, lanzados, indice = [], {}, {}
    comandos = {}
    cierres_prechequeo = {}
    for linea in _lineas(archivo):
        mensaje = linea.get("message")
        if not isinstance(mensaje, dict):
            continue
        contenido = mensaje.get("content")
        if linea.get("type") == "user" and isinstance(contenido, str):
            comando = COMANDO.match(contenido)
            if comando and comando[1] not in COMANDOS_DEL_CLI:
                etapa = comando[1]
        uso = mensaje.get("usage")
        # Un mismo mensaje ocupa una línea por bloque y todas repiten su `usage`.
        if uso and mensaje.get("id") not in indice:
            contexto = sum(
                uso.get(c, 0) for c in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
            )
            if contexto:
                indice[mensaje.get("id")] = len(turnos)
                usd = costo(uso, mensaje.get("model"))
                dia = _dia(linea["timestamp"]) if linea.get("timestamp") else None
                turnos.append(
                    {
                        "mensaje": mensaje["id"],
                        "etapa": etapa,
                        "usd": usd,
                        "contexto": contexto,
                        "usos": [],
                        "confirmaciones": [],
                        "dia": dia,
                        "fecha": datetime.fromisoformat(linea["timestamp"]).astimezone() if dia else None,
                        "tokens": {
                            "entrada": uso.get("input_tokens", 0),
                            "escritura_cache": uso.get("cache_creation_input_tokens", 0),
                            "lectura_cache": uso.get("cache_read_input_tokens", 0),
                            "salida": uso.get("output_tokens", 0),
                        },
                    }
                )
        for bloque in contenido if isinstance(contenido, list) else []:
            if bloque.get("type") == "tool_result" and not bloque.get("is_error"):
                cierre = cierres_prechequeo.pop(bloque.get("tool_use_id"), None)
                if cierre is not None:
                    try:
                        informe = json.loads(bloque.get("content", ""))
                    except (TypeError, ValueError):
                        informe = None
                    if isinstance(informe, dict) and isinstance(informe.get("lanzamientos_evitados"), int):
                        turnos[cierre]["evitados"] = informe["lanzamientos_evitados"]
                comando = comandos.get(bloque.get("tool_use_id"))
                if comando is not None:
                    posicion, texto = comando
                    resultado = str(bloque.get("content", ""))
                    if "POSTULADO" in resultado:
                        ids = re.findall(r'"id"\s*:\s*"([a-z0-9-]+)"', resultado)
                        turnos[posicion]["usos"].extend(f"resultado confirmar {id_}" for id_ in ids)
                        fecha = turnos[posicion]["fecha"]
                        if linea.get("timestamp"):
                            fecha = datetime.fromisoformat(linea["timestamp"]).astimezone()
                        turnos[posicion]["confirmaciones"].append((fecha, " ".join(ids) or texto))
            if bloque.get("type") != "tool_use":
                continue
            nombre, argumentos = bloque.get("name"), bloque.get("input", {})
            posicion = indice.get(mensaje.get("id"))
            if posicion is not None:
                texto = argumentos.get("command") or json.dumps(argumentos, ensure_ascii=False)
                turnos[posicion]["usos"].append(f"{nombre} {texto}")
                if nombre == "Bash" and (marca := PRECHEQUEO.search(texto)):
                    if marca[1] is None:
                        turnos[posicion]["inicio_prechequeo"] = True
                    elif marca[1] == "--observaciones":
                        cierres_prechequeo[bloque["id"]] = posicion
                if nombre == "Bash" and CONFIRMACION.search(texto):
                    comandos[bloque["id"]] = (posicion, texto)
                    turnos[posicion]["confirmaciones"].append((turnos[posicion]["fecha"], texto))
            if nombre == "Skill" and argumentos.get("skill") in skills:
                etapa = argumentos["skill"]
            elif nombre in ("Agent", "Task"):
                lanzados[bloque["id"]] = (etapa, posicion, argumentos.get("prompt", ""))
    return turnos, lanzados


def _leer_sesion(archivo: Path, skills: set[str]):
    turnos, lanzados = _recorrer(archivo, skills, SIN_ETAPA)
    subagentes = []
    for hijo in sorted((archivo.with_suffix("") / "subagents").glob("agent-*.jsonl")):
        meta_archivo = hijo.with_suffix(".meta.json")
        meta = json.loads(meta_archivo.read_text(encoding="utf-8")) if meta_archivo.exists() else {}
        etapa, posicion, prompt = lanzados.get(meta.get("toolUseId"), (SIN_ETAPA, None, ""))
        propios, _ = _recorrer(hijo, skills, etapa)
        if propios:
            datos = {
                "descripcion": meta.get("description", hijo.stem),
                "identificador": meta.get("toolUseId") or hijo.stem,
                "etapa": etapa,
                "turno": posicion,
                "prompt": prompt,
            }
            marcas = [datetime.fromisoformat(f) for linea in _lineas(hijo) if (f := linea.get("timestamp"))]
            datos |= {"inicio": min(marcas, default=None), "fin": max(marcas, default=None)}
            subagentes.append({**datos, "turnos": propios, "usd": _total(propios)})
    return turnos, subagentes


def _total(turnos: list) -> float:
    return sum(t["usd"] for t in turnos)


def _resumir(turnos: list) -> dict:
    return {
        "turnos": len(turnos),
        "contexto_max_k": round(max(t["contexto"] for t in turnos) / 1000),
        "usd": round(_total(turnos), 2),
    }


def _sumar_etapas(etapas: dict, turnos: list, subagentes: list) -> None:
    for turno in turnos:
        etapas[turno["etapa"]] = etapas.get(turno["etapa"], 0) + turno["usd"]
    for hijo in subagentes:
        etapas[hijo["etapa"]] = etapas.get(hijo["etapa"], 0) + hijo["usd"]


def _ordenar(etapas: dict) -> dict:
    return {e: round(g, 2) for e, g in sorted(etapas.items(), key=lambda par: -par[1])}


def resumir_sesion(archivo: Path, skills: set[str]) -> dict | None:
    turnos, subagentes = _leer_sesion(archivo, skills)
    if not turnos:
        return None
    etapas: dict[str, float] = {}
    _sumar_etapas(etapas, turnos, subagentes)
    principal, hijos = _total(turnos), sum(s["usd"] for s in subagentes)
    inicio = next(linea["timestamp"] for linea in _lineas(archivo) if linea.get("timestamp"))
    mayores = sorted(subagentes, key=lambda s: -s["usd"])[:3]
    return {
        "sesion": archivo.stem[:8],
        "fecha": _dia(inicio),
        "usd": round(principal + hijos, 2),
        "principal": {"contexto_inicial_k": round(turnos[0]["contexto"] / 1000), **_resumir(turnos)},
        "subagentes": {
            "cantidad": len(subagentes),
            "usd": round(hijos, 2),
            "mayores": [{"descripcion": s["descripcion"], **_resumir(s["turnos"])} for s in mayores],
        },
        "etapas_usd": _ordenar(etapas),
    }


def _sesiones(repo: Path, permitir_vacio: bool = False) -> tuple[list[Path], set[str]]:
    carpeta = carpeta_transcripts(repo)
    archivos = sorted(carpeta.glob("*.jsonl"), key=lambda a: a.stat().st_mtime, reverse=True)
    if not archivos and not permitir_vacio:
        raise ValueError(f"no hay transcripts en {carpeta}")
    bases = (repo / ".claude", Path.home() / ".claude")
    return archivos, {s.parent.name for base in bases for s in base.glob("skills/*/SKILL.md")}


def ultimas_sesiones(repo: Path, cantidad: int = 1) -> list[dict]:
    """Las sesiones más recientes del proyecto, la última al final."""
    archivos, skills = _sesiones(repo)
    sesiones = []
    for archivo in archivos:
        sesion = resumir_sesion(archivo, skills)
        if sesion:
            sesiones.append(sesion)
        if len(sesiones) == cantidad:
            break
    return sesiones[::-1]


def _confirmaciones(datos: Path) -> dict:
    """La transición a POSTULADO fija el intento. Los comandos del chat no prueban un envío."""
    confirmadas = {}
    for archivo in datos.glob("postulaciones/*/eventos.jsonl"):
        id_ = archivo.parent.name
        intento = 0
        for evento in postulaciones.eventos_de(datos, id_):
            if evento.tipo != "CAMBIO_ESTADO":
                continue
            if evento.estado == "ENVIO_INTENTADO":
                intento += 1
            if evento.estado != "POSTULADO" or not intento:
                continue
            carpeta = archivo.parent / "instantanea" / f"{intento:03d}"
            evidencia = carpeta / "evidencia.json"
            if not evidencia.is_file() or not (carpeta / "envio.json").is_file():
                continue
            prueba = postulaciones.Evidencia.model_validate_json(evidencia.read_text(encoding="utf-8"))
            envio = postulaciones.instantanea(datos, id_, intento)
            fuentes = []
            if (datos / "oportunidades" / id_ / "oportunidad.json").is_file():
                fuentes = [fuente.nombre for fuente in oportunidades.cargar(datos, id_).fuentes]
            confirmadas[id_] = {
                "fecha": evento.fecha.astimezone(),
                "intento": intento,
                "evidencia": prueba.tipo,
                "portal": envio.portal or "sin portal",
                "fuentes": fuentes,
                "preguntas": len(envio.respuestas),
            }
            break
    return confirmadas


def _consumo(contador: Counter) -> dict:
    return {
        "usd": contador["costo"] / ESCALA_USD,
        "tokens": {campo: contador[campo] for campo in ("entrada", "escritura_cache", "lectura_cache", "salida")},
    }


def _referencias(texto: str, conocidas: Set[str]) -> set[str]:
    return {nombre for nombre in IDENTIFICADOR.findall(texto) if nombre in conocidas}


def _destinos(turnos: list, conocidas: set[str]) -> list[set[str]]:
    """Rellena huecos breves solo si ambos extremos son de la misma oportunidad."""
    destinos = []
    anterior = None
    for posicion, turno in enumerate(turnos):
        ids = set()
        for uso in turno["usos"]:
            if uso.startswith(("Agent ", "Task ", "resultado ")) or OPERACION.search(uso):
                ids.update(_referencias(uso, conocidas))
        destinos.append(ids)
        if not ids:
            continue
        if anterior is not None and posicion - anterior <= TURNOS_DE_HUECO and ids == destinos[anterior] and len(ids) == 1:
            for intermedio in range(anterior + 1, posicion):
                destinos[intermedio] = ids
        anterior = posicion
    return destinos


class _Atribucion:
    """Acumula cada turno una vez y conserva por separado la confirmación y su costo observable."""

    def __init__(self, datos: Path):
        self.confirmadas = _confirmaciones(datos)
        self.conocidas = {ruta.parent.name for ruta in datos.glob("oportunidades/*/oportunidad.json")}
        self.conocidas.update(ruta.parent.name for ruta in datos.glob("postulaciones/*/eventos.jsonl"))
        self.costos = defaultdict(lambda: defaultdict(Counter))
        self.corridas = {}
        self.origen = {}
        self.contextos = defaultdict(list)
        self.limpias = {}
        self.vistos = {}

    def _ubicar_confirmaciones(self, sesion: str, turno: dict, agente: str) -> None:
        for fecha, texto in turno["confirmaciones"]:
            if not fecha:
                continue
            for id_ in _referencias(texto, self.confirmadas.keys()):
                distancia = abs((self.confirmadas[id_]["fecha"] - fecha).total_seconds())
                if distancia <= MARGEN_CONFIRMACION_SEGUNDOS:
                    candidato = (distancia, sesion, agente)
                    self.origen[id_] = min(candidato, self.origen.get(id_, candidato))

    def registrar(self, sesion: str, turnos: list, subagentes: list) -> None:
        grupos = {"atribuido": Counter(), COMPARTIDO: Counter(), SIN_ATRIBUIR: Counter()}
        destinos = _destinos(turnos, self.conocidas)

        def sumar(turno: dict, ids: set[str], agente: str) -> None:
            clave = (agente, turno["mensaje"], turno["fecha"], turno["usd"], hash(tuple(turno["usos"])))
            if self.vistos.setdefault(clave, sesion) != sesion:
                return
            self._ubicar_confirmaciones(sesion, turno, agente)
            gasto = Counter(turno["tokens"], costo=round(turno["usd"] * ESCALA_USD))
            if len(ids) > 1 or COMPARTIDO in ids:
                grupos[COMPARTIDO].update(gasto)
                return
            id_ = next(iter(ids), None)
            if id_ not in self.confirmadas or not turno["fecha"]:
                grupos[SIN_ATRIBUIR].update(gasto)
                return
            diferencia = (self.confirmadas[id_]["fecha"] - turno["fecha"]).total_seconds()
            if diferencia < -MARGEN_CIERRE_SEGUNDOS:
                grupos[SIN_ATRIBUIR].update(gasto)
                return
            grupos["atribuido"].update(gasto)
            cuenta = self.costos[id_][sesion]
            cuenta.update(gasto)
            cuenta[agente] += gasto["costo"]
            if agente == "principal":
                self.contextos[id_, sesion].append(turno["contexto"])
                self.limpias.setdefault(sesion, turno["contexto"] <= CONTEXTO_LIMPIO)

        for hijo in subagentes:
            proceso = _proceso(hijo["descripcion"])
            if proceso in (PROCESOS[0][0], PROCESOS[1][0]):
                for turno in hijo["turnos"]:
                    sumar(turno, {COMPARTIDO}, "subagentes")
                continue
            ids = _referencias(hijo["prompt"] + " " + hijo["descripcion"], self.conocidas)
            if len(ids) == 1 and proceso in ("preparar postulación", "adaptar CV", "revisar CV"):
                for turno in hijo["turnos"]:
                    sumar(turno, ids, "subagentes")
                continue
            propios = _destinos(hijo["turnos"], self.conocidas)
            ids.update(set().union(*propios))
            if not ids and hijo["turno"] is not None and proceso != "otros":
                ids = destinos[hijo["turno"]]
            for turno, referencias in zip(hijo["turnos"], propios):
                sumar(turno, referencias or ids, "subagentes")

        for turno, ids in zip(turnos, destinos):
            sumar(turno, ids, "principal")
        total = sum(grupos.values(), Counter())
        self.corridas[sesion] = {nombre: _consumo(grupo) for nombre, grupo in grupos.items()}
        self.corridas[sesion]["total"] = _consumo(total)

    def envios(self) -> list[dict]:
        filas = []
        for id_, confirmada in sorted(self.confirmadas.items(), key=lambda par: par[1]["fecha"]):
            fecha = confirmada["fecha"]
            partes = self.costos[id_]
            total = sum(partes.values(), Counter())
            _, sesion, origen = self.origen.get(id_, (None, None, None))
            contextos = self.contextos[id_, sesion]
            comparable = origen == "principal" and len(partes) == 1 and bool(contextos)
            filas.append({
                **confirmada,
                "fecha": fecha.isoformat(),
                "dia": fecha.date().isoformat(),
                "id": id_,
                "sesion": sesion,
                "confirmacion_en": origen,
                "limpia": self.limpias[sesion] if comparable else None,
                "contexto_inicial_k": round(contextos[0] / 1000) if contextos else None,
                "contexto_medio_k": round(sum(contextos) / len(contextos) / 1000) if contextos else None,
                "turnos": len(contextos),
                "principal_usd": total["principal"] / ESCALA_USD if partes else None,
                "subagentes_usd": total["subagentes"] / ESCALA_USD if partes else None,
                "consumo": _consumo(total) if partes else None,
                "por_corrida": {clave: _consumo(parte) for clave, parte in partes.items()},
            })
        return filas


def _proceso(descripcion: str) -> str:
    return next((nombre for nombre, patron in PROCESOS if re.search(patron, descripcion)), "otros")


def _dias_con_cv(datos: Path) -> dict[str, set[str]]:
    dias: dict[str, set[str]] = {}
    for carpeta in datos.glob("oportunidades/*/cv/*"):
        dias.setdefault(carpeta.parts[-3], set()).add(carpeta.name[:10])
    return dias


def _tramos_cv(turnos: list, dias_con_cv: dict):
    """Turnos seguidos que trabajan un CV y lo verifican, con las vacantes que nombran y tienen un CV de ese día
    (los comandos suelen armar la ruta con variables, así que basta el ID)."""
    tramos: list[list[int]] = []
    for i, turno in enumerate(turnos):
        if not any(MARCA_CV.search(uso) for uso in turno["usos"]):
            continue
        if tramos and i - tramos[-1][1] <= TURNOS_DE_HUECO:
            tramos[-1][1] = i
        else:
            tramos.append([i, i])
    for desde, hasta in tramos:
        tramo = turnos[desde : hasta + 1]
        usos = [uso for t in tramo for uso in t["usos"]]
        if not any(VERIFICACION_CV.search(uso) for uso in usos):
            continue
        dias = {t["dia"] for t in tramo}
        yield tramo, {i for i, propios in dias_con_cv.items() if propios & dias and any(i in uso for uso in usos)}


def _cv_en_principal(turnos: list, subagentes: list, dias_con_cv: dict) -> list[float]:
    """Gasto de cada CV que escribió el agente principal, con sus correcciones. No cuenta los que verificó un
    subagente de la sesión (son suyos), salvo el revisor, cuyo gasto va aparte."""
    delegados = {
        id_
        for s in subagentes
        if _proceso(s["descripcion"]) != "revisar CV"
        for _, ids in _tramos_cv(s["turnos"], dias_con_cv)
        for id_ in ids
    }
    gastos: dict[str, float] = {}
    for tramo, ids in _tramos_cv(turnos, dias_con_cv):
        for id_ in ids - delegados:
            gastos[id_] = gastos.get(id_, 0) + _total(tramo) / len(ids - delegados)
    return list(gastos.values())


def _consultas_por_subagente(buscadores: list, consultas: list) -> list[tuple[dict, set, list]]:
    """Cruza cada consulta del registro con el subagente que estaba corriendo y nombra su fuente. Las que nadie
    nombra (una fuente revisada de paso) van al único subagente en curso que la usó en sus herramientas."""
    cruces = [(s, set(), []) for s in buscadores]
    for consulta in consultas:
        en_curso = [c for c in cruces if c[0]["inicio"] and c[0]["inicio"] <= consulta.fecha <= c[0]["fin"]]
        clave = normalizar(consulta.fuente).split("-")[0]
        nombran = [c for c in en_curso if f"-{clave}-" in f"-{normalizar(c[0]['descripcion'])}-"]
        if len(nombran) == 1:
            nombran[0][1].add(consulta.fuente)
            nombran[0][2].append(consulta)
        elif not nombran:
            fuente = consulta.fuente.casefold()
            usan = [c for c in en_curso if any(fuente in u.casefold() for t in c[0]["turnos"] for u in t["usos"])]
            if len(usan) == 1:
                usan[0][2].append(consulta)
    return cruces


def _rendimiento(grupos: dict) -> dict:
    def fila(g: dict) -> dict:
        return {
            "subagentes": g["subagentes"],
            "usd": round(g["usd"], 2),
            "vistas": g["vistas"],
            "lecturas": g["lecturas"],
            "usd_por_100_vistas": round(100 * g["usd"] / g["vistas"], 2) if g["vistas"] else None,
            "usd_por_lectura": round(g["usd"] / g["lecturas"], 2) if g["lecturas"] else None,
        }

    total = {c: sum(g[c] for g in grupos.values()) for c in ("subagentes", "usd", "vistas", "lecturas")}
    filas = {n: fila(g) for n, g in sorted(grupos.items(), key=lambda par: -par[1]["usd"])}
    return filas | ({"total": fila(total)} if grupos else {})


def _estadistica(grupos: dict) -> dict:
    return {
        nombre: {
            "n": len(v),
            "usd_mediana": round(median(v), 2),
            "usd_min": round(min(v), 2),
            "usd_max": round(max(v), 2),
        }
        for nombre, v in sorted(grupos.items(), key=lambda par: -sum(par[1]))
    }


def _prechequeos(turnos: list):
    """Tramos del principal entre la apertura y el informe final. Excluir cortes y cambios de operación."""
    inicio = None
    for i, turno in enumerate(turnos):
        if turno.get("inicio_prechequeo"):
            inicio = i
        if inicio is None:
            continue
        if turno["etapa"] != turnos[inicio]["etapa"]:
            inicio = None
        elif "evitados" in turno:
            yield turnos[inicio : i + 1], turno["evitados"]
            inicio = None


def por_proceso(repo: Path, datos: Path | None = None) -> dict:
    """Costo unitario de cada tipo de proceso en todo el historial. Las postulaciones, el CV hecho en el agente
    principal y el cruce con el registro de búsquedas piden los datos del usuario."""
    archivos, skills = _sesiones(repo, permitir_vacio=datos is not None)
    atribucion = _Atribucion(datos) if datos else None
    procesos, portales, tamanos, etapas = {}, {}, {}, {}
    contextos = defaultdict(list)
    gasto_previo = Counter()
    lotes = evitados = 0
    consultas = busquedas.consultas(datos) if datos else []
    dias_con_cv = _dias_con_cv(datos) if datos else {}
    fuentes, cvs, sin_registro = {}, [], []
    for archivo in archivos:
        turnos, subagentes = _leer_sesion(archivo, skills)
        _sumar_etapas(etapas, turnos, subagentes)
        for tramo, descartes in _prechequeos(turnos):
            lotes += 1
            evitados += descartes
            for turno in tramo:
                gasto_previo.update(turno["tokens"])
                gasto_previo["costo"] += round(turno["usd"] * ESCALA_USD)
                gasto_previo["turnos"] += 1
        for hijo in subagentes:
            proceso = _proceso(hijo["descripcion"])
            procesos.setdefault(proceso, []).append(hijo["usd"])
            contextos[proceso].append(hijo["turnos"][0]["contexto"])
        buscadores = [s for s in subagentes if _proceso(s["descripcion"]) == PROCESOS[0][0]]
        for hijo, nombradas, propias in _consultas_por_subagente(buscadores, consultas) if datos else ():
            if not nombradas:
                sin_registro.append(hijo["usd"])
                continue
            grupo = fuentes.setdefault(
                " + ".join(sorted(nombradas)), {"subagentes": 0, "usd": 0, "vistas": 0, "lecturas": 0}
            )
            grupo["subagentes"] += 1
            grupo["usd"] += hijo["usd"]
            grupo["vistas"] += sum(c.vistas for c in propias)
            grupo["lecturas"] += sum(c.lecturas for c in propias)
        cvs += _cv_en_principal(turnos, subagentes, dias_con_cv)
        if atribucion:
            atribucion.registrar(archivo.stem, turnos, subagentes)
    envios = atribucion.envios() if atribucion else []
    for envio in envios:
        if envio["consumo"] is None:
            continue
        preguntas = envio["preguntas"]
        tamano = "sin preguntas" if not preguntas else "1 a 5" if preguntas <= 5 else "6 o más"
        portales.setdefault(envio["portal"], []).append(envio["consumo"]["usd"])
        tamanos.setdefault(tamano, []).append(envio["consumo"]["usd"])
    return {
        "prechequeo": {
            "lotes": lotes,
            "lanzamientos_evitados": evitados,
            "turnos": gasto_previo["turnos"],
            **_consumo(gasto_previo),
        },
        "subagentes": {
            nombre: {**fila, "contexto_inicial_mediana": median(contextos[nombre])}
            for nombre, fila in _estadistica(procesos).items()
        },
        "cv_en_agente_principal": _estadistica({"adaptar CV (1 vacante)": cvs} if cvs else {}),
        "busqueda_por_fuente": _rendimiento(fuentes),
        "busqueda_sin_registro": {"subagentes": len(sin_registro), "usd": round(sum(sin_registro), 2)},
        "confirmados": len(envios) if datos else None,
        "sin_consumo_atribuible": sum(envio["consumo"] is None for envio in envios) if datos else None,
        "postulacion_por_portal": _estadistica(portales),
        "postulacion_por_preguntas": _estadistica(tamanos),
        "etapas_usd": _ordenar(etapas),
    }


def _grupo_envios(envios: list[dict]) -> dict:
    if not envios:
        return {"n": 0}
    return {
        "n": len(envios),
        "principal_usd_mediana": round(median(e["principal_usd"] for e in envios), 2),
        "turnos_mediana": median(e["turnos"] for e in envios),
        "usd_por_turno_mediana": round(median(e["principal_usd"] / e["turnos"] for e in envios), 3),
    }


def _ahorro(base: dict, limpia: dict, campo: str) -> float | None:
    if not base.get("n") or not limpia.get("n") or not base[campo]:
        return None
    return round(1 - limpia[campo] / base[campo], 2)


def por_envios(repo: Path, datos: Path) -> dict:
    """B44: todos los envíos con evidencia. B35 compara únicamente los del principal en una sola sesión."""
    archivos, skills = _sesiones(repo, permitir_vacio=True)
    atribucion = _Atribucion(datos)
    for archivo in archivos:
        atribucion.registrar(archivo.stem, *_leer_sesion(archivo, skills))
    envios = atribucion.envios()
    base = _grupo_envios([envio for envio in envios if envio["limpia"] is False])
    limpia = _grupo_envios([envio for envio in envios if envio["limpia"] is True])
    por_envio = _ahorro(base, limpia, "principal_usd_mediana")
    por_turno = _ahorro(base, limpia, "usd_por_turno_mediana")
    if limpia["n"] < ENVIOS_LIMPIOS_MINIMOS:
        veredicto = f"sin conclusión: {limpia['n']} de {ENVIOS_LIMPIOS_MINIMOS} envíos limpios"
    elif not base["n"]:
        veredicto = "sin conclusión: sin envíos en sesiones largas"
    elif max(por_envio or 0, por_turno or 0) >= AHORRO_MINIMO:
        veredicto = "rinde"
    else:
        veredicto = "no rinde"
    return {
        "criterio": f"limpia: la primera postulación de la sesión parte con {CONTEXTO_LIMPIO // 1000} k o menos; "
        f"rinde con {ENVIOS_LIMPIOS_MINIMOS} o más envíos limpios y un ahorro de {AHORRO_MINIMO:.0%} o más "
        "por envío o por turno",
        "base_sesion_larga": base,
        "sesion_limpia": limpia,
        "ahorro_por_envio": por_envio,
        "ahorro_por_turno": por_turno,
        "veredicto": veredicto,
        "confirmados": len(envios),
        "sin_consumo_atribuible": sum(envio["consumo"] is None for envio in envios),
        "envios": envios,
        "corridas": atribucion.corridas,
    }


def para_rendimiento(repo: Path, datos: Path, consultas: list) -> tuple[list[dict], list[dict]]:
    """Reutiliza la atribución B44 y conserva los lotes de búsqueda enlazados al registro."""
    archivos, skills = _sesiones(repo, permitir_vacio=True)
    atribucion = _Atribucion(datos)
    indices = {id(consulta): i for i, consulta in enumerate(consultas)}
    candidatos = []
    coincidencias = Counter()
    vistos = set()
    for archivo in archivos:
        turnos, subagentes = _leer_sesion(archivo, skills)
        atribucion.registrar(archivo.stem, turnos, subagentes)
        buscadores = [s for s in subagentes if _proceso(s["descripcion"]) == PROCESOS[0][0]]
        for hijo, _, propias in _consultas_por_subagente(buscadores, consultas):
            gasto = Counter()
            for turno in hijo["turnos"]:
                clave = (hijo["identificador"], turno["mensaje"], turno["fecha"])
                if clave in vistos:
                    continue
                vistos.add(clave)
                gasto.update(turno["tokens"])
                gasto["costo"] += round(turno["usd"] * ESCALA_USD)
            if not gasto or hijo["fin"] is None:
                continue
            enlaces = [indices[id(c)] for c in propias]
            coincidencias.update(enlaces)
            candidatos.append((hijo["fin"].astimezone().date(), enlaces, _consumo(gasto)))
    lotes = []
    for fecha, enlaces, gasto in candidatos:
        # Una consulta que coincide con dos tareas no permite asignar el costo a ninguna de ellas.
        validos = enlaces if all(coincidencias[i] == 1 for i in enlaces) else []
        lotes.append({"fecha": fecha, "consultas": validos, "consumo": gasto})
    return atribucion.envios(), lotes
