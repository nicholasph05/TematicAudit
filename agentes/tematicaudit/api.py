"""Endpoint interno del AgenteGateway (FastAPI). Lo consume el API Gateway de Express
y también se puede probar directamente con Postman o cURL."""
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import repositorio
from .consolidar import codigo_http_fallo, consolidar
from .descarga import ErrorDescarga, validar_url

app = FastAPI(title="TematicAudit — AgenteGateway", version="2.0.0")
app.mount("/demo", StaticFiles(directory=Path(__file__).parent / "demo", html=True), name="demo")


class SolicitudAuditoria(BaseModel):
    url: str = Field(..., examples=["http://localhost:8000/demo/clinica-ok.html"])
    tematica: str = Field(..., examples=["Salud"])


def _gateway():
    g = getattr(app.state, "gateway", None)
    if g is None or not g.is_alive():
        raise HTTPException(503, {"error": "AGENTES_NO_DISPONIBLES",
                                  "detalle": "El AgenteGateway no está conectado a XMPP"})
    return g


@app.get("/salud")
async def salud():
    agentes = {a.name: a.is_alive() for a in getattr(app.state, "agentes", [])}
    return {"mongo": await run_in_threadpool(repositorio.ping), "agentes": agentes}


@app.get("/tematicas")
async def tematicas():
    return await run_in_threadpool(repositorio.tematicas)


@app.post("/auditar")
async def auditar(s: SolicitudAuditoria):
    try:
        validar_url(s.url)
    except ErrorDescarga as e:
        raise HTTPException(400, {"error": "URL_INVALIDA", "detalle": str(e)}) from e
    reglas = await run_in_threadpool(repositorio.reglas, s.tematica)
    if reglas is None:
        disponibles = await run_in_threadpool(repositorio.tematicas)
        raise HTTPException(400, {"error": "TEMATICA_DESCONOCIDA",
                                  "detalle": f"Temáticas disponibles: {', '.join(disponibles)}"})

    inicio = datetime.now(timezone.utc)
    salida = await _gateway().auditar(s.url, s.tematica, reglas)
    doc = consolidar(s.url, s.tematica, reglas, salida, inicio)

    if doc["estado"] == "fallida":
        codigo, error = codigo_http_fallo(salida)
        return JSONResponse(status_code=codigo, content={
            "detail": {"error": error, "detalle": "; ".join(dict.fromkeys(v for v in doc["errores"].values() if v)),
                       "conversacion": doc["conversacion"], "bitacoraACL": doc["bitacoraACL"]}})

    doc["_id"] = await run_in_threadpool(repositorio.guardar_auditoria, doc)
    doc["fecha"] = doc["fecha"].isoformat()
    return doc


@app.get("/auditorias")
async def auditorias(limite: int = Query(20, ge=1, le=100), url: str | None = None):
    return await run_in_threadpool(repositorio.listar_auditorias, limite, url)


@app.get("/auditorias/{id_}")
async def auditoria(id_: str):
    doc = await run_in_threadpool(repositorio.obtener_auditoria, id_)
    if doc is None:
        raise HTTPException(404, {"error": "NO_ENCONTRADA", "detalle": f"No existe la auditoría {id_}"})
    return doc
