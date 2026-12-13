"""Avisos por correo con Amazon SNS (Parte 4 de la guía de AWS, opcional).

- En local (SNS_TOPIC_ARN vacío) no hace nada.
- En AWS publica en el tema ecoraee-avisos con el rol de la EC2; no hay claves en el código.
Si SNS falla, el cierre del dispositivo igual queda guardado: el aviso es informativo.
"""
import logging

from ecoraee_comun import config
from ecoraee_comun.aws import cliente

log = logging.getLogger("ecoraee.avisos")


def enviar(asunto: str, mensaje: str) -> bool:
    """Publica el aviso. Devuelve True si se envió."""
    if not config.SNS_TOPIC_ARN:
        return False
    try:
        cliente("sns").publish(TopicArn=config.SNS_TOPIC_ARN, Subject=asunto[:100], Message=mensaje)
        return True
    except Exception:                         # noqa: BLE001  el aviso nunca rompe la operación
        log.exception("No se pudo enviar el aviso SNS")
        return False


def nombre_de(usuario: dict) -> str:
    return " ".join(x for x in (usuario.get("nombres"), usuario.get("apellidos")) if x) or usuario.get("id_usuario")


def categoria_de(d: dict) -> str:
    return d.get("nombre_categoria") or d.get("id_categoria") or "-"


def dispositivo_cerrado(d: dict, usuario: dict) -> bool:
    """Aviso directo por SNS: lo usa el modo de una sola pieza (local o EVENTOS_TOPIC_ARN vacío)."""
    return enviar(
        f"EcoRAEE: trazabilidad cerrada de {d['id_dispositivo']}",
        "Se cerró la trazabilidad de un dispositivo en EcoRAEE Cloud.\n\n"
        f"Dispositivo: {d['id_dispositivo']}\n"
        f"Categoría: {categoria_de(d)}\n"
        f"Estado: {d.get('estado_actual')}\n"
        f"Cerrado por: {nombre_de(usuario)}\n",
    )
