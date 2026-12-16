"""Dispositivos: registro, consulta, edición, trazabilidad completa y cierre."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ecoraee_comun import almacen
from .. import eventos
from ecoraee_comun.db import donde, ejecutar, get_db, todos, uno
from ..equipos import UNIDADES_PESO, DispositivoNuevo, validar_marca
from ecoraee_comun.seguridad import EXTERNOS, INTERNOS, asignado_a_org, puede_ver_en_ficha, requiere, usuario_actual

router = APIRouter(prefix="/api/dispositivos", tags=["Dispositivos y trazabilidad"])

ESTADOS = ["Registrado", "Recolectado", "Evaluado", "Reacondicionamiento", "Asignado",
           "Reciclaje", "Valorizado", "Disposicion", "Cerrado"]


class Ubicacion(BaseModel):
    ubicacion_centro: str = Field(min_length=1, max_length=30)


SQL_DISP = """SELECT d.id_dispositivo, d.codigo_qr, d.numero_serie, d.modelo, d.peso_kg, d.estado_actual,
       d.fecha_registro, d.id_categoria, cat.nombre_categoria, d.id_marca, m.nombre_marca,
       d.id_lote, l.codigo_lote, l.id_solicitud, s.id_usuario_generador, s.estado_solicitud,
       d.id_centro_actual, c.nombre_centro, d.ubicacion_centro, d.fecha_ingreso_centro,
       (SELECT cl.nombre_clasificacion FROM evaluacion e JOIN clasificacion cl ON cl.id_clasificacion = e.id_clasificacion
         WHERE e.id_dispositivo = d.id_dispositivo ORDER BY e.fecha_evaluacion DESC, e.id_evaluacion DESC OFFSET 0 ROWS FETCH NEXT 1 ROWS ONLY) AS clasificacion
