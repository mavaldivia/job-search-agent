"""Búsqueda en Himalayas por su API pública (B40): recorre todo lo abierto a Chile. Lo común a los portales está en
`descubrimiento`."""

import json
import urllib.parse
from datetime import date, timedelta
from functools import partial
from pathlib import Path
from urllib.parse import urlsplit

from agente0 import busquedas, descubrimiento
from agente0.datos import cargar_configuracion
from agente0.descubrimiento import Aviso, Corrida, DescubrimientoError, Recorrido, Traer, plano

FUENTE = "Himalayas"
CONSULTA = "todo lo abierto a Chile (API)"
API = "https://himalayas.app/jobs/api"
PAIS = "CL"
# Con 1,1 s entre pedidos la API cortó con 429; a 3 s recorrió el país completo.
ESPERA = 3.0
# Resguardo contra una paginación sin fin.
TOPE_PAGINAS = 400
NIVELES = {
    "Entry-level": "Ent",
    "Mid-level": "Mid",
    "Senior": "Sen",
    "Manager": "Man",
    "Director": "Dir",
    "Executive": "Exe",
}

http = partial(descubrimiento.http, espera=ESPERA)


def _clave(url: str) -> str | None:
    partes = urlsplit(url)
    trozos = partes.path.strip("/").split("/")
    if partes.netloc.endswith("himalayas.app") and len(trozos) == 4 and trozos[::2] == ["companies", "jobs"]:
        return f"{trozos[1]}/{trozos[3]}"
    return None


def _consultar(url: str, traer: Traer) -> str:
    """El estado del aviso por la API, que es como el portal pide comprobarlo."""
    empresa, aviso = _clave(url).split("/")
    try:
        return traer(f"{API}/companies/{empresa}/jobs/{aviso}")
    except DescubrimientoError as error:
        codigo = getattr(error.__cause__, "code", None)
        if codigo in (404, 410):
            return json.dumps({"codigo": codigo})
        raise


def _vigencia(aviso: Aviso, respuesta: str, hoy: date) -> tuple[str, str]:
    datos = json.loads(respuesta)
    evidencia = "la API del portal lo entrega como abierto" + (f", expira {aviso.cierra_el}" if aviso.cierra_el else "")
    if datos.get("codigo") == 410 or (aviso.cierra_el and aviso.cierra_el < hoy):
        return "cerrada", evidencia
    return ("abierta" if datos.get("job") else "sin_verificar"), evidencia


PORTAL = descubrimiento.Portal(
    fuente=FUENTE,
    comando="himalayas",
    clave=_clave,
    vigencia=_vigencia,
    recuerda_listados=True,
    # La API informa la última actualización, y es un agregador: no es la página de la empresa.
    fecha="actualizado",
    verificado_en="API del portal (agregador)",
)


def _aviso(dato: dict) -> Aviso:
    empresa = dato["companyName"].strip()
    cargo = dato["title"].strip()
    niveles = dato.get("seniority") or []
    paises = dato.get("locationRestrictions") or []
    # El filtro por país ya garantiza que Chile está entre ellos.
    if not paises:
        lugar = "sin restricción de país"
    else:
        lugar = ", ".join(paises) if len(paises) <= 4 else f"{len(paises)} países, entre ellos Chile"
    salario = "-".join(str(v) for v in (dato.get("minSalary"), dato.get("maxSalary")) if v)
    if salario:
        salario = f"{dato.get('currency')} {salario} ({dato.get('salaryPeriod')})"
    cabecera = (cargo, empresa, "/".join(niveles), dato.get("employmentType"), lugar, salario)
    vence = dato.get("expiryDate")
    return Aviso(
        clave=_clave(dato["guid"]),
        empresa=empresa,
        cargo=cargo,
        url=dato["guid"],
        publicada=date.fromtimestamp(dato["pubDate"]),
        cierra_el=date.fromtimestamp(vence) if vence else None,
        consulta=CONSULTA,
        grupo=(dato.get("parentCategories") or ["Otros"])[0],
        columnas=["/".join(NIVELES.get(n, n) for n in niveles)],
        texto=f"{' · '.join(filter(None, cabecera))}\n\n{plano(dato['description'])}",
    )


