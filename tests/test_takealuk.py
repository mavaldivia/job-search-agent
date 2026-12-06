import json
import re
import urllib.error
from datetime import date, timedelta

import pytest

from agente0 import busquedas, oportunidades, takealuk
from agente0.datos import crear_estructura
from agente0.descubrimiento import DescubrimientoError
from agente0.fuentes import guardar
from tests.test_oportunidades import criterios, filtros

FUENTE = {"nombre": "Take a Luk", "tipo": "especializada", "pais": "Chile", "metodo": "web", "riesgo": "bajo"}
HOY = date(2026, 11, 20)


def aviso(slug: str, hace: str, cargo: str = "Jefe de Datos", empresa: str = "Acme", publicada: int = 0) -> dict:
    return {"slug": slug, "hace": hace, "cargo": cargo, "empresa": empresa, "publicada": publicada}


def _tarjeta(a: dict) -> str:
    antiguedad = f"<div><svg><path/></svg> <span>{a['hace']}</span></div>" if a["hace"] else ""
    # Un proceso confidencial no trae línea de empresa.
    empresa = f'<p class="item-title text-secondary-dark truncate">{a["empresa"]}</p>' if a["empresa"] else ""
    return f"""<div class="card job-offer-card relative" >
<a href="/job_offers/{a["slug"]}">
<h2 class="card-title job-offer-card__title min-w-0">
  {a["cargo"].replace(" ", "   ")}
</h2>
{empresa}
<span class="break-words min-w-0">Providencia, Santiago, Chile</span>
<span class="tag-navy"><svg><path/></svg> Jornada Completa</span>
{antiguedad}
</a>
<dialog><a href="/users/sign_up">Crear cuenta</a></dialog>
</div>"""


def ficha(a: dict, vence: date = HOY + timedelta(days=60), jornada: str | list[str] = "FULL_TIME") -> str:
    datos = {
        "@type": "JobPosting",
        "title": a["cargo"],
        "hiringOrganization": {"name": a["empresa"]},
        "description": "<p>Cinco a&ntilde;os liderando equipos.</p><ul><li>SQL</li></ul>",
        "datePosted": str(HOY - timedelta(days=a["publicada"])),
        "validThrough": str(vence),
        "employmentType": jornada,
    }
    postular = f"/users/sign_in?return_to=%2Fjob_offers%2F{a['slug']}%3Ftab%3Dapply"
    return f'<script type="application/ld+json">{json.dumps(datos)}</script><a href="{postular}">Postular</a>'


class Portal:
    """Responde como el listado por país y las fichas del sitio, con avisos inventados."""

    def __init__(self, avisos: list[dict], fichas: dict[str, str] | None = None, corta_en: int | None = None):
        self.avisos, self.fichas, self.corta_en = avisos, fichas or {}, corta_en
        self.pedidas = []

    def __call__(self, url: str) -> str:
        self.pedidas.append(url)
        slug = re.search(r"/job_offers/([^/?]+)$", url)
        if slug:
            contenido = self.fichas.get(slug[1])
            if contenido == "404":
                error = DescubrimientoError("corte")
                error.__cause__ = urllib.error.HTTPError(url, 404, "x", None, None)
                raise error
            return contenido or ficha(next(a for a in self.avisos if a["slug"] == slug[1]))
        pagina = int(url.rsplit("=", 1)[1]) if "?page=" in url else 1
        if pagina == self.corta_en:
            raise DescubrimientoError("corte al leer")
        return "".join(map(_tarjeta, self.avisos[(pagina - 1) * 2 : pagina * 2]))


