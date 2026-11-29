import json
import re
import urllib.parse
from datetime import date, datetime, timedelta

import pytest

from agente0 import busquedas, chiletrabajos, descubrimiento, oportunidades
from agente0.datos import crear_estructura
from agente0.fuentes import guardar
from agente0.ids import normalizar
from tests.test_cli_busqueda import _cli
from tests.test_oportunidades import criterios, filtros

FUENTE = {"nombre": "Chiletrabajos", "tipo": "generalista", "pais": "Chile", "metodo": "web", "riesgo": "bajo"}
HOY = date(2026, 11, 20)


def aviso(numero: int, publicada: date, cargo: str = "Jefe de Datos", empresa: str = "Acme") -> dict:
    return {"numero": numero, "publicada": publicada, "cargo": cargo, "empresa": empresa}


def enlace(a: dict) -> str:
    return f"{chiletrabajos.SITIO}/trabajo/{normalizar(a['cargo'])}-{a['numero']}"


def _resultado(a: dict) -> str:
    mes = chiletrabajos.MESES[a["publicada"].month - 1].capitalize()
    return f"""<div class="job-item destacado">
<h2 class="title overflow-hidden"> <a href="{enlace(a)}" class="font-weight-bold">{a["cargo"][:12]}&#8230;</a> </h2>
<h3 class="meta"> {a["empresa"]},
<a href="{chiletrabajos.SITIO}/ciudad/santiago.html">Santiago</a> </h3>
<h3 class="meta"><i class="far fa-calendar"></i> {a["publicada"].day} de  {mes} de {a["publicada"].year}</h3>
</div>"""


def ficha(a: dict, vence: date = HOY + timedelta(days=60), sueldo: int = 0, extra: str = "", boton: bool = True) -> str:
    datos = {
        "@type": "JobPosting",
        "title": a["cargo"],
        "hiringOrganization": {"name": a["empresa"]},
        "baseSalary": {"value": {"Value": sueldo}},
        "employmentType": "FULL_TIME",
        "description": "Cinco a&ntilde;os liderando equipos.\r\n\r\nSQL avanzado.",
        "validThrough": f"{vence}T10:00:00",
    }
    postular = f"{chiletrabajos.SITIO}/trabajo/postular/{a['numero']}"
    return (
        f'<a href="{postular}" class="copy-link">{a["numero"]}</a>{extra}'
        + (f'<a href="{postular}" class="btn btn-lg btn-primary">Postular</a>' if boton else "")
        + f'<script type="application/ld+json">{json.dumps(datos)}</script>'
    )


