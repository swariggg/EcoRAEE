"""Ejecuta Edmonds-Karp sobre un archivo CSV de la carpeta dataset (RF-MD-04).

Uso, desde la carpeta del repositorio:
    python math/flujo_maximo.py math/dataset/ESC-1.csv
    python math/flujo_maximo.py "math/dataset/red a mano.csv"

El algoritmo es el mismo que usa la API (backend/app/flujo.py); aquí se lee la red
desde un CSV con las columnas nro_arista, origen, destino, capacidad_kg.
"""
import csv
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))
from app.flujo import edmonds_karp  # noqa: E402

FUENTE, SUMIDERO = "S", "T"


def leer_red(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return [(r["origen"], r["destino"], float(r["capacidad_kg"])) for r in csv.DictReader(f)]


def resolver(aristas):
    total, por_arista, corte, caminos = edmonds_karp(aristas, FUENTE, SUMIDERO)
    return {"total": total, "por_arista": por_arista, "corte": corte, "caminos": caminos,
            "capacidad_corte": sum(c for u, v, c in aristas if (u, v) in corte)}


def informe(nombre, aristas):
    r = resolver(aristas)
    lineas = [f"== {nombre} ==", "Caminos de aumento (BFS):"]
    acumulado = 0
    for i, c in enumerate(r["caminos"], 1):
        acumulado += c["aumento"]
        lineas.append(f"  {i}. {' -> '.join(c['nodos'])}  aumento {c['aumento']:g}  acumulado {acumulado:g}")
    lineas.append("Flujo por arista:")
    for u, v, cap in aristas:
        f = r["por_arista"][(u, v)]
        marca = "  CORTE" if (u, v) in r["corte"] else ("  saturada" if f == cap else "")
        lineas.append(f"  {u:>4} -> {v:<4} {f:7.1f} / {cap:7.1f}{marca}")
    lineas.append(f"Flujo máximo = {r['total']:g} kg/semana")
    lineas.append(f"Corte mínimo = {' + '.join(f'{u}->{v}' for u, v, _ in aristas if (u, v) in r['corte'])}"
                  f" = {r['capacidad_corte']:g} kg/semana")
    return "\n".join(lineas)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for ruta in sys.argv[1:]:
        print(informe(Path(ruta).stem, leer_red(ruta)))
        print()