def avisos() -> list[dict]:
    return [
        aviso("jefe-datos-acme", "Hace 3 horas", "Jefe de Datos", "Acme"),
        aviso("lider-bi-beta", "Hace 2 días", "Líder de BI", "Beta", publicada=2),
        aviso("sin-fecha-gamma", "", "Prevencionista", "Gamma", publicada=2),
        aviso("vendedor-delta", "Hace 5 días", "Vendedor", "Delta", publicada=5),
        aviso("antiguo-eta", "Hace 1 mes", "Antiguo", "Eta", publicada=40),
        aviso("antiguo-zeta", "Hace 1 mes", "Antiguo", "Zeta", publicada=40),
        aviso("nunca-theta", "Hace 2 meses", "Nunca", "Theta", publicada=70),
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


def test_listar_corta_en_la_primera_pagina_entera_fuera_de_ventana(raiz):
    portal = Portal(avisos())

    listado = takealuk.listar(raiz, portal, HOY)

    assert portal.pedidas == [takealuk.LISTADO, f"{takealuk.LISTADO}?page=2", f"{takealuk.LISTADO}?page=3"]
    assert "4 por revisar" in listado
    assert "11-18 | Providencia | Gamma | Prevencionista" in listado
    assert "Eta" not in listado and "Theta" not in listado


def test_registrar_usa_la_ficha_para_texto_y_fechas(raiz):
    listado = takealuk.listar(raiz, Portal(avisos()), HOY)
    n = numero(listado, "Beta")
    texto = takealuk.leer(raiz, [n], Portal(avisos()), HOY)
    assert f"publicado {HOY - timedelta(days=2)}" in texto and "- SQL" in texto

    resultado = takealuk.registrar(raiz, [juicio(n)], traer=Portal(avisos()), hoy=HOY)

    o = oportunidades.listar(raiz)[0]
    assert resultado["registradas"][0]["id"] == o.id
    assert o.url == f"{takealuk.SITIO}/job_offers/lider-bi-beta"
    assert o.cierra_el == HOY + timedelta(days=60)
    assert consulta(raiz)["cubre_desde"] == str(HOY - timedelta(days=30))


def test_la_corrida_siguiente_muestra_solo_lo_no_listado(raiz):
    takealuk.listar(raiz, Portal(avisos()), HOY)
    takealuk.registrar(raiz, traer=Portal(avisos()), hoy=HOY)
    siguientes = [
        aviso("nuevo-iota", "Hace 5 horas", "Head of Data", "Iota"),
        aviso("jefe-datos-acme", "Hace 1 día", "Jefe de Datos", "Acme"),
        aviso("lider-bi-beta", "Hace 3 días", "Líder de BI", "Beta"),
        aviso("vendedor-delta", "Hace 6 días", "Vendedor", "Delta"),
    ]
    portal = Portal(siguientes)

    listado = takealuk.listar(raiz, portal, HOY + timedelta(days=1))

    assert "1 por revisar" in listado and "Iota" in listado
    assert len(portal.pedidas) == 2


def test_un_aviso_vencido_o_retirado_no_se_registra(raiz):
    listado = takealuk.listar(raiz, Portal(avisos()), HOY)
    vencido, retirado = numero(listado, "Acme"), numero(listado, "Beta")
    takealuk.leer(raiz, [vencido, retirado], Portal(avisos()), HOY)
    fichas = {"jefe-datos-acme": ficha(avisos()[0], vence=HOY - timedelta(days=1)), "lider-bi-beta": "404"}

    resultado = takealuk.registrar(raiz, [juicio(vencido), juicio(retirado)], traer=Portal([], fichas), hoy=HOY)

    assert [x["motivo"] for x in resultado["no_registradas"]] == ["cerrada", "cerrada"]
    assert not oportunidades.listar(raiz)


def test_la_jornada_en_lista_se_lee_y_una_ficha_rota_no_bota_la_tanda_ni_se_pierde(raiz):
    listado = takealuk.listar(raiz, Portal(avisos()), HOY)
    en_lista, rota = numero(listado, "Acme"), numero(listado, "Beta")
    fichas = {
        "jefe-datos-acme": ficha(avisos()[0], jornada=["FULL_TIME", "CONTRACTOR"]),
        "lider-bi-beta": ficha(avisos()[1]).replace(str(HOY + timedelta(days=60)), "pronto"),
    }

    texto = takealuk.leer(raiz, [rota, en_lista], Portal(avisos(), fichas), HOY)

    assert "full time, contractor" in texto
    assert f"=== {rota} " in texto and "No se pudo leer: ValueError" in texto
    takealuk.registrar(raiz, traer=Portal(avisos(), fichas), hoy=HOY)
    despues = takealuk.listar(raiz, Portal(avisos()), HOY)
    assert "1 por revisar" in despues and "Beta" in despues


def test_un_proceso_confidencial_sin_empresa_se_lista_y_no_corta_el_recorrido(raiz):
    confidencial = aviso("logistica-conf", "Hace 2 días", "Encargado de Logística", "", publicada=2)
    fichas = {"logistica-conf": ficha(confidencial).replace('"name": ""', '"name": "Empresa confidencial"')}

    listado = takealuk.listar(raiz, Portal([confidencial, *avisos()]), HOY)

    assert "Cortado" not in listado and "Empresa no indicada" in listado
    texto = takealuk.leer(raiz, [numero(listado, "Empresa no indicada")], Portal([confidencial], fichas), HOY)
    assert "Empresa confidencial" in texto


def test_un_corte_cubre_solo_hasta_donde_llego(raiz):
    listado = takealuk.listar(raiz, Portal(avisos(), corta_en=2), HOY)

    assert "Cortado: corte en la página 2" in listado
    takealuk.registrar(raiz, traer=Portal(avisos()), hoy=HOY)
    assert consulta(raiz)["cubre_desde"] == str(HOY - timedelta(days=2))


def test_un_listado_irreconocible_corta_sin_dar_nada_por_revisado(raiz):
    with pytest.raises(DescubrimientoError, match="no trae avisos"):
        takealuk.listar(raiz, Portal([]), HOY)
    with pytest.raises(DescubrimientoError, match="antigüedad"):
        takealuk.listar(raiz, Portal([aviso("x", "Hace poco")]), HOY)
