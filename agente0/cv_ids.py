from pathlib import Path

ARCHIVO = "cv_id"


def leer(carpeta_cv: Path) -> int | None:
    archivo = carpeta_cv / ARCHIVO
    return int(archivo.read_text(encoding="utf-8").strip()) if archivo.is_file() else None


def asignar(raiz: Path, carpeta_cv: Path) -> int:
    """ID numérico del CV adaptado de esta carpeta: el que ya tiene o el siguiente de todos los del usuario."""
    existente = leer(carpeta_cv)
    if existente is not None:
        return existente
    if not carpeta_cv.is_dir():
        raise FileNotFoundError(f"la carpeta del CV {carpeta_cv} no existe.")
    usados = [int(a.read_text(encoding="utf-8").strip()) for a in (raiz / "oportunidades").glob(f"*/cv/*/{ARCHIVO}")]
    nuevo = max(usados, default=0) + 1
    (carpeta_cv / ARCHIVO).write_text(f"{nuevo}\n", encoding="utf-8")
    return nuevo
