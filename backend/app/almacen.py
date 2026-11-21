"""Dónde se guardan los archivos de evidencia.

- En local (EVIDENCE_BUCKET vacío): en la carpeta backend/uploads. La base guarda local://uploads/<archivo>.
- En AWS (EVIDENCE_BUCKET con el nombre del bucket): en S3, bajo evidencias/. La base guarda
  s3://<bucket>/evidencias/<archivo>. La EC2 usa su rol IAM; no hay claves en el código ni en .env.
El bucket es privado: la API lee el archivo y lo entrega solo si RN-07 lo permite.
"""
from pathlib import Path

from . import config

_s3 = None


def _cliente():
    global _s3
    if _s3 is None:
        import boto3                         # solo hace falta en AWS
        _s3 = boto3.client("s3", region_name=config.AWS_REGION or None)
    return _s3


def _prefijo_s3() -> str:
    return f"s3://{config.EVIDENCE_BUCKET}/evidencias/"


def ruta_para(nombre: str) -> str:
    """Ruta que se registra en evidencia.url_s3 para un archivo nuevo."""
    return _prefijo_s3() + nombre if config.EVIDENCE_BUCKET else f"local://uploads/{nombre}"


def guardar(nombre: str, datos: bytes, tipo: str) -> None:
    if config.EVIDENCE_BUCKET:
        _cliente().put_object(Bucket=config.EVIDENCE_BUCKET, Key=f"evidencias/{nombre}",
                              Body=datos, ContentType=tipo)
        return
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (config.UPLOAD_DIR / nombre).write_bytes(datos)


def tiene_archivo(url: str) -> bool:
    """False para los datos de ejemplo de 02_datos.sql, que no tienen archivo real."""
    return url.startswith("local://") or bool(config.EVIDENCE_BUCKET) and url.startswith(_prefijo_s3())


def leer(url: str) -> tuple[bytes, str] | None:
    """Devuelve (contenido, extensión) o None si el archivo no existe."""
    nombre = url.split("/")[-1]
    if url.startswith("local://"):
        ruta = (config.UPLOAD_DIR / nombre).resolve()
        if config.UPLOAD_DIR.resolve() not in ruta.parents or not ruta.exists():
            return None
        return ruta.read_bytes(), ruta.suffix
    if config.EVIDENCE_BUCKET and url.startswith(_prefijo_s3()):
        try:
            obj = _cliente().get_object(Bucket=config.EVIDENCE_BUCKET, Key=f"evidencias/{nombre}")
        except _cliente().exceptions.NoSuchKey:
            return None
        return obj["Body"].read(), Path(nombre).suffix
    return None
