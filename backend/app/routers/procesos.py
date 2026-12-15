"""Procesos del ciclo de vida: evaluación técnica, movimientos entre centros,
transferencias a destinos y tratamientos. Cada operación usa el procedimiento
almacenado correspondiente, así las reglas de negocio (triggers) se aplican siempre."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ecoraee_comun.db import auditar, donde, ejecutar, get_db, siguiente_id, todos, transaccion, uno
from ecoraee_comun.seguridad import EXTERNOS, OPERAN, asignado_a_org, requiere

router = APIRouter(prefix="/api", tags=["Procesos del ciclo de vida"])


# ------------------------------------------------------------------ evaluaciones
class Evaluacion(BaseModel):
    id_dispositivo: str = Field(min_length=1, max_length=20)
    id_condicion: str = Field(min_length=1, max_length=20)
    id_clasificacion: str = Field(min_length=1, max_length=20)
    diagnostico: str = Field(min_length=10, max_length=500)


class EvaluacionEditar(BaseModel):
    id_condicion: str = Field(min_length=1, max_length=20)
    id_clasificacion: str = Field(min_length=1, max_length=20)
    diagnostico: str = Field(min_length=10, max_length=500)


SQL_EVAL = """SELECT e.id_evaluacion, e.id_dispositivo, cat.nombre_categoria, e.fecha_evaluacion, e.diagnostico,
       e.id_condicion, co.nombre_condicion, e.id_clasificacion, cl.nombre_clasificacion,
       e.id_usuario_tecnico, CONCAT(u.nombres, ' ', u.apellidos) AS tecnico, d.estado_actual
FROM evaluacion e JOIN dispositivo d ON d.id_dispositivo = e.id_dispositivo
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN condicion co ON co.id_condicion = e.id_condicion
JOIN clasificacion cl ON cl.id_clasificacion = e.id_clasificacion
JOIN usuario u ON u.id_usuario = e.id_usuario_tecnico"""


def _de_su_org(u: dict) -> tuple[list, list]:
    """Igual que _solo_asignados, para consultas que ya unen el destino (alias de)."""
    return (["de.id_organizacion = ?"], [u["id_organizacion"]]) if u["id_rol"] in EXTERNOS else ([], [])


def _solo_asignados(u: dict, col: str) -> tuple[list, list]:
    """RNF-10: una entidad externa solo ve lo relacionado con los equipos enviados a su organización."""
    return ([asignado_a_org(col)], [u["id_organizacion"]]) if u["id_rol"] in EXTERNOS else ([], [])


@router.get("/evaluaciones")
def listar_evaluaciones(dispositivo: Optional[str] = None, cn=Depends(get_db), u: dict = Depends(requiere(*OPERAN))):
    cond, p = _solo_asignados(u, "e.id_dispositivo")
    if dispositivo:
        cond.append("e.id_dispositivo = ?"); p.append(dispositivo)
    return todos(cn, SQL_EVAL + donde(cond) + " ORDER BY e.fecha_evaluacion DESC, e.id_evaluacion DESC", *p)


@router.post("/evaluaciones", status_code=201)
def registrar_evaluacion(d: Evaluacion, cn=Depends(get_db), u: dict = Depends(requiere("TEC"))):   # RN-02
    nuevo = siguiente_id(cn, "evaluacion", "id_evaluacion", "EV-")
    ejecutar(cn, "EXEC sp_registrar_evaluacion ?, ?, ?, ?, ?, ?", nuevo, d.id_dispositivo, u["id_usuario"],
             d.id_condicion, d.id_clasificacion, d.diagnostico.strip())
    return uno(cn, SQL_EVAL + " WHERE e.id_evaluacion = ?", nuevo)


@router.put("/evaluaciones/{id}")
def corregir_evaluacion(id: str, d: EvaluacionEditar, cn=Depends(get_db), u: dict = Depends(requiere("TEC"))):   # RN-02
    ev = uno(cn, SQL_EVAL + " WHERE e.id_evaluacion = ?", id)
    if not ev:
        raise HTTPException(404, "Evaluación no encontrada.")
    if ev["estado_actual"] != "Evaluado":
        raise HTTPException(409, "Solo se corrige la evaluación mientras el equipo no tenga destino.")
    # 7.6: la corrección queda en la auditoría con los valores anteriores, para no perder lo que se evaluó antes.
    with transaccion(cn):
        ejecutar(cn, """UPDATE evaluacion SET id_condicion = ?, id_clasificacion = ?, diagnostico = ?, id_usuario_tecnico = ?
                        WHERE id_evaluacion = ?""", d.id_condicion, d.id_clasificacion, d.diagnostico.strip(), u["id_usuario"], id)
        auditar(cn, "evaluacion", "CORREGIR",
                f"{id} antes: {ev['nombre_condicion']} / {ev['nombre_clasificacion']} / {ev['diagnostico']}", u["id_usuario"])
    return uno(cn, SQL_EVAL + " WHERE e.id_evaluacion = ?", id)


# ------------------------------------------------------------------ movimientos
class Movimiento(BaseModel):
    id_dispositivo: str = Field(min_length=1, max_length=20)
    id_centro_destino: str = Field(min_length=1, max_length=20)
    ubicacion: str = Field(min_length=1, max_length=30)


SQL_MOV = """SELECT mv.id_movimiento, mv.id_dispositivo, mv.id_centro_origen, co.nombre_centro AS origen,
       mv.id_centro_destino, cd.nombre_centro AS destino, mv.fecha_salida, mv.fecha_recepcion, mv.estado_movimiento,
       CONCAT(u.nombres, ' ', u.apellidos) AS coordinador,
       (SELECT COUNT(*) FROM evidencia ev WHERE ev.id_movimiento = mv.id_movimiento) AS n_evidencias
