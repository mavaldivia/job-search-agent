import hashlib
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

PARAMETROS_DE_SEGUIMIENTO = {"trk", "trackingid", "refid", "fbclid", "gclid"}


# La BNE atiende la misma ficha en ambos dominios. Solo afecta las comparaciones: el ID sale del enlace tal como llegó.
DOMINIOS_EQUIVALENTES = {"bne.cl": "www.bne.cl", "bne.gob.cl": "www.bne.cl", "www.bne.gob.cl": "www.bne.cl"}


def normalizar(texto: str) -> str:
    ascii_ = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_.lower()).strip("-")


def _slug(texto: str) -> str:
    return normalizar(texto)[:30].strip("-")


def slug_empresa(empresa: str) -> str:
    return _slug(empresa)


def url_canonica(url: str) -> str:
    """Para comparar enlaces: dos dominios del mismo portal son el mismo aviso."""
    limpia = _url_limpia(url)
    partes = urlsplit(limpia)
    return partes._replace(netloc=DOMINIOS_EQUIVALENTES.get(partes.netloc, partes.netloc)).geturl()


def _url_limpia(url: str) -> str:
    partes = urlsplit(url.strip())
    consulta = sorted(
        (k, v)
        for k, v in parse_qsl(partes.query)
        if not k.lower().startswith("utm_") and k.lower() not in PARAMETROS_DE_SEGUIMIENTO
    )
    return f"{partes.scheme.lower()}://{partes.netloc.lower()}{partes.path.rstrip('/')}?{urlencode(consulta)}"


def id_postulacion(empresa: str, cargo: str, url: str) -> str:
    """ID estable: la misma vacante da el mismo ID aunque se detecte otro día o con parámetros de seguimiento."""
    slug_empresa, slug_cargo = _slug(empresa), _slug(cargo)
    if not slug_empresa or not slug_cargo or not url.strip():
        raise ValueError("empresa, cargo y url son obligatorios para generar el ID.")
    huella = hashlib.sha256(_url_limpia(url).encode()).hexdigest()[:6]
    return f"{slug_empresa}-{slug_cargo}-{huella}"


def id_existente(carpeta: Path, id_: str, url: str, archivo: str) -> str:
    """El ID ya guardado del mismo aviso bajo otro dominio equivalente; si no hay, `id_`."""
    if (carpeta / id_).exists():
        return id_
    buscada = url_canonica(url)
    for ficha in carpeta.glob(f"{id_.rsplit('-', 1)[0]}-*/{archivo}"):
        if url_canonica(json.loads(ficha.read_text(encoding="utf-8"))["url"]) == buscada:
            return ficha.parent.name
    return id_
