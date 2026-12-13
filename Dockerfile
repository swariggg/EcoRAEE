# EcoRAEE Cloud - imagen de la aplicación (API FastAPI).
# Se construye desde la raíz del repositorio:
#   docker build -t ecoraee-api .                              imagen completa (API + frontend, modo local)
#   docker build --build-arg SERVICIO=operacion -t ecoraee-operacion .   imagen de un solo servicio
# Con SERVICIO (identidad, operacion, evidencias o analitica) la imagen lleva solo los routers de ese servicio
# (ver backend/app/servicios.py) y solo las librerías que ese servicio usa. docker/construir_imagenes.sh arma las cuatro.
ARG SERVICIO=todos

# Etapa 1: deja solo el código que le toca a la imagen (sin los routers de otros servicios ni el frontend).
FROM python:3.12-slim-bookworm AS codigo
ARG SERVICIO
COPY backend/app /app/backend/app
COPY frontend /app/frontend
RUN cd /app/backend && python - <<'PY'
import os, pathlib
from app.servicios import SERVICIOS
servicio = os.environ.get("SERVICIO", "todos")
if servicio != "todos":
    propios = {f"{n}.py" for n in SERVICIOS[servicio]["routers"]} | {"__init__.py"}
    for f in pathlib.Path("app/routers").glob("*.py"):
        if f.name not in propios:
            f.unlink()
    pathlib.Path("app/gateway.py").unlink()
PY
RUN if [ "$SERVICIO" != "todos" ]; then rm -rf /app/frontend && mkdir /app/frontend; fi

# Etapa 2: la imagen final.
FROM python:3.12-slim-bookworm
ARG SERVICIO
ENV SERVICIO=$SERVICIO

# Driver ODBC 18 de Microsoft: pyodbc lo necesita para hablar con SQL Server (local). Con DB_ENGINE=postgres (AWS) no se usa,
# pero la misma imagen sirve para los dos motores.
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl gnupg ca-certificates unixodbc \
 && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
      | gpg --dearmor -o /usr/share/keyrings/microsoft.gpg \
 && echo "deb [signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" \
      > /etc/apt/sources.list.d/mssql-release.list \
 && apt-get update \
 && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
 && apt-get purge -y curl gnupg && apt-get autoremove -y \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app/backend

# Primero las dependencias: si solo cambia el código, Docker reutiliza esta capa.
# La librería común se instala con una versión fija (ver librerias/ecoraee_comun/CHANGELOG.md).
# Cada servicio instala solo lo que usa: boto3 (S3 y SNS) lo necesitan operacion y evidencias.
COPY librerias/ecoraee_comun /app/librerias/ecoraee_comun
COPY backend/requirements.txt .
RUN case "$SERVICIO" in identidad|analitica) extra="[sqlserver,postgres]" ;; *) extra="[aws,sqlserver,postgres]" ;; esac \
 && grep -v -E '^(pytest|httpx|moto|-e|#)' requirements.txt > req-imagen.txt \
 && pip install --no-cache-dir -r req-imagen.txt "/app/librerias/ecoraee_comun$extra" && rm req-imagen.txt

COPY --from=codigo /app/backend/app ./app
COPY --from=codigo /app/frontend /app/frontend

# Usuario sin privilegios: la API no corre como root.
RUN useradd --create-home ecoraee && mkdir -p /app/backend/uploads && chown -R ecoraee /app/backend/uploads
USER ecoraee

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=4)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