FROM movimiento mv JOIN centro co ON co.id_centro = mv.id_centro_origen
JOIN centro cd ON cd.id_centro = mv.id_centro_destino
JOIN usuario u ON u.id_usuario = mv.id_usuario_coordinador"""


@router.get("/movimientos")
def listar_movimientos(estado: Optional[str] = None, cn=Depends(get_db), u: dict = Depends(requiere(*OPERAN))):
    cond, p = _solo_asignados(u, "mv.id_dispositivo")
    if estado:
        cond.append("mv.estado_movimiento = ?"); p.append(estado)
    return todos(cn, SQL_MOV + donde(cond) + " ORDER BY mv.fecha_salida DESC, mv.id_movimiento DESC", *p)


@router.post("/movimientos", status_code=201)
def mover(d: Movimiento, cn=Depends(get_db), u: dict = Depends(requiere("COO"))):
    nuevo = siguiente_id(cn, "movimiento", "id_movimiento", "MOV-")
    # Atómico: si el centro destino está lleno, el CHECK revierte la operación (CP-05).
    ejecutar(cn, "EXEC sp_mover_dispositivo ?, ?, ?, ?, ?", nuevo, d.id_dispositivo, d.id_centro_destino,
             d.ubicacion.strip(), u["id_usuario"])
    return uno(cn, SQL_MOV + " WHERE mv.id_movimiento = ?", nuevo)


@router.post("/movimientos/{id}/cerrar")
def cerrar_movimiento(id: str, cn=Depends(get_db), _: dict = Depends(requiere("COO", "OPE"))):
    ejecutar(cn, "EXEC sp_cerrar_movimiento ?", id)          # RN-03: exige evidencia
    return uno(cn, SQL_MOV + " WHERE mv.id_movimiento = ?", id)


# ------------------------------------------------------------------ transferencias
class Transferencia(BaseModel):
    id_dispositivo: str = Field(min_length=1, max_length=20)
    id_destino: str = Field(min_length=1, max_length=20)


SQL_TRA = """SELECT t.id_transferencia, t.id_dispositivo, cat.nombre_categoria, t.id_destino, de.nombre_entidad,
       td.nombre_tipo AS tipo_destino, t.fecha_transferencia, t.estado_cierre, t.fecha_confirmacion_cierre,
       d.estado_actual, CONCAT(u.nombres, ' ', u.apellidos) AS coordinador, t.id_usuario_coordinador,
       tr.id_tratamiento, tr.tipo_tratamiento, tr.resultado AS resultado_tratamiento,
       (SELECT COUNT(*) FROM evidencia ev WHERE ev.id_transferencia = t.id_transferencia) AS n_evidencias
