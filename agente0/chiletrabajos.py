"""Búsqueda en Chiletrabajos por código (B39): recorre la búsqueda del sitio con cada término del usuario, de lo más
nuevo a lo más antiguo, hasta cubrir lo que ese término tiene pendiente. Lo común a los portales está en
`descubrimiento`."""

import html
import json
import re
import urllib.parse
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from agente0 import busquedas, descubrimiento
from agente0.descubrimiento import Aviso, Corrida, DescubrimientoError, Recorrido, Traer, plano

FUENTE = "Chiletrabajos"
SITIO = "https://www.chiletrabajos.cl"
POR_PAGINA = 30
# Resguardo contra una paginación sin fin.
TOPE_PAGINAS = 200
MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def _url(termino: str, salto: int) -> str:
    consulta = urllib.parse.urlencode(
        {"action": "search", "order_by": "", "ord": "", "within": "25", "2": termino, "filterSearch": "Buscar"}
    )
    return f"{SITIO}/encuentra-un-empleo{f'/{salto}' if salto else ''}?{consulta}"


def _clave(url: str) -> str | None:
    partes = urlsplit(url)
    numero = re.search(r"(\d+)$", partes.path.rstrip("/"))
    return numero[1] if numero and partes.netloc.endswith("chiletrabajos.cl") else None


def _corto(fragmento: str) -> str:
    # El portal a veces escapa dos veces los nombres.
    return " ".join(html.unescape(html.unescape(re.sub(r"<[^>]+>", " ", fragmento))).split())


def _cargo(enlace: str, visible: str) -> str:
    """El listado recorta los cargos largos y lo decisivo suele ir al final: entonces vale el del enlace, que viene
    completo aunque sin tildes. El nombre oficial lo repone la ficha."""
    if not visible.endswith("…"):
        return visible
    palabras = urlsplit(enlace).path.rstrip("/").rsplit("/", 1)[-1].split("-")[:-1]
    return " ".join(p for p in palabras if p) or visible


def _resultados(pagina: str, termino: str) -> list[Aviso]:
    # Solo el bloque de resultados: sin ninguno, el portal muestra «Ofertas Destacadas» ajenas al término.
    bloque = re.search(r"<!-- AQUI VA LOOP -->(.*?)<!-- END -->", pagina, re.S)
    if not bloque:
        raise DescubrimientoError("la página de resultados no trae el bloque esperado: revisar si el portal cambió.")
    avisos = []
    for trozo in re.split(r'<div class="job-item ', bloque[1])[1:]:
        enlace = re.search(r'<h2 class="title[^"]*">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', trozo, re.S)
        meta = re.search(r'<h3 class="meta">(.*?)</h3>', trozo, re.S)
        fecha = re.search(r"fa-calendar[^>]*></i>\s*(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", trozo)
        clave = enlace and _clave(enlace[1])
        if not (clave and meta and fecha and fecha[2].lower() in MESES):
            raise DescubrimientoError("un resultado no tiene la forma esperada: revisar si el portal cambió.")
        empresa, _, ciudad = meta[1].partition("<a ")
        avisos.append(
            Aviso(
                clave=clave,
                empresa=_corto(empresa).rstrip(",") or "Empresa no indicada",
                cargo=_cargo(enlace[1], _corto(enlace[2])),
                url=enlace[1],
                publicada=date(int(fecha[3]), MESES.index(fecha[2].lower()) + 1, int(fecha[1])),
                consulta=termino,
                grupo=termino,
                columnas=[_corto(f"<a {ciudad}") if ciudad else ""],
            )
        )
    return avisos


def _recorrer(termino: str, tramos: list[busquedas.Tramo], traer: Traer) -> tuple[Recorrido, list[Aviso], int]:
    """Los avisos de un término dentro de sus tramos pendientes, y cuántos resultados mostró el portal."""
    desde = tramos[0].desde
    en_tramo, vistos = {}, set()
    paginas, antiguas, cubre_desde, motivo = 0, 0, desde, None
    while True:
        pagina = traer(_url(termino, paginas * POR_PAGINA))
        resultados = _resultados(pagina, termino)
        paginas += 1
        repetida = all(a.clave in vistos for a in resultados)
        vistos.update(a.clave for a in resultados)
        en_tramo.update((a.clave, a) for a in resultados if any(t.desde <= a.publicada <= t.hasta for t in tramos))
        hay_siguiente = f"/encuentra-un-empleo/{paginas * POR_PAGINA}?" in pagina
        # `repetida` incluye la página vacía.
        if repetida or (len(resultados) < POR_PAGINA and not hay_siguiente):
            break
        # El portal fija destacados antiguos arriba y pueden llenar la primera página: se corta recién con dos páginas
        # seguidas enteras anteriores al tramo.
        antiguas = antiguas + 1 if max(a.publicada for a in resultados) < desde else 0
        if antiguas == 2:
            break
        if paginas == TOPE_PAGINAS:
            cubre_desde = max(desde, min(a.publicada for a in resultados))
            motivo = f"tope de {TOPE_PAGINAS} páginas"
            break
    recorrido = Recorrido(
        consulta=termino, cubre_desde=cubre_desde, paginas=paginas, en_tramo=len(en_tramo), motivo_corte=motivo
    )
    return recorrido, list(en_tramo.values()), len(vistos)


