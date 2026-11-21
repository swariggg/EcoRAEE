"""Solicitudes de entrega, lotes, recolección y recepción en el centro."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db import ejecutar, get_db, siguiente_id, todos, transaccion, uno
from ..seguridad import requiere, usuario_actual

# Las entidades externas (REA, BEN) no participan en las solicitudes (RNF-10).
VEN_SOLICITUDES = ("GEN", "OPE", "TEC", "COO")
from .dispositivos import DispositivoNuevo, insertar_dispositivo

router = APIRouter(prefix="/api/solicitudes", tags=["Solicitudes, lotes y recepción"])

SQL_SOL = """SELECT s.id_solicitud, s.fecha_solicitud, s.estado_solicitud, s.id_usuario_generador,
       u.nombres + ' ' + u.apellidos AS generador, o.nombre AS organizacion,
       s.id_centro_destino, c.nombre_centro, s.modalidad,
       (SELECT COUNT(*) FROM dispositivo d JOIN lote l ON l.id_lote = d.id_lote WHERE l.id_solicitud = s.id_solicitud) AS n_dispositivos,
       (SELECT ISNULL(SUM(d.peso_kg), 0) FROM dispositivo d JOIN lote l ON l.id_lote = d.id_lote WHERE l.id_solicitud = s.id_solicitud) AS peso_total_kg,
       rc.fecha_programada, rc.fecha_realizada, rc.id_usuario_operador AS operador_recoleccion
