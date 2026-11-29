"""AgenteSemantico: descarga la página, extrae sus metadatos y los valida contra la ontología."""
from .. import descarga, motor_semantico, ontologia
from .base import AgenteBase, AtenderSolicitudes, plantilla_request


def analizar(contenido: dict) -> dict:
    pagina = descarga.descargar(contenido["url"])
    return motor_semantico.analizar(pagina.html, contenido["tematica"], contenido["reglas"],
                                    ontologia.cargar())


class AgenteSemantico(AgenteBase):
    async def setup(self):
        ontologia.cargar()  # carga el .owl una sola vez al iniciar
        self.add_behaviour(AtenderSolicitudes(analizar), plantilla_request())
