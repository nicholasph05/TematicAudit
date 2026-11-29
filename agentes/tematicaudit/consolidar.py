"""Consolida las respuestas de los agentes en el documento que se guarda en Auditorias."""
from datetime import datetime, timezone

ORDEN = {"alta": 0, "media": 1, "baja": 2}


def consolidar(url: str, tematica: str, reglas: dict, salida: dict, inicio: datetime) -> dict:
    r_sem, r_dis = salida["respuestas"]["semantico"], salida["respuestas"]["diseno"]
    ok_sem, ok_dis = r_sem["performativa"] == "inform", r_dis["performativa"] == "inform"
    sem = r_sem["resultado"] if ok_sem else None
    dis = r_dis["resultado"] if ok_dis else None

    estado = "completada" if ok_sem and ok_dis else "parcial" if ok_sem or ok_dis else "fallida"

    if estado == "fallida":
        alerta = "rojo"
    elif (sem and sem["cobertura"] < 0.5) or (dis and dis["clasificacion"] == "Inadecuado"):
        alerta = "rojo"
    elif estado == "completada" and not sem["faltantes"] and dis["clasificacion"] == "Apropiado":
        alerta = "verde"
    else:
        alerta = "amarillo"

    puntajes = [x["puntaje"] for x in (sem, dis) if x]
    recomendaciones = (sem or {}).get("recomendaciones", []) + (dis or {}).get("recomendaciones", [])
    recomendaciones.sort(key=lambda r: ORDEN.get(r["prioridad"], 3))

    errores = {n: r.get("error") for n, r in (("semantico", r_sem), ("diseno", r_dis))
               if r["performativa"] != "inform"}
    fin = datetime.now(timezone.utc)
    return {
        "url": url,
        "tematica": tematica,
        "fecha": fin,
        "duracionMs": int((fin - inicio).total_seconds() * 1000),
        "estado": estado,
        "alerta": alerta,
        "puntuacionGlobal": round(sum(puntajes) / len(puntajes), 1) if puntajes else 0,
        "semantico": sem,
        "diseno": dis,
        "recomendaciones": recomendaciones,
        "errores": errores,
        "reglasVersion": reglas.get("version"),
        "conversacion": salida["conversacion"],
        "bitacoraACL": salida["bitacora"],
    }


def codigo_http_fallo(salida: dict) -> tuple[int, str]:
    """Para una auditoría fallida: 504 si nadie respondió a tiempo, 502 si la URL no se pudo leer."""
    respuestas = salida["respuestas"].values()
    if all(r["performativa"] == "timeout" for r in respuestas):
        return 504, "TIEMPO_AGOTADO"
    if any(r.get("tipo") == "ErrorDescarga" for r in respuestas):
        return 502, "URL_INACCESIBLE"
    return 500, "ERROR_AGENTES"
