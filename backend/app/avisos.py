"""Avisos por correo con Amazon SNS (Parte 4 de la guía de AWS, opcional).

- En local (SNS_TOPIC_ARN vacío) no hace nada.
- En AWS publica en el tema ecoraee-avisos con el rol de la EC2; no hay claves en el código.
Si SNS falla, el cierre del dispositivo igual queda guardado: el aviso es informativo.
"""
import logging

from . import config

log = logging.getLogger("ecoraee.avisos")
_sns = None


def _cliente():
    global _sns
    if _sns is None:
        import boto3                         # solo hace falta en AWS
        _sns = boto3.client("sns", region_name=config.AWS_REGION or None)
    return _sns


def enviar(asunto: str, mensaje: str) -> bool:
    """Publica el aviso. Devuelve True si se envió."""
    if not config.SNS_TOPIC_ARN:
        return False
    try:
        _cliente().publish(TopicArn=config.SNS_TOPIC_ARN, Subject=asunto[:100], Message=mensaje)
        return True
    except Exception:                         # noqa: BLE001  el aviso nunca rompe la operación
        log.exception("No se pudo enviar el aviso SNS")
        return False


def dispositivo_cerrado(d: dict, usuario: dict) -> bool:
    return enviar(
        f"EcoRAEE: trazabilidad cerrada de {d['id_dispositivo']}",
        "Se cerró la trazabilidad de un dispositivo en EcoRAEE Cloud.\n\n"
        f"Dispositivo: {d['id_dispositivo']}\n"
        f"Categoría: {d.get('nombre_categoria') or d.get('id_categoria') or '-'}\n"
        f"Estado: {d.get('estado_actual')}\n"
        f"Cerrado por: {' '.join(x for x in (usuario.get('nombres'), usuario.get('apellidos')) if x) or usuario.get('id_usuario')}\n",
    )
