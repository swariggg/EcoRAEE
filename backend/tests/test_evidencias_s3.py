"""Evidencias en S3 (como en AWS), sin cuenta de AWS: moto simula el bucket en memoria.

Comprueba que con EVIDENCE_BUCKET la API guarda el archivo en s3://<bucket>/evidencias/,
lo entrega de vuelta con RN-07 y que, si S3 falla, no queda la fila en la base (todo o nada).
"""
import io

import pytest
from fastapi.testclient import TestClient

moto = pytest.importorskip("moto")
import boto3  # noqa: E402

from ecoraee_comun.aws import cliente as aws_cliente  # noqa: E402

from ecoraee_comun import config  # noqa: E402
from ecoraee_comun.db import conectar, uno  # noqa: E402
from app.main import app  # noqa: E402
from test_integracion import COO, h, png_unico  # noqa: E402

BUCKET = "ecoraee-evidencias-prueba"


@pytest.fixture
def s3(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "prueba")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "prueba")
    monkeypatch.setattr(config, "EVIDENCE_BUCKET", BUCKET)
    monkeypatch.setattr(config, "AWS_REGION", "us-east-1")
    aws_cliente.cache_clear()
    with moto.mock_aws():
        yield boto3.client("s3", region_name="us-east-1")
    aws_cliente.cache_clear()


def _subir(cliente, datos):
    return cliente.post("/api/evidencias", headers=h(COO),
                        data={"tipo_documento": "Foto de prueba", "id_movimiento": "MOV-001"},
                        files={"archivo": ("foto.png", io.BytesIO(datos), "image/png")})


def test_evidencia_se_guarda_en_s3(s3):
    s3.create_bucket(Bucket=BUCKET)
    c = TestClient(app)
    datos = png_unico()
    r = _subir(c, datos)
    assert r.status_code == 201, r.text
    ev = r.json()
    assert ev["url_s3"].startswith(f"s3://{BUCKET}/evidencias/")
    clave = ev["url_s3"].removeprefix(f"s3://{BUCKET}/")
    assert s3.get_object(Bucket=BUCKET, Key=clave)["Body"].read() == datos
    lista = c.get("/api/evidencias", headers=h(COO)).json()
    assert next(e for e in lista if e["id_evidencia"] == ev["id_evidencia"])["archivo_local"] is True
    r = c.get(f"/api/evidencias/{ev['id_evidencia']}/archivo", headers=h(COO))
    assert r.status_code == 200 and r.content == datos and r.headers["content-type"] == "image/png"


def test_si_s3_falla_no_queda_la_fila(s3):
    c = TestClient(app, raise_server_exceptions=False)    # el bucket no existe: put_object falla
    datos = png_unico()
    assert _subir(c, datos).status_code == 500
    import hashlib
    cn = conectar()
    try:
        assert uno(cn, "SELECT 1 AS x FROM evidencia WHERE hash_sha256 = ?", hashlib.sha256(datos).hexdigest()) is None
    finally:
        cn.close()
