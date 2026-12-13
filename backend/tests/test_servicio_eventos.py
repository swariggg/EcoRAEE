"""Servicio de eventos (Node.js) de punta a punta, sin cuenta de AWS: moto simula SNS y SQS en un servidor local.

operacion publica el evento con app.eventos -> SNS -> SQS -> servicio Node -> SNS avisos -> (cola de captura).
Se salta si no hay Node o no se hizo `npm install` en servicios/eventos."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

moto = pytest.importorskip("moto")
import boto3  # noqa: E402
from moto.server import ThreadedMotoServer  # noqa: E402

from ecoraee_comun import config
from app import eventos  # noqa: E402
from ecoraee_comun.aws import cliente as aws_cliente  # noqa: E402

SERVICIO = Path(__file__).resolve().parents[2] / "servicios" / "eventos"
pytestmark = pytest.mark.skipif(not shutil.which("node") or not (SERVICIO / "node_modules").exists(),
                                reason="Falta Node.js o `npm install` en servicios/eventos")
DISP = {"id_dispositivo": "DSP-007", "nombre_categoria": "Laptop", "estado_actual": "Cerrado"}
COO = {"id_usuario": "U-COO1", "nombres": "Coordinadora", "apellidos": "Uno"}


@pytest.fixture
def nube(monkeypatch):
    servidor = ThreadedMotoServer(port=0, verbose=False)
    servidor.start()
    host, puerto = servidor.get_host_and_port()
    url = f"http://{host}:{puerto}"
    for k, v in {"AWS_ACCESS_KEY_ID": "prueba", "AWS_SECRET_ACCESS_KEY": "prueba", "AWS_ENDPOINT_URL": url, "AWS_REGION": "us-east-1", "AWS_DEFAULT_REGION": "us-east-1"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(config, "AWS_REGION", "us-east-1")
    aws_cliente.cache_clear()
    yield url
    aws_cliente.cache_clear()
    servidor.stop()


def _tema_con_cola(sns, sqs, nombre):
    tema = sns.create_topic(Name=nombre)["TopicArn"]
    cola = sqs.create_queue(QueueName=f"{nombre}-cola")["QueueUrl"]
    arn = sqs.get_queue_attributes(QueueUrl=cola, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    sns.subscribe(TopicArn=tema, Protocol="sqs", Endpoint=arn)
    return tema, cola


def _correr_servicio(env_extra: dict) -> subprocess.CompletedProcess:
    import os
    return subprocess.run(["node", "index.js", "--una-vez"], cwd=SERVICIO, env={**os.environ, **env_extra},
                          capture_output=True, text=True, timeout=60)


def test_el_evento_de_cierre_llega_como_aviso(nube, monkeypatch):
    sns, sqs = boto3.client("sns"), boto3.client("sqs")
    t_eventos, c_eventos = _tema_con_cola(sns, sqs, "eventos")
    t_avisos, c_avisos = _tema_con_cola(sns, sqs, "avisos")
    monkeypatch.setattr(config, "EVENTOS_TOPIC_ARN", t_eventos)
    monkeypatch.setattr(config, "SNS_TOPIC_ARN", "")           # sin aviso directo: solo por el servicio

    assert eventos.dispositivo_cerrado(DISP, COO) is True
    sqs.send_message(QueueUrl=c_eventos, MessageBody=json.dumps({"tipo": "otra.cosa", "version": 1, "datos": {}}))  # se ignora
    sqs.send_message(QueueUrl=c_eventos, MessageBody="esto no es json")                                              # veneno: queda

    r = _correr_servicio({"EVENTOS_QUEUE_URL": c_eventos, "AVISOS_TOPIC_ARN": t_avisos})
    assert r.returncode == 0, r.stderr

    avisos = [json.loads(m["Body"]) for m in sqs.receive_message(QueueUrl=c_avisos, MaxNumberOfMessages=10).get("Messages", [])]
    assert len(avisos) == 1
    assert avisos[0]["Subject"] == "EcoRAEE: trazabilidad cerrada de DSP-007"
    assert "Laptop" in avisos[0]["Message"] and "Coordinadora Uno" in avisos[0]["Message"]
    assert "falló" in r.stderr + r.stdout and "tipo desconocido" in r.stderr + r.stdout   # el veneno se reporta y no se borra
    pendientes = int(sqs.get_queue_attributes(QueueUrl=c_eventos, AttributeNames=["All"])["Attributes"]["ApproximateNumberOfMessages"])
    assert pendientes + int(sqs.get_queue_attributes(QueueUrl=c_eventos, AttributeNames=["All"])["Attributes"]["ApproximateNumberOfMessagesNotVisible"]) == 1


def test_sin_tema_de_eventos_se_usa_el_aviso_directo(nube, monkeypatch):
    sns, sqs = boto3.client("sns"), boto3.client("sqs")
    t_avisos, c_avisos = _tema_con_cola(sns, sqs, "avisos")
    monkeypatch.setattr(config, "EVENTOS_TOPIC_ARN", "")
    monkeypatch.setattr(config, "SNS_TOPIC_ARN", t_avisos)
    assert eventos.dispositivo_cerrado(DISP, COO) is True
    assert len(sqs.receive_message(QueueUrl=c_avisos).get("Messages", [])) == 1
