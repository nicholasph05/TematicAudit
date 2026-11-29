# Servicio de agentes: AgenteGateway (con su API), AgenteSemantico y AgenteDiseno.
# Se construye desde la raíz del repo para poder copiar también la ontología.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ONTOLOGIA_PATH=/app/ontologia/tematicaudit.owl

WORKDIR /app

COPY agentes/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agentes/tematicaudit ./tematicaudit
COPY ontologia ./ontologia

RUN useradd --create-home --uid 1000 agente
USER agente

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=4s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/salud', timeout=3)"

CMD ["python", "-m", "tematicaudit.main"]
