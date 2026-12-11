"""Reglas de la arquitectura por servicios: caja negra entre routers y mapa de rutas coherente con el código."""
import ast
from pathlib import Path

import pytest

from app import servicios
from app.servicios import SERVICIOS, TODOS, routers_de, servicio_de

ROUTERS = Path(__file__).resolve().parents[1] / "app" / "routers"


def _importaciones(archivo: Path) -> set[str]:
    nombres = set()
    for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
        if isinstance(nodo, ast.ImportFrom):
            nombres.add(("." * nodo.level) + (nodo.module or ""))
            nombres.update(("." * nodo.level) + (nodo.module or "") + "." + a.name for a in nodo.names)
        elif isinstance(nodo, ast.Import):
            nombres.update(a.name for a in nodo.names)
    return nombres


@pytest.mark.parametrize("archivo", sorted(p for p in ROUTERS.glob("*.py") if p.stem != "__init__"), ids=lambda p: p.stem)
def test_ningun_router_importa_a_otro_router(archivo):
    """Caja negra: lo que dos routers comparten vive en módulos comunes (db, seguridad, equipos...), nunca en otro router."""
    otros = {p.stem for p in ROUTERS.glob("*.py")} - {"__init__", archivo.stem}
    malos = [i for i in _importaciones(archivo) if i.lstrip(".").split(".")[0] in otros and i.startswith(".") and not i.startswith("..")
             or i.startswith("app.routers.")]
    assert not malos, f"{archivo.name} importa routers: {malos}"


def test_cada_router_pertenece_a_un_solo_servicio():
    asignados = [r for s in SERVICIOS.values() for r in s["routers"]]
    assert sorted(asignados) == sorted(p.stem for p in ROUTERS.glob("*.py") if p.stem != "__init__")
    assert len(asignados) == len(set(asignados))


def test_los_prefijos_declarados_son_los_de_las_rutas_reales():
    for nombre, s in SERVICIOS.items():
        reales = {"/".join(r.path.split("/")[:3]) for m in routers_de(nombre) for r in m.router.routes}
        assert reales <= set(s["prefijos"]), f"{nombre}: rutas sin prefijo declarado {reales - set(s['prefijos'])}"
        assert all(servicio_de(r) == nombre for r in reales)


def test_servicio_de_reparte_como_el_balanceador():
    assert servicio_de("/api/auth/login") == "identidad"
    assert servicio_de("/api/dispositivos/DSP-001") == "operacion"
    assert servicio_de("/api/evidencias") == "evidencias"
    assert servicio_de("/api/red/escenarios/ESC-1/ejecutar") == "analitica"
    assert servicio_de("/api/nada") is None and servicio_de("/api/centrosX") is None


def test_un_servicio_solo_carga_sus_routers():
    modulos = routers_de("evidencias")
    assert [m.__name__.split(".")[-1] for m in modulos] == ["evidencias"]
    assert len(routers_de(TODOS)) == 9 and servicios.TODOS == "todos"
