"""Arranca en local los 4 servicios de Python y el gateway, cada uno en su proceso (como en AWS).

    python levantar_servicios.py               # gateway en http://localhost:8000, servicios en 8101..8104
Cada servicio usa su propio usuario de SQL si definen SVC_<SERVICIO>_USER y SVC_<SERVICIO>_PASSWORD
(ver infrastructure/aws/cloudformation/usuarios_servicios.sql); si no, usa el DB_USER del .env. Ctrl+C los detiene."""
import os
import subprocess
import sys
import time

from app.gateway import PUERTO_BASE
from app.servicios import SERVICIOS

procesos = []
try:
    for i, nombre in enumerate(SERVICIOS):
        env = {**os.environ, "SERVICIO": nombre}
        usuario = os.environ.get(f"SVC_{nombre.upper()}_USER")
        if usuario:
            env.update(DB_TRUSTED="no", DB_USER=usuario, DB_PASSWORD=os.environ[f"SVC_{nombre.upper()}_PASSWORD"])
        procesos.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PUERTO_BASE + i)], env=env))
    procesos.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.gateway:app", "--port", os.environ.get("PUERTO", "8000")]))
    print("Servicios:", ", ".join(f"{n} -> {PUERTO_BASE + i}" for i, n in enumerate(SERVICIOS)), "| gateway -> http://localhost:8000")
    while all(p.poll() is None for p in procesos):
        time.sleep(1)
finally:
    for p in procesos:
        p.terminate()
