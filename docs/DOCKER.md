# EcoRAEE Cloud con Docker

La aplicación se empaqueta en una imagen Docker (`Dockerfile` en la raíz). La misma imagen se usa en dos lugares:

- **En local**, con `docker-compose.yml`: levanta SQL Server 2022 y la aplicación, sin instalar Python, el driver ODBC ni SQL Server en la computadora.
- **En AWS**, cada EC2 del Auto Scaling construye la imagen y la ejecuta (plantilla `infrastructure/aws/cloudformation/ecoraee.yaml`). La base sigue en Amazon RDS, no en un contenedor.

## Requisitos

- Docker Desktop (Windows o Mac) con WSL 2 en Windows.
- Unos 4 GB de RAM libres: SQL Server usa cerca de 700 MB y la API unos 50 MB, más lo que usa Docker Desktop.

## Levantar el sistema en local

Desde la raíz del repositorio:

```bash
copy docker\env.ejemplo .env         # en Mac o Linux: cp docker/env.ejemplo .env
# Editar .env y poner claves propias
docker compose up -d --build
```

La primera vez tarda unos minutos: descarga las imágenes y carga la base con `01_DDL.sql`, `02_DML.sql` y `12_usuarios_demo.sql`. Después se abre **http://localhost:8000** y se entra con los usuarios de prueba (`coo1@ecoraee.test`, `EcoRaee2026!`). El puerto 1433 de SQL Server solo se publica en `127.0.0.1` (no se ve desde la red).

| Contenedor | Qué hace |
|---|---|
| `db` | SQL Server 2022 Express. Los datos quedan en el volumen `sqldata`. |
| `db-init` | Carga la base solo si no existe y crea el usuario `app_api` con permisos mínimos (el mismo script que en AWS). Termina cuando acaba. |
| `api` | FastAPI + frontend en el puerto 8000. Se conecta como `app_api`, no como `sa`. |

## Comandos útiles

```bash
docker compose ps                 # estado de los contenedores
docker compose logs -f api        # log de la API
docker compose down               # apagar (los datos se conservan)
docker compose down -v            # apagar y borrar la base (la próxima vez se carga de nuevo)
```

Para ver la base en SSMS: servidor `localhost,1433`, autenticación de SQL Server, usuario `sa` y la clave de `MSSQL_SA_PASSWORD`.

## Por qué no se separó en microservicios

Se evaluó dividir la API en microservicios y se decidió mantener una sola API en un contenedor:

- Todos los módulos comparten la misma base y las mismas transacciones (traslados, transferencias, historial con triggers). Separarlos exigiría una base por servicio o una base compartida, y esta última anula la ventaja de los microservicios.
- Cada servicio necesitaría su propio contenedor, balanceo y despliegue en AWS, lo que sube el costo y la memoria (las EC2 son t3.micro con 1 GB).
- La API ya está separada por módulos (`backend/app/routers/`), así que se podría dividir más adelante si el sistema crece.
