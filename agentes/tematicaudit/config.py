"""Configuración leída de variables de entorno (ver docker-compose.yml y .env)."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent

# XMPP: el dominio de los JID es lógico ("localhost"); el host es donde está el servidor.
XMPP_DOMINIO = os.getenv("XMPP_DOMINIO", "localhost")
XMPP_HOST = os.getenv("XMPP_HOST", "localhost")
XMPP_PUERTO = int(os.getenv("XMPP_PUERTO", "5222"))
XMPP_PASSWORD = os.getenv("XMPP_PASSWORD", "cambiame")

JID_COORDINADOR = f"coordinador@{XMPP_DOMINIO}"
JID_SEMANTICO = f"semantico@{XMPP_DOMINIO}"
JID_DISENO = f"diseno@{XMPP_DOMINIO}"

# MongoDB ("mongomock://" usa una base en memoria, solo para pruebas)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27018")
MONGO_DB = os.getenv("MONGO_DB", "tematicaudit")

ONTOLOGIA_PATH = Path(os.getenv(
    "ONTOLOGIA_PATH", RAIZ.parent.parent / "ontologia" / "tematicaudit.owl"))

# Tiempo máximo que el coordinador espera a cada agente (segundos)
TIMEOUT_AGENTES = float(os.getenv("TIMEOUT_AGENTES", "45"))
# Descarga de páginas
TIMEOUT_DESCARGA = float(os.getenv("TIMEOUT_DESCARGA", "15"))
MAX_HOJAS_CSS = int(os.getenv("MAX_HOJAS_CSS", "6"))

API_PUERTO = int(os.getenv("API_PUERTO", "8000"))
