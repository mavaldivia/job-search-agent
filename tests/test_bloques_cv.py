import hashlib
import json

import pytest

from agente0 import bloques_cv, oportunidades
from tests.test_postulaciones import _cli
from tests.test_oportunidades import VIGENCIA


@pytest.fixture
def material(tmp_path):
    vacante = oportunidades.registrar(tmp_path, "Acme", "Jefe", "https://example.com/1", VIGENCIA)
    cv = tmp_path / "oportunidades" / vacante.id / "cv" / "2026-01-02"
    base = tmp_path / "cv" / "base" / "2026-01-01"
    perfil = tmp_path / "perfil"
    for carpeta in (cv, base, perfil):
        carpeta.mkdir(parents=True)
    texto = r"\item Lideré un proyecto de predicción."
    evidencia = "Proyecto de predicción, liderazgo confirmado."
    for nombre in ("cv_ats.tex", "auditoria.md", "resumen.md"):
        (cv / nombre).write_text(texto + "\n" + evidencia, encoding="utf-8")
    (cv / "cv_ats.pdf").write_bytes(b"%PDF-1.4")
    for nombre in ("base_ats.tex", "base_ats_auditoria.md", "limites.json"):
        (base / nombre).write_text("Base ficticia", encoding="utf-8")
    with (cv / "resumen.md").open("a", encoding="utf-8") as archivo:
        archivo.write(f"\nBase SHA256: {hashlib.sha256((base / 'base_ats.tex').read_bytes()).hexdigest()}\n")
    (perfil / "perfil.md").write_text(evidencia, encoding="utf-8")
    bloque = bloques_cv.Bloque(
        familia="datos", idioma="es", clave="experiencia", oportunidad=vacante.id,
        version_cv=cv.name, version_base=base.name, texto=texto, evidencias=[evidencia],
        aprobacion="Revisión ficticia aprobada",
    )
    return tmp_path, bloque


def test_versionado_y_lectura_por_familia_e_idioma(material):
    raiz, bloque = material
    assert _cli(raiz, "cv", "bloque-guardar", entrada=bloque.model_dump_json()).returncode == 0
    assert bloques_cv.guardar(raiz, bloque).version == 1  # repetir la misma solicitud es idempotente
    salida = _cli(raiz, "cv", "bloques", "datos", "es")
    [resultado] = json.loads(salida.stdout)
    assert resultado["vigente"] and resultado["bloque"] == bloque.model_dump(mode="json")
    assert bloques_cv.listar(raiz, "datos", "en") == []
    assert bloques_cv.listar(raiz, "otro", "es") == []
    nuevo = bloque.model_copy(update={"aprobacion": "Revisión ficticia posterior"})
    assert bloques_cv.guardar(raiz, nuevo).version == 2
    carpeta = raiz / "cv" / "bloques" / "datos" / "es" / "experiencia"
    assert (carpeta / "v001.json").exists()
    assert bloques_cv.listar(raiz, "datos", "es")[0].bloque == nuevo


def test_invalida_si_cambia_evidencia_o_base(material):
    raiz, bloque = material
    bloques_cv.guardar(raiz, bloque)
    perfil = raiz / "perfil" / "perfil.md"
    perfil.write_text("Evidencia corregida", encoding="utf-8")
    [resultado] = bloques_cv.listar(raiz, "datos", "es")
    assert not resultado.vigente and resultado.bloque is None
    perfil.write_text(bloque.evidencias[0], encoding="utf-8")
    assert bloques_cv.listar(raiz, "datos", "es")[0].vigente
    base_original = raiz / "cv" / "base" / bloque.version_base / "base_ats.tex"
    original = base_original.read_bytes()
    base_original.write_bytes(b"Base modificada")
    assert not bloques_cv.listar(raiz, "datos", "es")[0].vigente
    base_original.write_bytes(original)
    pdf = raiz / "oportunidades" / bloque.oportunidad / "cv" / bloque.version_cv / "cv_ats.pdf"
    original = pdf.read_bytes()
    pdf.write_bytes(b"%PDF-1.4 modificado")
    assert not bloques_cv.listar(raiz, "datos", "es")[0].vigente
    pdf.write_bytes(original)
    base = raiz / "cv" / "base" / "2026-01-03"
    base.mkdir()
    (base / "base_ats.tex").write_text("Nueva base", encoding="utf-8")
    assert bloques_cv.listar(raiz, "datos", "es")[0].motivo == "cambió la versión base"
    with pytest.raises(ValueError, match="base vigente"):
        bloques_cv.guardar(raiz, bloque)


