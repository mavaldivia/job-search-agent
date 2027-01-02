import csv
from concurrent.futures import ThreadPoolExecutor

import pytest

from agente0 import cv_ids
from agente0.datos import crear_estructura
from agente0.planilla import ARCHIVO, sincronizar
from agente0.postulaciones import Envio, Evidencia, confirmar_envio, crear, instantanea, intentar_envio
from tests.test_cli_busqueda import _cli
from tests.test_planilla import URL, _vacante


@pytest.fixture
def raiz(tmp_path):
    crear_estructura(tmp_path)
    return tmp_path


def _carpeta_cv(raiz, id_: str, fecha: str = "2026-01-10"):
    carpeta = raiz / "oportunidades" / id_ / "cv" / fecha
    carpeta.mkdir(parents=True)
    (carpeta / "cv_ats.pdf").write_bytes(b"pdf")
    return carpeta


def test_asigna_ids_consecutivos_y_conserva_el_de_cada_carpeta(raiz):
    a = _carpeta_cv(raiz, "vacante-a")
    b = _carpeta_cv(raiz, "vacante-b")

    assert cv_ids.asignar(raiz, a) == 1
    assert cv_ids.asignar(raiz, b) == 2
    assert cv_ids.asignar(raiz, a) == 1
    # Una adaptación nueva de la misma vacante es otro CV y toma otro ID.
    assert cv_ids.asignar(raiz, _carpeta_cv(raiz, "vacante-a", "2026-01-10-2")) == 3


def test_carriles_concurrentes_asignan_ids_unicos_por_carpeta(raiz):
    carpetas = [_carpeta_cv(raiz, f"vacante-{n}") for n in range(6)]
    solicitudes = [*carpetas, carpetas[0], carpetas[1]]
    with ThreadPoolExecutor(max_workers=8) as executor:
        resultados = list(executor.map(lambda c: _cli(raiz, "cv", "id", str(c)), solicitudes))
    assert all(r.returncode == 0 for r in resultados), [r.stderr for r in resultados]
    ids = [int(r.stdout) for r in resultados]
    assert sorted(ids[:6]) == list(range(1, 7))
    assert ids[6:] == ids[:2]
    assert [cv_ids.leer(c) for c in carpetas] == ids[:6]


def test_el_id_llega_a_la_instantanea_y_a_la_planilla(raiz):
    id_ = _vacante(raiz, 1)
    carpeta = _carpeta_cv(raiz, id_)
    cv_id = cv_ids.asignar(raiz, carpeta)
    crear(raiz, "Empresa 1", "Cargo 1", URL.format(1))

    intentar_envio(raiz, id_, Envio(autonomia=50, aprobacion="usuario", cv=carpeta / "cv_ats.pdf", portal="Portal"))
    confirmar_envio(raiz, id_, Evidencia(tipo="confirmacion_visible", detalle="folio"))
    sincronizar(raiz)

    assert instantanea(raiz, id_).cv_id == cv_id
    with (raiz / ARCHIVO).open(encoding="utf-8-sig", newline="") as f:
        (fila,) = list(csv.DictReader(f))
    assert fila["cv_id"] == str(cv_id)
