"""Recorridos de solo lectura en páginas ficticias, servidas en memoria."""

import json
import sys
import subprocess

import pytest

from agente0.navegador import Lectura, script


@pytest.fixture(scope="module")
def motor():
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        from pathlib import Path

        if not Path(p.chromium.executable_path).exists():
            pytest.skip("Chromium de Playwright no instalado")
        browser = p.chromium.launch(headless=True)
        yield browser
        browser.close()


@pytest.fixture
def pagina(motor):
    context = motor.new_context()
    page = context.new_page()
    yield page
    context.close()


def abrir(page, host, ruta, html):
    # La interceptación entrega todo localmente y bloquea cualquier otra carga.
    page.unroute_all()
    page.route(
        "**/*",
        lambda r: (
            r.fulfill(content_type="text/html; charset=utf-8", body=html)
            if r.request.url == f"https://{host}{ruta}" else r.abort()
        ),
    )
    page.goto(f"https://{host}{ruta}")


def leer(page, modo, ambito="main", **datos):
    from urllib.parse import urlsplit

    u = urlsplit(page.url)
    consulta = Lectura(host=u.hostname, ruta=u.path, ambito=ambito, **datos)
    return json.loads(page.evaluate(script(modo, consulta)))


@pytest.mark.parametrize("host,ruta,html", [
    ("www.laborum.cl", "/empleos", """<main>
        <a href='/empleos/control-de-calidad-123.html'>Hace 2 días<br>Control de calidad<br>Empresa ficticia</a>
        <a href='/empleos/otra-vacante-456.html'>Hoy<br>Otra vacante<br>Otra empresa</a></main>"""),
    ("www.trabajando.cl", "/trabajo-empleo/calidad", """<main>
        <article>Hace 2 días <a href='/trabajo-empleo/calidad/trabajo/123-control'>Control de calidad</a> Empresa ficticia</article>
        <article>Hoy <a href='/trabajo/456-otra-vacante'>Otra vacante de planificación</a> Otra empresa ficticia</article></main>"""),
])
def test_listados_de_laborum_y_trabajando_solo_lectura(pagina, host, ruta, html):
    abrir(pagina, host, ruta, html)
    antes = pagina.content()
    resultado = leer(pagina, "listado")
    assert resultado["estado"] == "lectura"
    assert resultado["total"] == 2
    assert [fila[0] for fila in resultado["avisos"]] == ["123", "456"]
    assert pagina.content() == antes


def test_listado_no_confunde_enlaces_de_la_misma_tarjeta(pagina):
    abrir(pagina, "www.trabajando.cl", "/trabajo-empleo/calidad", """<main>
        <article>Hace 2 días <a href='/trabajo/123-calidad'>Control de calidad</a>
        <a href='/trabajo/123-calidad'>Ver detalles</a> Empresa ficticia</article></main>""")
    assert leer(pagina, "listado")["estado"] == "revisar"


