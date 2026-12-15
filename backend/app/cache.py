"""Caché corta en memoria para lecturas que piden todos y cambian poco.

- Se guarda el resultado de una consulta durante CACHE_TTL_SEG segundos (60 por defecto; 0 la apaga).
- Solo se guardan respuestas iguales para todos los usuarios que pasan el permiso:
  los catálogos y el tablero de indicadores (son agregados, sin datos personales).
  Los centros NO se guardan: su ocupación debe verse al instante.
- Cualquier escritura que termina bien en este mismo proceso (POST, PUT, PATCH o DELETE)
  vacía la caché (ver app/main.py). Otro servicio que escribe no la vacía: en ese caso el dato
  puede tardar hasta CACHE_TTL_SEG segundos en verse (por ejemplo, el tablero después de una transferencia).
- Cada respuesta lleva la cabecera X-Cache-API: HIT (salió de la caché) o MISS (se consultó la base).
  No se llama X-Cache porque CloudFront pone su propia X-Cache ("Miss from cloudfront") y taparía la nuestra.
"""
import copy
import os
import threading
import time
from typing import Any, Callable

TTL = int(os.environ.get("CACHE_TTL_SEG", "60"))
_datos: dict[str, tuple[float, Any]] = {}
_candado = threading.Lock()


def obtener(clave: str, calcular: Callable[[], Any], ttl: int | None = None) -> tuple[Any, bool]:
    """Devuelve (valor, salió_de_caché). Si no está o venció, llama a calcular() y lo guarda."""
    ttl = TTL if ttl is None else ttl
    if ttl <= 0:
        return calcular(), False
    ahora = time.monotonic()
    with _candado:
        guardado = _datos.get(clave)
        if guardado and guardado[0] > ahora:
            return copy.deepcopy(guardado[1]), True
    valor = calcular()
    with _candado:
        _datos[clave] = (ahora + ttl, copy.deepcopy(valor))
    return valor, False


def limpiar() -> None:
    with _candado:
        _datos.clear()


def marcar(respuesta, salio_de_cache: bool) -> None:
    respuesta.headers["X-Cache-API"] = "HIT" if salio_de_cache else "MISS"
