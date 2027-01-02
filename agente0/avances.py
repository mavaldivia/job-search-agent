"""Trabajo privado recuperable antes del envío de una oportunidad."""

import hashlib
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from agente0 import cv_ids, oportunidades, postulaciones
from agente0.datos import bloqueo_exclusivo


class Avance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portal: str = Field(min_length=1)
    paso_verificado: str = Field(min_length=1)
    respuestas: list[postulaciones.RespuestaEnviada] = Field(default_factory=list)
    cv: Path | None = None
    pendientes: list[str] = Field(default_factory=list)


class VersionCV(BaseModel):
    archivo: Path
    id: int | None
    sha256: str
    auditoria_sha256: str


class RegistroAvance(BaseModel):
    fecha: datetime = Field(default_factory=lambda: datetime.now().astimezone())
    avance: Avance
    version_cv: VersionCV | None = None


class Reanudacion(BaseModel):
    accion: Literal["preparar", "revalidar", "verificar_envio", "detener", "revisar_registro"]
    estado_oportunidad: oportunidades.Estado
    estado_postulacion: postulaciones.Estado | None = None
    intento: int = 0
    registro: RegistroAvance | None = None
    cv_coincide: bool | None = None


def _huella(archivo: Path) -> str:
    return hashlib.sha256(archivo.read_bytes()).hexdigest()


def _version_cv(carpeta: Path, archivo: Path) -> VersionCV:
    archivo = archivo.resolve()
    base = (carpeta / "cv").resolve()
    if not archivo.is_relative_to(base) or archivo.suffix.lower() != ".pdf":
        raise ValueError("el CV debe ser un PDF adaptado para esta oportunidad.")
    auditoria = archivo.parent / "auditoria.md"
    if not archivo.is_file() or not auditoria.is_file():
        raise ValueError("para guardar la versión del CV deben existir el PDF y su auditoría.")
    return VersionCV(
        archivo=archivo,
        id=cv_ids.leer(archivo.parent),
        sha256=_huella(archivo),
        auditoria_sha256=_huella(auditoria),
    )


def reanudar(raiz: Path, id_: str) -> Reanudacion:
    oportunidad = oportunidades.cargar(raiz, id_)
    carpeta = raiz / "oportunidades" / id_
    resultado = Reanudacion(accion="preparar", estado_oportunidad=oportunidad.estado)
    postulacion = raiz / "postulaciones" / id_
    if (postulacion / "postulacion.json").exists():
        actual = postulaciones.cargar(raiz, id_)
        resultado.estado_postulacion = actual.estado
        resultado.intento = actual.intentos
        if actual.estado == "ENVIO_INTENTADO":
            resultado.accion = "verificar_envio"
            return resultado
        if actual.estado != "PREPARADA":
            resultado.accion = "detener"
            return resultado
        # Un corte dentro del propio CLI puede dejar una instantánea sin su transición.
        if (postulacion / "instantanea" / f"{actual.intentos + 1:03d}").exists():
            resultado.accion = "revisar_registro"
            return resultado
    elif postulacion.exists():
        resultado.accion = "revisar_registro"
        return resultado
    if oportunidad.estado not in ("POTENCIAL", "EN_POSTULACION"):
        resultado.accion = "detener"
        return resultado
    archivo = carpeta / "avance.json"
    if archivo.is_file():
        registro = RegistroAvance.model_validate_json(archivo.read_text(encoding="utf-8"))
        resultado.registro = registro
        resultado.accion = "revalidar"
        if registro.version_cv is not None:
            try:
                resultado.cv_coincide = _version_cv(carpeta, registro.version_cv.archivo) == registro.version_cv
            except (OSError, ValueError):
                resultado.cv_coincide = False
    return resultado


def guardar(raiz: Path, id_: str, avance: Avance) -> RegistroAvance:
    oportunidades.cargar(raiz, id_)
    carpeta = raiz / "oportunidades" / id_
    with bloqueo_exclusivo(carpeta / ".avance.lock"):
        estado = reanudar(raiz, id_)
        if estado.accion not in ("preparar", "revalidar"):
            raise ValueError(f"{id_}: {estado.accion}; no se puede guardar un avance de preparación.")
        version = _version_cv(carpeta, avance.cv) if avance.cv is not None else None
        if version is not None:
            avance = avance.model_copy(update={"cv": version.archivo})
        registro = RegistroAvance(avance=avance, version_cv=version)
        temporal = carpeta / "avance.json.tmp"
        temporal.write_text(registro.model_dump_json(indent=2) + "\n", encoding="utf-8")
        temporal.replace(carpeta / "avance.json")
    return registro
