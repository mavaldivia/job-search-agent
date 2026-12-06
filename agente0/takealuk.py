"""Búsqueda en Take a Luk por código (B40): recorre el listado de empleos en Chile, de lo más nuevo a lo más antiguo,
hasta cubrir lo pendiente. Lo común a los portales está en `descubrimiento`."""

import html
import json
import re
from datetime import date, timedelta
from functools import partial
from pathlib import Path
from urllib.parse import urlsplit

from agente0 import busquedas, descubrimiento
from agente0.descubrimiento import Aviso, Corrida, DescubrimientoError, Recorrido, Traer, plano

FUENTE = "Take a Luk"
CONSULTA = "empleos en Chile (listado)"
SITIO = "https://www.takealuk.com"
# El robots.txt del sitio veta paginar `/job_offers`; el listado por país sí se puede.
LISTADO = f"{SITIO}/empleos-en/chile"
# Resguardo contra una paginación sin fin.
TOPE_PAGINAS = 300
# La antigüedad del listado es relativa y «1 mes» abarca de 30 a 59 días: se cuenta como 32 para que quede fuera de la
# ventana de 30 días y su día de margen; si no, habría que recorrer todo ese mes.
DIAS = {"minuto": 0, "hora": 0, "día": 1, "semana": 7, "mes": 32, "año": 365}


def _clave(url: str) -> str | None:
    partes = urlsplit(url)
    trozos = partes.path.strip("/").split("/")
    if partes.netloc.endswith("takealuk.com") and len(trozos) == 2 and trozos[0] == "job_offers":
        return trozos[1]
    return None


def _corto(fragmento: str) -> str:
    fragmento = re.sub(r"(?s)<svg.*?</svg>", " ", fragmento)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragmento)).split())


def _publicada(etiqueta: str, hoy: date) -> date:
    partes = re.search(r"(\d+|un|una) (minuto|hora|día|semana|mes|año)", etiqueta)
    if not partes:
        raise DescubrimientoError(f"antigüedad no reconocida ({etiqueta!r}): revisar si el portal cambió.")
    cantidad = int(partes[1]) if partes[1].isdigit() else 1
    return hoy - timedelta(days=cantidad * DIAS[partes[2]])


def _tarjetas(pagina: str, anterior: date, hoy: date) -> list[Aviso]:
    """Las tarjetas de una página. Alguna no dice su antigüedad: como el orden es por fecha, vale la de la anterior."""
    avisos = []
    for trozo in pagina.split('<div class="card job-offer-card ')[1:]:
        cuerpo = trozo.split("</a>")[0]
        slug = re.search(r'href="/job_offers/([^"/?#]+)"', cuerpo)
        cargo = re.search(r'<h2 class="card-title job-offer-card__title[^"]*"[^>]*>(.*?)</h2>', cuerpo, re.S)
        empresa = re.search(r'<p class="item-title[^"]*"[^>]*>(.*?)</p>', cuerpo, re.S)
        # Un proceso confidencial no trae línea de empresa.
        if not (slug and cargo):
            raise DescubrimientoError("un resultado no tiene la forma esperada: revisar si el portal cambió.")
        lugar = re.search(r'<span class="break-words[^"]*">(.*?)</span>', cuerpo, re.S)
        hace = re.search(r"<span>\s*(Hace [^<]+?)\s*</span>", cuerpo)
        anterior = _publicada(hace[1], hoy) if hace else anterior
        avisos.append(
            Aviso(
                clave=slug[1],
                empresa=(_corto(empresa[1]) if empresa else "") or "Empresa no indicada",
                cargo=_corto(cargo[1]),
                url=f"{SITIO}/job_offers/{slug[1]}",
                publicada=anterior,
                consulta=CONSULTA,
                grupo="Chile",
                columnas=[_corto(lugar[1]).split(",")[0] if lugar else ""],
            )
        )
    return avisos


def _recorrer(desde: date, traer: Traer, hoy: date) -> tuple[Recorrido, list[Aviso]]:
    avisos: dict[str, Aviso] = {}
    paginas, ultima, cubre_desde, motivo = 0, hoy, desde, None
    while True:
        try:
            pagina = traer(f"{LISTADO}?page={paginas + 1}" if paginas else LISTADO)
        except DescubrimientoError as error:
            if not avisos:
                raise
            cubre_desde, motivo = max(desde, ultima), f"corte en la página {paginas + 1}: {error}"
            break
        tarjetas = _tarjetas(pagina, ultima, hoy)
        paginas += 1
        # Sin tarjetas nuevas es el fin del listado.
        if all(a.clave in avisos for a in tarjetas):
            break
        for a in tarjetas:
            avisos.setdefault(a.clave, a)
        ultima = tarjetas[-1].publicada
        if max(a.publicada for a in tarjetas) < desde:
            break
        if paginas == TOPE_PAGINAS:
            cubre_desde, motivo = max(desde, ultima), f"tope de {TOPE_PAGINAS} páginas"
            break
    if not avisos:
        raise DescubrimientoError("el listado no trae avisos: revisar si el portal cambió.")
    recorrido = Recorrido(consulta=CONSULTA, cubre_desde=cubre_desde, paginas=paginas, en_tramo=0, motivo_corte=motivo)
    return recorrido, list(avisos.values())


