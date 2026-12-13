"""Exporta los datos de SQL Server a un archivo SQL para cargarlos en PostgreSQL con psql.

Uso (desde la carpeta backend\\ con el entorno virtual activo, para tener pyodbc):
    python ..\\database\\postgres\\exportar_datos.py                      -> escribe 03_datos.sql en esta carpeta
    python ..\\database\\postgres\\exportar_datos.py salida.sql

Lee la base con las mismas variables de backend\\.env que usa la API (DB_SERVER, DB_NAME, DB_TRUSTED, DB_USER, DB_PASSWORD).
El archivo resultante usa COPY ... FROM STDIN (el formato más rápido de PostgreSQL) y se carga así:
    psql -h <endpoint-rds> -U postgres -d ecoraee -v ON_ERROR_STOP=1 -f 03_datos.sql
Durante la carga apaga los triggers de usuario (el historial y la auditoría ya vienen en los datos; si los triggers
corrieran, repetirían filas) y al final los vuelve a encender y ajusta los contadores de las columnas IDENTITY.
"""
import os
import re
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

os.environ.setdefault("DB_ENGINE", "sqlserver")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "librerias" / "ecoraee_comun" / "src"))
from ecoraee_comun.db import conectar  # noqa: E402

AQUI = Path(__file__).resolve().parent


def tablas_en_orden() -> list[str]:
    """El orden de 01_esquema.sql ya respeta las llaves foráneas (cada tabla va después de las que referencia)."""
    return re.findall(r"^CREATE TABLE (\w+)", (AQUI / "01_esquema.sql").read_text(encoding="utf-8"), re.M)


def campo(v) -> str:
    """Un valor en formato CSV de COPY: NULL = vacío sin comillas; el texto vacío y los demás textos van entre comillas."""
    if v is None:
        return ""
    if isinstance(v, (bytes, bytearray)):
        raise SystemExit("Hay una columna binaria: este exportador no la cubre.")
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, (datetime, date, Decimal)):
        return str(v)
    return '"' + str(v).replace('"', '""') + '"'


def main() -> None:
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "03_datos.sql"
    cn = conectar()
    tablas = tablas_en_orden()
    partes = ["-- Datos de EcoRAEE Cloud exportados desde SQL Server (generado por exportar_datos.py).",
              "-- Carga:  psql -h <endpoint-rds> -U postgres -d ecoraee -v ON_ERROR_STOP=1 -f 03_datos.sql",
              "SET client_encoding = 'UTF8';", "BEGIN;"]
    partes += [f"ALTER TABLE {t} DISABLE TRIGGER USER;" for t in tablas]
    identidades = []
    resumen = {}
    for t in tablas:
        cur = cn.cursor()
        cur.execute(f"SELECT * FROM {t}")
        cols = [c[0] for c in cur.description]
        filas = cur.fetchall()
        resumen[t] = len(filas)
        if not filas:
            continue
        cuerpo = "\n".join(",".join(campo(v) for v in f) for f in filas)
        partes.append(f"COPY {t} ({', '.join(cols)}) FROM STDIN WITH (FORMAT csv);")
        partes.append(cuerpo + "\n\\.")
        if t in ("auditoria", "indicador", "alerta"):
            identidades.append((t, cols[0]))
    for t, c in identidades:
        partes.append(f"SELECT setval(pg_get_serial_sequence('{t}', '{c}'), COALESCE((SELECT MAX({c}) FROM {t}), 1));")
    partes += [f"ALTER TABLE {t} ENABLE TRIGGER USER;" for t in tablas]
    partes.append("COMMIT;")
    destino.write_text("\n".join(partes) + "\n", encoding="utf-8")
    print(f"Escrito {destino} con {sum(resumen.values())} filas en {len(tablas)} tablas.")
    for t, n in resumen.items():
        print(f"  {t:<24}{n:>6}")


if __name__ == "__main__":
    main()
