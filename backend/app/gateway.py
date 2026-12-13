"""Gateway local: hace lo que en AWS hacen CloudFront y el balanceador. Reparte /api/* entre los servicios según
servicios.py y entrega el frontend (en AWS lo entrega S3). Solo para desarrollo y pruebas con los servicios separados.

    python levantar_servicios.py          # arranca los 4 servicios y este gateway en http://localhost:8000
"""
import os

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse

from ecoraee_comun import config
from .servicios import SERVICIOS, servicio_de

PUERTO_BASE = int(os.getenv("PUERTO_SERVICIOS", "8101"))
DESTINOS = {nombre: os.getenv(f"URL_{nombre.upper()}", f"http://127.0.0.1:{PUERTO_BASE + i}") for i, nombre in enumerate(SERVICIOS)}
SIN_REENVIAR = {"host", "content-length", "connection", "transfer-encoding"}

app = FastAPI(title="EcoRAEE Cloud · gateway local", docs_url=None, redoc_url=None, openapi_url=None)
http = httpx.AsyncClient(timeout=60)


@app.api_route("/api/{ruta:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def a_los_servicios(ruta: str, request: Request):
    servicio = servicio_de("/api/" + ruta)
    if not servicio:
        return JSONResponse({"detalle": "Not Found"}, status_code=404)
    destino = DESTINOS[servicio] + request.url.path + (f"?{request.url.query}" if request.url.query else "")
    cabeceras = {k: v for k, v in request.headers.items() if k.lower() not in SIN_REENVIAR}
    try:
        r = await http.request(request.method, destino, headers=cabeceras, content=await request.body())
    except httpx.HTTPError:
        return JSONResponse({"detalle": f"El servicio {servicio} no responde.", "codigo": 0}, status_code=502)
    return Response(r.content, status_code=r.status_code,
                    headers={k: v for k, v in r.headers.items() if k.lower() not in SIN_REENVIAR | {"content-encoding"}},
                    media_type=r.headers.get("content-type"))


@app.get("/{ruta:path}")
def frontend(ruta: str):
    """Archivos del frontend; lo que no existe devuelve la página de error (como CloudFront con S3)."""
    base = config.FRONTEND_DIR.resolve()
    archivo = (base / (ruta or "index.html")).resolve()
    if archivo.is_dir():
        archivo = archivo / "index.html"
    if base in archivo.parents and archivo.is_file():
        return FileResponse(archivo, headers={"Cache-Control": "no-cache"})
    return FileResponse(base / "error.html", status_code=404)
