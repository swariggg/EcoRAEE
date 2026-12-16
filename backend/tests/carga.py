"""Prueba de carga controlada (RNF-01): mide tiempos de respuesta de las operaciones principales.

Uso, con la API encendida en http://localhost:8000 (o la URL de ECORAEE_URL, por ejemplo el sitio de CloudFront):
    python tests/carga.py            # 200 pedidos por operación, 5 a la vez
    python tests/carga.py 500 10     # 500 pedidos, 10 a la vez

Solo hace lecturas, así que no cambia los datos. Muestra p50, p95, p99 y la tasa de errores.
"""
import json
import os
import statistics
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.environ.get("ECORAEE_URL", "http://localhost:8000").rstrip("/")
OBJETIVO_P95_MS = 500  # objetivo del equipo para operaciones de lectura
OPERACIONES = ["/api/panel", "/api/dispositivos?limite=121",   # la lista pide 120 por vez (RNF-05)
               "/api/dispositivos/DSP-001", "/api/solicitudes",
               "/api/centros", "/api/transferencias", "/api/red/escenarios"]


def token(correo):
    cuerpo = json.dumps({"correo": correo, "password": "EcoRaee2026!"}).encode()
    req = urllib.request.Request(f"{BASE}/api/auth/login", cuerpo, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)["token"]


def medir(ruta, cabecera):
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + ruta, headers=cabecera)) as r:
            r.read()
            ok = r.status == 200
    except Exception:
        ok = False
    return (time.perf_counter() - inicio) * 1000, ok


def percentil(datos, p):
    datos = sorted(datos)
    return datos[min(len(datos) - 1, int(round(p / 100 * (len(datos) - 1))))]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    hilos = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    cabecera = {"Authorization": f"Bearer {token('coo1@ecoraee.test')}"}
    print(f"{n} pedidos por operación, {hilos} concurrentes, objetivo p95 <= {OBJETIVO_P95_MS} ms\n")
    print(f"{'operación':32} {'p50':>7} {'p95':>7} {'p99':>7} {'errores':>8}  estado")
    for ruta in OPERACIONES:
        medir(ruta, cabecera)  # calentamiento
        with ThreadPoolExecutor(hilos) as ex:
            res = list(ex.map(lambda _: medir(ruta, cabecera), range(n)))
        t = [r[0] for r in res]
        errores = sum(not r[1] for r in res) / n * 100
        p95 = percentil(t, 95)
        estado = "cumple" if p95 <= OBJETIVO_P95_MS and errores == 0 else "NO cumple"
        print(f"{ruta:32} {statistics.median(t):7.0f} {p95:7.0f} {percentil(t, 99):7.0f} {errores:7.1f}%  {estado}")


if __name__ == "__main__":
    main()
