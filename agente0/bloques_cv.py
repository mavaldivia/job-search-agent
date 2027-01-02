"""Piloto de recuperación de fragmentos de CV con su evidencia y versión de origen."""

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from agente0 import oportunidades
from agente0.datos import bloqueo_exclusivo

_SLUG = r"[a-z0-9]+(-[a-z0-9]+)*"
_VERSION = r"\d{4}-\d{2}-\d{2}(-\d+)?"
_ARCHIVOS_CV = ("cv_ats.tex", "cv_ats.pdf", "auditoria.md", "resumen.md")
_ARCHIVOS_BASE = ("base_ats.tex", "base_ats_auditoria.md", "limites.json")


class Bloque(BaseModel):
    model_config = ConfigDict(extra="forbid")

    familia: str = Field(pattern=f"^{_SLUG}$")
    idioma: Literal["es", "en"]
    clave: str = Field(pattern=f"^{_SLUG}$")
    oportunidad: str = Field(pattern=f"^{_SLUG}$")
    version_cv: str = Field(pattern=f"^{_VERSION}$")
    version_base: str = Field(pattern=f"^{_VERSION}$")
    texto: str = Field(min_length=1)
    evidencias: list[str] = Field(min_length=1)
    aprobacion: str = Field(pattern=r"\S")
    # Para un CV histórico sin huella de origen: revisión expresa del fragmento contra la base y el perfil actuales.
    revalidacion_base: str | None = Field(default=None, pattern=r"\S")


class Version(BaseModel):
    version: int
    fecha: datetime = Field(default_factory=lambda: datetime.now().astimezone())
    bloque: Bloque
    huellas: dict[str, str]


class Resultado(BaseModel):
    clave: str
    version: int
    vigente: bool
    motivo: str = ""
    bloque: Bloque | None = None


def _base_actual(raiz: Path) -> str:
    bases = [
        archivo.parent.name
        for archivo in (raiz / "cv" / "base").glob("*/base_ats.tex")
        if re.fullmatch(_VERSION, archivo.parent.name)
    ]
    if not bases:
        raise ValueError("no existe un CV base.")
    return max(bases, key=lambda nombre: (nombre[:10], int(nombre[11:] or "1")))


def _archivos(raiz: Path, bloque: Bloque) -> list[Path]:
    cv = Path("oportunidades") / bloque.oportunidad / "cv" / bloque.version_cv
    base = Path("cv") / "base" / bloque.version_base
    return [Path("perfil/perfil.md"), *(cv / a for a in _ARCHIVOS_CV), *(base / a for a in _ARCHIVOS_BASE)]


def _material(raiz: Path, bloque: Bloque) -> dict[str, bytes]:
    return {str(a): (raiz / a).read_bytes() for a in _archivos(raiz, bloque)}


def _huellas(material: dict[str, bytes]) -> dict[str, str]:
    return {archivo: hashlib.sha256(contenido).hexdigest() for archivo, contenido in material.items()}


def _verificar_base_origen(bloque: Bloque, material: dict[str, bytes]) -> None:
    base = Path("cv") / "base" / bloque.version_base / "base_ats.tex"
    resumen = Path("oportunidades") / bloque.oportunidad / "cv" / bloque.version_cv / "resumen.md"
    huellas = re.findall(r"(?im)^Base SHA256: ([0-9a-f]{64})\s*$", material[str(resumen)].decode("utf-8"))
    actual = hashlib.sha256(material[str(base)]).hexdigest()
    if huellas == [actual]:
        return
    if not bloque.revalidacion_base:
        raise ValueError("la huella de la base de origen falta o difiere; revalidar el fragmento contra la base y el perfil actuales")


def _carpeta(raiz: Path, familia: str, idioma: str) -> Path:
    if not re.fullmatch(_SLUG, familia) or idioma not in ("es", "en"):
        raise ValueError("familia o idioma inválido.")
    return raiz / "cv" / "bloques" / familia / idioma


def _versiones(carpeta: Path) -> list[Path]:
    return sorted(
        (archivo for archivo in carpeta.glob("v*.json") if re.fullmatch(r"v\d{3,}\.json", archivo.name)),
        key=lambda archivo: int(archivo.stem[1:]),
    )


