"""Lee la red de la base de datos (vista vw_red), exporta el dataset y ejecuta el algoritmo (CP-09).

Requisitos: la base EcoRaEE_CLOUD creada con 01, 02 y 05, y backend/.env configurado
(el mismo archivo que usa la API).

Uso, desde la carpeta del repositorio:
    python math/ejecutar_desde_bd.py

Escribe math/dataset/ESC-n.csv y math/resultados/resultados.txt. Para guardar una ejecución
en la base (tablas resultado y resultado_arista, sp_guardar_resultado_flujo) se usa el botón
"Ejecutar algoritmo" de la pantalla Red y flujo máximo, que llama a la API.
"""
import csv
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA.parent / "backend"))
sys.path.insert(0, str(CARPETA))
from app.db import conectar  # noqa: E402
from flujo_maximo import informe, leer_red  # noqa: E402


def corto(id_nodo):
    return id_nodo.removeprefix("N-")


def exportar(cn):
    cur = cn.cursor()
    cur.execute("SELECT id_escenario, nro_arista, id_nodo_origen, id_nodo_destino, capacidad_kg "
                "FROM vw_red ORDER BY id_escenario, nro_arista")
    redes = {}
    for esc, nro, u, v, c in cur.fetchall():
        redes.setdefault(esc, []).append((nro, corto(u), corto(v), float(c)))
    rutas = []
    for esc, filas in redes.items():
        ruta = CARPETA / "dataset" / f"{esc}.csv"
        with open(ruta, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["nro_arista", "origen", "destino", "capacidad_kg"])
            w.writerows(filas)
        rutas.append(ruta)
    return rutas


if __name__ == "__main__":
    with conectar() as cn:
        rutas = exportar(cn)
    rutas.insert(0, CARPETA / "dataset" / "red_pequena.csv")
    texto = "\n\n".join(informe(r.stem, leer_red(r)) for r in rutas)
    (CARPETA / "resultados" / "resultados.txt").write_text(texto + "\n", encoding="utf-8")
    print(texto)
