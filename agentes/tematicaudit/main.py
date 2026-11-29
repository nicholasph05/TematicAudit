"""Arranque del servicio de agentes: conecta los 3 agentes a XMPP y levanta la API del
AgenteGateway en el mismo bucle de eventos."""
import logging

import spade
import uvicorn

from . import config
from .agentes import AgenteDiseno, AgenteGateway, AgenteSemantico
from .api import app


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    for ruidoso in ("slixmpp", "spade", "httpx", "pyjabber"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)

    semantico = AgenteSemantico(config.JID_SEMANTICO, config.XMPP_PASSWORD)
    diseno = AgenteDiseno(config.JID_DISENO, config.XMPP_PASSWORD)
    gateway = AgenteGateway(config.JID_COORDINADOR, config.XMPP_PASSWORD)
    agentes = [semantico, diseno, gateway]
    for agente in agentes:
        await agente.iniciar()

    app.state.gateway = gateway
    app.state.agentes = agentes
    servidor = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=config.API_PUERTO, log_level="info"))
    try:
        await servidor.serve()
    finally:
        for agente in agentes:
            await agente.stop()


if __name__ == "__main__":
    spade.run(main())
