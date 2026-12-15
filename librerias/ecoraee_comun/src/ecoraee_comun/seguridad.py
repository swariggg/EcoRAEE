"""Login con bcrypt + JWT y control de acceso por rol (RF-INT-01, CP-01)."""
import logging
import secrets
import time
from collections import defaultdict, deque
from functools import lru_cache
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import config
from .db import get_db, uno

log = logging.getLogger("ecoraee")

_SECRETO = config.JWT_SECRET or secrets.token_urlsafe(48)
if not config.JWT_SECRET:
    log.warning("JWT_SECRET vacío en .env: se generó uno temporal (las sesiones se pierden al reiniciar).")

ROLES = {
    "ADM": "Administrador",
    "GEN": "Generador",
    "OPE": "Operador de centro",
    "TEC": "Técnico evaluador",
    "COO": "Coordinador logístico",
    "REA": "Reacondicionador/reciclador",
    "BEN": "Entidad beneficiaria",
}
INTERNOS = ("ADM", "OPE", "TEC", "COO")                    # personal de la universidad
EXTERNOS = ("REA", "BEN")                                  # entidades que reciben equipos
# Quienes operan el proceso. El administrador gestiona catálogos, usuarios, roles, centros y parámetros (PDF 6.1), no opera.
OPERAN = ("OPE", "TEC", "COO", "REA", "BEN")

# RNF-10 (acceso proporcional): una entidad externa solo ve los equipos que se enviaron a su
# organización. Fragmento para filtrar por d.id_dispositivo (un parámetro: id_organizacion).
SQL_ASIGNADO_A_ORG = """EXISTS (SELECT 1 FROM transferencia tx JOIN destino dx ON dx.id_destino = tx.id_destino
                                WHERE tx.id_dispositivo = {col} AND dx.id_organizacion = ?)"""


def asignado_a_org(col: str = "d.id_dispositivo") -> str:
    return SQL_ASIGNADO_A_ORG.format(col=col)

# Datos del usuario que la API usa en cada petición (login y token).
SQL_SESION = """SELECT u.id_usuario, u.id_rol, r.nombre_rol, u.nombres, u.apellidos,
       u.correo_institucional, u.id_organizacion, u.activo
FROM usuario u JOIN rol r ON r.id_rol = u.id_rol"""

_bearer = HTTPBearer(auto_error=False)
_intentos: dict[str, deque] = defaultdict(deque)


def hash_password(clave: str) -> str:
    return bcrypt.hashpw(clave.encode(), bcrypt.gensalt(12)).decode()


@lru_cache(maxsize=1)
def _hash_ficticio() -> str:
    return hash_password("contraseña-que-nadie-usa")


def verificar_password_o_simular(clave: str, hash_guardado: str | None) -> bool:
    """Siempre gasta el mismo tiempo de bcrypt, exista o no la cuenta, para que el tiempo de respuesta
    del login no delate qué correos están registrados."""
    if hash_guardado is None:
        verificar_password(clave, _hash_ficticio())
        return False
    return verificar_password(clave, hash_guardado)


def verificar_password(clave: str, hash_guardado: str) -> bool:
    try:
        return bcrypt.checkpw(clave.encode(), hash_guardado.encode())
    except ValueError:            # el hash no es bcrypt (p. ej. 'hash_demo')
        return False


def _vigentes(clave: str) -> deque:
    ahora = time.monotonic()
    q = _intentos[clave]
    while q and ahora - q[0] > 60:
        q.popleft()
    return q


def verificar_bloqueo(*claves: str) -> None:
    """Máximo 5 intentos FALLIDOS por minuto por correo (y 20 por IP)."""
    for clave in claves:
        tope = config.INTENTOS_LOGIN_POR_MINUTO * (4 if clave.startswith("ip:") else 1)
        if len(_vigentes(clave)) >= tope:
            raise HTTPException(429, "Demasiados intentos fallidos. Espere un minuto e intente de nuevo.")


def registrar_fallo(*claves: str) -> None:
    for clave in claves:
        _vigentes(clave).append(time.monotonic())


def crear_token(usuario: dict) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=config.JWT_MINUTOS)
    datos = {"sub": usuario["id_usuario"], "rol": usuario["id_rol"], "exp": exp}
    return jwt.encode(datos, _SECRETO, algorithm="HS256")


def usuario_actual(cred: HTTPAuthorizationCredentials | None = Depends(_bearer), cn=Depends(get_db)) -> dict:
    if cred is None:
        raise HTTPException(401, "Debe iniciar sesión.", headers={"WWW-Authenticate": "Bearer"})
    try:
        datos = jwt.decode(cred.credentials, _SECRETO, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "La sesión expiró. Inicie sesión de nuevo.")
    except jwt.PyJWTError:
        raise HTTPException(401, "Token inválido.")
    u = uno(cn, SQL_SESION + " WHERE u.id_usuario = ?", datos["sub"])
    if not u or not u["activo"]:
        raise HTTPException(401, "El usuario no existe o está inactivo.")
    return u


def requiere(*roles: str):
    """Dependencia: deja pasar solo a los roles indicados. El administrador NO pasa siempre:
    según 6.1 gestiona catálogos, usuarios, roles, centros y parámetros, pero no opera equipos."""
    def _dep(u: dict = Depends(usuario_actual)) -> dict:
        if u["id_rol"] not in roles:
            raise HTTPException(403, "Su rol no tiene permiso para esta acción.")
        return u
    return _dep


EXT_FOTO = (".jpg", ".jpeg", ".png")


def es_foto_publica(ev: dict) -> bool:
    """Foto del equipo (JPG o PNG) con nivel Interno. Por recomendación del docente es la única evidencia que ve todo el que
    puede ver el equipo (también quien lo entregó, el administrador y la entidad externa a la que se asignó).
    Las actas y certificados (PDF) y todo lo Restringido siguen con RN-07."""
    return (ev.get("url_s3") or "").lower().endswith(EXT_FOTO) and ev.get("nivel_acceso") == "Interno"


def puede_ver_en_ficha(ev: dict, u: dict) -> bool:
    """Evidencias que aparecen en la ficha de un equipo que esta persona YA puede ver.
    Quien entrega equipos (GEN) y el administrador solo ven la foto; los demás, además, lo que permite RN-07."""
    if u["id_rol"] in ("GEN", "ADM"):
        return es_foto_publica(ev)
    return es_foto_publica(ev) or puede_ver_evidencia(ev, u)


def puede_ver_evidencia(ev: dict, u: dict) -> bool:
    """RN-07: las evidencias restringidas solo las ven el coordinador, el administrador y quien las subió."""
    if ev["id_usuario_carga"] == u["id_usuario"]:
        return True
    # RNF-10: una entidad externa solo ve las evidencias de las entregas a su organización.
    if u["id_rol"] in EXTERNOS:
        return ev["org_destino"] == u["id_organizacion"] and ev["nivel_acceso"] == "Interno"
    return ev["nivel_acceso"] == "Interno" or u["id_rol"] == "COO"
