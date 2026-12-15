"""Caché corta de la API (app/cache.py): guarda, vence, se apaga con 0 y se vacía al escribir."""
import time

from app import cache


def test_guarda_y_devuelve_copia():
    cache.limpiar()
    llamadas = []
    calc = lambda: llamadas.append(1) or {"n": len(llamadas)}
    v1, hit1 = cache.obtener("prueba", calc, ttl=60)
    v1["n"] = 99                               # modificar lo devuelto no cambia lo guardado
    v2, hit2 = cache.obtener("prueba", calc, ttl=60)
    assert (hit1, hit2) == (False, True) and v2 == {"n": 1} and len(llamadas) == 1


def test_vence_y_se_puede_apagar():
    cache.limpiar()
    cache.obtener("corto", lambda: 1, ttl=1)
    time.sleep(1.1)
    assert cache.obtener("corto", lambda: 2, ttl=1) == (2, False)
    assert cache.obtener("apagada", lambda: 3, ttl=0) == (3, False)
    assert cache.obtener("apagada", lambda: 4, ttl=0) == (4, False)


def test_limpiar_vacia_todo():
    cache.obtener("x", lambda: 1, ttl=60)
    cache.limpiar()
    assert cache.obtener("x", lambda: 2, ttl=60) == (2, False)
