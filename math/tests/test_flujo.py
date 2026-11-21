"""Pruebas del modelo de red (CP-07, CP-08, RN-05). No necesitan la base de datos.

Uso, desde la carpeta del repositorio:
    python -m pytest math/tests -v
"""
import sys
from pathlib import Path

import pytest

CARPETA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CARPETA))
from flujo_maximo import leer_red, resolver  # noqa: E402

DATASET = CARPETA / "dataset"


def test_red_pequena_coincide_con_calculo_manual():
    """CP-07: los tres caminos de la tabla de la sección 5.2 y el total de 14 kg."""
    r = resolver(leer_red(DATASET / "red_pequena.csv"))
    assert [c["nodos"] for c in r["caminos"]] == [["S", "A", "T"], ["S", "A", "L", "T"], ["S", "B", "L", "T"]]
    assert [c["aumento"] for c in r["caminos"]] == [5, 4, 5]
    assert r["total"] == 14


def test_red_pequena_corte_minimo():
    """CP-08: el corte 8 de la tabla, X = {S, A, B, L}, con A->T y L->T."""
    r = resolver(leer_red(DATASET / "red_pequena.csv"))
    assert r["corte"] == {("A", "T"), ("L", "T")}
    assert r["capacidad_corte"] == 14


ESPERADO = {
    "ESC-1": (140, {("LAB", "DIS"), ("FUN", "T"), ("REC", "T")}),
    "ESC-2": (145, {("FUN", "T"), ("REC", "T"), ("DIS", "T")}),
    "ESC-3": (140, {("LAB", "DIS"), ("FUN", "T"), ("REC", "T")}),
    "ESC-4": (145, {("NOR", "REC"), ("SUR", "REC"), ("LAB", "TAL"), ("LAB", "REC"), ("LAB", "DIS")}),
    "ESC-5": (180, {("NOR", "LAB"), ("SUR", "LAB"), ("NOR", "REC"), ("SUR", "REC")}),
}


@pytest.mark.parametrize("escenario", sorted(ESPERADO))
def test_escenarios(escenario):
    """RF-MD-05: flujo y corte de los 5 escenarios de la tabla de la sección 6."""
    aristas = leer_red(DATASET / f"{escenario}.csv")
    r = resolver(aristas)
    flujo, corte = ESPERADO[escenario]
    assert r["total"] == flujo
    assert r["corte"] == corte
    assert r["capacidad_corte"] == r["total"]          # teorema de flujo máximo y corte mínimo


@pytest.mark.parametrize("escenario", sorted(ESPERADO))
def test_capacidad_y_conservacion(escenario):
    """RN-05: 0 <= f(a) <= c(a) en toda arista, y lo que entra a un nodo intermedio sale de él."""
    aristas = leer_red(DATASET / f"{escenario}.csv")
    r = resolver(aristas)
    for u, v, c in aristas:
        assert 0 <= r["por_arista"][(u, v)] <= c
    nodos = {u for u, _, _ in aristas} | {v for _, v, _ in aristas}
    for n in nodos - {"S", "T"}:
        entra = sum(f for (u, v), f in r["por_arista"].items() if v == n)
        sale = sum(f for (u, v), f in r["por_arista"].items() if u == n)
        assert entra == sale
