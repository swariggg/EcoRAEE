"""Genera las capturas de pantalla de la sección 10.4 del PDF en evidence/segundo-avance/capturas.

Requisitos: la API encendida en http://localhost:8000 con la base recién creada (01_DDL, 02_DML y 12_usuarios_demo), y
    pip install playwright
    python -m playwright install chromium

Uso, desde la carpeta del repositorio:
    python evidence/generar_capturas.py
Si ya hay un Chromium instalado, se puede indicar con la variable CHROMIUM_PATH.
"""
import json
import os
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("ECORAEE_URL", "http://localhost:8000")
CLAVE = "EcoRaee2026!"
SALIDA = Path(__file__).resolve().parent / "segundo-avance" / "capturas"

# (archivo, usuario, ruta, tema, ancho, qué demuestra)
CAPTURAS = [
    ("01_login", None, "login.html", "light", 1280, "Inicio de sesión (RF-INT-01)"),
    ("02_inicio_coordinador", "coo1", "#/panel", "light", 1280, "Inicio por rol con indicadores"),
    ("03_registro_solicitud", "gen1", "#/solicitudes?nueva=1", "light", 1280, "Registro de equipos en una solicitud (RF-INT-02, CP-02)"),
    ("04_inventario_dispositivos", "coo1", "#/dispositivos", "light", 1280, "Inventario de dispositivos"),
    ("05_inventario_centro", "coo1", "#/centros/C-NOR", "light", 1280, "Inventario y ocupación de un centro (RN-06)"),
    ("06_evaluacion", "tec1", "#/evaluaciones", "light", 1280, "Evaluación técnica (RN-02)"),
    ("07_movimientos", "coo1", "#/movimientos", "light", 1280, "Movimientos entre centros (RN-03)"),
    ("08_transferencias", "coo1", "#/transferencias", "light", 1280, "Transferencias a destinos (RN-04, RN-08)"),
    ("09_evidencias", "coo1", "#/evidencias", "light", 1280, "Evidencias con acceso por rol (RN-07)"),
    ("10_red_flujo_maximo", "coo1", "#/red", "light", 1280, "Grafo, flujo por arista y corte mínimo (CP-07, CP-08)"),
    ("11_indicadores", "coo1", "#/indicadores", "light", 1280, "Indicadores de la sección 10.2 (RF-INT-05)"),
    ("12_trazabilidad_ficha", "coo1", "#/dispositivos/DSP-001", "light", 1280, "Línea de vida de un equipo cerrado (CP-14)"),
    ("13_acceso_denegado", "gen1", "#/red", "light", 1280, "Ruta no permitida para el rol (CP-01)"),
    ("14_entidad_externa", "rea1", "#/dispositivos", "light", 1280, "Entidad externa: solo equipos asignados (RNF-10)"),
    ("15_inicio_modo_oscuro", "coo1", "#/panel", "dark", 1280, "Modo oscuro (RNF-07)"),
    ("16_celular_indicadores", "ope1", "#/indicadores", "light", 390, "Vista en celular (RNF-07)"),
]


def sesion(usuario):
    cuerpo = json.dumps({"correo": f"{usuario}@ecoraee.test", "password": CLAVE}).encode()
    req = urllib.request.Request(f"{BASE}/api/auth/login", cuerpo, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    opciones = {"executable_path": os.environ["CHROMIUM_PATH"]} if os.environ.get("CHROMIUM_PATH") else {}
    with sync_playwright() as pw:
        nav = pw.chromium.launch(**opciones)
        for archivo, usuario, ruta, tema, ancho, texto in CAPTURAS:
            ctx = nav.new_context(viewport={"width": ancho, "height": 800}, color_scheme=tema)
            p = ctx.new_page()
            p.goto(f"{BASE}/login.html")
            if usuario:
                p.evaluate("s => sessionStorage.setItem('ecoraee.sesion', JSON.stringify(s))", sesion(usuario))
                p.goto(f"{BASE}/index.html{ruta}")
            p.wait_for_timeout(1800)
            p.evaluate("() => document.getAnimations().forEach(a => { try { a.finish(); } catch (e) {} })")
            p.screenshot(path=str(SALIDA / f"{archivo}.jpg"), full_page=True, type="jpeg", quality=80)
            print(f"{archivo}.jpg  {texto}")
            ctx.close()
        nav.close()


if __name__ == "__main__":
    main()
