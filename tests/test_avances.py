import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest

from agente0 import avances, postulaciones
from tests.test_postulaciones import PORTAL, URL, _alistar, _cli, _envio, _solicitud


@pytest.fixture
def oportunidad(tmp_path):
    _alistar(tmp_path)
    id_ = json.loads(_cli(tmp_path, "oportunidad", "listar").stdout)[0]["id"]
    return tmp_path, id_


def _avance(raiz, id_):
    carpeta = raiz / "oportunidades" / id_ / "cv" / "2026-01-01"
    carpeta.mkdir(parents=True)
    cv = carpeta / "cv_ats.pdf"
    cv.write_bytes(b"%PDF-1.4")
    (carpeta / "auditoria.md").write_text("Auditoría ficticia", encoding="utf-8")
    (carpeta / "cv_id").write_text("1\n", encoding="utf-8")
    return avances.Avance(
        portal=PORTAL,
        paso_verificado="Formulario, paso 2 de 3",
        cv=cv,
        respuestas=[postulaciones.RespuestaEnviada(pregunta="Ubicación", texto="Centro")],
        pendientes=["Revisar la vista previa"],
    )


def _reanudar(raiz, id_):
    respuesta = _cli(raiz, "postulacion", "reanudar", id_)
    assert respuesta.returncode == 0, respuesta.stderr
    return avances.Reanudacion.model_validate_json(respuesta.stdout)


def test_recupera_trabajo_antes_de_crear_y_detecta_archivos_cambiados(oportunidad):
    raiz, id_ = oportunidad
    assert _reanudar(raiz, id_).accion == "preparar"
    avance = _avance(raiz, id_)
    salida = _cli(raiz, "postulacion", "guardar-avance", id_, entrada=avance.model_dump_json())
    assert salida.returncode == 0, salida.stderr
    # Cada llamada CLI parte en un proceso distinto, como al retomar una sesión.
    recuperado = _reanudar(raiz, id_)
    assert recuperado.accion == "revalidar" and recuperado.cv_coincide
    assert recuperado.registro.avance == avance
    assert recuperado.registro.version_cv.id == 1
    assert not (raiz / "postulaciones" / id_).exists()
    auditoria = avance.cv.parent / "auditoria.md"
    original = auditoria.read_bytes()
    auditoria.write_text("Auditoría modificada", encoding="utf-8")
    assert _reanudar(raiz, id_).cv_coincide is False
    auditoria.write_bytes(original)
    avance.cv.write_bytes(b"%PDF-1.4 modificado")
    assert _reanudar(raiz, id_).cv_coincide is False
    avance.cv.unlink()
    assert _reanudar(raiz, id_).cv_coincide is False


def test_interrupcion_antes_y_despues_del_clic_no_autoriza_reenvio(oportunidad):
    raiz, id_ = oportunidad
    avance = _avance(raiz, id_)
    avances.guardar(raiz, id_, avance)
    assert postulaciones.crear(raiz, "Acme", "Jefe", URL).id == id_
    assert _reanudar(raiz, id_).accion == "revalidar"
    solicitud = _solicitud(avance.cv)
    assert _cli(raiz, "postulacion", "intentar", id_, entrada=solicitud).returncode == 0

    # Corte después de congelar, antes de presionar: solo una verificación de no envío permite volver.
    assert _reanudar(raiz, id_).accion == "verificar_envio"
    assert _cli(raiz, "postulacion", "intentar", id_, entrada=solicitud).returncode != 0
    assert _cli(raiz, "postulacion", "guardar-avance", id_, entrada=avance.model_dump_json()).returncode != 0
    assert _cli(raiz, "postulacion", "fallido", id_, entrada='{"detalle":""}').returncode != 0
    assert _cli(raiz, "postulacion", "fallido", id_, entrada='{"detalle":"Vista previa aún sin enviar; historial comprobado"}').returncode == 0
    assert _reanudar(raiz, id_).accion == "revalidar"

    # Corte después del segundo clic, antes de registrar la evidencia: confirmar el intento existente.
    bloqueado = _cli(raiz, "postulacion", "intentar", id_, entrada=solicitud)
    assert bloqueado.returncode != 0 and "pausa entre envíos" in bloqueado.stderr
    # Simula que transcurrió la pausa reglamentaria sin esperar dos minutos en la prueba.
    historial = raiz / "postulaciones" / id_ / "eventos.jsonl"
    eventos = [json.loads(linea) for linea in historial.read_text().splitlines()]
    for evento in eventos:
        evento["fecha"] = (datetime.fromisoformat(evento["fecha"]) - timedelta(minutes=3)).isoformat()
    historial.write_text("".join(json.dumps(evento) + "\n" for evento in eventos))
    assert _cli(raiz, "postulacion", "intentar", id_, entrada=solicitud).returncode == 0
    recuperado = _reanudar(raiz, id_)
    assert (recuperado.accion, recuperado.intento) == ("verificar_envio", 2)
    assert _cli(raiz, "postulacion", "intentar", id_, entrada=solicitud).returncode != 0
    evidencia = '{"tipo":"correo","detalle":"Acuse ficticio"}'
    assert _cli(raiz, "postulacion", "confirmar", id_, entrada=evidencia).returncode == 0
    assert _reanudar(raiz, id_).accion == "detener"
    assert _cli(raiz, "postulacion", "confirmar", id_, entrada=evidencia).returncode != 0
    assert len(postulaciones.intentos_de_envio(raiz)) == 2
    assert len((raiz / "postulaciones.csv").read_text().splitlines()) == 2


