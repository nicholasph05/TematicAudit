from datetime import datetime, timezone

from tematicaudit.consolidar import codigo_http_fallo, consolidar

SEM_OK = {"puntaje": 95, "cobertura": 1.0, "faltantes": [], "recomendaciones": []}
SEM_MAL = {"puntaje": 10, "cobertura": 0.0, "faltantes": ["ServicioMedico"],
           "recomendaciones": [{"prioridad": "alta", "mensaje": "x"}]}
DIS_OK = {"puntaje": 88, "clasificacion": "Apropiado", "recomendaciones": [{"prioridad": "baja", "mensaje": "y"}]}
DIS_MEDIO = {"puntaje": 60, "clasificacion": "Aceptable", "recomendaciones": []}


def _salida(sem, dis):
    def r(x):
        return x if "performativa" in x else {"performativa": "inform", "resultado": x}
    return {"conversacion": "abc", "bitacora": [], "respuestas": {"semantico": r(sem), "diseno": r(dis)}}


def _doc(sem, dis):
    return consolidar("http://x", "Salud", {"version": 1}, _salida(sem, dis), datetime.now(timezone.utc))


def test_todo_bien_es_verde():
    d = _doc(SEM_OK, DIS_OK)
    assert (d["estado"], d["alerta"], d["puntuacionGlobal"]) == ("completada", "verde", 91.5)


def test_diseno_aceptable_es_amarillo():
    assert _doc(SEM_OK, DIS_MEDIO)["alerta"] == "amarillo"


def test_faltan_obligatorias_es_rojo_y_recomendaciones_ordenadas():
    d = _doc(SEM_MAL, DIS_OK)
    assert d["alerta"] == "rojo"
    assert [r["prioridad"] for r in d["recomendaciones"]] == ["alta", "baja"]


def test_timeout_de_un_agente_deja_auditoria_parcial():
    d = _doc(SEM_OK, {"performativa": "timeout", "error": "diseno no respondió"})
    assert d["estado"] == "parcial" and d["diseno"] is None and "diseno" in d["errores"]


def test_codigos_http_de_fallo():
    timeout = {"performativa": "timeout"}
    caida = {"performativa": "failure", "tipo": "ErrorDescarga", "error": "sin conexión"}
    assert codigo_http_fallo(_salida(timeout, timeout))[0] == 504
    assert codigo_http_fallo(_salida(caida, caida))[0] == 502
