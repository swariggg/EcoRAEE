"""Clientes de AWS (S3, SNS) compartidos. Solo se crean si la app corre en AWS; en local no se usan.
Usan el rol IAM del equipo donde corre la API: no hay claves en el código ni en .env."""
from functools import lru_cache

from . import config


@lru_cache(maxsize=None)
def cliente(servicio: str):
    import boto3                         # solo hace falta en AWS
    return boto3.client(servicio, region_name=config.AWS_REGION or None)