def test_envios_simultaneos_y_registro_interrumpido(oportunidad):
    raiz, id_ = oportunidad
    postulaciones.crear(raiz, "Acme", "Jefe", URL)
    envio = _envio(raiz)
    destino = raiz / "postulaciones" / id_ / "instantanea" / "001"
    destino.mkdir(parents=True)
    assert avances.reanudar(raiz, id_).accion == "revisar_registro"
    with pytest.raises(postulaciones.PostulacionError, match="instantánea sin transición"):
        postulaciones.intentar_envio(raiz, id_, envio)
    destino.rmdir()  # Simula la revisión local de la carpeta vacía del caso ficticio.

    def intentar():
        try:
            postulaciones.intentar_envio(raiz, id_, envio)
            return True
        except postulaciones.PostulacionError:
            return False

    with ThreadPoolExecutor(max_workers=2) as tareas:
        assert sum(tareas.map(lambda _: intentar(), range(2))) == 1
    assert avances.reanudar(raiz, id_).accion == "verificar_envio"
    assert len(postulaciones.intentos_de_envio(raiz)) == 1


def test_no_reutiliza_pdf_de_otra_oportunidad(oportunidad):
    raiz, id_ = oportunidad
    archivo = raiz / "otro.pdf"
    archivo.write_bytes(b"%PDF-1.4")
    avance = avances.Avance(portal=PORTAL, paso_verificado="CV", cv=archivo)
    with pytest.raises(ValueError, match="PDF adaptado para esta oportunidad"):
        avances.guardar(raiz, id_, avance)


def test_recupera_confirmacion_si_se_corta_dentro_del_cli(oportunidad, monkeypatch):
    raiz, id_ = oportunidad
    postulaciones.crear(raiz, "Acme", "Jefe", URL)
    postulaciones.intentar_envio(raiz, id_, _envio(raiz))
    evidencia = postulaciones.Evidencia(tipo="correo", detalle="Acuse ficticio")

    def corte(*args):
        raise OSError("Interrupción al guardar estado")

    with monkeypatch.context() as m:
        m.setattr(postulaciones, "_guardar_estado", corte)
        with pytest.raises(OSError, match="Interrupción"):
            postulaciones.confirmar_envio(raiz, id_, evidencia)
    assert avances.reanudar(raiz, id_).accion == "verificar_envio"
    with pytest.raises(postulaciones.PostulacionError, match="evidencia de confirmación"):
        postulaciones.envio_fallido(raiz, id_, "Fallo aparente")
    assert postulaciones.confirmar_envio(raiz, id_, evidencia).estado == "POSTULADO"
    assert sum(e.estado == "POSTULADO" for e in postulaciones.eventos_de(raiz, id_)) == 1
