import json

import pytest

from agente0.__main__ import main
from agente0.busquedas import Consulta
from agente0.consumo import carpeta_transcripts, costo, por_envios, por_proceso, ultimas_sesiones
from agente0.datos import REPO

# Transcripts inventados: solo reproducen la forma de los de Claude Code.
USO = {
    "input_tokens": 1000,
    "cache_creation_input_tokens": 100_000,
    "cache_creation": {"ephemeral_1h_input_tokens": 100_000},
    "cache_read_input_tokens": 1_000_000,
    "output_tokens": 19_800,
}  # a precio Sonnet: 0,002 + 0,4 + 0,1 + 0,198 = 0,70 USD


def _turno(id_, *bloques, minuto=0, uso=USO):
    return {
        "type": "assistant",
        "timestamp": f"2030-01-15T15:{minuto:02}:00.000Z",
        "message": {"id": id_, "usage": uso, "content": list(bloques)},
    }


def _escribir(archivo, lineas):
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text("".join(json.dumps(linea) + "\n" for linea in lineas), encoding="utf-8")


def _bash(comando):
    return {"type": "tool_use", "id": comando, "name": "Bash", "input": {"command": comando}}


def _subagente(sesion, numero, descripcion, *lineas):
    hijo = sesion / "subagents" / f"agent-{numero}.jsonl"
    _escribir(hijo, lineas)
    hijo.with_suffix(".meta.json").write_text(json.dumps({"toolUseId": str(numero), "description": descripcion}))


