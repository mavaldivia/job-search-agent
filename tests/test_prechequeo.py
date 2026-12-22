import io
import json
from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from agente0 import autonomia, fuentes, oportunidades, postulaciones, ranking
from agente0.__main__ import main
from agente0.configuracion import editar
from agente0.datos import ENV_VAR, crear_estructura
from agente0.prechequeo import Lote, revisar
from tests.test_autonomia import JUICIOS
from tests.test_carriles import CORPORATIVO, FUENTES, enviar, vacante

A = "https://portal-a.example.com/"
B = "https://portal-b.example.com/"
RENTA = dict(rol="Operaciones", seniority="Lead", mercado="Chile", presencialidad="remota", evidencia="Aviso")
WEB = dict(
    fecha=date.today().isoformat(),
    vigencia="vigente",
    sesion="activa",
    destino="directo",
    preguntas="resueltas",
    evidencia="Botón y formulario visibles",
)


@pytest.fixture
def raiz(tmp_path):
    crear_estructura(tmp_path)
    fuentes.guardar(tmp_path, FUENTES)
    editar(tmp_path, {"autonomia": 100, "mercado": {"renta_estandar": 2_000_000}}, confirmacion="prueba")
    return tmp_path


def lote(*ids, **web):
    return Lote(vacantes={i: {"renta": RENTA, "web": {**WEB, **web}} for i in ids})


def contenido(raiz):
    return {p: p.read_bytes() for p in raiz.rglob("*") if p.is_file()}


def test_tres_pasadas_del_cli_no_escriben_y_no_cuentan_comprobaciones_faltantes(raiz, monkeypatch, capsys):
    i = vacante(raiz, 1, A + "1")
    ranking.generar(raiz)
    antes = contenido(raiz)
    monkeypatch.setenv(ENV_VAR, str(raiz))
    for opciones, datos, falta in [
        ([], {}, "renta"),
        (["--rentas"], {"vacantes": {i: {"renta": RENTA}}}, "web"),
        (["--observaciones"], lote(i).model_dump(mode="json"), None),
    ]:
        monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(datos)))
        assert main(["carriles", "prechequeo", *opciones]) == 0
        informe = json.loads(capsys.readouterr().out)
        [fila] = informe["por_portal"]["Portal A"]
        assert fila.get("falta") == falta
        assert informe["listas"] == int(falta is None)
        assert informe["lanzamientos_evitados"] == 0
    assert fila["sugerida"] == 2_000_000
    assert contenido(raiz) == antes


def test_agrupa_por_portal_y_solo_considera_las_candidatas_reales(raiz):
    a, b, c, d, e = [vacante(raiz, n, url + str(n), 95 - n) for n, url in enumerate([A, B, A, B, A], 1)]
    ranking.generar(raiz)
    editar(raiz, {"compuerta": {"limites_diarios": {"bajo": 2}}})
    datos = lote(a, b, c, d, e)
    datos.vacantes[c].web.vigencia = "cerrada"
    datos.pausas["Portal B"] = "login"
    antes = contenido(raiz)
    informe = revisar(raiz, datos)
    assert [f.estado for f in informe.por_portal["Portal A"]] == ["lista", "descartada", "bloqueada"]
    assert [f.motivos for f in informe.por_portal["Portal B"]] == [["login"], ["login"]]
    assert (informe.candidatas, informe.listas, informe.incompletas, informe.lanzamientos_evitados) == (4, 1, 0, 3)
    assert contenido(raiz) == antes
    assert revisar(raiz, lote(b, d)).listas == 2


@pytest.mark.parametrize(
    "web,estado",
    [
        ({"fecha": date.today() - timedelta(days=1)}, "bloqueada"),
        ({"vigencia": "sin_verificar"}, "bloqueada"),
        ({"vigencia": "ya_postulada"}, "bloqueada"),
        ({"sesion": "sin_verificar"}, "bloqueada"),
        ({"sesion": "no_requerida", "preguntas": "sin_visibles", "destino": "externo_verificado"}, "lista"),
        ({"sesion": "captcha"}, "pendiente_usuario"),
        ({"sesion": "2fa"}, "pendiente_usuario"),
        ({"destino": "sin_verificar"}, "bloqueada"),
        ({"destino": "inaccesible"}, "bloqueada"),
        ({"preguntas": "sin_verificar"}, "bloqueada"),
        ({"preguntas": "falta_respuesta"}, "pendiente_usuario"),
        ({"intervenciones": ["terminos", "documento", "privacidad"]}, "pendiente_usuario"),
    ],
)
def test_nunca_se_asume_que_una_lectura_incompleta_basta(raiz, web, estado):
    i = vacante(raiz, 1, A + "1")
    ranking.generar(raiz)
    [fila] = revisar(raiz, lote(i, **web)).por_portal["Portal A"]
    assert fila.estado == estado and fila.motivos
    assert oportunidades.cargar(raiz, i).estado == "POTENCIAL"


def test_rige_el_nivel_efectivo_por_portal(raiz):
    a, b = vacante(raiz, 1, A + "1"), vacante(raiz, 2, B + "2")
    ranking.generar(raiz)
    informe = revisar(raiz, lote(a, b, intervenciones=["renta", "reemplazo_cv"]))
    assert informe.por_portal["Portal A"][0].estado == "lista"
    assert informe.por_portal["Portal B"][0].motivos == ["renta", "reemplazo_cv"]


