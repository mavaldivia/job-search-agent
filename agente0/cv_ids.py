from pathlib import Path

from agente0.datos import bloqueo_exclusivo

ARCHIVO = "cv_id"


def leer(carpeta_cv: Path) -> int | None:
    archivo = carpeta_cv / ARCHIVO
    return int(archivo.read_text(encoding="utf-8").strip()) if archivo.is_file() else None


def asignar(raiz: Path, carpeta_cv: Path) -> int:
    """ID numérico del CV adaptado de esta carpeta: el que ya tiene o el siguiente de todos los del usuario."""
    with bloqueo_exclusivo(raiz / ".cv_id.lock"):
        existente = leer(carpeta_cv)
        if existente is not None:
            return existente
        if not carpeta_cv.is_dir():
            raise FileNotFoundError(f"la carpeta del CV {carpeta_cv} no existe.")
        usados = [int(a.read_text(encoding="utf-8").strip()) for a in (raiz / "oportunidades").glob(f"*/cv/*/{ARCHIVO}")]
        nuevo = max(usados, default=0) + 1
        temporal = carpeta_cv / f"{ARCHIVO}.tmp"
        temporal.write_text(f"{nuevo}\n", encoding="utf-8")
        temporal.replace(carpeta_cv / ARCHIVO)
        return nuevo
