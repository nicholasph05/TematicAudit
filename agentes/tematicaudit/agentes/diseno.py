"""AgenteDiseno: descarga la página y sus hojas de estilo y evalúa el diseño con lógica difusa."""
from .. import descarga, estilos, motor_difuso
from .base import AgenteBase, AtenderSolicitudes, plantilla_request


def analizar(contenido: dict) -> dict:
    pagina = descarga.descargar(contenido["url"], con_css=True)
    return motor_difuso.analizar(estilos.extraer(pagina.html, pagina.css_externo), contenido["reglas"])


class AgenteDiseno(AgenteBase):
    async def setup(self):
        self.add_behaviour(AtenderSolicitudes(analizar), plantilla_request())