def test_filtro_actual_y_cuadre_de_renta_sin_aplicar_ni_navegar(raiz):
    a, b, c, d = [vacante(raiz, n, A + str(n), 95 - n) for n in range(1, 5)]
    ranking.generar(raiz)
    editar(raiz, {"priorizacion": {"renta_minima": 1_000_000, "empresas_excluidas": ["Empresa 3"]}})
    oportunidades.observar_renta(raiz, a, unidad="CLP líquido mensual", avisa_desde=900_000, evidencia="aviso")
    o = oportunidades.cargar(raiz, b)
    oportunidades.registrar(raiz, o.empresa, o.cargo, o.url, o.vigencia.model_dump(), renta_publicada=950_000)
    antes = contenido(raiz)
    datos = Lote(vacantes={a: {"renta": RENTA}, d: {"renta": {**RENTA, "mercado": "Perú"}}})
    informe = revisar(raiz, datos)
    assert [f.estado for f in informe.por_portal["Portal A"]] == ["descartada", "descartada", "bloqueada", "bloqueada"]
    assert informe.lanzamientos_evitados == 4
    assert contenido(raiz) == antes


def test_una_url_identica_bloquea_y_un_par_similar_se_puede_aclarar(raiz):
    a = vacante(raiz, 1, A + "1", 95)
    b = vacante(raiz, 2, A + "1?utm_source=otra", 92)
    c = vacante(raiz, 1, B + "3", 88)
    ranking.generar(raiz)
    datos = lote(a, b, c)
    informe = revisar(raiz, datos)
    assert informe.por_portal["Portal A"][1].estado == "bloqueada"
    assert informe.por_portal["Portal B"][0].estado == "pendiente_usuario"
    datos.vacantes[c].diferencia = "Otra ciudad y código de requisición"
    assert revisar(raiz, datos).listas == 2


def test_tope_reservado_entre_portales_y_preparada_una_sola_vez(raiz):
    a = vacante(raiz, 1, A + "1", 95, "Acme")
    b = vacante(raiz, 2, B + "2", 90, "Acme")
    c = vacante(raiz, 3, A + "3", 85, "Acme")
    ranking.generar(raiz)
    postulaciones.crear(raiz, "Acme", "Cargo 1", A + "1")
    informe = revisar(raiz, lote(a, b, c))
    assert informe.listas == informe.candidatas == 1
    assert informe.por_portal["Portal B"][0].id == b
    assert {f.id for f in informe.por_portal["Portal A"] if f.estado == "bloqueada"} == {a, c}
    assert not informe.sin_carril and informe.lanzamientos_evitados == 0


def test_un_intento_bloquea_el_reenvio_y_la_pausa_afecta_solo_su_portal(raiz):
    a, b, c = vacante(raiz, 1, A + "1"), vacante(raiz, 2, A + "2"), vacante(raiz, 3, B + "3")
    ranking.generar(raiz)
    postulaciones.crear(raiz, "Empresa 1", "Cargo 1", A + "1")
    enviar(raiz, raiz, a, "Portal A")
    informe = revisar(raiz, lote(a, b, c))
    assert informe.sin_carril[0].id == a and "ENVIO_INTENTADO" in informe.sin_carril[0].motivos[0]
    assert "pausa" in informe.por_portal["Portal A"][0].motivos[0]
    assert informe.por_portal["Portal B"][0].estado == "lista"


def test_una_fuente_inactiva_no_se_cuela_por_el_carril_corporativo(raiz):
    i = vacante(raiz, 1, A + "1")
    ranking.generar(raiz)
    fuentes.guardar(raiz, [{**FUENTES[0], "activa": False}, CORPORATIVO])
    assert revisar(raiz, lote(i)).sin_carril[0].estado == "bloqueada"


def test_no_autoriza_el_envio_si_cambia_la_compuerta(raiz):
    i = vacante(raiz, 1, A + "1")
    ranking.generar(raiz)
    assert revisar(raiz, lote(i)).listas == 1
    editar(raiz, {"priorizacion": {"empresas_excluidas": ["Empresa 1"]}})
    solicitud = autonomia.SolicitudEnvio(portal="Portal A", cv=raiz / "cv.pdf", juicios=JUICIOS)
    with pytest.raises(autonomia.AutonomiaError, match="empresa_no_excluida"):
        autonomia.preparar_envio(raiz, i, solicitud)


def test_rechaza_escritura_datos_ajenos_y_destinos_no_verificados(raiz):
    i = vacante(raiz, 1, A + "1")
    ranking.generar(raiz)
    with pytest.raises(ValidationError):
        Lote(vacantes={i: {"renta": {**RENTA, "aplicar": True}}})
    with pytest.raises(ValidationError):
        lote(i, destino="externo")
    with pytest.raises(ValueError, match="fuera del plan"):
        revisar(raiz, lote("id-ajeno"))


def test_login_en_el_origen_pausa_el_carril_pero_el_de_un_destino_solo_su_vacante(raiz):
    a, b = vacante(raiz, 1, A + "1"), vacante(raiz, 2, A + "2")
    ranking.generar(raiz)
    datos = lote(a, b)
    datos.vacantes[a].web.sesion = "login"
    assert revisar(raiz, datos).listas == 0
    datos.vacantes[a].web.destino = "externo_verificado"
    assert revisar(raiz, datos).listas == 1