class Portal:
    """Responde como la búsqueda y las fichas del sitio, con avisos inventados."""

    def __init__(self, terminos: dict[str, list[dict]], fichas: dict[int, str] | None = None, por_pagina: int = 2):
        self.terminos, self.fichas, self.por_pagina = terminos, fichas or {}, por_pagina
        self.pedidas = []

    def __call__(self, url: str) -> str:
        self.pedidas.append(url)
        ficha_de = re.search(r"/trabajo/[a-z0-9-]*?-(\d+)$", url)
        if ficha_de:
            numero = int(ficha_de[1])
            todos = {a["numero"]: a for lista in self.terminos.values() for a in lista}
            return self.fichas.get(numero) or ficha(todos[numero])
        partes = urllib.parse.urlsplit(url)
        termino = urllib.parse.parse_qs(partes.query)["2"][0]
        salto = int(partes.path.rsplit("/", 1)[-1]) if partes.path[-1].isdigit() else 0
        avisos = self.terminos.get(termino, [])
        pagina = avisos[salto // chiletrabajos.POR_PAGINA * self.por_pagina :][: self.por_pagina]
        siguiente = salto // chiletrabajos.POR_PAGINA * self.por_pagina + self.por_pagina < len(avisos)
        paginador = f'<a href="/encuentra-un-empleo/{salto + chiletrabajos.POR_PAGINA}?x">+</a>' if siguiente else ""
        # Sin resultados el sitio muestra destacados ajenos fuera del bloque de resultados.
        ajenos = "" if pagina else _resultado(aviso(999, HOY, "Copero", "Ajena"))
        cuerpo = "".join(map(_resultado, pagina))
        return f"<!-- AQUI VA LOOP -->{cuerpo}<!-- END -->{paginador}{ajenos}"


def portal(**fichas) -> Portal:
    jefe = aviso(101, HOY - timedelta(days=2), "Jefe de Datos y Analítica", "Acme")
    return Portal(
        {
            "datos": [
                aviso(104, HOY - timedelta(days=1), "Digitador", "Gamma"),
                jefe,
                aviso(103, HOY - timedelta(days=3), "Líder de BI", "Beta"),
                aviso(102, HOY - timedelta(days=60), "Antiguo", "Delta"),
            ],
            "jefe de datos": [jefe],
            "forecasting": [],
        },
        {int(k[1:]): v for k, v in fichas.items()},
    )


@pytest.fixture
def raiz(tmp_path):
    crear_estructura(tmp_path)
    guardar(tmp_path, [FUENTE])
    busquedas.guardar_terminos(tmp_path, ["datos", "jefe de datos", "forecasting"])
    return tmp_path


def numero(listado: str, empresa: str) -> int:
    return int(next(linea for linea in listado.splitlines() if f"| {empresa} |" in linea).split(" |")[0])


def juicio(n: int, **extra) -> dict:
    return {"n": n, "criterios": criterios(80, 60), "filtros": filtros(), "brecha_principal": "ninguna", **extra}


def consultas(raiz) -> dict:
    lineas = (raiz / busquedas.ARCHIVO).read_text(encoding="utf-8").splitlines()
    return {r["consulta"]: r for r in map(json.loads, lineas) if r["tipo"] == "CONSULTA"}


def test_listar_une_los_terminos_sin_destacados_ajenos_ni_conocidos(raiz):
    oportunidades.registrar(
        raiz,
        "Beta",
        "Líder de BI",
        f"{chiletrabajos.SITIO}/trabajo/lider-de-bi-103",
        {"verificada_el": HOY, "fuente": "aviso", "evidencia": "abierto"},
    )

    listado = chiletrabajos.listar(raiz, portal(), HOY)

    assert "3 avisos distintos" in listado and "1 ya conocidos; 2 por revisar" in listado
    assert "Ajena" not in listado and "Delta" not in listado and "| Beta |" not in listado
    # El aviso que traen dos términos sale una vez, bajo el más específico.
    assert listado.index("## jefe de datos") < listado.index("## datos") and listado.count("| Acme |") == 1
    # El listado recorta el cargo: sale completo desde el enlace.
    assert f"{numero(listado, 'Acme')} | 11-18 | Santiago | Acme | jefe de datos y analitica" in listado


def test_un_destacado_antiguo_no_corta_la_paginacion(raiz):
    antiguos = [aviso(n, HOY - timedelta(days=50), "Antiguo", f"Vieja{n}") for n in (1, 2)]
    sitio = Portal({"datos": [*antiguos, aviso(3, HOY - timedelta(days=1), "Jefe", "Nueva")]})

    listado = chiletrabajos.listar(raiz, sitio, HOY)

    assert "| Nueva |" in listado and "1 avisos distintos" in listado


def test_no_pagina_mas_alla_del_tramo_pendiente(raiz):
    antiguos = [aviso(n, HOY - timedelta(days=50), "Antiguo", f"Vieja{n}") for n in range(2, 12)]
    sitio = Portal({"datos": [aviso(1, HOY, "Jefe", "Nueva"), *antiguos]})

    chiletrabajos.listar(raiz, sitio, HOY)

    # La primera mezcla fechas; con dos enteras antiguas se corta aunque queden más.
    assert sum("=datos&" in url for url in sitio.pedidas) == 3


def test_al_llegar_al_tope_de_paginas_queda_registrado_el_corte(raiz, monkeypatch):
    monkeypatch.setattr(chiletrabajos, "TOPE_PAGINAS", 1)
    sitio = Portal({"datos": [aviso(n, HOY - timedelta(days=n), "Jefe", f"E{n}") for n in range(1, 6)]})

    listado = chiletrabajos.listar(raiz, sitio, HOY)
    chiletrabajos.registrar(raiz, traer=sitio, hoy=HOY)

    assert "Cortado: «datos», tope de 1 páginas." in listado
    datos = consultas(raiz)["datos"]
    assert (datos["cubre_desde"], datos["motivo_corte"]) == (str(HOY - timedelta(days=2)), "tope de 1 páginas")


def test_leer_trae_el_texto_completo_y_los_nombres_sin_recortar(raiz):
    listado = chiletrabajos.listar(raiz, portal(), HOY)
    acme, gamma = numero(listado, "Acme"), numero(listado, "Gamma")
    sitio = portal(n101=ficha(aviso(101, HOY, "Jefe de Datos y Analítica"), sueldo=3000000), n104="<html></html>")

    texto = chiletrabajos.leer(raiz, [acme, gamma], sitio, HOY)

    assert "Jefe de Datos y Analítica · Acme · Santiago · full time · sueldo publicado CLP 3000000 mensual" in texto
    assert "Cinco años liderando equipos.\nSQL avanzado." in texto
    assert "No se pudo leer" in texto
    with pytest.raises(descubrimiento.DescubrimientoError, match="sin haberlo leído"):
        chiletrabajos.registrar(raiz, [juicio(gamma)], traer=sitio, hoy=HOY)


def test_registrar_guarda_la_oportunidad_las_vistas_y_una_consulta_por_termino(raiz):
    sitio = portal()
    listado = chiletrabajos.listar(raiz, sitio, HOY)
    acme, gamma = numero(listado, "Acme"), numero(listado, "Gamma")
    chiletrabajos.leer(raiz, [acme], sitio, HOY)

    resultado = chiletrabajos.registrar(
        raiz,
        [juicio(acme, renta_publicada=3000000)],
        [{"n": gamma, "motivo": "mal fit"}],
        traer=sitio,
        hoy=HOY,
    )

    [o] = oportunidades.listar(raiz)
    assert o.id == resultado["registradas"][0]["id"] and o.cargo == "Jefe de Datos y Analítica"
    assert (o.publicada, o.cierra_el, o.renta_publicada) == (HOY - timedelta(days=2), HOY + timedelta(days=60), 3000000)
    assert "SQL avanzado." in (raiz / "oportunidades" / o.id / "publicacion.txt").read_text(encoding="utf-8")
    # La descartada sin leer queda con el nombre oficial, no con el recorte del listado.
    assert [(v.empresa, v.cargo) for v in busquedas.vistas(raiz)] == [("Gamma", "Digitador")]
    resumen = {t: (c["vistas"], c["lecturas"], c["nuevas"], c["cubre_desde"]) for t, c in consultas(raiz).items()}
    assert resumen == {
        "datos": (3, 0, 1, "2026-10-21"),
        "jefe de datos": (1, 1, 1, "2026-10-21"),
        "forecasting": (0, 0, 0, "2026-10-21"),
    }


@pytest.mark.parametrize(
    "cambios, motivo",
    [
        ({"extra": "Este anuncio ha expirado o ha sido desactivado por el empleador."}, "cerrada"),
        ({"vence": HOY - timedelta(days=1)}, "cerrada"),
        ({"boton": False}, "sin_verificar"),
    ],
)
def test_un_aviso_sin_vigencia_verificada_no_se_registra(raiz, cambios, motivo):
    sitio = portal()
    acme = numero(chiletrabajos.listar(raiz, sitio, HOY), "Acme")
    chiletrabajos.leer(raiz, [acme], sitio, HOY)
    despues = portal(n101=ficha(aviso(101, HOY), **cambios))

    resultado = chiletrabajos.registrar(raiz, [juicio(acme)], traer=despues, hoy=HOY)

    assert [x["motivo"] for x in resultado["no_registradas"]] == [motivo]
    assert oportunidades.listar(raiz) == []


def test_cada_termino_sigue_desde_lo_que_ya_tenia_cubierto(raiz):
    antes = datetime(HOY.year, HOY.month, HOY.day - 2, 12).astimezone()
    busquedas.registrar_consulta(
        raiz,
        "Chiletrabajos",
        "datos",
        ahora=antes,
        paginas=1,
        lecturas=0,
        vistas=0,
        nuevas=0,
        cubre_desde=HOY - timedelta(days=30),
    )

    listado = chiletrabajos.listar(raiz, portal(), HOY)

    # «datos» ya cubrió hasta hace tres días; los otros términos revisan la ventana completa.
    assert "| Gamma |" in listado and "| Beta |" not in listado and "| Acme |" in listado


@pytest.mark.parametrize(
    "sitio", [lambda url: "<html>bloqueado</html>", Portal({}), lambda url: "<!-- AQUI VA LOOP --><!-- END -->"]
)
def test_si_el_sitio_cambia_se_corta_sin_dar_nada_por_revisado(raiz, sitio):
    with pytest.raises(descubrimiento.DescubrimientoError):
        chiletrabajos.listar(raiz, sitio, HOY)

    assert not (raiz / busquedas.ARCHIVO).exists()


def test_sin_terminos_no_parte(tmp_path):
    crear_estructura(tmp_path)
    guardar(tmp_path, [FUENTE])

    with pytest.raises(descubrimiento.DescubrimientoError, match="terminos-guardar"):
        chiletrabajos.listar(tmp_path, portal(), HOY)


def test_terminos_y_registro_por_cli(raiz):
    guardados = _cli(raiz, "busqueda", "terminos-guardar", entrada=json.dumps(["Analítica", "analitica", " datos "]))

    assert json.loads(guardados.stdout) == ["Analítica", "datos"], guardados.stderr
    assert json.loads(_cli(raiz, "busqueda", "terminos").stdout) == ["Analítica", "datos"]
    sin_listado = _cli(raiz, "chiletrabajos", "leer", "1")
    assert sin_listado.returncode == 1 and "chiletrabajos listar" in sin_listado.stderr
