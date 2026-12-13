"""Configuración de la API. Los valores salen del archivo backend/.env (no se sube a Git).
La API se ejecuta desde la carpeta backend/ (o con ECORAEE_BASE apuntando a ella): de ahí salen .env, uploads/ y ../frontend."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(os.getenv("ECORAEE_BASE") or Path.cwd()).resolve()   # carpeta backend/
load_dotenv(BASE_DIR / ".env")

# ---- Base de datos: SQL Server en local, PostgreSQL en AWS (Amazon RDS). DB_ENGINE elige el motor. ----
DB_ENGINE = os.getenv("DB_ENGINE", "sqlserver").strip().lower()
if DB_ENGINE not in ("sqlserver", "postgres"):
    raise RuntimeError("DB_ENGINE debe ser 'sqlserver' o 'postgres'.")
DB_SERVER = os.getenv("DB_SERVER", "localhost")             # servidor SQL Server, o el endpoint de RDS en PostgreSQL
DB_PORT = int(os.getenv("DB_PORT", "5432" if DB_ENGINE == "postgres" else "1433"))
DB_NAME = os.getenv("DB_NAME") or ("ecoraee" if DB_ENGINE == "postgres" else "EcoRaEE_CLOUD")
DB_SSLMODE = os.getenv("DB_SSLMODE", "prefer")              # solo PostgreSQL; en RDS use "require"
# "yes" = autenticación de Windows. "no" = usuario y contraseña de SQL Server.
DB_TRUSTED = os.getenv("DB_TRUSTED", "yes").lower() in ("yes", "true", "1", "si", "sí")
DB_USER = os.getenv("DB_USER", "")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_DRIVER = os.getenv("DB_DRIVER", "")                      # vacío = se detecta solo

# ---- Servicio: "todos" = un solo proceso (local); identidad | operacion | evidencias | analitica (ver servicios.py) ----
SERVICIO = os.getenv("SERVICIO", "").strip().lower() or "todos"

# ---- Seguridad ----
JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_MINUTOS = int(os.getenv("JWT_MINUTOS", "120"))
INTENTOS_LOGIN_POR_MINUTO = 5
# Proxies delante de la API que agregan X-Forwarded-For: 0 en local, 2 en AWS (CloudFront + ALB).
PROXY_SALTOS = int(os.getenv("PROXY_SALTOS", "0"))

# ---- Evidencias: vacío = disco local (backend/uploads); con nombre = bucket de S3 (AWS) ----
EVIDENCE_BUCKET = os.getenv("EVIDENCE_BUCKET", "").strip()
AWS_REGION = os.getenv("AWS_REGION", "").strip()
# ---- Avisos: vacío = sin avisos; con el ARN del tema SNS = correo al cerrar un dispositivo (AWS) ----
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "").strip()
# ---- Eventos: con el ARN del tema de eventos, los hechos del negocio se publican ahí y los atiende el servicio "eventos" (Node.js) ----
EVENTOS_TOPIC_ARN = os.getenv("EVENTOS_TOPIC_ARN", "").strip()
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR / "uploads"))
MAX_MB_EVIDENCIA = 5
TIPOS_EVIDENCIA = {"image/jpeg": ".jpg", "image/png": ".png", "application/pdf": ".pdf"}

# ---- Frontend ----
FRONTEND_DIR = BASE_DIR.parent / "frontend"
CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5500,http://127.0.0.1:5500"
).split(",") if o.strip()]