FROM dispositivo d
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN marca m ON m.id_marca = d.id_marca
JOIN lote l ON l.id_lote = d.id_lote
JOIN solicitud s ON s.id_solicitud = l.id_solicitud
LEFT JOIN centro c ON c.id_centro = d.id_centro_actual"""


def obtener(cn, id: str, u: dict) -> dict:
    d = uno(cn, SQL_DISP + " WHERE d.id_dispositivo = ? OR d.codigo_qr = ?", id, id)
    if not d:
        raise HTTPException(404, "Dispositivo no encontrado.")
    if u["id_rol"] == "GEN" and d["id_usuario_generador"] != u["id_usuario"]:
        raise HTTPException(403, "Solo puede ver los equipos que usted entregó.")
    if u["id_rol"] in EXTERNOS and not uno(cn, "SELECT 1 AS x FROM dispositivo d WHERE d.id_dispositivo = ? AND "
                                           + asignado_a_org(), d["id_dispositivo"], u["id_organizacion"]):
        raise HTTPException(403, "Solo puede ver los equipos asignados a su organización.")
    return d


def _poner_fotos(cn, filas: list, u: dict) -> None:
    """Agrega foto_evidencia (id de la última foto JPG o PNG subida como evidencia) a cada equipo de la lista, para que la tarjeta
    muestre la foto real en lugar del dibujo. La lista ya trae solo los equipos que esta persona puede ver, y la foto Interno
    la ve cualquiera de ellos (recomendación del docente); una foto Restringida sigue la regla RN-07."""
    for f in filas:
        f["foto_evidencia"] = None
    if not filas:
        return
    ids = {f["id_dispositivo"] for f in filas}
    imagenes = todos(cn, """SELECT x.id_dispositivo, ev.id_evidencia, ev.nivel_acceso, ev.id_usuario_carga, ev.url_s3, dd.id_organizacion AS org_destino
                            FROM (SELECT e.id_dispositivo, ev.id_evidencia FROM evidencia ev JOIN evaluacion e ON e.id_evaluacion = ev.id_evaluacion
                                  UNION ALL SELECT m.id_dispositivo, ev.id_evidencia FROM evidencia ev JOIN movimiento m ON m.id_movimiento = ev.id_movimiento
                                  UNION ALL SELECT t.id_dispositivo, ev.id_evidencia FROM evidencia ev JOIN transferencia t ON t.id_transferencia = ev.id_transferencia) x
                            JOIN evidencia ev ON ev.id_evidencia = x.id_evidencia
                            LEFT JOIN transferencia tt ON tt.id_transferencia = ev.id_transferencia
                            LEFT JOIN destino dd ON dd.id_destino = tt.id_destino
                            WHERE RIGHT(LOWER(ev.url_s3), 4) IN ('.jpg', '.png') OR RIGHT(LOWER(ev.url_s3), 5) = '.jpeg'
                            ORDER BY ev.fecha_carga""")
    por_equipo = {}
    for ev in imagenes:
        if ev["id_dispositivo"] in ids and puede_ver_en_ficha(ev, u):
            por_equipo.setdefault(ev["id_dispositivo"], []).append(ev)
    for f in filas:
        for ev in reversed(por_equipo.get(f["id_dispositivo"], [])):      # la más reciente primero
            if almacen.tiene_archivo(ev["url_s3"]):
                f["foto_evidencia"] = ev["id_evidencia"]
                break


@router.get("")
def listar(estado: Optional[str] = None, centro: Optional[str] = None, categoria: Optional[str] = None,
           clasificacion: Optional[str] = None, q: Optional[str] = None,
           limite: Optional[int] = Query(None, ge=1, le=1000, description="RNF-05: máximo de filas (sin valor = todas)"),
           cn=Depends(get_db), u: dict = Depends(usuario_actual)):
    cond, p = [], []
    if u["id_rol"] == "GEN":
        cond.append("s.id_usuario_generador = ?"); p.append(u["id_usuario"])
    if u["id_rol"] in EXTERNOS:
        cond.append(asignado_a_org()); p.append(u["id_organizacion"])
    if estado:
        cond.append("d.estado_actual = ?"); p.append(estado)
    if centro:
        cond.append("d.id_centro_actual = ?"); p.append(centro)
    if categoria:
        cond.append("d.id_categoria = ?"); p.append(categoria)
    # La búsqueda acepta varias palabras (todas deben coincidir) y mira código, QR, serie, modelo, marca, categoría, estado y centro.
    for palabra in (q or "").split()[:6]:
        cond.append("(d.id_dispositivo LIKE ? OR d.codigo_qr LIKE ? OR d.numero_serie LIKE ? OR d.modelo LIKE ? OR m.nombre_marca LIKE ?"
                    " OR cat.nombre_categoria LIKE ? OR d.estado_actual LIKE ? OR c.nombre_centro LIKE ?)")
        p += [f"%{palabra}%"] * 8
    sql = SQL_DISP + donde(cond)
    filas = todos(cn, f"SELECT * FROM ({sql}) x" + (" WHERE x.clasificacion = ?" if clasificacion else "")
                  + " ORDER BY LEN(x.id_dispositivo), x.id_dispositivo" + (" OFFSET 0 ROWS FETCH NEXT ? ROWS ONLY" if limite else ""),
                  *p, *([clasificacion] if clasificacion else []), *([limite] if limite else []))
    _poner_fotos(cn, filas, u)
    return filas


@router.get("/unidades-peso")
def unidades_peso(_: dict = Depends(usuario_actual)):
    """Unidades que la app acepta y su equivalencia en kg (el frontend las consume de aquí)."""
    return [{"unidad": k, "nombre": v["nombre"], "factor_kg": float(v["factor_kg"])} for k, v in UNIDADES_PESO.items()]


@router.get("/modelos")
def modelos(id_marca: Optional[str] = None, id_categoria: Optional[str] = None, cn=Depends(get_db), _: dict = Depends(usuario_actual)):
    """Modelos ya registrados (para la lista desplegable del formulario), de la marca y categoría pedidas."""
    cond, par = ["d.modelo IS NOT NULL", "d.modelo <> ''"], []
    if id_marca: cond.append("d.id_marca = ?"); par.append(id_marca)
    if id_categoria: cond.append("d.id_categoria = ?"); par.append(id_categoria)
    filas = todos(cn, f"SELECT DISTINCT d.modelo FROM dispositivo d{donde(cond)} ORDER BY d.modelo", *par)
    return [f["modelo"] for f in filas]


@router.get("/serie-existe")
def serie_existe(serie: str = Query(..., max_length=100), excepto: Optional[str] = None, cn=Depends(get_db), u: dict = Depends(usuario_actual)):
    """Avisa al escribir el número de serie si ya hay un equipo con ese valor (la base no permite repetirlo).
    Solo el personal interno recibe además el id del equipo: a un generador no se le revela un equipo ajeno."""
    d = uno(cn, "SELECT id_dispositivo FROM dispositivo WHERE numero_serie = ? AND id_dispositivo <> ?", serie.strip(), excepto or "")
    return {"existe": bool(d), "id_dispositivo": d["id_dispositivo"] if d and u["id_rol"] in INTERNOS else None}


@router.get("/estados")
def estados(_: dict = Depends(usuario_actual)):
    return ESTADOS


@router.get("/{id}")
def ver(id: str, cn=Depends(get_db), u: dict = Depends(usuario_actual)):
    d = obtener(cn, id, u)
    i = d["id_dispositivo"]
    d["historial"] = todos(cn, "SELECT * FROM vw_trazabilidad WHERE id_dispositivo = ? ORDER BY nro_cambio", i)
    d["evaluaciones"] = todos(cn, """SELECT e.id_evaluacion, e.fecha_evaluacion, e.diagnostico, co.nombre_condicion,
                                            cl.nombre_clasificacion, CONCAT(u.nombres, ' ', u.apellidos) AS tecnico
                                     FROM evaluacion e JOIN condicion co ON co.id_condicion = e.id_condicion
                                     JOIN clasificacion cl ON cl.id_clasificacion = e.id_clasificacion
                                     JOIN usuario u ON u.id_usuario = e.id_usuario_tecnico
                                     WHERE e.id_dispositivo = ? ORDER BY e.fecha_evaluacion""", i)
    d["movimientos"] = todos(cn, """SELECT mv.id_movimiento, co.nombre_centro AS origen, cd.nombre_centro AS destino,
                                           mv.fecha_salida, mv.fecha_recepcion, mv.estado_movimiento
                                    FROM movimiento mv JOIN centro co ON co.id_centro = mv.id_centro_origen
                                    JOIN centro cd ON cd.id_centro = mv.id_centro_destino
                                    WHERE mv.id_dispositivo = ? ORDER BY mv.fecha_salida""", i)
    d["transferencias"] = todos(cn, """SELECT t.id_transferencia, de.nombre_entidad, td.nombre_tipo, t.fecha_transferencia,
                                              t.estado_cierre, t.fecha_confirmacion_cierre,
                                              tr.tipo_tratamiento, tr.resultado AS resultado_tratamiento
                                       FROM transferencia t JOIN destino de ON de.id_destino = t.id_destino
                                       JOIN tipo_destino td ON td.id_tipo_destino = de.id_tipo_destino
                                       LEFT JOIN tratamiento tr ON tr.id_transferencia = t.id_transferencia
                                       WHERE t.id_dispositivo = ?""" + (" AND de.id_organizacion = ?" if u["id_rol"] in EXTERNOS else "")
                                    + " ORDER BY t.fecha_transferencia", i, *([u["id_organizacion"]] if u["id_rol"] in EXTERNOS else []))
    # Todos los roles reciben evidencias, cada uno solo las que puede ver (puede_ver_en_ficha).
    d["evidencias"] = todos(cn, """SELECT ev.id_evidencia, ev.tipo_documento, ev.nivel_acceso, ev.fecha_carga,
                                         ev.id_transferencia, ev.id_evaluacion, ev.id_movimiento, ev.url_s3,
                                         ev.id_usuario_carga, dd.id_organizacion AS org_destino
                                  FROM evidencia ev
                                  LEFT JOIN transferencia tt ON tt.id_transferencia = ev.id_transferencia
                                  LEFT JOIN destino dd ON dd.id_destino = tt.id_destino
                                  WHERE ev.id_evaluacion IN (SELECT id_evaluacion FROM evaluacion WHERE id_dispositivo = ?)
                                     OR ev.id_movimiento IN (SELECT id_movimiento FROM movimiento WHERE id_dispositivo = ?)
                                     OR ev.id_transferencia IN (SELECT id_transferencia FROM transferencia WHERE id_dispositivo = ?)
                                  ORDER BY ev.fecha_carga""", i, i, i)
    # RN-07 y RNF-10: la ficha lista solo las evidencias que esta persona podría abrir (la foto Interno la ven todos).
    d["evidencias"] = [ev for ev in d["evidencias"] if puede_ver_en_ficha(ev, u)]
    for ev in d["evidencias"]:
        ev.pop("id_usuario_carga"); ev.pop("org_destino")
        # El tipo de archivo sale de la extensión guardada: solo una foto reemplaza el dibujo del equipo en la ficha.
        url = ev.pop("url_s3")
        ev["archivo_local"] = almacen.tiene_archivo(url)
        ev["es_imagen"] = url.lower().endswith((".jpg", ".jpeg", ".png"))
    return d


@router.put("/{id}")
def actualizar(id: str, d: DispositivoNuevo, cn=Depends(get_db), u: dict = Depends(requiere("GEN", "OPE"))):
    actual = obtener(cn, id, u)              # un generador solo llega aquí con sus propios equipos (403 si no)
    if actual["estado_actual"] != "Registrado":
        raise HTTPException(409, "Solo se editan los datos de un equipo en estado Registrado (antes de recolectarlo).")
    validar_marca(cn, d.id_categoria, d.id_marca)
    ejecutar(cn, """UPDATE dispositivo SET id_categoria = ?, id_marca = ?, numero_serie = ?, modelo = ?, peso_kg = ?
                    WHERE id_dispositivo = ? AND estado_actual = 'Registrado'""",
             d.id_categoria, d.id_marca, (d.numero_serie or "").strip() or None, (d.modelo or "").strip() or None,
             d.peso_kg, actual["id_dispositivo"])
    return obtener(cn, actual["id_dispositivo"], u)


@router.patch("/{id}/ubicacion")
def cambiar_ubicacion(id: str, d: Ubicacion, cn=Depends(get_db), u: dict = Depends(requiere("OPE", "COO"))):
    actual = obtener(cn, id, u)
    if not actual["id_centro_actual"]:
        raise HTTPException(409, "El equipo no está en un centro.")
    ejecutar(cn, "UPDATE dispositivo SET ubicacion_centro = ? WHERE id_dispositivo = ?",
             d.ubicacion_centro.strip(), actual["id_dispositivo"])
    return obtener(cn, actual["id_dispositivo"], u)


@router.post("/{id}/cerrar")
def cerrar_trazabilidad(id: str, cn=Depends(get_db), u: dict = Depends(requiere("COO"))):
    actual = obtener(cn, id, u)
    ejecutar(cn, "EXEC sp_cerrar_trazabilidad ?, ?", actual["id_dispositivo"], u["id_usuario"])   # RN-08
    cerrado = obtener(cn, actual["id_dispositivo"], u)
    eventos.dispositivo_cerrado(cerrado, u)                   # evento a SNS/SQS en AWS; en local no hace nada
    return cerrado
