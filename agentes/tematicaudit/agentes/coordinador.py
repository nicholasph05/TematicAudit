"""AgenteGateway (JID coordinador@localhost): inicia el protocolo FIPA-Request con los
agentes Semántico y Diseño en paralelo, espera sus respuestas con timeout y entrega
el resultado para consolidarlo."""
import asyncio
import json
from uuid import uuid4

from spade.behaviour import CyclicBehaviour, OneShotBehaviour

from .. import config
from .base import AgenteBase, mensaje, registro

FINALES = {"inform", "failure", "not-understood", "refuse"}


class EnviarSolicitudes(OneShotBehaviour):
    def __init__(self, mensajes):
        super().__init__()
        self.mensajes = mensajes

    async def run(self):
        for m in self.mensajes:
            self.agent.anotar(m.thread, registro(m, de=str(self.agent.jid), direccion="envia"))
            await self.send(m)


class RecibirRespuestas(CyclicBehaviour):
    async def run(self):
        msg = await self.receive(timeout=5)
        if not msg:
            return
        self.agent.anotar(msg.thread, registro(msg))
        perf = msg.get_metadata("performative")
        clave = (msg.thread, str(msg.sender).split("/")[0])
        futuro = self.agent.pendientes.get(clave)
        if perf in FINALES and futuro and not futuro.done():
            try:
                cuerpo = json.loads(msg.body)
            except json.JSONDecodeError:
                cuerpo = {"error": "Respuesta no es JSON"}
            futuro.set_result((perf, cuerpo))


class AgenteGateway(AgenteBase):
    PARTICIPANTES = {"semantico": config.JID_SEMANTICO, "diseno": config.JID_DISENO}

    async def setup(self):
        self.pendientes: dict[tuple[str, str], asyncio.Future] = {}
        self.bitacoras: dict[str, list[dict]] = {}
        self.add_behaviour(RecibirRespuestas())

    def anotar(self, conversacion: str, entrada: dict) -> None:
        self.bitacoras.setdefault(conversacion, []).append(entrada)

    async def auditar(self, url: str, tematica: str, reglas: dict,
                      timeout: float = config.TIMEOUT_AGENTES) -> dict:
        conv = uuid4().hex[:12]
        loop = asyncio.get_running_loop()
        futuros = {}
        for nombre, jid in self.PARTICIPANTES.items():
            futuros[nombre] = self.pendientes[(conv, jid)] = loop.create_future()

        contenido = {"url": url, "tematica": tematica, "reglas": reglas}
        self.add_behaviour(EnviarSolicitudes(
            [mensaje(jid, "request", contenido, conv) for jid in self.PARTICIPANTES.values()]))

        await asyncio.wait(futuros.values(), timeout=timeout)

        respuestas = {}
        for nombre, futuro in futuros.items():
            jid = self.PARTICIPANTES[nombre]
            if futuro.done():
                perf, cuerpo = futuro.result()
                respuestas[nombre] = {"performativa": perf, **cuerpo}
            else:
                futuro.cancel()
                respuestas[nombre] = {"performativa": "timeout",
                                      "error": f"{jid} no respondió en {timeout:.0f} s"}
                self.anotar(conv, {"hora": None, "de": jid, "para": str(self.jid),
                                   "performativa": "timeout", "conversacion": conv})
            self.pendientes.pop((conv, jid), None)

        return {"conversacion": conv, "respuestas": respuestas,
                "bitacora": self.bitacoras.pop(conv, [])}
