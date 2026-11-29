import json
from pathlib import Path

import pytest

from tematicaudit.ontologia import cargar

AQUI = Path(__file__).parent
DEMO = AQUI.parent / "tematicaudit" / "demo"


@pytest.fixture(scope="session")
def reglas() -> dict:
    """Mismos documentos que carga mongo/init/init-db.js."""
    return {r["tematica"]: r for r in json.loads((AQUI / "reglas_tematicas.json").read_text("utf-8"))}


@pytest.fixture(scope="session")
def onto():
    return cargar()


@pytest.fixture(scope="session")
def demo():
    return lambda nombre: (DEMO / f"{nombre}.html").read_text("utf-8")