def guardar(raiz: Path, bloque: Bloque) -> Version:
    oportunidades.cargar(raiz, bloque.oportunidad)
    carpeta = _carpeta(raiz, bloque.familia, bloque.idioma) / bloque.clave
    carpeta.mkdir(parents=True, exist_ok=True)
    with bloqueo_exclusivo(carpeta / ".lock"):
        if bloque.version_base != _base_actual(raiz):
            raise ValueError("usar el CV base vigente para registrar un bloque.")
        material = _material(raiz, bloque)
        _verificar_base_origen(bloque, material)
        cv = Path("oportunidades") / bloque.oportunidad / "cv" / bloque.version_cv / "cv_ats.tex"
        if not bloque.texto.strip() or bloque.texto not in material[str(cv)].decode("utf-8"):
            raise ValueError("el fragmento debe coincidir literalmente con el CV de origen.")
        perfil = material[str(Path("perfil/perfil.md"))].decode("utf-8")
        if any(not evidencia.strip() or evidencia not in perfil for evidencia in bloque.evidencias):
            raise ValueError("cada evidencia debe ser un extracto literal del perfil vigente.")
        huellas = _huellas(material)
        versiones = _versiones(carpeta)
        ultimo = Version.model_validate_json(versiones[-1].read_text(encoding="utf-8")) if versiones else None
        if ultimo and ultimo.bloque == bloque and ultimo.huellas == huellas:
            return ultimo
        numero = ultimo.version + 1 if ultimo else 1
        version = Version(version=numero, bloque=bloque, huellas=huellas)
        temporal = carpeta / "version.tmp"
        temporal.write_text(version.model_dump_json(indent=2) + "\n", encoding="utf-8")
        temporal.replace(carpeta / f"v{numero:03d}.json")
        return version


def listar(raiz: Path, familia: str, idioma: str) -> list[Resultado]:
    resultados = []
    for carpeta in sorted(_carpeta(raiz, familia, idioma).glob("*")):
        versiones = _versiones(carpeta)
        if not versiones:
            continue
        version = Version.model_validate_json(versiones[-1].read_text(encoding="utf-8"))
        bloque = version.bloque
        motivo = ""
        try:
            if bloque.version_base != _base_actual(raiz):
                motivo = "cambió la versión base"
            else:
                material = _material(raiz, bloque)
                if _huellas(material) != version.huellas:
                    motivo = "cambiaron el perfil o los archivos de respaldo"
                else:
                    try:
                        _verificar_base_origen(bloque, material)
                    except ValueError as error:
                        motivo = str(error)
        except (OSError, ValueError):
            motivo = "falta un archivo de respaldo"
        resultados.append(
            Resultado(
                clave=bloque.clave, version=version.version, vigente=not motivo,
                motivo=motivo, bloque=None if motivo else bloque,
            )
        )
    return resultados


_REFERENCIA = re.compile(rf"(?m)^[ \t]*<<BLOQUE:(?P<clave>{_SLUG}):v(?P<version>[1-9][0-9]*)>>[ \t]*$")


def referencias(raiz: Path, familia: str, idioma: str) -> list[dict]:
    """Vista para quien ya lee el perfil: evita retransmitir sus extractos literales."""
    resultados = listar(raiz, familia, idioma)
    perfil = (raiz / "perfil" / "perfil.md").read_text(encoding="utf-8") if any(r.vigente for r in resultados) else ""
    filas = []
    for r in resultados:
        fila = {"clave": r.clave, "version": r.version, "vigente": r.vigente}
        if r.bloque is None:
            fila["motivo"] = r.motivo
        else:
            lineas = []
            for evidencia in r.bloque.evidencias:
                inicio = perfil.find(evidencia)
                if inicio < 0:
                    raise ValueError("el perfil cambió durante la consulta de bloques")
                primera = perfil.count("\n", 0, inicio) + 1
                lineas.append([primera, primera + evidencia.count("\n")])
            fila.update(referencia=f"<<BLOQUE:{r.clave}:v{r.version}>>", texto=r.bloque.texto, evidencia_lineas=lineas)
        filas.append(fila)
    return filas


def resolver(raiz: Path, familia: str, idioma: str, tex: str) -> str:
    """Expande referencias completas de línea a versiones exactas y vigentes, sin escribir archivos."""
    vigentes = {r.clave: r for r in listar(raiz, familia, idioma) if r.vigente}
    usados = set()

    def sustituir(m: re.Match) -> str:
        clave, version = m.group("clave", "version")
        bloque = vigentes.get(clave)
        if bloque is None or bloque.version != int(version) or bloque.bloque is None:
            raise ValueError(f"bloque no vigente o versión distinta: {clave} v{version}")
        if clave in usados:
            raise ValueError(f"bloque repetido: {clave}")
        usados.add(clave)
        return bloque.bloque.texto

    resultado = _REFERENCIA.sub(sustituir, tex)
    if "<<BLOQUE:" in resultado:
        raise ValueError("referencia de bloque no reconocida; debe ocupar una línea completa")
    return resultado
