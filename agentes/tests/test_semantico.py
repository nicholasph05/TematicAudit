from tematicaudit import motor_semantico
from tematicaudit.extractor_semantico import extraer, normalizar_tipo


def test_normaliza_tipos_schema():
    assert normalizar_tipo("https://schema.org/MedicalClinic") == "MedicalClinic"
    assert normalizar_tipo("schema:Course") == "Course"


def test_extrae_jsonld_anidado_y_open_graph(demo):
    datos = extraer(demo("clinica-ok"))
    tipos = {t["tipo"] for t in datos["tipos"]}
    assert {"MedicalClinic", "MedicalProcedure", "ContactPoint", "PostalAddress"} <= tipos
    assert datos["openGraph"]["og:title"] == "Clínica Santa Lucía"
    assert datos["etiquetasHTML5"]["main"] == 1


def test_extrae_rdfa(demo):
    datos = extraer(demo("universidad-ok"))
    assert {t["fuente"] for t in datos["tipos"]} == {"RDFa"}
    assert "EducationalOccupationalProgram" in {t["tipo"] for t in datos["tipos"]}


def test_jsonld_mal_formado_no_rompe_el_analisis():
    datos = extraer('<script type="application/ld+json">{ "@type": </script>')
    assert datos["tipos"] == [] and datos["errores"]


def test_sitio_que_cumple_queda_completo(demo, reglas, onto):
    r = motor_semantico.analizar(demo("clinica-ok"), "Salud", reglas["Salud"], onto)
    assert r["faltantes"] == []
    assert r["cobertura"] == 1.0
    assert "SitioSaludCompleto" in r["clasificacionOntologica"]


def test_sitio_con_fallas_lista_faltantes(demo, reglas, onto):
    r = motor_semantico.analizar(demo("clinica-fallas"), "Salud", reglas["Salud"], onto)
    assert set(r["faltantes"]) == {"OrganizacionMedica", "ServicioMedico", "PuntoContacto"}
    assert not r["completoSegunOntologia"]
    assert any(x["prioridad"] == "alta" for x in r["recomendaciones"])


def test_misma_pagina_con_otra_tematica(demo, reglas, onto):
    r = motor_semantico.analizar(demo("clinica-ok"), "EducacionUniversitaria",
                                 reglas["EducacionUniversitaria"], onto)
    assert set(r["faltantes"]) == {"Universidad", "ProgramaAcademico"}


def test_reglas_de_mongo_coinciden_con_la_ontologia(reglas, onto):
    for regla in reglas.values():
        _, inconsistencias = motor_semantico.entidades_de_reglas(regla, onto)
        assert inconsistencias == []
