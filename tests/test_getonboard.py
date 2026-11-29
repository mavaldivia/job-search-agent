import json
from datetime import date, datetime, timedelta

import pytest

from agente0 import busquedas, descubrimiento, getonboard, oportunidades
from agente0.datos import crear_estructura
from agente0.fuentes import guardar
from tests.test_cli_busqueda import _cli
from tests.test_oportunidades import VIGENCIA, criterios, filtros

FUENTE = {"nombre": "Get on Board", "tipo": "especializada", "pais": "Chile", "metodo": "web", "riesgo": "bajo"}
HOY = date(2026, 11, 20)
ABIERTA = '<a class="gb-btn js-go-to-apply">Apply now</a>'
CERRADA = "<h2>Closed job</h2><p>No longer accepting applications</p>"


def aviso(slug: str, publicada: date, cargo: str = "Jefe de Datos", empresa: str = "Acme") -> dict:
    return {
        "id": slug,
        "attributes": {
            "title": cargo,
            "company": {"data": {"attributes": {"name": empresa}}},
            "seniority": {"data": {"attributes": {"name": "Senior"}}},
            "remote_modality": "hybrid",
            "countries": ["Chile"],
            "min_salary": 2000,
            "max_salary": 3000,
            "published_at": int(datetime(publicada.year, publicada.month, publicada.day, 12).timestamp()),
            "description_headline": "Requisitos",
            "description": "<ul><li>Cinco a&ntilde;os liderando equipos.</li><li>SQL avanzado.</li></ul>",
            "functions": "<p>Dirigir la estrategia de datos.</p>",
        },
    }


class Portal:
    """Responde como la API y las páginas del portal, con avisos inventados."""

    def __init__(self, categorias: dict[str, list[dict]], paginas: dict[str, str] | None = None):
        self.categorias, self.paginas = categorias, paginas or {}

    def __call__(self, url: str) -> str:
        if url.startswith(f"{getonboard.API}/categories?"):
            return json.dumps({"data": [{"id": c} for c in self.categorias]})
        if url.startswith(f"{getonboard.API}/categories/"):
            categoria = url.split("/categories/")[1].split("/")[0]
            pagina = int(url.split("&page=")[1].split("&")[0])
            # Una vacante por página para recorrer la paginación.
            avisos = self.categorias[categoria]
            return json.dumps({"meta": {"total_pages": max(len(avisos), 1)}, "data": avisos[pagina - 1 : pagina]})
        return self.paginas.get(url.rsplit("/", 1)[-1], ABIERTA)


def portal(**paginas: str) -> Portal:
    return Portal(
        {
            "data": [
                aviso("jefe-datos-acme", HOY - timedelta(days=2)),
                aviso("lider-analitica-beta", HOY - timedelta(days=5), "Líder de Analítica", "Beta"),
                aviso("antiguo-gamma", HOY - timedelta(days=60), "Analista", "Gamma"),
            ],
            "otros": [aviso("jefe-bi-delta", HOY - timedelta(days=1), "Jefe de BI", "Delta")],
        },
        {k.replace("_", "-"): v for k, v in paginas.items()},
    )


@pytest.fixture
def raiz(tmp_path):
    crear_estructura(tmp_path)
    guardar(tmp_path, [FUENTE])
    return tmp_path


def numero(listado: str, empresa: str) -> int:
    return int(next(linea for linea in listado.splitlines() if f"| {empresa} |" in linea).split(" |")[0])


def juicio(n: int) -> dict:
    return {"n": n, "criterios": criterios(80, 60), "filtros": filtros(), "brecha_principal": "Sin brecha mayor."}


def consultas(raiz) -> list[dict]:
    archivo = raiz / busquedas.ARCHIVO
    lineas = archivo.read_text(encoding="utf-8").splitlines() if archivo.exists() else []
    return [r for r in map(json.loads, lineas) if r["tipo"] == "CONSULTA"]


def test_listar_muestra_solo_lo_de_la_ventana_que_no_se_conoce(raiz):
    # Registrada antes con otra forma de enlace: se reconoce por el final de la URL.
    oportunidades.registrar(raiz, "Acme", "Jefe de Datos", "https://www.getonbrd.com/jobs/jefe-datos-acme", VIGENCIA)
    # La misma vacante que otra fuente trajo con otro enlace queda marcada, no escondida.
    oportunidades.registrar(raiz, "Delta", "Jefe de BI", "https://empleos.example.com/9", VIGENCIA)

    listado = getonboard.listar(raiz, portal(), HOY)

    assert "3 avisos publicados desde 2026-10-21" in listado
    assert "1 ya conocidos; 2 por revisar" in listado
    assert "Gamma" not in listado and "| Acme |" not in listado
    assert "¿duplicado? delta-jefe-de-bi-" in next(x for x in listado.splitlines() if "| Delta |" in x)