def test_formulario_chiletrabajos_y_validacion_lote(pagina):
    abrir(
        pagina,
        "www.chiletrabajos.cl",
        "/trabajo/postular/123",
        """
    <main><h1>Control de calidad</h1><form>
    <label for="q1">Pregunta</label><textarea id="q1" name="q1" maxlength="255" required>Texto aprobado.</textarea>
    <input type=hidden name=q1_label value="¿Experiencia en operaciones?">
    <label for="renta">Renta</label><input id=renta type=number value=1234 required>
    <fieldset><legend>Disponibilidad</legend><label><input id=si type=radio name=disp checked>Sí</label>
    <label><input id=no type=radio name=disp>No</label></fieldset>
    <label for="cv">Currículum</label><input type=file id=cv name=att1 accept=".pdf">
    <label for="rut">RUT</label><input id=rut value="IDENTIDAD_FICTICIA">
    <input type=password value="SECRETO_FICTICIO">
    <textarea hidden name=duplicado>OCULTO_FICTICIO</textarea>
    <button type=submit>Postular</button></form></main>
    """,
    )
    antes = pagina.content()
    inventario = leer(pagina, "formulario", "main form")
    assert inventario["total"] == 7
    assert inventario["ocultos"] == 1
    assert inventario["campos"][0][3] == "¿Experiencia en operaciones?"
    assert inventario["campos"][0][-1]["max"] == 255
    assert inventario["campos"][2][3] == "Disponibilidad / Sí"
    assert inventario["campos"][4][-1]["accept"] == ".pdf"
    for secreto in ("IDENTIDAD_FICTICIA", "SECRETO_FICTICIO", "OCULTO_FICTICIO", "Texto aprobado."):
        assert secreto not in json.dumps(inventario)
    campos = [
        dict(selector="#q1", etiqueta="¿Experiencia en operaciones?", valor="Texto aprobado."),
        dict(selector="#renta", etiqueta="Renta", valor="1234"),
        dict(selector="#si", etiqueta="Disponibilidad / Sí", valor=True, tipo="marcado"),
        dict(selector="#rut", etiqueta="RUT", valor="IDENTIDAD_FICTICIA"),
        dict(selector="#cv", etiqueta="Currículum", valor="ejemplo.pdf", tipo="archivo"),
    ]
    lote = leer(pagina, "verificar", "main form", campos=campos)
    assert lote["resultados"] == ["coincide", "coincide", "coincide", "campo distinto o requiere revision", "distinto"]
    assert pagina.content() == antes
    pagina.locator("#cv").set_input_files({"name": "ejemplo.pdf", "mimeType": "application/pdf", "buffer": b"ejemplo"})
    assert leer(pagina, "verificar", "main form", campos=campos[-1:])["estado"] == "coinciden"
    pagina.locator("#q1").fill("Texto modificado")
    assert leer(pagina, "verificar", "main form", campos=campos[:1])["resultados"] == ["distinto"]


def test_modal_unico_y_cambio_de_paso(pagina):
    abrir(
        pagina,
        "www.linkedin.com",
        "/jobs/view/123",
        """
    <main><h1>Vacante ficticia</h1><dialog open><h2>Contacto</h2>
    <label>Ciudad<input id=ciudad value=Centro></label>
    <select aria-label="País"><option>Chile</option><option>Otro</option></select>
    <button>Siguiente</button></dialog><dialog><input id=ciudad value=Otra></dialog></main>
    """,
    )
    consulta = Lectura(
        host="www.linkedin.com",
        ruta="/jobs/view/123",
        ambito="dialog",
        ancla=dict(selector="dialog[open] h2", texto="Contacto"),
        campos=[dict(selector="#ciudad", etiqueta="Ciudad", valor="Centro")],
    )
    js = script("verificar", consulta)
    assert json.loads(pagina.evaluate(js))["estado"] == "coinciden"
    pagina.locator("h2").evaluate("(e)=>e.textContent='Currículum'")
    assert json.loads(pagina.evaluate(js))["motivo"] == "cambio de vacante o paso"
    abrir(pagina, "www.linkedin.com", "/jobs/view/124", "<main>Otra oferta</main>")
    assert json.loads(pagina.evaluate(js))["motivo"] == "cambio de pagina"


def test_vacante_seleccionada_y_control_deshabilitado(pagina):
    abrir(
        pagina,
        "www.linkedin.com",
        "/jobs/search-results/?currentJobId=123",
        '<main><div aria-disabled="true"><label>Ciudad<input id=ciudad value=Centro></label></div></main>',
    )
    campos = [dict(selector="#ciudad", etiqueta="Ciudad", valor="Centro")]
    assert leer(pagina, "verificar", campos=campos)["motivo"] == "falta identificar la vacante seleccionada"
    datos = dict(campos=campos, parametros={"currentJobId": "123"})
    assert leer(pagina, "verificar", **datos)["resultados"] == ["revisar validez"]
    pagina.locator("div").evaluate("(e)=>e.removeAttribute('aria-disabled')")
    assert leer(pagina, "verificar", **datos)["estado"] == "coinciden"
    pagina.evaluate("history.replaceState(null, '', '?currentJobId=124')")
    assert leer(pagina, "verificar", **datos)["motivo"] == "cambio de parametros de pagina"
    pagina.evaluate("history.replaceState(null, '', '?currentJobId=123&currentJobId=124')")
    assert leer(pagina, "verificar", **datos)["motivo"] == "cambio de parametros de pagina"


