"""Búsqueda en Get on Board por su API pública (B37): el código baja, filtra por ventana y descarta lo conocido sin
gastar tokens; el agente ve una línea por aviso nuevo, lee los que le interesan y entrega solo el juicio."""

import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field

from agente0 import busquedas, oportunidades, ranking
from agente0.datos import cargar_configuracion
from agente0.ids import normalizar

FUENTE = "Get on Board"
# Se recorren todas las categorías del portal: la cobertura no depende de los términos ni de lo que decida el modelo.
CONSULTA = "todas las categorías (API)"
SITIO = "https://www.getonbrd.com"
API = f"{SITIO}/api/v0"
CORRIDA = "busquedas/getonboard_corrida.json"
ESPERA = 1.1
SECCIONES = (
    (None, "projects"),
    ("functions_headline", "functions"),
    ("description_headline", "description"),
    ("desirable_headline", "desirable"),
    ("benefits_headline", "benefits"),
)

Traer = Callable[[str], str]


class GetOnBoardError(ValueError):
    pass


class Aviso(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str
    categoria: str
    empresa: str
    cargo: str
    url: str
    publicada: date
    seniority: str
    modalidad: str
    paises: str
    salario_usd: str
    texto: str
    posible_duplicado: str = ""


class Corrida(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha: date
    desde: date
    pedidos: int
    en_tramo: int
    avisos: list[Aviso]
    leidos: list[int] = Field(default_factory=list)
    cerrada: bool = False


class _Evaluada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    n: int
    criterios: dict
    filtros: dict
    brecha_principal: str


class _Descartada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    n: int
    motivo: str = Field(min_length=1)


def _http(url: str) -> str:
    time.sleep(ESPERA)
    pedido = urllib.request.Request(url, headers={"User-Agent": "job-search-client", "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as respuesta:
            return respuesta.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as error:
        raise GetOnBoardError(f"corte al leer {url}: {error}") from error


def _plano(fragmento: str) -> str:
    texto = re.sub(r"<li[^>]*>", "\n- ", fragmento or "")
    texto = re.sub(r"<(br|/p|/h\d|/div|/ul|/ol)[^>]*>", "\n", texto)
    texto = html.unescape(re.sub(r"<[^>]+>", "", texto))
    return re.sub(r"[ \t\xa0]*\n\s*", "\n", texto).strip()


def _aviso(dato: dict, categoria: str) -> Aviso:
    a = dato["attributes"]
    empresa = a["company"]["data"]["attributes"]["name"].strip()
    cargo = a["title"].strip()
    seniority = ((a.get("seniority") or {}).get("data") or {}).get("attributes", {}).get("name", "?")
    modalidad = a.get("remote_modality") or "?"
    paises = ", ".join((a.get("countries") or [])[:4])
    tramo = [str(v) for v in (a.get("min_salary"), a.get("max_salary")) if v]
    salario = "-".join(tramo)
    cabecera = " · ".join(filter(None, (cargo, empresa, seniority, modalidad, paises, salario and f"USD {salario}")))
    partes = [cabecera]
    for titulo, cuerpo in SECCIONES:
        contenido = _plano(a.get(cuerpo))
        if contenido:
            partes.append("\n".join(filter(None, (titulo and a.get(titulo), contenido))))
    return Aviso(
        slug=dato["id"],
        categoria=categoria,
        empresa=empresa,
        cargo=cargo,
        # La forma con categoría es la de los registros anteriores: de la URL sale el ID.
        url=f"{SITIO}/jobs/{categoria}/{dato['id']}",
        publicada=date.fromtimestamp(a["published_at"]),
        seniority=seniority,
        modalidad=modalidad,
        paises=paises,
        salario_usd=salario,
        texto="\n\n".join(partes),
    )


def _descargar(traer: Traer) -> tuple[list[Aviso], int]:
    avisos, pedidos = {}, 1
    try:
        categorias = [c["id"] for c in json.loads(traer(f"{API}/categories?per_page=100"))["data"]]
        for categoria in categorias:
            pagina, paginas = 1, 1
            while pagina <= paginas:
                consulta = urllib.parse.urlencode(
                    {"per_page": 100, "page": pagina, "expand": '["company","seniority"]'}
                )
                respuesta = json.loads(traer(f"{API}/categories/{categoria}/jobs?{consulta}"))
                pedidos += 1
                paginas = respuesta["meta"]["total_pages"]
                for dato in respuesta["data"]:
                    avisos.setdefault(dato["id"], _aviso(dato, categoria))
                pagina += 1
    except (KeyError, TypeError, json.JSONDecodeError) as error:
        raise GetOnBoardError(f"la API respondió algo inesperado ({error!r}): revisar el módulo.") from error
    # Un listado vacío es un cambio del portal, no un día sin vacantes: no se debe dar nada por revisado.
    if not avisos:
        raise GetOnBoardError("la API no devolvió ningún aviso: revisar si el portal cambió.")
    return list(avisos.values()), pedidos


def _slug(url: str) -> str | None:
    partes = urlsplit(url)
    return partes.path.rstrip("/").rsplit("/", 1)[-1] if partes.netloc.endswith("getonbrd.com") else None


def _conocidos(raiz: Path) -> tuple[set[str], dict[tuple[str, str], str]]:
    slugs, pares = set(), {}
    for vista in busquedas.vistas(raiz):
        slugs.add(_slug(vista.url))
        pares[normalizar(vista.empresa), normalizar(vista.cargo)] = f"vista en {vista.fuente}"
    for o in oportunidades.listar(raiz):
        slugs.update(_slug(u) for u in (o.url, *(f.url for f in o.fuentes)))
        pares[normalizar(o.empresa), normalizar(o.cargo)] = f"{o.id} {o.estado}"
    return slugs, pares


def _guardar(raiz: Path, corrida: Corrida) -> None:
    archivo = raiz / CORRIDA
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(corrida.model_dump_json(indent=1), encoding="utf-8")


def _cargar(raiz: Path, hoy: date) -> Corrida:
    archivo = raiz / CORRIDA
    corrida = Corrida.model_validate_json(archivo.read_text(encoding="utf-8")) if archivo.exists() else None
    if corrida is None or corrida.fecha != hoy:
        raise GetOnBoardError("no hay un listado de hoy: corre `getonboard listar`.")
    return corrida


def _elegidos(corrida: Corrida, numeros: list[int]) -> list[Aviso]:
    fuera = [n for n in numeros if not 1 <= n <= len(corrida.avisos)]
    if fuera:
        raise GetOnBoardError(f"números fuera del listado: {fuera}")
    return [corrida.avisos[n - 1] for n in numeros]


def listar(raiz: Path, traer: Traer = _http, hoy: date | None = None) -> str:
    """Baja el portal completo y muestra, una línea por aviso, lo publicado en los tramos sin revisar y no conocido."""
    hoy = hoy or date.today()
    tramos = busquedas.pendiente(raiz, FUENTE, CONSULTA, hoy)
    avisos, pedidos = _descargar(traer)
    en_tramo = [a for a in avisos if any(t.desde <= a.publicada <= t.hasta for t in tramos)]
    slugs, pares = _conocidos(raiz)
    nuevos = sorted(
        (a for a in en_tramo if a.slug not in slugs),
        key=lambda a: (a.categoria, -a.publicada.toordinal(), a.slug),
    )
    for a in nuevos:
        a.posible_duplicado = pares.get((normalizar(a.empresa), normalizar(a.cargo)), "")
    desde = tramos[0].desde
    _guardar(raiz, Corrida(fecha=hoy, desde=desde, pedidos=pedidos, en_tramo=len(en_tramo), avisos=nuevos))

    lineas = [
        f"{FUENTE}: {len(en_tramo)} avisos publicados desde {desde} ({pedidos} pedidos); "
        f"{len(en_tramo) - len(nuevos)} ya conocidos; {len(nuevos)} por revisar.",
        "n | publicado | seniority | modalidad | países | USD | empresa | cargo",
    ]
    for n, a in enumerate(nuevos, start=1):
        if n == 1 or a.categoria != nuevos[n - 2].categoria:
            lineas.append(f"## {a.categoria}")
        columnas = (n, f"{a.publicada:%m-%d}", a.seniority, a.modalidad, a.paises, a.salario_usd, a.empresa, a.cargo)
        marca = f"  [¿duplicado? {a.posible_duplicado}]" if a.posible_duplicado else ""
        lineas.append(" | ".join(str(c) for c in columnas) + marca)
    return "\n".join(lineas)


def leer(raiz: Path, numeros: list[int], hoy: date | None = None) -> str:
    """Texto literal y completo de los avisos elegidos; queda anotado cuáles se mostraron."""
    corrida = _cargar(raiz, hoy or date.today())
    elegidos = _elegidos(corrida, numeros)
    corrida.leidos = sorted({*corrida.leidos, *numeros})
    _guardar(raiz, corrida)
    return "\n\n".join(f"=== {n} · publicado {a.publicada} · {a.url}\n{a.texto}" for n, a in zip(numeros, elegidos))


def _vigencia(pagina: str) -> str:
    if "No longer accepting applications" in pagina:
        return "cerrada"
    return "abierta" if "js-go-to-apply" in pagina else "sin_verificar"


def registrar(
    raiz: Path,
    evaluaciones: list[dict] | None = None,
    descartadas: list[dict] | None = None,
    traer: Traer = _http,
    hoy: date | None = None,
) -> dict:
    """Cierra la corrida: verifica en la página oficial cada aviso puntuado, lo registra con su texto literal, anota
    las descartadas y deja la consulta en el registro."""
    hoy = hoy or date.today()
    corrida = _cargar(raiz, hoy)
    if corrida.cerrada:
        raise GetOnBoardError("esta corrida ya se registró: corre `getonboard listar` para una nueva.")
    evaluadas = [_Evaluada.model_validate(e) for e in evaluaciones or []]
    vistas = [_Descartada.model_validate(d) for d in descartadas or []]
    _elegidos(corrida, [x.n for x in (*evaluadas, *vistas)])
    sin_leer = [e.n for e in evaluadas if e.n not in corrida.leidos]
    if sin_leer:
        raise GetOnBoardError(f"no se puntúa un aviso sin haberlo leído (`getonboard leer`): {sin_leer}")

    config = cargar_configuracion(raiz).priorizacion
    registradas, no_registradas = [], []
    for e in evaluadas:
        a = corrida.avisos[e.n - 1]
        estado = _vigencia(traer(a.url))
        if estado != "abierta":
            no_registradas.append({"n": e.n, "cargo": a.cargo, "motivo": estado})
            continue
        o = oportunidades.registrar(
            raiz,
            empresa=a.empresa,
            cargo=a.cargo,
            url=a.url,
            publicada=a.publicada,
            fuentes=[{"nombre": FUENTE, "url": a.url}],
            vigencia={
                "verificada_el": hoy,
                "fuente": "página oficial del aviso en Get on Board",
                "evidencia": "botón de postulación visible, sin aviso de cierre",
            },
        )
        o = oportunidades.evaluar(raiz, o.id, a.texto, e.criterios, e.filtros, e.brecha_principal, fecha=hoy)
        quiero, tengo, _, _ = ranking.puntuar(o, config)
        excluye = [nombre for nombre, filtro in o.evaluacion.filtros.items() if filtro.excluye]
        registradas.append({"n": e.n, "id": o.id, "quiero": quiero, "tengo": tengo, "excluye": excluye})

    for d in vistas:
        a = corrida.avisos[d.n - 1]
        busquedas.registrar_vista(
            raiz,
            FUENTE,
            ahora=_ahora(hoy),
            empresa=a.empresa,
            cargo=a.cargo,
            url=a.url,
            motivo=f"{d.motivo} (publicada {a.publicada})",
        )
    busquedas.registrar_consulta(
        raiz,
        FUENTE,
        CONSULTA,
        ahora=_ahora(hoy),
        paginas=corrida.pedidos,
        lecturas=len(corrida.leidos),
        vistas=corrida.en_tramo,
        nuevas=len(registradas) + len(vistas),
        cubre_desde=corrida.desde,
    )
    corrida.cerrada = True
    _guardar(raiz, corrida)
    return {"registradas": registradas, "no_registradas": no_registradas, "vistas": len(vistas)}


def _ahora(hoy: date) -> datetime:
    return datetime.combine(hoy, datetime.now().time()).astimezone()