def test_leer_entrega_el_texto_literal_sin_etiquetas(raiz):
    listado = getonboard.listar(raiz, portal(), HOY)

    texto = getonboard.leer(raiz, [numero(listado, "Beta")], HOY)

    assert "Requisitos\n- Cinco años liderando equipos.\n- SQL avanzado." in texto
    assert "Dirigir la estrategia de datos." in texto and "<" not in texto
    with pytest.raises(descubrimiento.DescubrimientoError, match="fuera del listado"):
        getonboard.leer(raiz, [99], HOY)


def test_no_se_puntua_un_aviso_sin_haberlo_leido(raiz):
    listado = getonboard.listar(raiz, portal(), HOY)

    with pytest.raises(descubrimiento.DescubrimientoError, match="sin haberlo leído"):
        getonboard.registrar(raiz, [juicio(numero(listado, "Acme"))], traer=portal(), hoy=HOY)

    assert oportunidades.listar(raiz) == [] and consultas(raiz) == []


def test_registrar_guarda_el_texto_literal_las_vistas_y_la_consulta(raiz):
    listado = getonboard.listar(raiz, portal(), HOY)
    acme, beta = numero(listado, "Acme"), numero(listado, "Beta")
    getonboard.leer(raiz, [acme], HOY)

    resultado = getonboard.registrar(
        raiz, [juicio(acme)], [{"n": beta, "motivo": "seniority"}], traer=portal(), hoy=HOY
    )

    [o] = oportunidades.listar(raiz)
    assert o.url == "https://www.getonbrd.com/jobs/data/jefe-datos-acme"
    assert o.vigencia.verificada_el == HOY and o.publicada == HOY - timedelta(days=2)
    assert "- SQL avanzado." in (raiz / "oportunidades" / o.id / "publicacion.txt").read_text(encoding="utf-8")
    assert resultado["registradas"] == [{"n": acme, "id": o.id, "quiero": 60.0, "tengo": 80.0, "excluye": []}]
    assert [v.motivo for v in busquedas.vistas(raiz)] == [f"seniority (publicada {HOY - timedelta(days=5)})"]
    [c] = consultas(raiz)
    assert (c["cubre_desde"], c["vistas"], c["lecturas"], c["nuevas"]) == ("2026-10-21", 3, 1, 2)
    with pytest.raises(descubrimiento.DescubrimientoError, match="ya se registró"):
        getonboard.registrar(raiz, traer=portal(), hoy=HOY)


def test_al_dia_siguiente_solo_aparece_lo_publicado_despues_de_lo_cubierto(raiz):
    getonboard.listar(raiz, portal(), HOY)
    getonboard.registrar(raiz, traer=portal(), hoy=HOY)
    manana = HOY + timedelta(days=1)
    con_nuevo = portal()
    con_nuevo.categorias["otros"].append(aviso("nuevo-epsilon", manana, "Head of Data", "Epsilon"))

    listado = getonboard.listar(raiz, con_nuevo, manana)

    assert "1 por revisar" in listado and "| Epsilon |" in listado


@pytest.mark.parametrize("pagina, motivo", [(CERRADA, "cerrada"), ("<html></html>", "sin_verificar")])
def test_un_aviso_sin_vigencia_verificada_no_se_registra(raiz, pagina, motivo):
    sitio = portal(jefe_datos_acme=pagina)
    listado = getonboard.listar(raiz, sitio, HOY)
    acme = numero(listado, "Acme")
    getonboard.leer(raiz, [acme], HOY)

    resultado = getonboard.registrar(raiz, [juicio(acme)], traer=sitio, hoy=HOY)

    assert resultado["no_registradas"] == [{"n": acme, "cargo": "Jefe de Datos", "motivo": motivo}]
    assert oportunidades.listar(raiz) == []


@pytest.mark.parametrize(
    "sitio",
    [
        Portal({"data": []}),
        lambda url: json.dumps({"otra": "forma"}),
        lambda url: "<html>bloqueado</html>",
    ],
)
def test_si_el_portal_cambia_se_corta_sin_dar_nada_por_revisado(raiz, sitio):
    with pytest.raises(descubrimiento.DescubrimientoError):
        getonboard.listar(raiz, sitio, HOY)

    assert consultas(raiz) == []


def test_un_listado_de_otro_dia_no_sirve(raiz):
    getonboard.listar(raiz, portal(), HOY)

    with pytest.raises(descubrimiento.DescubrimientoError, match="listado de hoy"):
        getonboard.leer(raiz, [1], HOY + timedelta(days=1))


def test_leer_y_registrar_por_cli(raiz):
    hoy = date.today()
    getonboard.listar(raiz, Portal({"data": [aviso("jefe-datos-acme", hoy)]}), hoy)

    leido = _cli(raiz, "getonboard", "leer", "1")
    registrado = _cli(
        raiz, "getonboard", "registrar", entrada=json.dumps({"descartadas": [{"n": 1, "motivo": "mal fit"}]})
    )

    assert leido.returncode == 0 and "SQL avanzado" in leido.stdout, leido.stderr
    assert json.loads(registrado.stdout)["vistas"] == 1, registrado.stderr
