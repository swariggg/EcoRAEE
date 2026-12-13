"""Aviso SNS al cerrar un dispositivo (Parte 4 de AWS), sin cuenta de AWS: moto simula SNS y SQS.

Comprueba que en local no se envía nada, que en AWS el mensaje llega al tema y que un fallo
de SNS no rompe el cierre.
"""
import json

import pytest

moto = pytest.importorskip("moto")
import boto3  # noqa: E402

from ecoraee_comun.aws import cliente as aws_cliente  # noqa: E402

from ecoraee_comun import config
from app import avisos  # noqa: E402

DISP = {"id_dispositivo": "DISP-001", "nombre_categoria": "Laptop", "estado_actual": "Cerrado"}
COO = {"id_usuario": "U-COO1", "nombres": "Coordinadora", "apellidos": "Uno"}


@pytest.fixture
def aws(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "prueba")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "prueba")
    monkeypatch.setattr(config, "AWS_REGION", "us-east-1")
    aws_cliente.cache_clear()
    with moto.mock_aws():
        yield
    aws_cliente.cache_clear()


def test_en_local_no_envia(monkeypatch):
    monkeypatch.setattr(config, "SNS_TOPIC_ARN", "")
    assert avisos.dispositivo_cerrado(DISP, COO) is False


def test_aviso_llega_al_tema(aws, monkeypatch):
    sns = boto3.client("sns", region_name="us-east-1")
    sqs = boto3.client("sqs", region_name="us-east-1")
    tema = sns.create_topic(Name="ecoraee-avisos")["TopicArn"]
    cola = sqs.create_queue(QueueName="prueba")["QueueUrl"]
    arn_cola = sqs.get_queue_attributes(QueueUrl=cola, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    sns.subscribe(TopicArn=tema, Protocol="sqs", Endpoint=arn_cola)
    monkeypatch.setattr(config, "SNS_TOPIC_ARN", tema)

    assert avisos.dispositivo_cerrado(DISP, COO) is True
    msg = json.loads(sqs.receive_message(QueueUrl=cola)["Messages"][0]["Body"])
    assert msg["Subject"] == "EcoRAEE: trazabilidad cerrada de DISP-001"
    assert "Laptop" in msg["Message"] and "Coordinadora Uno" in msg["Message"]


def test_fallo_de_sns_no_rompe_el_cierre(aws, monkeypatch):
    monkeypatch.setattr(config, "SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789012:no-existe")
    assert avisos.dispositivo_cerrado(DISP, COO) is False

