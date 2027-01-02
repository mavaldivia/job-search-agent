"""Búsqueda de vacantes por código (B37, B39), lo común a los portales: el código baja, filtra por ventana y descarta
lo conocido sin gastar tokens; el agente ve una línea por aviso nuevo, lee los que le interesan y entrega solo el
juicio."""

import html
import json
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from agente0 import busquedas, oportunidades, ranking
from agente0.datos import cargar_configuracion
from agente0.ids import normalizar

ESPERA = 1.1

Traer = Callable[[str], str]


class DescubrimientoError(ValueError):
    pass


class Aviso(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Identificador del aviso dentro del portal: de él depende reconocerlo aunque el enlace cambie de forma.
    clave: str
    empresa: str
    cargo: str
    url: str
    publicada: date
    cierra_el: date | None = None
    consulta: str
    grupo: str
    columnas: list[str] = Field(default_factory=list)
    # Vacío mientras el portal no lo entregue en el listado: lo completa `leer`.
    texto: str = ""
    posible_duplicado: str = ""


class Recorrido(BaseModel):
    """Lo hecho por una consulta en esta corrida; `registrar` lo pasa al registro de búsquedas."""

    model_config = ConfigDict(extra="forbid")

    consulta: str
    cubre_desde: date
    paginas: int
    en_tramo: int
    motivo_corte: str | None = None


class Corrida(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha: date
    recorridos: list[Recorrido]
    avisos: list[Aviso]
    leidos: list[int] = Field(default_factory=list)
    fallidos: list[int] = Field(default_factory=list)
    cerrada: bool = False


@dataclass(frozen=True)
class Portal:
    fuente: str
    comando: str
    clave: Callable[[str], str | None]
    # Estado (abierta, cerrada o sin_verificar) y evidencia, según la página oficial del aviso.
    vigencia: Callable[[Aviso, str, date], tuple[str, str]]
    # Para portales cuya fecha de listado no dice qué ya se mostró: lo listado se recuerda por identificador.
    recuerda_listados: bool = False
    # Qué fecha entrega el portal: si no es la de publicación, no se guarda como tal en la oportunidad.
    fecha: str = "publicado"
    verificado_en: str = "página oficial del aviso"

    @property
    def archivo(self) -> str:
        return f"busquedas/{self.comando}_corrida.json"

    @property
    def listados(self) -> str:
        return f"busquedas/{self.comando}_listados.json"


class _Evaluada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    n: int
    criterios: dict
    filtros: dict
    brecha_principal: str
    renta_publicada: int | None = None
    familia: str | None = None


class _Descartada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    n: int
    motivo: str = Field(min_length=1)


def http(url: str, espera: float = ESPERA) -> str:
    time.sleep(espera)
    pedido = urllib.request.Request(url, headers={"User-Agent": "job-search-client", "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as respuesta:
            return respuesta.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as error:
        raise DescubrimientoError(f"corte al leer {url}: {error}") from error


def plano(fragmento: str) -> str:
    texto = re.sub(r"<li[^>]*>", "\n- ", fragmento or "")
    texto = re.sub(r"<(br|/p|/h\d|/div|/ul|/ol)[^>]*>", "\n", texto)
    texto = html.unescape(re.sub(r"<[^>]+>", "", texto))
    return re.sub(r"[ \t\r\xa0]*\n\s*", "\n", texto).strip()


def jornada(valor: str | list[str] | None) -> str:
    """El `employmentType` de la ficha estructurada puede venir como texto o como lista."""
    valores = valor if isinstance(valor, list) else [valor]
    return ", ".join(v.replace("_", " ").lower() for v in valores if v)


def _intentar(completar: Callable[[Aviso], str], aviso: Aviso) -> str:
    """Una ficha con una forma inesperada no puede botar los demás avisos de la tanda: devuelve el motivo."""
    try:
        return completar(aviso)
    except (ValueError, TypeError, AttributeError, KeyError) as error:
        return f"{type(error).__name__}: {error}"


def conocidos(raiz: Path, clave: Callable[[str], str | None]) -> tuple[set[str], dict[tuple[str, str], str]]:
    claves, pares = set(), {}
    for vista in busquedas.vistas(raiz):
        claves.add(clave(vista.url))
        pares[normalizar(vista.empresa), normalizar(vista.cargo)] = f"vista en {vista.fuente}"
    for o in oportunidades.listar(raiz):
        claves.update(clave(u) for u in (o.url, *(f.url for f in o.fuentes)))
        pares[normalizar(o.empresa), normalizar(o.cargo)] = f"{o.id} {o.estado}"
    claves.discard(None)
    return claves, pares


def nuevos(raiz: Path, portal: Portal, avisos: list[Aviso]) -> list[Aviso]:
    """Quita los ya registrados o vistos por su identificador; la coincidencia por empresa y cargo solo se marca."""
    claves, pares = conocidos(raiz, portal.clave)
    resultado = [a for a in avisos if a.clave not in claves]
    for a in resultado:
        a.posible_duplicado = pares.get((normalizar(a.empresa), normalizar(a.cargo)), "")
    return resultado


def _listados(raiz: Path, portal: Portal) -> dict[str, str]:
    archivo = raiz / portal.listados
    return json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else {}


def sin_listar(raiz: Path, portal: Portal, avisos: list[Aviso]) -> list[Aviso]:
    """Quita los que ya salieron en un listado que se llegó a registrar."""
    listados = _listados(raiz, portal)
    return [a for a in avisos if a.clave not in listados]


def _recordar(raiz: Path, portal: Portal, avisos: list[Aviso], hoy: date) -> None:
    listados = _listados(raiz, portal) | {a.clave: hoy.isoformat() for a in avisos}
    (raiz / portal.listados).write_text(json.dumps(listados, ensure_ascii=False, indent=0), encoding="utf-8")


def guardar(raiz: Path, portal: Portal, corrida: Corrida) -> None:
    archivo = raiz / portal.archivo
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(corrida.model_dump_json(indent=1), encoding="utf-8")


def _cargar(raiz: Path, portal: Portal, hoy: date) -> Corrida:
    archivo = raiz / portal.archivo
    corrida = Corrida.model_validate_json(archivo.read_text(encoding="utf-8")) if archivo.exists() else None
    if corrida is None or corrida.fecha != hoy:
        raise DescubrimientoError(f"no hay un listado de hoy: corre `{portal.comando} listar`.")
    return corrida


def _elegidos(corrida: Corrida, numeros: list[int]) -> list[Aviso]:
    fuera = [n for n in numeros if not 1 <= n <= len(corrida.avisos)]
    if fuera:
        raise DescubrimientoError(f"números fuera del listado: {fuera}")
    return [corrida.avisos[n - 1] for n in numeros]


def lineas(avisos: list[Aviso]) -> list[str]:
    """Una línea numerada por aviso, bajo el encabezado de su grupo."""
    resultado = []
    for n, a in enumerate(avisos, start=1):
        if n == 1 or a.grupo != avisos[n - 2].grupo:
            resultado.append(f"## {a.grupo}")
        columnas = (n, f"{a.publicada:%m-%d}", *a.columnas, a.empresa, a.cargo)
        marca = f"  [¿duplicado? {a.posible_duplicado}]" if a.posible_duplicado else ""
        resultado.append(" | ".join(str(c) for c in columnas) + marca)
    return resultado


def leer(
    raiz: Path, portal: Portal, numeros: list[int], hoy: date, completar: Callable[[Aviso], str] | None = None
) -> str:
    """Texto literal y completo de los avisos elegidos; queda anotado cuáles se mostraron. `completar` baja el texto
    de los que el listado no trae y devuelve el motivo si no pudo."""
    corrida = _cargar(raiz, portal, hoy)
    bloques = []
    for n, a in zip(numeros, _elegidos(corrida, numeros)):
        fallo = _intentar(completar, a) if completar and not a.texto else ""
        if fallo:
            corrida.fallidos = sorted({*corrida.fallidos, n})
            bloques.append(f"=== {n} · {a.url}\nNo se pudo leer: {fallo}")
            continue
        corrida.leidos = sorted({*corrida.leidos, n})
        corrida.fallidos = [x for x in corrida.fallidos if x != n]
        bloques.append(f"=== {n} · {portal.fecha} {a.publicada} · {a.url}\n{a.texto}")
    guardar(raiz, portal, corrida)
    return "\n\n".join(bloques)


def registrar(
    raiz: Path,
    portal: Portal,
    evaluaciones: list[dict] | None,
    descartadas: list[dict] | None,
    traer: Traer,
    hoy: date,
    completar: Callable[[Aviso], str] | None = None,
) -> dict:
    """Cierra la corrida: verifica en la página oficial cada aviso puntuado, lo registra con su texto literal, anota
    las descartadas y deja cada consulta en el registro. `completar` repone los nombres enteros de las descartadas que
    nadie leyó, para reconocerlas después en otra fuente."""
    corrida = _cargar(raiz, portal, hoy)
    if corrida.cerrada:
        raise DescubrimientoError(f"esta corrida ya se registró: corre `{portal.comando} listar` para una nueva.")
    evaluadas = [_Evaluada.model_validate(e) for e in evaluaciones or []]
    vistas = [_Descartada.model_validate(d) for d in descartadas or []]
    _elegidos(corrida, [x.n for x in (*evaluadas, *vistas)])
    sin_leer = [e.n for e in evaluadas if e.n not in corrida.leidos]
    if sin_leer:
        raise DescubrimientoError(f"no se puntúa un aviso sin haberlo leído (`{portal.comando} leer`): {sin_leer}")

    config = cargar_configuracion(raiz).priorizacion
    registradas, no_registradas, nuevas = [], [], []
    for e in evaluadas:
        a = corrida.avisos[e.n - 1]
        estado, evidencia = portal.vigencia(a, traer(a.url), hoy)
        if estado != "abierta":
            no_registradas.append({"n": e.n, "cargo": a.cargo, "motivo": estado})
            continue
        o = oportunidades.registrar(
            raiz,
            empresa=a.empresa,
            cargo=a.cargo,
            url=a.url,
            publicada=a.publicada if portal.fecha == "publicado" else None,
            cierra_el=a.cierra_el,
            renta_publicada=e.renta_publicada,
            fuentes=[{"nombre": portal.fuente, "url": a.url}],
            vigencia={
                "verificada_el": hoy,
                "fuente": f"{portal.verificado_en} en {portal.fuente}",
                "evidencia": evidencia,
            },
        )
        o = oportunidades.evaluar(raiz, o.id, a.texto, e.criterios, e.filtros, e.brecha_principal, fecha=hoy, familia=e.familia)
        quiero, tengo, _, _ = ranking.puntuar(o, config)
        excluye = [nombre for nombre, filtro in o.evaluacion.filtros.items() if filtro.excluye]
        registradas.append({"n": e.n, "id": o.id, "quiero": quiero, "tengo": tengo, "excluye": excluye})
        nuevas.append(a.consulta)

    ahora = datetime.combine(hoy, datetime.now().time()).astimezone()
    for d in vistas:
        a = corrida.avisos[d.n - 1]
        if completar and not a.texto:
            _intentar(completar, a)
        busquedas.registrar_vista(
            raiz,
            portal.fuente,
            ahora=ahora,
            empresa=a.empresa,
            cargo=a.cargo,
            url=a.url,
            motivo=f"{d.motivo} ({portal.fecha[:-1]}a {a.publicada})",
        )
        nuevas.append(a.consulta)
    reintentar = []
    if portal.recuerda_listados:
        # Lo que no se pudo leer o verificar vuelve a salir: si no, se perdería. Salvo que se descartara igual.
        sin_ver = {x["n"] for x in no_registradas if x["motivo"] == "sin_verificar"}
        sin_ver.update(set(corrida.fallidos) - {d.n for d in vistas})
        reintentar = [a for n, a in enumerate(corrida.avisos, start=1) if n in sin_ver]
        _recordar(raiz, portal, [a for n, a in enumerate(corrida.avisos, start=1) if n not in sin_ver], hoy)
    for r in corrida.recorridos:
        # Para que vuelvan a salir, su fecha tampoco puede quedar como cubierta.
        fechas = [a.publicada for a in reintentar if a.consulta == r.consulta]
        cubre_desde = max(r.cubre_desde, min(hoy, max(fechas) + timedelta(days=1))) if fechas else r.cubre_desde
        busquedas.registrar_consulta(
            raiz,
            portal.fuente,
            r.consulta,
            ahora=ahora,
            paginas=r.paginas,
            lecturas=sum(corrida.avisos[n - 1].consulta == r.consulta for n in corrida.leidos),
            vistas=r.en_tramo,
            nuevas=nuevas.count(r.consulta),
            cubre_desde=cubre_desde,
            motivo_corte=r.motivo_corte,
        )
    corrida.cerrada = True
    guardar(raiz, portal, corrida)
    return {"registradas": registradas, "no_registradas": no_registradas, "vistas": len(vistas)}
