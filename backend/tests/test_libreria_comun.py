"""La librería común tiene versión propia y los servicios no llevan copias de su código."""
import re
from importlib.metadata import version
from pathlib import Path

import ecoraee_comun

RAIZ = Path(__file__).resolve().parents[2]
COMUN = ("config", "db", "seguridad", "errores", "aws", "almacen")


def test_version_instalada_figura_en_el_changelog():
    v = version("ecoraee-comun")
    assert ecoraee_comun.__version__ == v
    assert re.search(rf"^## {re.escape(v)}\b", (RAIZ / "librerias/ecoraee_comun/CHANGELOG.md").read_text(encoding="utf-8"), re.M)


def test_los_servicios_no_duplican_el_codigo_comun():
    assert not [m for m in COMUN if (RAIZ / "backend/app" / f"{m}.py").exists()]
