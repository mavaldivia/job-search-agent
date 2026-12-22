"""Contratos entre las rutas de lectura de las skills y el CLI."""

import re

from agente0.datos import REPO
from agente0.prechequeo import Lote

SKILLS = REPO / ".claude" / "skills"
POSTULAR = SKILLS / "postular"
BUSCAR = SKILLS / "actualizar_postulaciones_potenciales"


def test_rutas_de_lectura_por_etapa():
    for carpeta, etapas in (
        (BUSCAR, ["coordinar", "codigo", "listados", "laborum", "puntuar", "ranking", "fuentes"]),
        (POSTULAR, ["preparar", "mercado", "navegador", "../adaptar_cv/SKILL", "formulario", "renta", "envio"]),
    ):
        entrada = (carpeta / "SKILL.md").read_text()
        assert "CLAUDE.md" in entrada
        for etapa in etapas:
            assert f"`{etapa}.md`" in entrada
            assert (carpeta / f"{etapa}.md").is_file()
    entrada = (POSTULAR / "SKILL.md").read_text()
    assert entrada.index("`navegador.md`") < entrada.index("`../adaptar_cv/SKILL.md`")
    for etapa in ("preparar", "mercado", "navegador", "prechequeo", "subagente"):
        texto = (POSTULAR / f"{etapa}.md").read_text()
        assert "adaptar_cv/SKILL.md" not in texto and "base_ats.tex" not in texto


def test_los_dos_lotes_requieren_el_prechequeo_y_el_ejemplo_es_valido():
    for nombre in ("postular100", "postula_sin_buscar100"):
        assert "carriles prechequeo --observaciones" in (SKILLS / nombre / "SKILL.md").read_text()
    assert "prechequeo.md" in (POSTULAR / "carriles.md").read_text()
    guia = (POSTULAR / "prechequeo.md").read_text()
    [ejemplo] = re.findall(r"```json\n(.*?)\n```", guia, re.S)
    assert Lote.model_validate_json(ejemplo).vacantes
    envio = (POSTULAR / "envio.md").read_text()
    assert envio.index("autonomia evaluar") < envio.index("postulacion intentar") < envio.index("postulacion confirmar")
