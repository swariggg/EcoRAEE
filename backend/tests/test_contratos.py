"""El contrato de cada servicio no cambia sin que alguien lo decida (docs/contratos/*.json)."""
import json

import pytest

from app.contratos import CARPETA, contrato_de
from app.servicios import SERVICIOS


@pytest.mark.parametrize("servicio", list(SERVICIOS))
def test_contrato_guardado_coincide(servicio):
    guardado = json.loads((CARPETA / f"{servicio}.json").read_text(encoding="utf-8"))
    assert contrato_de(servicio) == guardado, (
        f"El contrato de {servicio} cambió. Si es a propósito: cd backend && python -m app.contratos --escribir")
