import json
from datetime import date, datetime, timedelta

import pytest

from agente0 import busquedas, fuentes, listados, oportunidades
from agente0.datos import crear_estructura
from agente0.listados import LABORUM, LINKEDIN, TRABAJANDO, Lote, clave, procesar
from tests.test_cli_busqueda import _cli

HOY = date(2026, 5, 9)


@pytest.fixture
def raiz(tmp_path):
    crear_estructura(tmp_path)
    fuentes.guardar(
        tmp_path,
        [
            dict(
                nombre=f,
                tipo="generalista",
                pais="Chile",
                metodo="navegador",
                riesgo="alto" if f == LINKEDIN else "medio",
            )
            for f in listados.DOMINIOS
        ],
    )
    return tmp_path


def pagina(n, *avisos, fin=True, segundo=0):
    return dict(numero=n, inicio=f"{HOY}T00:00:{segundo:02}+00:00", fin=fin, avisos=list(avisos))


def consulta(*paginas, termino="Calidad", **datos):
    return (
        dict(consulta=termino, paginas=list(paginas), desde="2026-05-06", revisada=True, nuevas=0, lecturas=0) | datos
    )


def lote(fuente, *consultas):
    return Lote(fuente=fuente, fecha=HOY, consultas=list(consultas))


def lab(n, titulo="Supervisor", fecha="08-05-2026"):
    return dict(id=n, titulo=titulo, empresa="Acme", fechaPublicacion=fecha, detalle="texto extenso")


def li(n):
    return dict(id=f"job-card-component-ref-{n}", empresa="Taller", cargo="Jefatura")


@pytest.mark.parametrize(
    ("portal", "url"),
    [
        (LABORUM, "https://www.laborum.cl/empleos/rol-2-123.html?utm_campaign=x"),
        (TRABAJANDO, "https://www.trabajando.cl/trabajo-empleo/otro%20cargo/trabajo/123-titulo"),
        (LINKEDIN, "https://cl.linkedin.com/jobs/view/rol-123/"),
        (LINKEDIN, "https://www.linkedin.com/jobs/search/?currentJobId=123"),
    ],
)
def test_clave_acotada_al_portal_y_al_aviso(portal, url):
    assert clave(portal, url) == "123"
    assert clave(portal, url.replace(".cl/", ".cl.ejemplo/").replace(".com/", ".com.ejemplo/")) is None
    assert clave(portal, "https://www.linkedin.com/jobs/search/?keywords=123") is None


def test_laborum_todos_los_ids_nuevos_con_pistas_sin_mutar(raiz):
    busquedas.registrar_vista(
        raiz,
        LABORUM,
        empresa="Acme",
        cargo="Supervisor",
        url="https://laborum.cl/empleos/antes-101.html",
        motivo="revisada",
    )
    oportunidades.registrar(
        raiz,
        empresa="Otra",
        cargo="Turnos",
        url="https://ejemplo.test/1",
        fuentes=[dict(nombre=LABORUM, url="https://www.laborum.cl/empleos/otra-102.html")],
        vigencia=dict(verificada_el=HOY, fuente="portal", evidencia="abierta"),
    )
    datos = lote(
        LABORUM,
        consulta(
            pagina(0, lab(101), lab(102), lab(103), fin=False), pagina(1, lab(104, fecha="01-02-2026"), segundo=1)
        ),
        consulta(pagina(0, lab(103), lab(105, "Gerencia"), segundo=2), termino="Turnos"),
    )
    salida = procesar(raiz, datos, hoy=HOY)
    assert [f[0] for f in salida["avisos"]] == ["103", "104", "105"]
    assert salida["avisos"][0][-1] == "vista en Laborum"
    assert "fuera de ventana" in salida["avisos"][1][-1]
    assert "texto extenso" not in str(salida)
    assert not busquedas.consultas(raiz)
    assert procesar(raiz, datos, hoy=HOY, registrar=True)["registradas"] == 2
    assert [(c.paginas, c.vistas, c.cubre_desde) for c in busquedas.consultas(raiz)] == [
        (2, 4, date(2026, 5, 6)),
        (1, 2, date(2026, 5, 6)),
    ]
    with pytest.raises(ValueError, match="último registro"):
        procesar(raiz, datos, hoy=HOY, registrar=True)


