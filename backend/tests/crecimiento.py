"""Escenario de crecimiento (RNF-05): agrega centros, una categoría nueva y miles de equipos
usando solo la API (sin cambiar código ni esquema) y compara los tiempos antes y después.

Uso, con la API encendida en http://localhost:8000:
    python tests/crecimiento.py            # 2000 equipos nuevos
    python tests/crecimiento.py 5000       # otra cantidad

Escribe datos de prueba en la base. Al terminar, vuelva a ejecutar 01_esquema, 02_datos y
05_usuarios_demo para dejar la base de la demo como estaba.
"""
import json
import sys
import time
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

from carga import BASE, OBJETIVO_P95_MS, OPERACIONES, medir, percentil, token

POR_SOLICITUD = 200          # máximo que acepta POST /api/solicitudes
CENTROS_NUEVOS = 5


def pedir(metodo, ruta, cabecera, cuerpo=None):
    req = urllib.request.Request(BASE + ruta, json.dumps(cuerpo).encode() if cuerpo is not None else None,
                                 {**cabecera, "Content-Type": "application/json"}, method=metodo)
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def contar(cabecera):
    panel = pedir("GET", "/api/indicadores/tablero", cabecera)
    centros = pedir("GET", "/api/centros", cabecera)
    categorias = pedir("GET", "/api/catalogos/categorias", cabecera)
    return panel["total"], len(centros), len(categorias)


def tiempos(cabecera, n=100, hilos=5):
    filas = {}
    for ruta in OPERACIONES:
        medir(ruta, cabecera)
        with ThreadPoolExecutor(hilos) as ex:
            res = list(ex.map(lambda _: medir(ruta, cabecera), range(n)))
        filas[ruta] = (percentil([r[0] for r in res], 95), sum(not r[1] for r in res) / n * 100)
    return filas


def main():
    equipos = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    coo = {"Authorization": f"Bearer {token('coo1@ecoraee.test')}"}
    adm = {"Authorization": f"Bearer {token('admin@ecoraee.test')}"}
    gen = {"Authorization": f"Bearer {token('gen1@ecoraee.test')}"}

    antes_n = contar(coo)
    antes_t = tiempos(coo)
    inicio = time.perf_counter()

    sufijo = uuid.uuid4().hex[:4]
    categoria = pedir("POST", "/api/catalogos/categorias", adm, {"nombre_categoria": f"Consolas {sufijo}"})
    marca = pedir("POST", "/api/catalogos/marcas", adm,
                  {"nombre_marca": f"Marca {sufijo}", "categorias": [categoria["id_categoria"], "CAT-CEL"]})
    por_centro = -(-equipos // CENTROS_NUEVOS)
    centros = [pedir("POST", "/api/centros", adm, {"id_tipo_centro": "TC-ACO", "nombre_centro": f"Acopio {sufijo}-{i + 1}",
                                                   "capacidad_unidades": por_centro + 50, "capacidad_volumetrica_m3": 200})["id_centro"]
               for i in range(CENTROS_NUEVOS)]

    hechos = 0
    while hechos < equipos:
        lote = min(POR_SOLICITUD, equipos - hechos, por_centro - hechos % por_centro)
        centro = centros[hechos // por_centro]
        dispositivos = [{"id_categoria": categoria["id_categoria"] if (hechos + i) % 4 == 0 else "CAT-CEL",
                         "id_marca": marca["id_marca"], "peso_kg": 0.3} for i in range(lote)]
        pedir("POST", "/api/solicitudes", gen, {"id_centro_destino": centro, "dispositivos": dispositivos})
        hechos += lote
    carga_s = time.perf_counter() - inicio

    despues_n = contar(coo)
    despues_t = tiempos(coo)

    print(f"Escenario de crecimiento: {equipos} equipos nuevos, {CENTROS_NUEVOS} centros y 1 categoría, solo con la API")
    print(f"Registro de los datos nuevos: {carga_s:.1f} s\n")
    print(f"{'':12} {'equipos':>8} {'centros':>8} {'categorías':>11}")
    print(f"{'antes':12} {antes_n[0]:>8} {antes_n[1]:>8} {antes_n[2]:>11}")
    print(f"{'después':12} {despues_n[0]:>8} {despues_n[1]:>8} {despues_n[2]:>11}\n")
    print(f"{'operación':32} {'p95 antes':>10} {'p95 después':>12} {'errores':>8}  estado (objetivo p95 <= {OBJETIVO_P95_MS} ms)")
    for ruta in OPERACIONES:
        p_antes, _ = antes_t[ruta]
        p_desp, err = despues_t[ruta]
        estado = "cumple" if p_desp <= OBJETIVO_P95_MS and err == 0 else "NO cumple"
        print(f"{ruta:32} {p_antes:10.0f} {p_desp:12.0f} {err:7.1f}%  {estado}")


if __name__ == "__main__":
    main()
