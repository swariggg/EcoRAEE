"""EcoRAEE Cloud - API (FastAPI).

Ejecutar desde la carpeta backend/:
    uvicorn app.main:app --reload
y abrir http://localhost:8000 (frontend). La documentación interactiva (/docs, /redoc, /openapi.json) está CERRADA por defecto:
solo se abre con la variable DOCS_PUBLICAS=1 (por ejemplo, al desarrollar). El contrato de cada servicio sale de docs/contratos/*.json.

Variable SERVICIO (ver servicios.py): vacía = "todos", un solo proceso con toda la API y el frontend (modo local);
identidad, operacion, evidencias o analitica = solo los routers de ese servicio (modo microservicios, en AWS).
"""
import logging
import os
import time

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from ecoraee_comun import config
from ecoraee_comun.db import driver_odbc, get_db, uno
from ecoraee_comun.errores import registrar_manejadores
from ecoraee_comun.seguridad import requiere
from . import cache
from .servicios import SERVICIOS, TODOS, routers_de

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="EcoRAEE Cloud API" + ("" if config.SERVICIO == TODOS else f" · servicio {config.SERVICIO}"),
    version="0.4.0",
    description="API de EcoRAEE Cloud: trazabilidad de RAEE con SQL Server."
                + ("" if config.SERVICIO == TODOS else " " + SERVICIOS[config.SERVICIO]["resumen"]),
    **({} if os.environ.get("DOCS_PUBLICAS") == "1" else {"docs_url": None, "redoc_url": None, "openapi_url": None}),
)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_credentials=False,
                   allow_methods=["*"], allow_headers=["Authorization", "Content-Type"])
registrar_manejadores(app)


log = logging.getLogger("ecoraee")


@app.middleware("http")
async def cache_y_tiempos(request, call_next):
    """Mide cada petición y evita archivos viejos del frontend.

    - Cabecera Server-Timing: en F12 > Red > Tiempos se ve cuánto tardó la API.
    - Peticiones de más de 1 s quedan avisadas en la consola de uvicorn.
    - El navegador revalida HTML, CSS y JS en cada carga (304 si no cambiaron).
    """
    inicio = time.perf_counter()
    respuesta = await call_next(request)
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and respuesta.status_code < 400:
        cache.limpiar()          # una escritura que terminó bien vacía la caché corta de este proceso
    ms = (time.perf_counter() - inicio) * 1000
    respuesta.headers["Server-Timing"] = f"app;dur={ms:.0f}"
    if ms > 1000:
        log.warning("Petición lenta: %s %s tardó %.0f ms", request.method, request.url.path, ms)
    if not request.url.path.startswith("/api"):
        respuesta.headers["Cache-Control"] = "no-cache"
    return respuesta

for modulo in routers_de(config.SERVICIO):
    app.include_router(modulo.router)


@app.middleware("http")
async def limitar_cuerpo_de_evidencias(request: Request, call_next):
    """Rechaza por Content-Length las subidas muy grandes sin recibirlas completas (el tope real de 5 MB se vuelve a revisar en el router)."""
    if request.method == "POST" and request.url.path == "/api/evidencias":
        largo = request.headers.get("content-length")
        if largo and largo.isdigit() and int(largo) > (config.MAX_MB_EVIDENCIA + 1) * 1024 * 1024:
            return JSONResponse({"detalle": f"El archivo supera {config.MAX_MB_EVIDENCIA} MB."}, status_code=413)
    return await call_next(request)


@app.get("/api/health", tags=["Salud"])
def salud(cn=Depends(get_db)):
    """El balanceador (en AWS) usa este endpoint: solo dice si la API y la base responden, sin datos de versión."""
    uno(cn, "SELECT 1 AS x")
    return {"estado": "ok"}


@app.get("/api/health/detalle", tags=["Salud"])
def salud_detalle(cn=Depends(get_db), _: dict = Depends(requiere("ADM"))):
    """Base, versión de SQL Server y driver: solo para el administrador."""
    fila = uno(cn, "SELECT DB_NAME() AS base, @@VERSION AS version")
    return {"estado": "ok", "base": fila["base"], "driver": driver_odbc(),
            "sql_server": fila["version"].split("\n")[0]}


# El frontend (HTML + JS) se sirve desde la misma API solo en modo local: en AWS lo entrega S3 con CloudFront.
if config.SERVICIO == TODOS and config.FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIR, html=True), name="frontend")
