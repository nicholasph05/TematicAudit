"""Base común de los agentes: conexión XMPP, mensajes FIPA-ACL y bitácora."""
import asyncio
import json
import logging
from datetime import datetime, timezone

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour
from spade.message import Message
from spade.template import Template

from .. import config

ONTOLOGIA_ACL = "tematicaudit"
LENGUAJE_ACL = "json"
log = logging.getLogger("tematicaudit.acl")


def mensaje(para: str, performativa: str, contenido: dict, conversacion: str) -> Message:
    msg = Message(to=para, body=json.dumps(contenido, ensure_ascii=False, default=str), thread=conversacion)
    msg.set_metadata("performative", performativa)
    msg.set_metadata("ontology", ONTOLOGIA_ACL)
    msg.set_metadata("language", LENGUAJE_ACL)
    return msg


def responder(original: Message, performativa: str, contenido: dict) -> Message:
    r = original.make_reply()
    r.body = json.dumps(contenido, ensure_ascii=False, default=str)
    r.set_metadata("performative", performativa)
    r.set_metadata("ontology", ONTOLOGIA_ACL)
    r.set_metadata("language", LENGUAJE_ACL)
    return r


def registro(msg: Message, de: str | None = None, direccion: str = "recibe") -> dict:
    """Entrada de bitácora ACL para un mensaje enviado o recibido."""
    entrada = {
        "hora": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "de": (de or str(msg.sender)).split("/")[0],
        "para": str(msg.to).split("/")[0],
        "performativa": msg.get_metadata("performative"),
        "conversacion": msg.thread,
    }
    log.info("[ACL %s] %s -> %s  %s  conv=%s", direccion.upper(), entrada["de"], entrada["para"],
             entrada["performativa"], entrada["conversacion"])
    return entrada


class AgenteBase(Agent):
    """El dominio del JID (localhost) es lógico; la conexión de red va a XMPP_HOST.
    Dentro de Docker, 'localhost' sería el propio contenedor, por eso se separan."""

    async def _async_connect(self) -> None:
        conectar = self.client.connect

        def conectar_al_servidor(host=None, port=5222, **kwargs):
            return conectar(host=config.XMPP_HOST, port=config.XMPP_PUERTO, **kwargs)

        self.client.connect = conectar_al_servidor
        # Prosody corre sin TLS dentro de la red interna de Docker. SCRAM es un mecanismo
        # de desafío-respuesta: la contraseña nunca viaja en claro, aun sin cifrado.
        self.client["feature_mechanisms"].unencrypted_scram = True
        await super()._async_connect()

    async def iniciar(self, intentos: int = 20, espera: float = 3.0) -> None:
        """Conecta con reintentos: al arrancar con Docker, Prosody puede tardar unos segundos."""
        for i in range(1, intentos + 1):
            try:
                await asyncio.wait_for(self.start(auto_register=False), timeout=15)
                logging.getLogger("tematicaudit").info("%s conectado a %s:%s", self.jid,
                                                       config.XMPP_HOST, config.XMPP_PUERTO)
                return
            except Exception as e:  # noqa: BLE001
                logging.getLogger("tematicaudit").warning("%s: intento %d/%d sin conexión (%s)",
                                                          self.jid, i, intentos, e.__class__.__name__)
                try:
                    await self.stop()
                except Exception:  # noqa: BLE001
                    pass
                await asyncio.sleep(espera)
        raise RuntimeError(f"{self.jid} no pudo conectarse a {config.XMPP_HOST}:{config.XMPP_PUERTO}")


class AtenderSolicitudes(CyclicBehaviour):
    """Protocolo FIPA-Request del lado del participante:
    request -> agree (acepta de inmediato) -> inform (resultado) | failure (error).
    Cada solicitud se procesa en su propia tarea para atender varias a la vez."""

    def __init__(self, procesar):
        super().__init__()
        self.procesar = procesar  # función síncrona (contenido) -> resultado
        self.tareas: set[asyncio.Task] = set()

    async def run(self):
        msg = await self.receive(timeout=5)
        if not msg:
            return
        registro(msg)
        try:
            contenido = json.loads(msg.body)
        except json.JSONDecodeError:
            await self._enviar(responder(msg, "not-understood", {"error": "Contenido JSON inválido"}))
            return
        await self._enviar(responder(msg, "agree", {"estado": "procesando"}))
        tarea = asyncio.create_task(self._trabajar(msg, contenido))
        self.tareas.add(tarea)
        tarea.add_done_callback(self.tareas.discard)

    async def _trabajar(self, msg, contenido):
        try:
            resultado = await asyncio.to_thread(self.procesar, contenido)
            await self._enviar(responder(msg, "inform", {"resultado": resultado}))
        except Exception as e:  # noqa: BLE001
            logging.getLogger("tematicaudit").exception("Error procesando %s", msg.thread)
            await self._enviar(responder(msg, "failure", {"error": str(e), "tipo": e.__class__.__name__}))

    async def _enviar(self, msg):
        registro(msg, de=str(self.agent.jid), direccion="envia")
        await self.send(msg)


def plantilla_request() -> Template:
    return Template(metadata={"performative": "request", "ontology": ONTOLOGIA_ACL})