@pytest.fixture
def transcripts(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    carpeta = carpeta_transcripts(REPO)
    comando = "<command-message>todos</command-message>\n<command-name>/todos</command-name>"
    skill = {"type": "tool_use", "id": "a", "name": "Skill", "input": {"skill": "postular"}}
    ajena = {"type": "tool_use", "id": "b", "name": "Skill", "input": {"skill": "ayuda-del-navegador"}}
    agente = {"type": "tool_use", "id": "c", "name": "Agent", "input": {}}
    _escribir(
        carpeta / "sesion01.jsonl",
        [
            {"type": "user", "timestamp": "2030-01-15T15:00:00.000Z", "message": {"content": comando}},
            _turno("m1", {"type": "text", "text": "hola"}),
            _turno("m1", skill),
            _turno("m2", ajena),
            _turno("m3", agente),
        ],
    )
    hijo = carpeta / "sesion01" / "subagents" / "agent-1.jsonl"
    _escribir(hijo, [_turno("s1")])
    hijo.with_suffix(".meta.json").write_text(json.dumps({"toolUseId": "c", "description": "vacante inventada"}))
    return carpeta


def test_gasto_por_sesion_y_etapa(transcripts):
    [sesion] = ultimas_sesiones(REPO)
    assert sesion["fecha"] == "2030-01-15"
    assert sesion["principal"]["turnos"] == 3
    assert sesion["principal"]["contexto_max_k"] == 1101
    assert sesion["usd"] == 2.8
    assert sesion["etapas_usd"] == {"postular": 2.1, "todos": 0.7}
    assert sesion["subagentes"]["mayores"][0]["descripcion"] == "vacante inventada"


def test_comando(transcripts, capsys):
    assert main(["consumo"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["sesion"] == "sesion01"
    assert main(["consumo", "0"]) == 2


def test_sin_transcripts(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    assert main(["consumo"]) == 1
    assert "no hay transcripts" in capsys.readouterr().err


def test_precio_por_modelo():
    assert round(costo(USO, "claude-haiku-5-5"), 2) == 0.2  # sobre 100 k de contexto
    assert round(costo(USO, "claude-sonnet-5-5"), 2) == 0.7


def test_costo_por_proceso(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    carpeta = carpeta_transcripts(REPO)
    id_ = "empresa-inventada-cargo-000000"
    agente = {"type": "tool_use", "id": "a", "name": "Agent", "input": {}}
    inicio = {
        "type": "tool_use",
        "id": "b",
        "name": "Bash",
        "input": {"command": f"python -m agente0 autonomia evaluar {id_}"},
    }
    fin = {
        "type": "tool_use",
        "id": "c",
        "name": "Bash",
        "input": {"command": f"python -m agente0 postulacion confirmar {id_}"},
    }
    _escribir(carpeta / "sesion02.jsonl", [_turno("m0"), _turno("m1", inicio), _turno("m2", agente), _turno("m3", fin)])
    hijo = carpeta / "sesion02" / "subagents" / "agent-1.jsonl"
    _escribir(hijo, [_turno("s1")])
    hijo.with_suffix(".meta.json").write_text(json.dumps({"toolUseId": "a", "description": "Preparar postulación"}))
    envio = tmp_path / "datos" / "postulaciones" / id_ / "instantanea" / "1" / "envio.json"
    envio.parent.mkdir(parents=True)
    envio.write_text(json.dumps({"portal": "Portal inventado", "respuestas": [1, 2, 3]}))
    resultado = por_proceso(REPO, tmp_path / "datos")
    assert resultado["subagentes"]["preparar postulación"]["n"] == 1
    assert resultado["postulacion_por_portal"]["Portal inventado"]["usd_mediana"] == 2.8
    assert list(resultado["postulacion_por_preguntas"]) == ["1 a 5"]


def test_costo_por_resultado_visto_y_aviso_leido(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    carpeta = carpeta_transcripts(REPO)
    de_paso = "Empresa Inventada (portal de empleo)"
    _escribir(carpeta / "sesion03.jsonl", [_turno("m0")])
    # Dos buscadores a la vez: cada consulta va al que nombra su fuente, o al que la usó si nadie la nombra.
    for numero, descripcion, bloques in (
        (1, "Buscar en Laborum", []),
        (2, "Buscar en portales corporativos", [_bash(f'registrar "{de_paso}"')]),
        (3, "Buscar solo puntaje", []),
    ):
        _subagente(carpeta / "sesion03", numero, descripcion, _turno("s1", *bloques), _turno("s2", minuto=10))
    registro = tmp_path / "datos" / "busquedas" / "registro.jsonl"
    registro.parent.mkdir(parents=True)
    registro.write_text(
        "".join(
            Consulta(
                fecha=f"2030-01-15T{hora}:05:00+00:00",
                fuente=fuente,
                consulta="cargo inventado",
                paginas=1,
                vistas=vistas,
                lecturas=lecturas,
                nuevas=0,
                cubre_desde="2030-01-01",
            ).model_dump_json()
            + "\n"
            for hora, fuente, vistas, lecturas in (
                (15, "Laborum", 50, 2),
                (15, "Portales corporativos", 30, 1),
                (15, de_paso, 20, 1),
                (18, "Laborum", 999, 9),
            )
        )
    )
    resultado = por_proceso(REPO, tmp_path / "datos")
    fuentes = resultado["busqueda_por_fuente"]
    assert fuentes["Laborum"] == {
        "subagentes": 1,
        "usd": 1.4,
        "vistas": 50,
        "lecturas": 2,
        "usd_por_100_vistas": 2.8,
        "usd_por_lectura": 0.7,
    }
    assert (fuentes["Portales corporativos"]["vistas"], fuentes["Portales corporativos"]["lecturas"]) == (50, 2)
    assert (fuentes["total"]["subagentes"], fuentes["total"]["usd"]) == (2, 2.8)
    assert resultado["busqueda_sin_registro"] == {"subagentes": 1, "usd": 1.4}


def test_cv_hecho_por_el_agente_principal(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    carpeta = carpeta_transcripts(REPO)
    propio, delegado, anterior = (f"empresa-inventada-cargo-{n}" for n in ("aaaaaa", "bbbbbb", "cccccc"))
    for id_, fecha in ((propio, "2030-01-15"), (delegado, "2030-01-15"), (anterior, "2029-12-01")):
        (tmp_path / "datos" / "oportunidades" / id_ / "cv" / fecha).mkdir(parents=True)

    def verificar(id_):
        return _bash(f"ID={id_}; python -m agente0 cv verificar $D/cv_ats.tex $D/limites.json")

    agente = {"type": "tool_use", "id": "1", "name": "Agent", "input": {}}
    _escribir(
        carpeta / "sesion04.jsonl",
        [
            # El CV de otro día solo se leyó como plantilla: no reparte el gasto.
            _turno("m1", _bash(f"cp $O/{anterior}/cv/x/cv_ats.tex ."), verificar(propio)),
            _turno("m2", agente),
            *(_turno(f"m{n}") for n in range(3, 8)),
            _turno("m8", verificar(delegado)),
        ],
    )
    _subagente(carpeta / "sesion04", 1, "Preparar postulación", _turno("s1", verificar(delegado)))
    resultado = por_proceso(REPO, tmp_path / "datos")["cv_en_agente_principal"]
    assert resultado == {"adaptar CV (1 vacante)": {"n": 1, "usd_mediana": 0.7, "usd_min": 0.7, "usd_max": 0.7}}


def test_envios_en_sesion_limpia_contra_larga(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    carpeta = carpeta_transcripts(REPO)
    chico = {"input_tokens": 1000, "cache_read_input_tokens": 29_000, "output_tokens": 1000}  # 30 k de contexto
    datos = tmp_path / "datos"
    for sesion, uso in (("sesion03", chico), ("sesion04", USO)):
        id_ = f"empresa-inventada-{sesion}-000000"
        evaluar = _bash(f"python -m agente0 autonomia evaluar {id_}")
        confirmar = _bash(f"python -m agente0 postulacion confirmar {id_}")
        lineas = [_turno("m1", evaluar, uso=uso), _turno("m2", uso=uso), _turno("m3", confirmar, uso=uso)]
        _escribir(carpeta / f"{sesion}.jsonl", lineas)
        envio = datos / "postulaciones" / id_ / "instantanea" / "1" / "envio.json"
        envio.parent.mkdir(parents=True)
        envio.write_text(json.dumps({"portal": "Portal inventado", "respuestas": []}))
    resultado = por_envios(REPO, datos)
    limpia, larga = resultado["sesion_limpia"], resultado["base_sesion_larga"]
    assert (limpia["n"], larga["n"]) == (1, 1)
    assert larga["principal_usd_mediana"] == 2.1 and larga["turnos_mediana"] == 3
    assert limpia["principal_usd_mediana"] < 0.1
    assert resultado["ahorro_por_envio"] > 0.9
    assert resultado["veredicto"] == "sin conclusión: 1 de 5 envíos limpios"
    assert sorted(e["limpia"] for e in resultado["envios"]) == [False, True]
    monkeypatch.delenv("AGENTE0_DATOS", raising=False)
    assert main(["consumo", "envios"]) == 1  # sin datos no hay con qué cruzar
    assert "error" in capsys.readouterr().err