FROM solicitud s
JOIN usuario u ON u.id_usuario = s.id_usuario_generador
JOIN organizacion o ON o.id_organizacion = u.id_organizacion
JOIN centro c ON c.id_centro = s.id_centro_destino
LEFT JOIN recoleccion rc ON rc.id_solicitud = s.id_solicitud"""


class SolicitudNueva(BaseModel):
    id_centro_destino: str = Field(min_length=1, max_length=20)
    id_usuario_generador: Optional[str] = Field(None, max_length=20, description="Solo el operador lo indica (registro asistido en el centro)")
    # PDF 6.2: el generador solicita la recolección o informa que entrega él mismo en el centro.
    modalidad: Literal["Entrega", "Recoleccion"] = "Entrega"
    dispositivos: list[DispositivoNuevo] = Field(min_length=1, max_length=200)


class SolicitudEditar(BaseModel):
    id_centro_destino: str = Field(min_length=1, max_length=20)
    modalidad: Optional[Literal["Entrega", "Recoleccion"]] = None


class Recoleccion(BaseModel):
    id_usuario_operador: str = Field(min_length=1, max_length=20)
    fecha_programada: datetime


class Recepcion(BaseModel):
    ubicacion: str = Field(min_length=1, max_length=30)


def obtener_solicitud(cn, id: str, u: dict) -> dict:
    s = uno(cn, SQL_SOL + " WHERE s.id_solicitud = ?", id)
    if not s:
        raise HTTPException(404, "Solicitud no encontrada.")
    if u["id_rol"] == "GEN" and s["id_usuario_generador"] != u["id_usuario"]:
        raise HTTPException(403, "Solo puede ver sus propias solicitudes.")
    return s


def _pendiente_y_propia(s: dict, u: dict):
    if s["estado_solicitud"] != "Pendiente":
        raise HTTPException(409, "Solo se puede modificar una solicitud Pendiente.")
    if u["id_rol"] not in ("ADM", "OPE") and s["id_usuario_generador"] != u["id_usuario"]:
        raise HTTPException(403, "Solo el generador de la solicitud puede modificarla.")


# ---------------------------------------------------------------- capacidad del centro
# Lugares libres = capacidad - ocupación - equipos ya comprometidos en otras solicitudes Pendientes
# del mismo centro (todavía no ocupan espacio, pero llegarán). Así no se sobrevende un centro.
SQL_COMPROMETIDOS = """SELECT COUNT(*) AS n FROM dispositivo d
    JOIN lote l ON l.id_lote = d.id_lote JOIN solicitud s ON s.id_solicitud = l.id_solicitud
    WHERE s.id_centro_destino = ? AND s.estado_solicitud = 'Pendiente' AND s.id_solicitud <> ?"""


def exigir_espacio(cn, id_centro: str, equipos: int, excluir_solicitud: str = ""):
    c = uno(cn, "SELECT capacidad_unidades, ocupacion_actual_unidades FROM centro WHERE id_centro = ?", id_centro)
    if not c:
        raise HTTPException(400, "El centro de acopio no existe.")
    libres = c["capacidad_unidades"] - c["ocupacion_actual_unidades"] - uno(cn, SQL_COMPROMETIDOS, id_centro, excluir_solicitud)["n"]
    if libres <= 0:
        raise HTTPException(409, "El centro de acopio no tiene espacio libre. Elija otro centro.")
    if equipos > libres:
        raise HTTPException(409, f"El centro solo tiene {libres} lugares libres y la solicitud trae {equipos} equipos.")


def equipos_de(cn, id_solicitud: str) -> int:
    return uno(cn, """SELECT COUNT(*) AS n FROM dispositivo d JOIN lote l ON l.id_lote = d.id_lote
                      WHERE l.id_solicitud = ?""", id_solicitud)["n"]


@router.get("")
def listar(estado: Optional[str] = None, cn=Depends(get_db), u: dict = Depends(requiere(*VEN_SOLICITUDES))):
    cond, p = [], []
    if u["id_rol"] == "GEN":
        cond.append("s.id_usuario_generador = ?"); p.append(u["id_usuario"])
    if estado:
        cond.append("s.estado_solicitud = ?"); p.append(estado)
    where = (" WHERE " + " AND ".join(cond)) if cond else ""
    return todos(cn, SQL_SOL + where + " ORDER BY s.fecha_solicitud DESC, s.id_solicitud DESC", *p)


@router.get("/{id}")
def ver(id: str, cn=Depends(get_db), u: dict = Depends(requiere(*VEN_SOLICITUDES))):
    s = obtener_solicitud(cn, id, u)
    s["lotes"] = todos(cn, """SELECT l.id_lote, l.codigo_lote, l.fecha_creacion,
                                     (SELECT COUNT(*) FROM dispositivo d WHERE d.id_lote = l.id_lote) AS n_dispositivos
                              FROM lote l WHERE l.id_solicitud = ? ORDER BY l.id_lote""", id)
    s["dispositivos"] = todos(cn, """SELECT d.id_dispositivo, d.id_lote, cat.nombre_categoria, m.nombre_marca, d.modelo,
                                            d.numero_serie, d.codigo_qr, d.peso_kg, d.estado_actual
                                     FROM dispositivo d JOIN lote l ON l.id_lote = d.id_lote
                                     JOIN categoria cat ON cat.id_categoria = d.id_categoria
                                     JOIN marca m ON m.id_marca = d.id_marca
                                     WHERE l.id_solicitud = ? ORDER BY d.id_dispositivo""", id)
    s["recepcion"] = uno(cn, """SELECT r.*, u.nombres + ' ' + u.apellidos AS operador FROM recepcion r
                                JOIN usuario u ON u.id_usuario = r.id_usuario_operador WHERE r.id_solicitud = ?""", id)
    return s


@router.post("", status_code=201)
def crear(d: SolicitudNueva, cn=Depends(get_db), u: dict = Depends(requiere("GEN", "OPE"))):
    generador, modalidad = u["id_usuario"], d.modalidad
    if u["id_rol"] == "OPE":
        # Registro asistido (RNF-07, conectividad o alfabetización digital): el generador llega al centro
        # con sus equipos y el operador los registra a su nombre. Por eso siempre es entrega en el centro.
        if not d.id_usuario_generador:
            raise HTTPException(422, "Indique el generador que entrega los equipos.")
        generador, modalidad = d.id_usuario_generador, "Entrega"
    g = uno(cn, "SELECT id_rol, activo FROM usuario WHERE id_usuario = ?", generador)
    if not g or not g["activo"] or g["id_rol"] != "GEN":
        raise HTTPException(400, "El generador no existe, está inactivo o no tiene el rol de generador.")
    exigir_espacio(cn, d.id_centro_destino, len(d.dispositivos))
    with transaccion(cn):
        id_sol = siguiente_id(cn, "solicitud", "id_solicitud", "S-")
        ejecutar(cn, "INSERT INTO solicitud (id_solicitud, id_usuario_generador, id_centro_destino, modalidad) VALUES (?, ?, ?, ?)",
                 id_sol, generador, d.id_centro_destino, modalidad)
        id_lote = crear_lote(cn, id_sol)
        for disp in d.dispositivos:
            insertar_dispositivo(cn, id_lote, disp)
    return ver(id_sol, cn, u)


def crear_lote(cn, id_solicitud: str) -> str:
    id_lote = siguiente_id(cn, "lote", "id_lote", "L-")
    codigo = siguiente_id(cn, "lote", "codigo_lote", f"LOTE-{date.today().year}-")
    ejecutar(cn, "INSERT INTO lote (id_lote, id_solicitud, codigo_lote) VALUES (?, ?, ?)", id_lote, id_solicitud, codigo)
    return id_lote


@router.put("/{id}")
def actualizar(id: str, d: SolicitudEditar, cn=Depends(get_db), u: dict = Depends(requiere("GEN", "OPE"))):
    s = obtener_solicitud(cn, id, u)
    _pendiente_y_propia(s, u)
    if d.id_centro_destino != s["id_centro_destino"]:
        exigir_espacio(cn, d.id_centro_destino, equipos_de(cn, id), id)
    modalidad = d.modalidad or s["modalidad"]
    if modalidad == "Entrega" and s["fecha_programada"]:
        raise HTTPException(409, "La solicitud ya tiene una recolección programada. Cancélela antes de cambiar a entrega en el centro.")
    ejecutar(cn, "UPDATE solicitud SET id_centro_destino = ?, modalidad = ? WHERE id_solicitud = ? AND estado_solicitud = 'Pendiente'",
             d.id_centro_destino, modalidad, id)
    return ver(id, cn, u)


@router.delete("/{id}")
def cancelar(id: str, cn=Depends(get_db), u: dict = Depends(requiere("GEN", "OPE"))):
    """Eliminación lógica: la solicitud pasa a Cancelada (sus equipos quedan registrados
    con historial, que por RN-01 no se puede borrar)."""
    s = obtener_solicitud(cn, id, u)
    _pendiente_y_propia(s, u)
    ejecutar(cn, "UPDATE solicitud SET estado_solicitud = 'Cancelada' WHERE id_solicitud = ?", id)
    ejecutar(cn, "INSERT INTO auditoria (tabla_afectada, operacion, detalle, id_usuario) VALUES ('solicitud', 'CANCELAR', ?, ?)",
             f"Solicitud {id} cancelada", u["id_usuario"])
    return {"id_solicitud": id, "estado_solicitud": "Cancelada"}


# ---------------------------------------------------------------- lotes
@router.post("/{id}/lotes", status_code=201)
def nuevo_lote(id: str, cn=Depends(get_db), u: dict = Depends(requiere("GEN", "OPE"))):
    s = obtener_solicitud(cn, id, u)
    _pendiente_y_propia(s, u)
    id_lote = crear_lote(cn, id)
    return uno(cn, "SELECT * FROM lote WHERE id_lote = ?", id_lote)


@router.delete("/{id}/lotes/{id_lote}", status_code=204)
def eliminar_lote(id: str, id_lote: str, cn=Depends(get_db), u: dict = Depends(requiere("GEN", "OPE"))):
    s = obtener_solicitud(cn, id, u)
    _pendiente_y_propia(s, u)
    # Un lote con dispositivos no se puede borrar (FK) -> 409.
    if ejecutar(cn, "DELETE FROM lote WHERE id_lote = ? AND id_solicitud = ?", id_lote, id) == 0:
        raise HTTPException(404, "Lote no encontrado en esta solicitud.")


@router.post("/{id}/dispositivos", status_code=201)
def agregar_dispositivo(id: str, d: DispositivoNuevo, id_lote: Optional[str] = None,
                        cn=Depends(get_db), u: dict = Depends(requiere("GEN", "OPE"))):
    s = obtener_solicitud(cn, id, u)
    _pendiente_y_propia(s, u)
    if not id_lote:
        ultimo = uno(cn, "SELECT TOP 1 id_lote FROM lote WHERE id_solicitud = ? ORDER BY id_lote DESC", id)
        id_lote = ultimo["id_lote"] if ultimo else crear_lote(cn, id)
    elif not uno(cn, "SELECT 1 AS x FROM lote WHERE id_lote = ? AND id_solicitud = ?", id_lote, id):
        raise HTTPException(400, "El lote no pertenece a la solicitud.")
    exigir_espacio(cn, s["id_centro_destino"], equipos_de(cn, id) + 1, id)
    with transaccion(cn):
        nuevo = insertar_dispositivo(cn, id_lote, d)
    return uno(cn, "SELECT * FROM dispositivo WHERE id_dispositivo = ?", nuevo)


# ---------------------------------------------------------------- recolección
@router.put("/{id}/recoleccion")
def programar_recoleccion(id: str, d: Recoleccion, cn=Depends(get_db), u: dict = Depends(requiere("OPE", "COO"))):
    s = obtener_solicitud(cn, id, u)
    if s["estado_solicitud"] != "Pendiente":
        raise HTTPException(409, "Solo se programa la recolección de solicitudes Pendientes.")
    if s["modalidad"] != "Recoleccion":
        raise HTTPException(409, "El generador eligió entregar los equipos en el centro; esta solicitud no lleva recolección.")
    op = uno(cn, "SELECT id_rol, activo FROM usuario WHERE id_usuario = ?", d.id_usuario_operador)
    if not op or op["id_rol"] != "OPE" or not op["activo"]:
        raise HTTPException(400, "El responsable debe ser un operador de centro activo.")
    if d.fecha_programada.date() < date.today():
        raise HTTPException(422, "La fecha programada no puede estar en el pasado.")
    existe = uno(cn, "SELECT id_recoleccion FROM recoleccion WHERE id_solicitud = ?", id)
    if existe:
        ejecutar(cn, "UPDATE recoleccion SET id_usuario_operador = ?, fecha_programada = ? WHERE id_solicitud = ?",
                 d.id_usuario_operador, d.fecha_programada, id)
    else:
        nuevo = siguiente_id(cn, "recoleccion", "id_recoleccion", "R-")
        ejecutar(cn, """INSERT INTO recoleccion (id_recoleccion, id_solicitud, id_usuario_operador, fecha_programada)
                        VALUES (?, ?, ?, ?)""", nuevo, id, d.id_usuario_operador, d.fecha_programada)
    return uno(cn, "SELECT * FROM recoleccion WHERE id_solicitud = ?", id)


@router.delete("/{id}/recoleccion", status_code=204)
def cancelar_recoleccion(id: str, cn=Depends(get_db), u: dict = Depends(requiere("OPE", "COO"))):
    obtener_solicitud(cn, id, u)
    if ejecutar(cn, "DELETE FROM recoleccion WHERE id_solicitud = ? AND fecha_realizada IS NULL", id) == 0:
        raise HTTPException(404, "No hay una recolección pendiente para esta solicitud.")


# ---------------------------------------------------------------- recepción (sp_recibir_solicitud)
@router.post("/{id}/recibir")
def recibir(id: str, d: Recepcion, cn=Depends(get_db), u: dict = Depends(requiere("OPE"))):
    obtener_solicitud(cn, id, u)
    id_rec = siguiente_id(cn, "recepcion", "id_recepcion", "REC-")
    # El procedimiento es atómico: si el centro no tiene espacio, el CHECK revierte todo (RN-06).
    ejecutar(cn, "EXEC sp_recibir_solicitud ?, ?, ?, ?", id_rec, id, u["id_usuario"], d.ubicacion.strip())
    return ver(id, cn, u)
