"""Eventos del negocio hacia el servicio "eventos" (Node.js), por SNS y SQS.

El servicio que ocurre el hecho solo lo publica y sigue: no sabe quién lo atiende ni cómo (contrato en
servicios/eventos/README.md). Sin EVENTOS_TOPIC_ARN (local) se usa el aviso directo de avisos.py, que a su vez
no hace nada si SNS_TOPIC_ARN tampoco está."""
import json
import logging
from datetime import datetime, timezone

from ecoraee_comun import config
from . import avisos
from ecoraee_comun.aws import cliente

log = logging.getLogger("ecoraee.eventos")
VERSION = 1


def publicar(tipo: str, datos: dict) -> bool:
    """Publica {"tipo", "version", "ocurrio", "datos"} en el tema de eventos. Devuelve True si se publicó."""
    if not config.EVENTOS_TOPIC_ARN:
        return False
    cuerpo = {"tipo": tipo, "version": VERSION, "ocurrio": datetime.now(timezone.utc).isoformat(), "datos": datos}
    try:
        cliente("sns").publish(TopicArn=config.EVENTOS_TOPIC_ARN, Message=json.dumps(cuerpo, ensure_ascii=False),
                               MessageAttributes={"tipo": {"DataType": "String", "StringValue": tipo}})
        return True
    except Exception:                         # noqa: BLE001  un evento perdido nunca rompe la operación
        log.exception("No se pudo publicar el evento %s", tipo)
        return False


def dispositivo_cerrado(d: dict, usuario: dict) -> bool:
    datos = {"id_dispositivo": d["id_dispositivo"], "categoria": avisos.categoria_de(d),
             "estado": d.get("estado_actual"), "cerrado_por": avisos.nombre_de(usuario)}
    return publicar("dispositivo.cerrado", datos) or avisos.dispositivo_cerrado(d, usuario)
