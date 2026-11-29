import pytest

from tematicaudit import estilos, motor_difuso
from tematicaudit.colores import colores_en, contraste, delta_e


def test_contraste_wcag():
    assert contraste("#000000", "#FFFFFF") == pytest.approx(21, abs=0.01)
    assert contraste("#777777", "#FFFFFF") == pytest.approx(4.48, abs=0.01)


def test_delta_e():
    assert delta_e("#0077B6", "#0077B6") == 0
    assert delta_e("#FF0000", "#0077B6") > 50


def test_lee_formatos_de_color():
    assert colores_en("#fff") == ["#FFFFFF"]
    assert colores_en("rgb(0, 119, 182)") == ["#0077B6"]
    assert colores_en("rgba(0,0,0,0.1)") == []  # casi transparente
    assert colores_en("1px solid red") == ["#FF0000"]


def test_resuelve_variables_css(demo):
    e = estilos.extraer(demo("clinica-ok"))
    assert "#0077B6" in {c["hex"] for c in e["colores"]}
    assert e["fuentes"][0]["familia"] == "Open Sans"
    assert e["tamanoBasePx"] == 16


def test_sitio_que_cumple_es_apropiado(demo, reglas):
    r = motor_difuso.analizar(estilos.extraer(demo("clinica-ok")), reglas["Salud"])
    assert r["clasificacion"] == "Apropiado"
    assert r["recomendaciones"] == []


def test_sitio_con_fallas_es_inadecuado(demo, reglas):
    r = motor_difuso.analizar(estilos.extraer(demo("clinica-fallas")), reglas["Salud"])
    assert r["clasificacion"] == "Inadecuado"
    assert {"Comic Sans MS", "Papyrus"} <= set(r["detalle"]["fuentesPenalizadas"])
    assert r["detalle"]["coloresPenalizados"]


def test_caso_intermedio_es_aceptable(reglas):
    medidas = {"distancia": 32.5, "afinidad": 0.5, "contraste": 7.0}
    r = motor_difuso.evaluar(medidas, reglas["Salud"]["umbrales"])
    assert r["clasificacion"] == "Aceptable"


def test_base_de_reglas_cubre_las_27_combinaciones(reglas):
    _, extra = motor_difuso.construir(reglas["Salud"]["umbrales"])
    assert len(extra["tabla"]) == 27