def test_rechaza_textos_sin_respaldo_o_archivos_faltantes(material):
    raiz, bloque = material
    with pytest.raises(ValueError, match="coincidir literalmente"):
        bloques_cv.guardar(raiz, bloque.model_copy(update={"texto": "Texto inventado"}))
    with pytest.raises(ValueError, match="extracto literal"):
        bloques_cv.guardar(raiz, bloque.model_copy(update={"evidencias": ["Evidencia inventada"]}))
    bloques_cv.guardar(raiz, bloque)
    auditoria = raiz / "oportunidades" / bloque.oportunidad / "cv" / bloque.version_cv / "auditoria.md"
    auditoria.unlink()
    [resultado] = bloques_cv.listar(raiz, "datos", "es")
    assert not resultado.vigente and resultado.bloque is None
    with pytest.raises(FileNotFoundError):
        bloques_cv.guardar(raiz, bloque)


def test_base_modificada_el_mismo_dia_exige_revalidacion(material):
    raiz, bloque = material
    base = raiz / "cv" / "base" / "2026-01-01" / "base_ats.tex"
    base.write_text("Otro contenido en la misma fecha", encoding="utf-8")
    with pytest.raises(ValueError, match="huella de la base de origen"):
        bloques_cv.guardar(raiz, bloque)
    revisado = bloque.model_copy(update={"revalidacion_base": "Fragmento cotejado íntegramente con evidencia vigente."})
    bloques_cv.guardar(raiz, revisado)
    assert bloques_cv.listar(raiz, "datos", "es")[0].vigente


def test_referencias_compactas_y_resolucion_exigen_version_vigente(material):
    raiz, bloque = material
    bloques_cv.guardar(raiz, bloque)
    r = _cli(raiz, "cv", "bloques", "datos", "es", "--referencias")
    [fila] = json.loads(r.stdout)
    assert fila["evidencia_lineas"] == [[1, 1]]
    assert fila["referencia"] == "<<BLOQUE:experiencia:v1>>"
    assert "evidencias" not in fila and fila["texto"] == bloque.texto
    original = "Inicio\n" + fila["referencia"] + "\nFin\n"
    r = _cli(raiz, "cv", "resolver-bloques", "datos", "es", entrada=original)
    assert r.returncode == 0 and r.stdout == "Inicio\n" + bloque.texto + "\nFin\n"
    with pytest.raises(ValueError, match="repetido"):
        bloques_cv.resolver(raiz, "datos", "es", fila["referencia"] + "\n" + fila["referencia"])
    with pytest.raises(ValueError, match="línea completa"):
        bloques_cv.resolver(raiz, "datos", "es", "Texto " + fila["referencia"])
    nuevo = bloque.model_copy(update={"aprobacion": "Auditoría posterior"})
    bloques_cv.guardar(raiz, nuevo)
    with pytest.raises(ValueError, match="versión distinta"):
        bloques_cv.resolver(raiz, "datos", "es", original)
    (raiz / "perfil" / "perfil.md").write_text("Perfil actualizado", encoding="utf-8")
    with pytest.raises(ValueError, match="no vigente"):
        bloques_cv.resolver(raiz, "datos", "es", original.replace(":v1", ":v2"))