def _datos(pagina: str) -> dict:
    for bloque in re.findall(r"""<script type=['"]application/ld\+json['"]>(.*?)</script>""", pagina, re.S):
        try:
            datos = json.loads(bloque, strict=False)
        except json.JSONDecodeError:
            continue
        if datos.get("@type") == "JobPosting":
            return datos
    return {}


def _completar(aviso: Aviso, pagina: str) -> str:
    """Toma de la ficha estructurada del aviso el texto literal y los nombres sin recortar."""
    datos = _datos(pagina)
    descripcion = plano(datos.get("description") or "")
    if not descripcion:
        return "la página no trae la ficha del aviso"
    aviso.cargo = _corto(datos.get("title") or "") or aviso.cargo
    empresa = _corto((datos.get("hiringOrganization") or {}).get("name") or "")
    if empresa and not empresa.startswith("Inicia sesión"):
        aviso.empresa = empresa
    vence = (datos.get("validThrough") or "")[:10]
    aviso.cierra_el = date.fromisoformat(vence) if vence else None
    sueldo = str(((datos.get("baseSalary") or {}).get("value") or {}).get("Value") or "0")
    jornada = (datos.get("employmentType") or "").replace("_", " ").lower()
    cabecera = (
        aviso.cargo,
        aviso.empresa,
        *aviso.columnas,
        jornada,
        f"sueldo publicado CLP {sueldo} mensual" if sueldo != "0" else "",
    )
    aviso.texto = f"{' · '.join(filter(None, cabecera))}\n\n{descripcion}"
    return ""


def _vigencia(aviso: Aviso, pagina: str, hoy: date) -> tuple[str, str]:
    vence = (_datos(pagina).get("validThrough") or "")[:10]
    evidencia = "botón Postular visible, sin aviso de cierre" + (f", expira {vence}" if vence else "")
    if "ha expirado o ha sido desactivado" in pagina or (vence and vence < hoy.isoformat()):
        return "cerrada", evidencia
    # El enlace a postular también está en la ficha de un aviso cerrado: cuenta solo el botón principal.
    boton = re.search(rf'href="[^"]*/trabajo/postular/{aviso.clave}"\s+class="[^"]*btn-primary', pagina)
    return ("abierta" if boton else "sin_verificar"), evidencia


PORTAL = descubrimiento.Portal(fuente=FUENTE, comando="chiletrabajos", clave=_clave, vigencia=_vigencia)


def listar(raiz: Path, traer: Traer = descubrimiento.http, hoy: date | None = None) -> str:
    """Busca cada término y muestra, una línea por aviso, lo publicado en sus tramos sin revisar y no conocido. Cada
    aviso sale una vez, bajo el término más específico que lo trajo."""
    hoy = hoy or date.today()
    terminos = busquedas.terminos(raiz)
    if not terminos:
        raise DescubrimientoError("no hay términos de búsqueda: guárdalos con `busqueda terminos-guardar`.")
    recorridos, hallados, resultados = [], {}, 0
    for termino in terminos:
        recorrido, avisos, mostrados = _recorrer(termino, busquedas.pendiente(raiz, FUENTE, termino, hoy), traer)
        recorridos.append(recorrido)
        hallados[termino] = avisos
        resultados += mostrados
    # Todos los términos vacíos es un cambio del portal, no un día sin vacantes: no se debe dar nada por revisado.
    if not resultados:
        raise DescubrimientoError("ningún término devolvió resultados: revisar si el portal cambió.")

    unicos, orden = {}, sorted(terminos, key=lambda t: len(hallados[t]))
    for termino in orden:
        for a in hallados[termino]:
            unicos.setdefault(a.clave, a)
    nuevos = sorted(
        descubrimiento.nuevos(raiz, PORTAL, list(unicos.values())),
        key=lambda a: (orden.index(a.grupo), -a.publicada.toordinal(), a.clave),
    )
    descubrimiento.guardar(raiz, PORTAL, Corrida(fecha=hoy, recorridos=recorridos, avisos=nuevos))

    pedidos = sum(r.paginas for r in recorridos)
    desde = min(r.cubre_desde for r in recorridos)
    cabecera = [
        f"{FUENTE}: {len(unicos)} avisos distintos publicados desde {desde} ({len(terminos)} términos, {pedidos} "
        f"pedidos); {len(unicos) - len(nuevos)} ya conocidos; {len(nuevos)} por revisar.",
        *(f"Cortado: «{r.consulta}», {r.motivo_corte}." for r in recorridos if r.motivo_corte),
        "n | publicado | ciudad | empresa | cargo",
    ]
    return "\n".join(cabecera + descubrimiento.lineas(nuevos))


def leer(raiz: Path, numeros: list[int], traer: Traer = descubrimiento.http, hoy: date | None = None) -> str:
    return descubrimiento.leer(
        raiz, PORTAL, numeros, hoy or date.today(), completar=lambda a: _completar(a, traer(a.url))
    )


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
        traer,
        hoy or date.today(),
        completar=lambda a: _completar(a, traer(a.url)),
    )
