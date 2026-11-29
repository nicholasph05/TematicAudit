"""Acceso a MongoDB: lectura de ReglasTematicas y escritura/consulta de Auditorias."""
from functools import lru_cache

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import DESCENDING, MongoClient

from . import config

RESUMEN = {"url": 1, "tematica": 1, "fecha": 1, "estado": 1, "alerta": 1, "puntuacionGlobal": 1,
           "duracionMs": 1, "semantico.puntaje": 1, "semantico.faltantes": 1,
           "diseno.puntaje": 1, "diseno.clasificacion": 1}


@lru_cache(maxsize=1)
def _db():
    if config.MONGO_URI.startswith("mongomock://"):
        import mongomock  # solo para pruebas
        return mongomock.MongoClient()[config.MONGO_DB]
    return MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000, tz_aware=True)[config.MONGO_DB]


def _serializar(doc: dict) -> dict:
    doc = dict(doc)
    doc["_id"] = str(doc["_id"])
    if hasattr(doc.get("fecha"), "isoformat"):
        doc["fecha"] = doc["fecha"].isoformat()
    if hasattr(doc.get("actualizado"), "isoformat"):
        doc["actualizado"] = doc["actualizado"].isoformat()
    return doc


def ping() -> bool:
    try:
        _db().command("ping")
        return True
    except Exception:
        return False


def tematicas() -> list[str]:
    return sorted(d["tematica"] for d in _db().ReglasTematicas.find({}, {"tematica": 1}))


def reglas(tematica: str) -> dict | None:
    doc = _db().ReglasTematicas.find_one({"tematica": tematica})
    return _serializar(doc) if doc else None


def guardar_auditoria(doc: dict) -> str:
    return str(_db().Auditorias.insert_one(dict(doc)).inserted_id)


def listar_auditorias(limite: int = 20, url: str | None = None) -> list[dict]:
    filtro = {"url": url} if url else {}
    cursor = _db().Auditorias.find(filtro, RESUMEN).sort("fecha", DESCENDING).limit(limite)
    return [_serializar(d) for d in cursor]


def obtener_auditoria(id_: str) -> dict | None:
    try:
        doc = _db().Auditorias.find_one({"_id": ObjectId(id_)})
    except InvalidId:
        return None
    return _serializar(doc) if doc else None
