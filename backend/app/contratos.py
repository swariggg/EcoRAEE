"""Contrato de cada servicio: rutas, parámetros y campos que acepta. Se guarda en docs/contratos/<servicio>.json y una prueba avisa si
cambia sin que se haya actualizado, porque quien llama a un servicio (otro servicio, el frontend) solo conoce ese contrato.
Actualizar a propósito:  python -m app.contratos --escribir   (desde backend/)"""
import json
import sys
from pathlib import Path

from fastapi import FastAPI

from .servicios import SERVICIOS, routers_de

CARPETA = Path(__file__).resolve().parents[2] / "docs" / "contratos"


def contrato_de(servicio: str) -> dict:
    app = FastAPI()
    for modulo in routers_de(servicio):
        app.include_router(modulo.router)
    esquema = app.openapi()
    componentes = esquema.get("components", {}).get("schemas", {})
    contrato = {}
    for ruta, metodos in sorted(esquema["paths"].items()):
        for metodo, op in sorted(metodos.items()):
            cuerpo = {}
            contenido = (op.get("requestBody") or {}).get("content", {})
            for tipo, c in contenido.items():
                ref = c.get("schema", {}).get("$ref", "").split("/")[-1]
                sch = componentes.get(ref, c.get("schema", {}))
                cuerpo = {"tipo": tipo, "campos": sorted(sch.get("properties", {})), "obligatorios": sorted(sch.get("required", []))}
            contrato[f"{metodo.upper()} {ruta}"] = {
                "parametros": sorted(f"{p['in']}:{p['name']}{'*' if p.get('required') else ''}" for p in op.get("parameters", [])),
                "cuerpo": cuerpo,
            }
    return contrato


def main() -> None:
    CARPETA.mkdir(parents=True, exist_ok=True)
    for nombre in SERVICIOS:
        (CARPETA / f"{nombre}.json").write_text(json.dumps(contrato_de(nombre), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("escrito", CARPETA / f"{nombre}.json")


if __name__ == "__main__":
    if "--escribir" not in sys.argv:
        sys.exit("Use --escribir para actualizar los contratos guardados.")
    main()