def test_trabajando_respeta_huecos_de_cobertura_y_no_recorta_titulos(raiz):
    busquedas.registrar_consulta(
        raiz,
        TRABAJANDO,
        "Calidad",
        ahora=datetime(2026, 5, 8),
        paginas=1,
        lecturas=1,
        vistas=2,
        nuevas=1,
        cubre_desde=date(2026, 5, 6),
    )
    avisos = [
        dict(
            idOferta=n,
            nombreEmpresa="Empresa",
            nombreCargo="Control de calidad",
            fechaPublicacion=f"2026-05-0{n}T10:30:00",
            ubicacion="Centro",
        )
        for n in (9, 8, 7, 6, 5)
    ]
    salida = procesar(raiz, lote(TRABAJANDO, consulta(pagina(1, *avisos, fin=False))), hoy=HOY)
    assert [f[0] for f in salida["avisos"]] == ["9", "8", "5"]
    assert salida["avisos"][1][-1] == "comparar con 9"
    assert salida["consultas"][0]["siguiente"] == 2
    assert salida["paginas_restantes"] == 4


def test_comparacion_de_pagina_detecta_omisiones_antes_del_filtro_y_del_cierre(raiz):
    busquedas.registrar_vista(
        raiz, LABORUM, empresa="Acme", cargo="Supervisor",
        url="https://laborum.cl/empleos/aviso-101.html", motivo="revisada",
    )
    datos = lote(
        LABORUM,
        consulta(pagina(0, lab(101), lab(102), lab(102)) | {"referencia": ["101", "102", "103"]}),
    )
    salida = procesar(raiz, datos, hoy=HOY)
    assert salida["comparaciones"] == [
        dict(
            consulta="Calidad", pagina=0, referencia=3, captura=3,
            faltantes=["103"], adicionales=["102"],
            omitidos=[["101", "conocido"], ["102", "repetido en el lote"]],
        )
    ]
    assert [f[0] for f in salida["avisos"]] == ["102"]
    with pytest.raises(ValueError, match="difieren"):
        procesar(raiz, datos, hoy=HOY, registrar=True)
    assert not busquedas.consultas(raiz)
    datos.consultas[0].paginas[0].avisos[-1] = lab(103)
    comparacion = procesar(raiz, datos, hoy=HOY, registrar=True)["comparaciones"][0]
    assert not comparacion["faltantes"] and not comparacion["adicionales"]
    assert len(busquedas.consultas(raiz)) == 1


def test_linkedin_sin_fecha_y_tope_compartido_entre_terminos(raiz):
    busquedas.registrar_consulta(
        raiz,
        LINKEDIN,
        "Antes",
        ahora=datetime(2026, 5, 8),
        paginas=1,
        lecturas=1,
        vistas=1,
        nuevas=0,
        cubre_desde=HOY - timedelta(days=3),
    )
    primero = consulta(pagina(1, li(1), li(2)), pagina(2, li(3), segundo=2), lecturas=2)
    primero["paginas"][0]["fin"] = False
    segundo = consulta(pagina(1, li(2), li(4), fin=False, segundo=4), termino="Nuevo")
    datos = lote(LINKEDIN, primero, segundo)
    salida = procesar(raiz, datos, hoy=HOY)
    assert salida["paginas_restantes"] == 0 and salida["lecturas_restantes"] == 8
    assert salida["consultas"][-1]["corte"] == "tope"
    assert [f[:2] for f in salida["avisos"]] == [[str(i), None] for i in range(1, 5)]
    extra = consulta(pagina(1, li(5), segundo=6), termino="Otro")
    with pytest.raises(ValueError, match="cupo"):
        procesar(raiz, lote(LINKEDIN, primero, segundo, extra), hoy=HOY, registrar=True)
    assert len(busquedas.consultas(raiz)) == 1
    procesar(raiz, datos, hoy=HOY, registrar=True)
    assert busquedas.consultas(raiz)[-1].cubre_desde == HOY
    assert busquedas.cupo(raiz, LINKEDIN, HOY).paginas_restantes == 0


