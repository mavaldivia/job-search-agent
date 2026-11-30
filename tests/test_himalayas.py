import json
import urllib.error
import urllib.parse
from datetime import date, datetime, timedelta

import pytest

from agente0 import busquedas, himalayas, oportunidades
from agente0.datos import crear_estructura
from agente0.descubrimiento import DescubrimientoError
from agente0.fuentes import guardar
from tests.test_cli_busqueda import _cli
from tests.test_oportunidades import criterios, filtros

FUENTE = {"nombre": "Himalayas", "tipo": "generalista", "pais": "Remoto", "metodo": "web", "riesgo": "bajo"}
HOY = date(2026, 11, 20)


def _momento(dia: date) -> int:
    return int(datetime(dia.year, dia.month, dia.day, 12).timestamp())


def aviso(slug: str, hace: int, cargo: str, empresa: str = "Acme", paises: list[str] | None = None, **extra) -> dict:
    return {
        "guid": f"https://himalayas.app/companies/{empresa.lower()}/jobs/{slug}",
        "title": cargo,
        "companyName": empresa,
        "employmentType": "Full Time",
        "seniority": ["Manager", "Senior"],
        "locationRestrictions": paises or [],
        "parentCategories": ["Data Science"],
        "minSalary": 90000,
        "maxSalary": 120000,
        "salaryPeriod": "annual",
        "currency": "USD",
        "description": "<p>Five years leading teams.</p><ul><li>SQL</li></ul>",
        "pubDate": _momento(HOY - timedelta(days=hace)),
        "expiryDate": _momento(HOY + timedelta(days=40)),
        **extra,
    }


def _error(url: str, codigo: int) -> DescubrimientoError:
    error = DescubrimientoError(f"corte al leer {url}")
    error.__cause__ = urllib.error.HTTPError(url, codigo, "x", None, None)
    return error


class Portal:
    """Responde como la API del portal, con avisos inventados."""

    def __init__(self, avisos: list[dict], por_pagina: int = 2, corta_en: int | None = None, estados=None):
        self.avisos, self.por_pagina, self.corta_en = avisos, por_pagina, corta_en
        self.estados = estados or {}
        self.pedidas = []

    def __call__(self, url: str) -> str:
        self.pedidas.append(url)
        partes = urllib.parse.urlsplit(url)
        if partes.path.endswith("/search"):
            pagina = int(urllib.parse.parse_qs(partes.query)["page"][0])
            if pagina == self.corta_en:
                raise _error(url, 429)
            desde = (pagina - 1) * self.por_pagina
            return json.dumps({"jobs": self.avisos[desde : desde + self.por_pagina]})
        slug = partes.path.rsplit("/", 1)[-1]
        if slug in self.estados:
            raise _error(url, self.estados[slug])
        return json.dumps({"job": {"title": slug}})


def avisos() -> list[dict]:
    return [
        aviso("antiguo", 45, "Data Manager", "Delta"),
        aviso("head-of-data", 2, "Head of Data", "Acme", ["Chile", "Peru"]),
        aviso("analytics-lead", 1, "Analytics Lead", "Beta"),
        aviso("copywriter", 3, "Copywriter", "Gamma"),
    ]


@pytest.fixture
def raiz(tmp_path):
    crear_estructura(tmp_path)
    guardar(tmp_path, [FUENTE])
    return tmp_path


def numero(listado: str, empresa: str) -> int:
    return int(next(linea for linea in listado.splitlines() if f"| {empresa} |" in linea).split(" |")[0])


def juicio(n: int) -> dict:
    return {"n": n, "criterios": criterios(80, 60), "filtros": filtros(), "brecha_principal": "ninguna"}


def consulta(raiz) -> dict:
    lineas = (raiz / busquedas.ARCHIVO).read_text(encoding="utf-8").splitlines()
    return [r for r in map(json.loads, lineas) if r["tipo"] == "CONSULTA"][-1]


def test_listar_recorre_hasta_la_pagina_vacia_y_deja_lo_fuera_de_ventana(raiz):
    portal = Portal(avisos())

    listado = himalayas.listar(raiz, portal, HOY)

    assert len(portal.pedidas) == 3
    assert "3 por revisar" in listado
    assert "Delta" not in listado
    assert "| Man/Sen | Acme | Head of Data" in listado