@pytest.mark.parametrize(
    "host,ruta,texto,estado",
    [
        ("www.laborum.cl", "/empleos/aviso-123.html", "¡Postulación exitosa!", "mensaje_visible"),
        ("www.trabajando.cl", "/trabajo/123", "¡Has postulado al empleo!", "mensaje_visible"),
        ("www.chiletrabajos.cl", "/trabajo/postular/123", "Postulacion exitosa", "mensaje_visible"),
        ("www.linkedin.com", "/jobs/view/123", "Solicitud enviada", "mensaje_visible"),
        ("candidato.cl.computrabajo.com", "/candidate/postapply", "Te postulaste correctamente", "mensaje_visible"),
        ("candidato.cl.computrabajo.com", "/candidate/home", "Te postulaste correctamente", "revisar"),
        ("ejemplo.buk.cl", "/form/show_attempt", "Éxito — Respuesta Enviada!", "mensaje_visible"),
        (
            "ejemplo.buk.cl",
            "/form/show_attempt",
            "Advertencia: Tus respuestas fueron enviadas. Revisa tu correo electrónico para validar tu identidad y completar tu postulación",
            "revisar",
        ),
        ("www.linkedin.com", "/jobs/view/123", "Vista previa: no se ha enviado", "revisar"),
        ("www.laborum.cl.ejemplo.test", "/empleos/123.html", "¡Postulación exitosa!", "revisar"),
    ],
)
def test_confirmacion_solo_mensaje_visible(pagina, host, ruta, texto, estado):
    abrir(pagina, host, ruta, f"<main><p>{texto}</p><p hidden>¡Postulación exitosa!</p></main>")
    assert leer(pagina, "confirmacion")["estado"] == estado


def test_confirmacion_oculta_o_ambigua(pagina):
    abrir(
        pagina,
        "www.laborum.cl",
        "/empleos/123.html",
        "<main><p style='display:none'>¡Postulación exitosa!</p><p>Postularme</p></main>",
    )
    assert leer(pagina, "confirmacion")["estado"] == "revisar"
    abrir(
        pagina,
        "www.laborum.cl",
        "/empleos/123.html",
        "<main><dialog open>¡Postulación exitosa!</dialog><dialog open>Otra</dialog></main>",
    )
    assert leer(pagina, "confirmacion", "dialog")["motivo"] == "ambito ausente o ambiguo"


def test_listado_linkedin_paginacion_preserva_texto(pagina):
    abrir(
        pagina,
        "www.linkedin.com",
        "/jobs/search-results/",
        """
    <main><ul><li componentkey="job-card-component-ref-123">Jefe de operaciones | Empresa de ejemplo</li>
    <li hidden componentkey="job-card-component-ref-124">Oculta</li>
    <li componentkey="job-card-component-ref-125">Gerente de calidad | Otra empresa</li></ul></main>
    """,
    )
    assert leer(pagina, "listado", cantidad=1) == dict(
        estado="lectura", total=2, desde=0, avisos=[["123", "Jefe de operaciones | Empresa de ejemplo"]],
        ids_pagina=["123", "125"],
    )
    segundo = leer(pagina, "listado", desde=1)
    assert segundo["avisos"][0][0] == "125"
    assert segundo["ids_pagina"] == ["123", "125"]
    assert leer(pagina, "listado", desde=2)["estado"] == "revisar"
    pagina.locator("li").last.evaluate("(e)=>e.setAttribute('componentkey','job-card-component-ref-123')")
    assert leer(pagina, "listado")["motivo"] == "identificadores incompletos o repetidos"


def test_cli_genera_javascript_y_rechaza_parametros_invalidos():
    datos = dict(host="www.linkedin.com", ruta="/jobs/view/123", ambito="dialog")

    def cli(modo, entrada):
        return subprocess.run(
            [sys.executable, "-m", "agente0", "navegador", "script", modo],
            input=json.dumps(entrada),
            text=True,
            capture_output=True,
        )

    resultado = cli("formulario", datos)
    assert resultado.returncode == 0 and resultado.stdout.strip() == script("formulario", Lectura(**datos))
    assert cli("verificar", datos).returncode == 1
    assert cli("formulario", datos | {"ruta": "/jobs/view/123?secret=1"}).returncode == 1
