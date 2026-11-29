"""Búsqueda en Get on Board por su API pública (B37). Lo común a los portales está en `descubrimiento`."""

import json
import urllib.parse
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from agente0 import busquedas, descubrimiento
from agente0.descubrimiento import Aviso, Corrida, DescubrimientoError, Recorrido, Traer, plano

FUENTE = "Get on Board"
# Se recorren todas las categorías del portal: la cobertura no depende de los términos ni de lo que decida el modelo.
CONSULTA = "todas las categorías (API)"
SITIO = "https://www.getonbrd.com"
API = f"{SITIO}/api/v0"
SECCIONES = (
    (None, "projects"),
    ("functions_headline", "functions"),
    ("description_headline", "description"),
    ("desirable_headline", "desirable"),
    ("benefits_headline", "benefits"),
)


def _clave(url: str) -> str | None:
    partes = urlsplit(url)
    return partes.path.rstrip("/").rsplit("/", 1)[-1] if partes.netloc.endswith("getonbrd.com") else None


def _vigencia(aviso: Aviso, pagina: str, hoy: date) -> tuple[str, str]:
    evidencia = "botón de postulación visible, sin aviso de cierre"
    if "No longer accepting applications" in pagina:
        return "cerrada", evidencia
    return ("abierta" if "js-go-to-apply" in pagina else "sin_verificar"), evidencia


PORTAL = descubrimiento.Portal(fuente=FUENTE, comando="getonboard", clave=_clave, vigencia=_vigencia)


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
        contenido = plano(a.get(cuerpo))
        if contenido:
            partes.append("\n".join(filter(None, (titulo and a.get(titulo), contenido))))
    return Aviso(
        clave=dato["id"],
        empresa=empresa,
        cargo=cargo,
        # La forma con categoría es la de los registros anteriores: de la URL sale el ID.
        url=f"{SITIO}/jobs/{categoria}/{dato['id']}",
        publicada=date.fromtimestamp(a["published_at"]),
        consulta=CONSULTA,
        grupo=categoria,
        columnas=[seniority, modalidad, paises, salario],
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
        raise DescubrimientoError(f"la API respondió algo inesperado ({error!r}): revisar el módulo.") from error
    # Un listado vacío es un cambio del portal, no un día sin vacantes: no se debe dar nada por revisado.
    if not avisos:
        raise DescubrimientoError("la API no devolvió ningún aviso: revisar si el portal cambió.")
    return list(avisos.values()), pedidos


def listar(raiz: Path, traer: Traer = descubrimiento.http, hoy: date | None = None) -> str:
    """Baja el portal completo y muestra, una línea por aviso, lo publicado en los tramos sin revisar y no conocido."""
    hoy = hoy or date.today()
    tramos = busquedas.pendiente(raiz, FUENTE, CONSULTA, hoy)
    avisos, pedidos = _descargar(traer)
    en_tramo = [a for a in avisos if any(t.desde <= a.publicada <= t.hasta for t in tramos)]
    nuevos = sorted(
        descubrimiento.nuevos(raiz, PORTAL, en_tramo),
        key=lambda a: (a.grupo, -a.publicada.toordinal(), a.clave),
    )
    desde = tramos[0].desde
    recorrido = Recorrido(consulta=CONSULTA, cubre_desde=desde, paginas=pedidos, en_tramo=len(en_tramo))
    descubrimiento.guardar(raiz, PORTAL, Corrida(fecha=hoy, recorridos=[recorrido], avisos=nuevos))
    cabecera = [
        f"{FUENTE}: {len(en_tramo)} avisos publicados desde {desde} ({pedidos} pedidos); "
        f"{len(en_tramo) - len(nuevos)} ya conocidos; {len(nuevos)} por revisar.",
        "n | publicado | seniority | modalidad | países | USD | empresa | cargo",
    ]
    return "\n".join(cabecera + descubrimiento.lineas(nuevos))


def leer(raiz: Path, numeros: list[int], hoy: date | None = None) -> str:
    return descubrimiento.leer(raiz, PORTAL, numeros, hoy or date.today())


def registrar(
    raiz: Path,
    evaluaciones: list[dict] | None = None,
    descartadas: list[dict] | None = None,
    traer: Traer = descubrimiento.http,
    hoy: date | None = None,
) -> dict:
    return descubrimiento.registrar(raiz, PORTAL, evaluaciones, descartadas, traer, hoy or date.today())
