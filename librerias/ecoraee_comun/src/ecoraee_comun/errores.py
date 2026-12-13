"""Manejo de errores: convierte los errores de SQL Server y de validación en
respuestas JSON claras en español: {"detalle": "...", "codigo": ...}."""
import logging
import re

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException

from . import config

if config.DB_ENGINE == "postgres":
    import psycopg
    ErrorBD = psycopg.Error
else:
    import pyodbc
    ErrorBD = pyodbc.Error

log = logging.getLogger("ecoraee")
PAGINA_ERROR = config.FRONTEND_DIR / "error.html"

# Mensajes amigables para las restricciones CHECK con nombre.
RESTRICCIONES = {
    "ck_centro_capacidad": "RN-06: el centro no tiene capacidad disponible (o la nueva capacidad es menor que su ocupación).",
    "ck_rn08_fecha": "RN-08: no se puede cerrar la transferencia sin fecha de confirmación.",
    "ck_movimiento_fecha": "RN-03: un movimiento cerrado necesita fecha de recepción.",
    "chk_evidencia_origen": "La evidencia debe respaldar exactamente una operación.",
}

_NUM = re.compile(r"\((\d+)\)\s*\(SQL")


def _mensaje_sql(exc: "pyodbc.Error") -> tuple[int | None, str]:
    texto = str(exc.args[1] if len(exc.args) > 1 else exc)
    m = _NUM.search(texto)
    numero = int(m.group(1)) if m else None
    # El primer mensaje del servidor está después de "[SQL Server]".
    msg = texto.split("[SQL Server]")[1] if "[SQL Server]" in texto else texto
    msg = _NUM.split(msg)[0].strip()
    return numero, msg


def traducir_error_pg(exc) -> tuple[int, str, int | None]:
    """Errores de PostgreSQL a la misma respuesta que da SQL Server (mismos códigos de estado y mensajes)."""
    estado = getattr(exc, "sqlstate", None) or ""
    d = getattr(exc, "diag", None)
    msg = (d.message_primary if d else None) or str(exc)
    if isinstance(exc, (psycopg.OperationalError, psycopg.InterfaceError)) and not estado.startswith(("23", "40", "P0")):
        return 503, "No se pudo conectar con la base de datos. Revise que el servicio esté encendido y el archivo .env.", None
    if estado == "P0001":                                    # regla de negocio: regla(codigo, mensaje) en 02_programables.sql
        detalle = (d.message_detail if d else None) or ""
        return 409, msg, int(detalle) if detalle.isdigit() else None
    if estado == "23505":
        return 409, "Ya existe un registro con ese valor (dato duplicado).", 2627
    if estado == "23503":
        if d and "update or delete" in (d.message_primary or ""):
            return 409, "No se puede eliminar: hay otros registros que dependen de este.", 547
        return 400, "Uno de los datos hace referencia a un registro que no existe.", 547
    if estado == "23514":
        nombre = (d.constraint_name if d else None) or ""
        if nombre in RESTRICCIONES:
            return 409, RESTRICCIONES[nombre], 547
        return 400, f"Un dato no cumple las reglas de la base de datos ({nombre}).", 547
    if estado in ("40001", "40P01"):
        return 409, "La operación fue revertida por una regla de negocio.", 3609
    log.exception("Error SQL no controlado")
    return 500, "Error en la base de datos.", None


def traducir_error_sql(exc) -> tuple[int, str, int | None]:
    if config.DB_ENGINE == "postgres":
        return traducir_error_pg(exc)
    numero, msg = _mensaje_sql(exc)
    estado = exc.args[0] if exc.args else ""
    if isinstance(exc, (pyodbc.OperationalError, pyodbc.InterfaceError)) or str(estado).startswith("08"):
        return 503, "No se pudo conectar con SQL Server. Revise que el servicio esté encendido y el archivo .env.", numero
    if numero and 50000 <= numero < 51000:
        return 409, msg, numero                       # regla de negocio (THROW de triggers y procedimientos)
    if numero in (2627, 2601):
        return 409, "Ya existe un registro con ese valor (dato duplicado).", numero
    if numero == 547:
        if "DELETE" in msg:
            return 409, "No se puede eliminar: hay otros registros que dependen de este.", numero
        if "FOREIGN KEY" in msg:
            return 400, "Uno de los datos hace referencia a un registro que no existe.", numero
        if "CHECK" in msg:
            # Se busca el nombre de la restricción sin depender del idioma de SQL Server
            # (en inglés: constraint "x"; en español: restricción CHECK "x").
            nombre = next((n for n in RESTRICCIONES if n in msg), "")
            if nombre:
                return 409, RESTRICCIONES[nombre], numero
            restr = re.search(r"""CHECK\s*(?:constraint\s*)?["'«]([^"'»]+)""", msg)
            nombre = restr.group(1) if restr else ""
            return 400, f"Un dato no cumple las reglas de la base de datos ({nombre}).", numero
    if numero == 3609:
        return 409, "La operación fue revertida por una regla de negocio.", numero
    log.exception("Error SQL no controlado")
    return 500, "Error en la base de datos.", numero


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(ErrorBD)
    async def _sql(_: Request, exc):
        status, msg, numero = traducir_error_sql(exc)
        return JSONResponse(status_code=status, content={"detalle": msg, "codigo": numero})

    @app.exception_handler(HTTPException)
    async def _http(request: Request, exc: HTTPException):
        # Una página del sitio que no existe (no la API) muestra la pantalla "Estás perdido".
        if exc.status_code == 404 and not request.url.path.startswith("/api") and PAGINA_ERROR.exists():
            return FileResponse(PAGINA_ERROR, status_code=404)
        return JSONResponse(status_code=exc.status_code, content={"detalle": exc.detail},
                            headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, exc: RequestValidationError):
        campos, detalle = [], "Datos inválidos."
        for e in exc.errors():
            loc = ".".join(str(x) for x in e.get("loc", []) if x not in ("body", "query", "path"))
            msg = e.get("msg", "")
            if e.get("type") == "value_error":            # validación propia (p. ej. peso fuera de rango tras convertir)
                msg = msg.removeprefix("Value error, ")
                detalle = msg
                if "peso" in msg.lower():
                    loc = f"{loc}.peso" if loc else "peso"
            campos.append({"campo": loc, "mensaje": msg})
        return JSONResponse(status_code=422, content={"detalle": detalle, "campos": campos})

    @app.exception_handler(Exception)
    async def _otro(_: Request, exc: Exception):
        log.exception("Error no controlado")
        return JSONResponse(status_code=500, content={"detalle": "Error interno del servidor."})