def _descargar(traer: Traer) -> tuple[list[Aviso], int, str | None]:
    """El listado completo, las páginas pedidas y, si se cortó a medias, por qué."""
    avisos: dict[str, Aviso] = {}
    paginas, motivo = 0, None
    while True:
        if paginas == TOPE_PAGINAS:
            motivo = f"tope de {TOPE_PAGINAS} páginas"
            break
        consulta = urllib.parse.urlencode({"country": PAIS, "sort": "recent", "page": paginas + 1})
        try:
            pagina = [_aviso(d) for d in json.loads(traer(f"{API}/search?{consulta}"))["jobs"]]
        except DescubrimientoError as error:
            if not avisos:
                raise
            motivo = f"corte en la página {paginas + 1}: {error}"
            break
        except (KeyError, TypeError, ValueError) as error:
            raise DescubrimientoError(f"la API respondió algo inesperado ({error!r}): revisar el módulo.") from error
        paginas += 1
        # La documentación pide seguir hasta una página vacía: una corta no es el final.
        if not pagina:
            break
        for a in pagina:
            avisos.setdefault(a.clave, a)
    # Un listado vacío es un cambio del portal, no un día sin vacantes: no se debe dar nada por revisado.
    if not avisos:
        raise DescubrimientoError("la API no devolvió ningún aviso: revisar si el portal cambió.")
    return list(avisos.values()), paginas, motivo


def listar(raiz: Path, traer: Traer = http, hoy: date | None = None) -> str:
    """Muestra, una línea por aviso, lo actualizado dentro de la ventana que no se haya listado ni se conozca. El
    orden del portal no es por fecha, así que siempre se recorre entero."""
    hoy = hoy or date.today()
    busquedas.validar_fuente(raiz, FUENTE)
    desde = hoy - timedelta(days=cargar_configuracion(raiz).priorizacion.ventana_dias)
    avisos, paginas, motivo = _descargar(traer)
    en_ventana = [a for a in avisos if a.publicada >= desde]
    sin_listar = descubrimiento.sin_listar(raiz, PORTAL, en_ventana)
    nuevos = sorted(
        descubrimiento.nuevos(raiz, PORTAL, sin_listar),
        key=lambda a: (a.grupo, -a.publicada.toordinal(), a.empresa, a.clave),
    )
    # Cortado, no se da nada por revisado: lo que faltó puede ser de cualquier fecha.
    recorrido = Recorrido(
        consulta=CONSULTA,
        cubre_desde=hoy if motivo else desde,
        paginas=paginas,
        en_tramo=len(sin_listar),
        motivo_corte=motivo,
    )
    descubrimiento.guardar(raiz, PORTAL, Corrida(fecha=hoy, recorridos=[recorrido], avisos=nuevos))
    cabecera = [
        f"{FUENTE}: {len(avisos)} avisos abiertos a Chile ({paginas} pedidos); {len(en_ventana)} actualizados desde "
        f"{desde}; {len(en_ventana) - len(nuevos)} ya listados o conocidos; {len(nuevos)} por revisar.",
        *([f"Cortado: {motivo}."] if motivo else []),
        "n | actualizado | seniority | empresa | cargo",
    ]
    return "\n".join(cabecera + descubrimiento.lineas(nuevos))


def leer(raiz: Path, numeros: list[int], hoy: date | None = None) -> str:
    return descubrimiento.leer(raiz, PORTAL, numeros, hoy or date.today())


def registrar(
    raiz: Path,
    evaluaciones: list[dict] | None = None,
    descartadas: list[dict] | None = None,
    traer: Traer = http,
    hoy: date | None = None,
) -> dict:
    return descubrimiento.registrar(
        raiz, PORTAL, evaluaciones, descartadas, partial(_consultar, traer=traer), hoy or date.today()
    )
