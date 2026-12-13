"""Conexión a la base de datos y funciones de ayuda para consultar.

Dos motores con el mismo código de la API (variable DB_ENGINE):
  sqlserver  SQL Server con pyodbc (local, con Windows o con usuario y contraseña).
  postgres   PostgreSQL con psycopg (AWS, Amazon RDS).
Las consultas se escriben una sola vez, con "?" como marcador. Para PostgreSQL se traducen las pocas
diferencias de sintaxis (ver _traducir) y los procedimientos se llaman con CALL.
"""
import re
from contextlib import contextmanager
from functools import lru_cache

from . import config

POSTGRES = config.DB_ENGINE == "postgres"

if POSTGRES:
    import psycopg
else:
    import pyodbc

_PREFERIDOS = ["ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"]


def driver_odbc() -> str:
    if POSTGRES:
        return "psycopg"
    if config.DB_DRIVER:
        return config.DB_DRIVER
    instalados = pyodbc.drivers()
    for d in _PREFERIDOS:
        if d in instalados:
            return d
    raise RuntimeError(
        "No se encontró un driver ODBC para SQL Server. Instale 'ODBC Driver 18 for SQL Server'."
    )


def cadena_conexion() -> str:
    drv = driver_odbc()
    partes = [f"DRIVER={{{drv}}}", f"SERVER={config.DB_SERVER}", f"DATABASE={config.DB_NAME}"]
    if config.DB_TRUSTED:
        partes.append("Trusted_Connection=yes")
    else:
        partes += [f"UID={config.DB_USER}", f"PWD={config.DB_PASSWORD}"]
    if drv.startswith("ODBC Driver 1"):
        # SQL Server local usa un certificado autofirmado.
        partes += ["Encrypt=yes", "TrustServerCertificate=yes"]
    return ";".join(partes) + ";"


# ---------------------------------------------------------------- PostgreSQL

_BOOLEANOS = r"(?:\w+\.)?(?:activo|en_corte_minimo|cierra_trazabilidad)"


@lru_cache(maxsize=512)
def _traducir(sql: str) -> str:
    """Pasa una consulta escrita para SQL Server a PostgreSQL. Solo cubre lo que la API usa."""
    s = sql.replace("%", "%%").replace("?", "%s")
    m = re.match(r"\s*EXEC\s+(\w+)\s*(.*)$", s, re.S | re.I)             # EXEC sp_x ?, ?  ->  CALL sp_x(%s, %s)
    if m:
        return f"CALL {m.group(1)}({m.group(2).strip()})"
    s = re.sub(r"\bISNULL\(", "COALESCE(", s, flags=re.I)
    s = re.sub(r"\bLEN\(", "LENGTH(", s, flags=re.I)
    s = re.sub(r"\bLIKE\b", "ILIKE", s, flags=re.I)                      # SQL Server compara sin distinguir mayúsculas
    s = re.sub(rf"({_BOOLEANOS})\s*=\s*1\b", r"\1 = TRUE", s, flags=re.I)  # columnas BIT -> BOOLEAN
    s = re.sub(rf"({_BOOLEANOS})\s*=\s*0\b", r"\1 = FALSE", s, flags=re.I)
    s = re.sub(r"\bDB_NAME\(\)", "current_database()", s, flags=re.I)
    s = s.replace("@@VERSION", "version()")
    return s


class _CursorPG:
    """Cursor con la misma interfaz mínima que pyodbc: execute, fetchall, description, rowcount, nextset."""

    def __init__(self, cur):
        self._c = cur

    def execute(self, sql, params=()):
        self._c.execute(_traducir(sql), tuple(params) if params else None)
        return self

    def fetchall(self):
        return self._c.fetchall()

    def fetchone(self):
        return self._c.fetchone()

    def nextset(self):
        return False

    @property
    def description(self):
        return self._c.description

    @property
    def rowcount(self):
        return self._c.rowcount


class _ConexionPG:
    def __init__(self, cn):
        self._cn = cn

    def cursor(self):
        return _CursorPG(self._cn.cursor())

    @property
    def autocommit(self):
        return self._cn.autocommit

    @autocommit.setter
    def autocommit(self, valor):
        self._cn.autocommit = valor

    def commit(self):
        self._cn.commit()

    def rollback(self):
        self._cn.rollback()

    def close(self):
        self._cn.close()


def conectar():
    if POSTGRES:
        cn = psycopg.connect(host=config.DB_SERVER, port=config.DB_PORT, dbname=config.DB_NAME, user=config.DB_USER,
                             password=config.DB_PASSWORD, sslmode=config.DB_SSLMODE, connect_timeout=10, autocommit=True)
        return _ConexionPG(cn)
    return pyodbc.connect(cadena_conexion(), autocommit=True, timeout=10)


def get_db():
    """Dependencia de FastAPI: una conexión por petición."""
    cn = conectar()
    try:
        yield cn
    finally:
        cn.close()


def _filas(cur) -> list[dict]:
    if cur.description is None:
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, fila)) for fila in cur.fetchall()]


def todos(cn, sql: str, *params) -> list[dict]:
    cur = cn.cursor()
    cur.execute(sql, params)
    return _filas(cur)


def uno(cn, sql: str, *params) -> dict | None:
    r = todos(cn, sql, *params)
    return r[0] if r else None


def ejecutar(cn, sql: str, *params) -> int:
    cur = cn.cursor()
    cur.execute(sql, params)
    n = cur.rowcount
    # Consumir resultados intermedios (procedimientos con varios SELECT/mensajes).
    while cur.nextset():
        pass
    return n


def donde(cond: list[str]) -> str:
    """Arma el WHERE de los listados con filtros opcionales ('' si no hay filtros)."""
    return (" WHERE " + " AND ".join(cond)) if cond else ""


def auditar(cn, tabla: str, operacion: str, detalle: str, id_usuario: str | None) -> None:
    """Deja constancia en la tabla auditoria (7.6). detalle se corta a 300 caracteres (largo de la columna)."""
    ejecutar(cn, "INSERT INTO auditoria (tabla_afectada, operacion, detalle, id_usuario) VALUES (?, ?, ?, ?)",
             tabla, operacion, detalle[:300], id_usuario)


@contextmanager
def transaccion(cn):
    """Agrupa varias sentencias en una sola transacción (todo o nada)."""
    cn.autocommit = False
    try:
        yield cn
        cn.commit()
    except Exception:
        cn.rollback()
        raise
    finally:
        cn.autocommit = True


def siguiente_id(cn, tabla: str, columna: str, prefijo: str, ancho: int = 3) -> str:
    """Genera el siguiente código (p. ej. S-005) a partir del mayor número existente.

    tabla y columna vienen siempre del código (nunca del usuario).
    """
    if POSTGRES:
        # Igual que en SQL Server, si dos peticiones eligen el mismo número la llave primaria rechaza la segunda.
        fila = uno(
            cn,
            f"SELECT MAX(CAST(SUBSTRING({columna} FROM ?) AS INT)) AS n FROM {tabla} WHERE {columna} ~ ?",
            len(prefijo) + 1, "^" + re.escape(prefijo) + "[0-9]+$",
        )
    else:
        fila = uno(
            cn,
            f"SELECT MAX(TRY_CAST(SUBSTRING({columna}, ?, 20) AS INT)) AS n "
            f"FROM {tabla} WITH (UPDLOCK, HOLDLOCK) WHERE {columna} LIKE ?",
            len(prefijo) + 1, prefijo + "%",
        )
    n = (fila["n"] or 0) + 1
    return f"{prefijo}{str(n).zfill(ancho)}"