FROM transferencia t JOIN destino de ON de.id_destino = t.id_destino
JOIN tipo_destino td ON td.id_tipo_destino = de.id_tipo_destino
JOIN dispositivo d ON d.id_dispositivo = t.id_dispositivo
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN usuario u ON u.id_usuario = t.id_usuario_coordinador
LEFT JOIN tratamiento tr ON tr.id_transferencia = t.id_transferencia"""


@router.get("/transferencias")
def listar_transferencias(estado: Optional[str] = None, cn=Depends(get_db), u: dict = Depends(requiere(*OPERAN))):
    cond, p = _de_su_org(u)                 # cada entidad externa ve solo lo que se envió a su organización
    if estado:
        cond.append("t.estado_cierre = ?"); p.append(estado)
    return todos(cn, SQL_TRA + donde(cond) + " ORDER BY t.fecha_transferencia DESC, t.id_transferencia DESC", *p)


# RN-09 (decisión DEC-IN-01 de Innovación en la Sociedad): los equipos que guardan datos de las personas
# (laptop, computador de escritorio y celular) no salen de la universidad sin un acta de borrado seguro.
CATEGORIAS_CON_DATOS = ("CAT-LAP", "CAT-PC", "CAT-CEL")
PALABRA_ACTA_BORRADO = "borrado"           # el tipo de documento debe decir, por ejemplo, "Acta de borrado de datos"


def exigir_borrado_de_datos(cn, id_dispositivo: str, id_destino: str) -> None:
    """RN-09: antes de asignar un destino externo, la evaluación del equipo debe tener su acta de borrado.
    Si el destino no es compatible con la clasificación se deja pasar: ese error lo da el trigger (RN-04)."""
    e = uno(cn, """SELECT d.id_categoria,
                          (SELECT COUNT(*) FROM compatibilidad_destino cd JOIN destino de ON de.id_tipo_destino = cd.id_tipo_destino
                            WHERE de.id_destino = ? AND cd.id_clasificacion = (
                                  SELECT ev.id_clasificacion FROM evaluacion ev WHERE ev.id_dispositivo = d.id_dispositivo
                                  ORDER BY ev.fecha_evaluacion DESC, ev.id_evaluacion DESC OFFSET 0 ROWS FETCH NEXT 1 ROWS ONLY)) AS compatible,
                          (SELECT COUNT(*) FROM evidencia x JOIN evaluacion ev ON ev.id_evaluacion = x.id_evaluacion
                            WHERE ev.id_dispositivo = d.id_dispositivo AND LOWER(x.tipo_documento) LIKE ?) AS actas
                   FROM dispositivo d WHERE d.id_dispositivo = ?""",
            id_destino, f"%{PALABRA_ACTA_BORRADO}%", id_dispositivo)
    if e and e["id_categoria"] in CATEGORIAS_CON_DATOS and e["compatible"] and not e["actas"]:
        raise HTTPException(409, "RN-09: este equipo puede guardar datos personales. Antes de enviarlo fuera de la universidad, "
                                 "el técnico debe subir en su evaluación el «Acta de borrado de datos».")


# RN-10 (decisión DEC-IN-02 de Innovación en la Sociedad): los residuos solo van a gestores de reciclaje o a disposición
# final que tengan registrada su licencia ambiental (riesgo R-IN-12: que terminen en gestores sin licencia).
TIPOS_CON_LICENCIA = ("TD-GES", "TD-DIS")


def exigir_licencia_ambiental(cn, id_destino: str) -> None:
    de = uno(cn, "SELECT id_tipo_destino, certificacion_ambiental FROM destino WHERE id_destino = ?", id_destino)
    if de and de["id_tipo_destino"] in TIPOS_CON_LICENCIA and not (de["certificacion_ambiental"] or "").strip():
        raise HTTPException(409, "RN-10: este gestor o sitio de disposición no tiene registrada su licencia ambiental. "
                                 "El administrador debe registrarla en Destinos antes de enviarle equipos.")


@router.post("/transferencias", status_code=201)
def asignar_destino(d: Transferencia, cn=Depends(get_db), u: dict = Depends(requiere("COO"))):
    exigir_licencia_ambiental(cn, d.id_destino)                      # RN-10 (DEC-IN-02)
    exigir_borrado_de_datos(cn, d.id_dispositivo, d.id_destino)      # RN-09 (DEC-IN-01)
    nuevo = siguiente_id(cn, "transferencia", "id_transferencia", "TR-")
    # RN-04 (compatibilidad clasificación-destino) la valida el trigger.
    ejecutar(cn, "EXEC sp_asignar_destino ?, ?, ?, ?", nuevo, d.id_dispositivo, d.id_destino, u["id_usuario"])
    return uno(cn, SQL_TRA + " WHERE t.id_transferencia = ?", nuevo)


def _transferencia_de(cn, id: str, u: dict) -> dict:
    t = uno(cn, """SELECT t.id_transferencia, t.id_usuario_coordinador, de.id_organizacion, de.id_tipo_destino
                   FROM transferencia t JOIN destino de ON de.id_destino = t.id_destino WHERE t.id_transferencia = ?""", id)
    if not t:
        raise HTTPException(404, "Transferencia no encontrada.")
    if u["id_rol"] in EXTERNOS and t["id_organizacion"] != u["id_organizacion"]:
        raise HTTPException(403, "Esta transferencia se envió a otra organización.")
    return t


@router.post("/transferencias/{id}/confirmar")
def confirmar_transferencia(id: str, cn=Depends(get_db), u: dict = Depends(requiere("COO", "REA", "BEN"))):
    t = _transferencia_de(cn, id, u)
    # Separación de funciones (7.6): quien autorizó la transferencia no confirma su propia entrega;
    # la confirma la entidad que recibe u otro coordinador (6.2).
    if t["id_usuario_coordinador"] == u["id_usuario"]:
        raise HTTPException(403, "Usted autorizó esta transferencia: la confirma la entidad que recibe u otro coordinador.")
    ejecutar(cn, "EXEC sp_confirmar_transferencia ?", id)     # RN-08: exige evidencia de entrega
    return uno(cn, SQL_TRA + " WHERE t.id_transferencia = ?", id)


# ------------------------------------------------------------------ tratamientos
class Tratamiento(BaseModel):
    id_transferencia: str = Field(min_length=1, max_length=20)
    tipo_tratamiento: Literal["Reacondicionamiento", "Reciclaje", "Disposicion_controlada"]
    resultado: str = Field(min_length=5, max_length=300)


@router.get("/tratamientos")
def listar_tratamientos(cn=Depends(get_db), u: dict = Depends(requiere(*OPERAN))):
    cond, p = _de_su_org(u)
    return todos(cn, """SELECT tr.*, t.id_dispositivo, de.nombre_entidad, CONCAT(u.nombres, ' ', u.apellidos) AS responsable
                        FROM tratamiento tr JOIN transferencia t ON t.id_transferencia = tr.id_transferencia
                        JOIN destino de ON de.id_destino = t.id_destino
                        JOIN usuario u ON u.id_usuario = tr.id_usuario_responsable"""
                 + donde(cond) + " ORDER BY tr.fecha_tratamiento DESC", *p)


@router.post("/tratamientos", status_code=201)
def registrar_tratamiento(d: Tratamiento, cn=Depends(get_db), u: dict = Depends(requiere("REA"))):
    _transferencia_de(cn, d.id_transferencia, u)        # solo la organización que recibió el equipo
    nuevo = siguiente_id(cn, "tratamiento", "id_tratamiento", "TRT-")
    ejecutar(cn, "EXEC sp_registrar_tratamiento ?, ?, ?, ?, ?", nuevo, d.id_transferencia, u["id_usuario"],
             d.tipo_tratamiento, d.resultado.strip())
    return uno(cn, "SELECT * FROM tratamiento WHERE id_tratamiento = ?", nuevo)