def test_registrar_guarda_el_texto_verificado_por_la_api(raiz):
    himalayas.listar(raiz, Portal(avisos()), HOY)
    listado = himalayas.listar(raiz, Portal(avisos()), HOY)
    n = numero(listado, "Acme")
    texto = himalayas.leer(raiz, [n], HOY)
    assert f"actualizado {HOY - timedelta(days=2)}" in texto
    assert "Chile, Peru" in texto and "USD 90000-120000 (annual)" in texto and "- SQL" in texto
    portal = Portal(avisos())

    resultado = himalayas.registrar(raiz, [juicio(n)], traer=portal, hoy=HOY)

    assert portal.pedidas == [f"{himalayas.API}/companies/acme/jobs/head-of-data"]
    o = oportunidades.listar(raiz)[0]
    assert resultado["registradas"][0]["id"] == o.id
    assert o.url == "https://himalayas.app/companies/acme/jobs/head-of-data"
    assert o.cierra_el == HOY + timedelta(days=40)
    assert o.publicada is None
    assert o.vigencia.fuente == "API del portal (agregador) en Himalayas"
    assert consulta(raiz)["cubre_desde"] == str(HOY - timedelta(days=30))


def test_lo_ya_listado_no_vuelve_aunque_el_portal_le_cambie_la_fecha(raiz):
    himalayas.listar(raiz, Portal(avisos()), HOY)
    himalayas.registrar(raiz, traer=Portal([]), hoy=HOY)
    actualizados = [a | {"pubDate": _momento(HOY + timedelta(days=1))} for a in avisos()[1:]]
    nuevo = aviso("chief-data", 0, "Chief Data Officer", "Epsilon", pubDate=_momento(HOY + timedelta(days=1)))

    listado = himalayas.listar(raiz, Portal([*actualizados, nuevo]), HOY + timedelta(days=1))

    assert "1 por revisar" in listado and "Epsilon" in listado


def test_un_listado_sin_registrar_se_vuelve_a_mostrar(raiz):
    himalayas.listar(raiz, Portal(avisos()), HOY)

    assert "3 por revisar" in himalayas.listar(raiz, Portal(avisos()), HOY)


def test_un_aviso_cerrado_no_se_registra_y_el_no_verificado_vuelve(raiz):
    listado = himalayas.listar(raiz, Portal(avisos()), HOY)
    cerrado, dudoso = numero(listado, "Acme"), numero(listado, "Beta")
    himalayas.leer(raiz, [cerrado, dudoso], HOY)

    resultado = himalayas.registrar(
        raiz,
        [juicio(cerrado), juicio(dudoso)],
        traer=Portal([], estados={"head-of-data": 410, "analytics-lead": 404}),
        hoy=HOY,
    )

    assert [x["motivo"] for x in resultado["no_registradas"]] == ["cerrada", "sin_verificar"]
    assert not oportunidades.listar(raiz)
    despues = himalayas.listar(raiz, Portal(avisos()), HOY)
    assert "1 por revisar" in despues and "Beta" in despues


def test_un_corte_a_medias_muestra_lo_leido_y_no_da_nada_por_cubierto(raiz):
    listado = himalayas.listar(raiz, Portal(avisos(), corta_en=2), HOY)

    assert "Cortado: corte en la página 2" in listado
    assert "1 por revisar" in listado
    himalayas.registrar(raiz, traer=Portal([]), hoy=HOY)
    assert consulta(raiz)["cubre_desde"] == str(HOY)
    assert consulta(raiz)["motivo_corte"].startswith("corte en la página 2")


def test_sin_respuesta_o_sin_fuente_no_se_registra_nada(raiz, tmp_path):
    with pytest.raises(DescubrimientoError):
        himalayas.listar(raiz, Portal(avisos(), corta_en=1), HOY)
    with pytest.raises(DescubrimientoError, match="ningún aviso"):
        himalayas.listar(raiz, Portal([]), HOY)
    guardar(raiz, [{**FUENTE, "nombre": "Otra"}])
    portal = Portal(avisos())
    with pytest.raises(ValueError, match="fuentes.json"):
        himalayas.listar(raiz, portal, HOY)
    assert not portal.pedidas


def test_cli_exige_un_listado_de_hoy(raiz):
    resultado = _cli(raiz, "himalayas", "leer", "1")

    assert resultado.returncode == 1
    assert "himalayas listar" in resultado.stderr