def _consultar(url: str, traer: Traer) -> str:
    """La página del aviso; vacía si el sitio ya lo retiró."""
    try:
        return traer(url)
    except DescubrimientoError as error:
        if getattr(error.__cause__, "code", None) in (404, 410):
            return ""
        raise


def _datos(pagina: str) -> dict:
    for bloque in re.findall(r"""<script type=['"]application/ld\+json['"][^>]*>(.*?)</script>""", pagina, re.S):
        try:
            datos = json.loads(bloque, strict=False)
        except json.JSONDecodeError:
            continue
        if isinstance(datos, dict) and datos.get("@type") == "JobPosting":
            return datos
    return {}


def _completar(aviso: Aviso, pagina: str) -> str:
    """Toma de la ficha estructurada del aviso el texto literal y las fechas exactas."""
    datos = _datos(pagina)
    descripcion = plano(datos.get("description") or "")
    if not descripcion:
        return "la página no trae la ficha del aviso"
    aviso.cargo = " ".join(html.unescape(datos.get("title") or "").split()) or aviso.cargo
    aviso.empresa = html.unescape((datos.get("hiringOrganization") or {}).get("name") or "") or aviso.empresa
    publicada, vence = (datos.get("datePosted") or "")[:10], (datos.get("validThrough") or "")[:10]
    aviso.publicada = date.fromisoformat(publicada) if publicada else aviso.publicada
    aviso.cierra_el = date.fromisoformat(vence) if vence else None
    sueldo = datos.get("baseSalary")
    cabecera = (
        aviso.cargo,
        aviso.empresa,
        *aviso.columnas,
        descubrimiento.jornada(datos.get("employmentType")),
        f"sueldo publicado {json.dumps(sueldo, ensure_ascii=False)}" if sueldo else "",
    )
    aviso.texto = f"{' · '.join(filter(None, cabecera))}\n\n{descripcion}"
    return ""


def _vigencia(aviso: Aviso, pagina: str, hoy: date) -> tuple[str, str]:
    vence = (_datos(pagina).get("validThrough") or "")[:10]
    evidencia = "botón Postular visible" + (f" y vigencia hasta {vence}" if vence else "")
    # Un aviso vencido conserva el botón: manda la fecha de su ficha.
    if not pagina or (vence and vence < hoy.isoformat()):
        return "cerrada", evidencia
    return ("abierta" if vence and "tab%3Dapply" in pagina else "sin_verificar"), evidencia


PORTAL = descubrimiento.Portal(
    fuente=FUENTE, comando="takealuk", clave=_clave, vigencia=_vigencia, recuerda_listados=True
)


def listar(raiz: Path, traer: Traer = descubrimiento.http, hoy: date | None = None) -> str:
    """Muestra, una línea por aviso, lo publicado en los tramos sin revisar que no se haya listado ni se conozca."""
    hoy = hoy or date.today()
    tramos = busquedas.pendiente(raiz, FUENTE, CONSULTA, hoy)
    # La antigüedad relativa puede errar por un día: se mira uno más y lo ya listado no se repite.
    margen = timedelta(days=1)
    recorrido, avisos = _recorrer(tramos[0].desde - margen, traer, hoy)
    recorrido.cubre_desde = max(recorrido.cubre_desde, tramos[0].desde)
    en_tramo = [a for a in avisos if any(t.desde - margen <= a.publicada <= t.hasta for t in tramos)]
    sin_listar = descubrimiento.sin_listar(raiz, PORTAL, en_tramo)
    recorrido.en_tramo = len(sin_listar)
    nuevos = sorted(
        descubrimiento.nuevos(raiz, PORTAL, sin_listar),
        key=lambda a: (-a.publicada.toordinal(), a.empresa, a.clave),
    )
    descubrimiento.guardar(raiz, PORTAL, Corrida(fecha=hoy, recorridos=[recorrido], avisos=nuevos))
    cabecera = [
        f"{FUENTE}: {len(en_tramo)} avisos en Chile publicados desde {tramos[0].desde} ({recorrido.paginas} pedidos); "
        f"{len(en_tramo) - len(nuevos)} ya listados o conocidos; {len(nuevos)} por revisar.",
        *([f"Cortado: {recorrido.motivo_corte}."] if recorrido.motivo_corte else []),
        "n | publicado (aprox.) | lugar | empresa | cargo",
    ]
    return "\n".join(cabecera + descubrimiento.lineas(nuevos))


def _completador(traer: Traer):
    return lambda aviso: _completar(aviso, _consultar(aviso.url, traer))


def leer(raiz: Path, numeros: list[int], traer: Traer = descubrimiento.http, hoy: date | None = None) -> str:
    return descubrimiento.leer(raiz, PORTAL, numeros, hoy or date.today(), completar=_completador(traer))


def registrar(
    raiz: Path,
    evaluaciones: list[dict] | None = None,
    descartadas: list[dict] | None = None,
    traer: Traer = descubrimiento.http,
    hoy: date | None = None,
) -> dict:
    return descubrimiento.registrar(
        raiz,
        PORTAL,
        evaluaciones,
        descartadas,
        partial(_consultar, traer=traer),
        hoy or date.today(),
        completar=_completador(traer),
    )
