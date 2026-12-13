"""Mapa de servicios de EcoRAEE Cloud: qué routers y qué rutas atiende cada uno.

Es la única fuente de verdad: main.py lo usa para armar cada servicio (variable de entorno SERVICIO), el gateway local
lo usa para repartir las peticiones, y en AWS las reglas del balanceador copian los mismos prefijos. Un servicio nunca
importa el código de otro: se hablan por HTTP (contrato en /openapi.json) y por eventos (SNS y SQS)."""
from importlib import import_module

SERVICIOS = {
    "identidad": {
        "resumen": "Quién es quién: sesión, usuarios, centros, destinos y catálogos.",
        "routers": ("auth", "catalogos", "admin"),
        "prefijos": ("/api/auth", "/api/catalogos", "/api/centros", "/api/destinos", "/api/usuarios", "/api/health"),
    },
    "operacion": {
        "resumen": "Ciclo de vida del equipo: solicitudes, lotes, equipos, evaluaciones, movimientos y transferencias.",
        "routers": ("solicitudes", "dispositivos", "procesos"),
        "prefijos": ("/api/solicitudes", "/api/dispositivos", "/api/evaluaciones", "/api/movimientos",
                     "/api/transferencias", "/api/tratamientos"),
    },
    "evidencias": {
        "resumen": "Fotos y actas que respaldan cada operación (disco local o S3).",
        "routers": ("evidencias",),
        "prefijos": ("/api/evidencias",),
        # Misma API escrita en Node.js (servicios/evidencias): es la que corre en AWS. El router de Python sirve al modo "todos".
        "alterno": {"carpeta": "servicios/evidencias", "comando": ("node", "index.js")},
    },
    "analitica": {
        "resumen": "Lo que se calcula sobre los datos: panel, alertas, indicadores, auditoría y flujo máximo.",
        "routers": ("panel", "red"),
        "prefijos": ("/api/panel", "/api/alertas", "/api/indicadores", "/api/auditoria", "/api/red"),
    },
}
TODOS = "todos"        # monolito: todos los routers en un proceso (modo local)


def routers_de(servicio: str):
    """Módulos de router que debe cargar este servicio (se importan solo los suyos)."""
    nombres = [n for s in SERVICIOS.values() for n in s["routers"]] if servicio == TODOS else SERVICIOS[servicio]["routers"]
    return [import_module(f"{__package__}.routers.{n}") for n in nombres]


def servicio_de(ruta: str) -> str | None:
    """Servicio que atiende una ruta (el gateway y el balanceador aplican esta misma regla por prefijo)."""
    return next((nombre for nombre, s in SERVICIOS.items()
                 if any(ruta == p or ruta.startswith(p + "/") for p in s["prefijos"])), None)