@pytest.mark.parametrize(
    ("segunda", "motivo"),
    [
        (consulta(pagina(0, lab(3)), termino="Otro"), "segundo"),
        (consulta(pagina(1, lab(3), segundo=1), termino="Otro"), "secuencia"),
        (consulta(pagina(0, lab(3), segundo=1), termino="Otro", revisada=False), "revisión"),
        (consulta(pagina(0, lab(3), segundo=1, fin=False), termino="Otro"), "fin"),
        (consulta(pagina(0, {}, segundo=1), termino="Otro"), "tarjeta"),
        (consulta(pagina(0, lab(3), segundo=1, fin=False), pagina(1, lab(3), segundo=2), termino="Otro"), "repetida"),
    ],
)
def test_error_en_ultima_consulta_no_registra_la_primera(raiz, segunda, motivo):
    with pytest.raises(ValueError, match=motivo):
        procesar(raiz, lote(LABORUM, consulta(pagina(0, lab(1))), segunda), registrar=True, hoy=HOY)
    assert not busquedas.consultas(raiz)


def test_captcha_antes_de_primera_pagina(raiz):
    corte = consulta(motivo_corte="CAPTCHA")
    otra = consulta(pagina(1, li(1)), termino="Otro")
    with pytest.raises(ValueError, match="después de un corte"):
        procesar(raiz, lote(LINKEDIN, corte, otra), hoy=HOY)
    procesar(raiz, lote(LINKEDIN, corte), registrar=True, hoy=HOY)
    assert busquedas.consultas(raiz)[0].cubre_desde == HOY
    with pytest.raises(ValueError, match="cortada hoy"):
        procesar(raiz, lote(LINKEDIN, otra), hoy=HOY)


def test_cli_previsualiza_sin_cerrar(raiz):
    datos = dict(fuente=LABORUM, fecha=str(date.today()), consultas=[dict(consulta="Turnos")])
    salida = _cli(raiz, "busqueda", "listados", entrada=json.dumps(datos))
    assert salida.returncode == 0, salida.stderr
    assert json.loads(salida.stdout)["consultas"][0]["siguiente"] == 0
    assert _cli(raiz, "busqueda", "registrar-listados", entrada=json.dumps(datos)).returncode == 1
    assert not busquedas.consultas(raiz)


def test_lecturas_restantes_y_corte_sin_dar_por_cubiertas_las_fechas(raiz):
    busquedas.registrar_consulta(
        raiz,
        LINKEDIN,
        "Ayer",
        ahora=datetime(2026, 5, 8),
        paginas=1,
        lecturas=1,
        vistas=1,
        nuevas=0,
        cubre_desde=HOY - timedelta(days=1),
    )
    busquedas.registrar_consulta(
        raiz,
        LINKEDIN,
        "Previa",
        ahora=datetime.fromisoformat(f"{HOY}T00:00:00+00:00"),
        paginas=1,
        lecturas=9,
        vistas=9,
        nuevas=0,
        cubre_desde=HOY,
    )
    datos = lote(LINKEDIN, consulta(pagina(1, li(1), li(2), fin=False, segundo=3), lecturas=2))
    with pytest.raises(ValueError, match="cupo de lecturas"):
        procesar(raiz, datos, hoy=HOY, registrar=True)
    datos.consultas[0].lecturas = 1
    salida = procesar(raiz, datos, hoy=HOY, registrar=True)
    assert salida["lecturas_restantes"] == 0
    assert salida["consultas"][0]["siguiente"] is None
    assert busquedas.consultas(raiz)[-1].cubre_desde == HOY


def test_no_se_registra_una_consulta_incompleta_ni_una_fuente_inactiva(raiz):
    datos = lote(LABORUM, dict(consulta="Turnos", paginas=[pagina(0, lab(9))], desde=HOY, revisada=True))
    with pytest.raises(ValueError, match="lecturas y nuevas"):
        procesar(raiz, datos, hoy=HOY, registrar=True)
    fuentes.guardar(raiz, [f.model_dump() | {"activa": False} for f in fuentes.cargar(raiz)])
    with pytest.raises(ValueError, match="activa"):
        procesar(raiz, datos, hoy=HOY)
    assert not busquedas.consultas(raiz)
