"""Límite de intentos de login con la IP real cuando hay CloudFront y ALB delante (AWS)."""
from ecoraee_comun import config

def test_ip_real_detras_de_cloudfront_y_alb(monkeypatch):
    from starlette.requests import Request

    from app.routers.auth import ip_cliente

    def req(xff):
        return Request({"type": "http", "client": ("10.0.1.5", 1234),
                        "headers": [(b"x-forwarded-for", xff.encode())] if xff else []})
    monkeypatch.setattr(config, "PROXY_SALTOS", 0)
    assert ip_cliente(req("1.1.1.1, 2.2.2.2")) == "10.0.1.5"
    monkeypatch.setattr(config, "PROXY_SALTOS", 2)
    assert ip_cliente(req("9.9.9.9, 200.1.1.1, 130.176.0.1")) == "200.1.1.1"   # 9.9.9.9 inventada
    assert ip_cliente(req("")) == "10.0.1.5"
