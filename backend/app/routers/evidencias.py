"""Evidencias (fotos y actas). En local se guardan en backend/uploads; en AWS, en el bucket
privado de S3 (ver almacen.py). La base guarda la ruta y el hash SHA-256."""
import hashlib
import uuid
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from ecoraee_comun import almacen, config
from ecoraee_comun.db import ejecutar, get_db, siguiente_id, todos, transaccion, uno
from ecoraee_comun.seguridad import EXTERNOS, OPERAN, asignado_a_org, es_foto_publica, puede_ver_evidencia, requiere, usuario_actual

# El administrador no opera (6.1), por eso no sube evidencias; sí puede consultarlas.
SUBEN = ("OPE", "TEC", "COO", "REA", "BEN")

router = APIRouter(prefix="/api/evidencias", tags=["Evidencias"])

FIRMAS = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG": "image/png", b"%PDF": "application/pdf"}

SQL_EVI = """SELECT ev.id_evidencia, ev.id_transferencia, ev.id_evaluacion, ev.id_movimiento, ev.tipo_documento,
       ev.nivel_acceso, ev.fecha_carga, ev.hash_sha256, ev.url_s3, ev.id_usuario_carga,
       CONCAT(u.nombres, ' ', u.apellidos) AS cargado_por,
       COALESCE(t.id_dispositivo, e.id_dispositivo, m.id_dispositivo) AS id_dispositivo,
       de.id_organizacion AS org_destino
FROM evidencia ev JOIN usuario u ON u.id_usuario = ev.id_usuario_carga
LEFT JOIN transferencia t ON t.id_transferencia = ev.id_transferencia
LEFT JOIN evaluacion e ON e.id_evaluacion = ev.id_evaluacion
LEFT JOIN movimiento m ON m.id_movimiento = ev.id_movimiento
LEFT JOIN destino de ON de.id_destino = t.id_destino"""


@router.get("")
def listar(cn=Depends(get_db), u: dict = Depends(requiere(*OPERAN))):
    filas = todos(cn, SQL_EVI + " ORDER BY ev.fecha_carga DESC")
    return [dict(f, archivo_local=almacen.tiene_archivo(f["url_s3"]), url_s3=None, org_destino=None)
            for f in filas if puede_ver_evidencia(f, u)]


@router.post("", status_code=201)
async def subir(archivo: UploadFile = File(...),
                tipo_documento: str = Form(..., min_length=3, max_length=50),
                nivel_acceso: Literal["Interno", "Restringido"] = Form("Interno"),
                id_transferencia: Optional[str] = Form(None),
                id_evaluacion: Optional[str] = Form(None),
                id_movimiento: Optional[str] = Form(None),
                cn=Depends(get_db), u: dict = Depends(requiere(*SUBEN))):
    origen = [x for x in (id_transferencia, id_evaluacion, id_movimiento) if x]
    if len(origen) != 1:
        raise HTTPException(422, "La evidencia debe respaldar exactamente una operación (transferencia, evaluación o movimiento).")
    if u["id_rol"] in EXTERNOS:
        t = uno(cn, """SELECT de.id_organizacion FROM transferencia t JOIN destino de ON de.id_destino = t.id_destino
                       WHERE t.id_transferencia = ?""", id_transferencia) if id_transferencia else None
        if not t or t["id_organizacion"] != u["id_organizacion"]:
            raise HTTPException(403, "Solo puede subir evidencias de las entregas a su organización.")
    datos = await archivo.read(config.MAX_MB_EVIDENCIA * 1024 * 1024 + 1)
    if len(datos) > config.MAX_MB_EVIDENCIA * 1024 * 1024:
        raise HTTPException(413, f"El archivo supera {config.MAX_MB_EVIDENCIA} MB.")
    if not datos:
        raise HTTPException(422, "El archivo está vacío.")
    tipo = next((t for firma, t in FIRMAS.items() if datos.startswith(firma)), None)
    if tipo is None:
        raise HTTPException(415, "Solo se aceptan imágenes JPG, PNG o documentos PDF.")
    sha = hashlib.sha256(datos).hexdigest()
    if uno(cn, "SELECT 1 AS x FROM evidencia WHERE hash_sha256 = ?", sha):
        raise HTTPException(409, "Ese archivo ya fue cargado como evidencia.")

    nombre = f"{uuid.uuid4().hex}{config.TIPOS_EVIDENCIA[tipo]}"
    # Todo o nada: si la base o el almacenamiento fallan, no queda ni la fila ni el archivo.
    with transaccion(cn):
        nuevo = siguiente_id(cn, "evidencia", "id_evidencia", "EVI-", 4)
        ejecutar(cn, """INSERT INTO evidencia (id_evidencia, id_transferencia, id_evaluacion, id_movimiento,
                        id_usuario_carga, url_s3, hash_sha256, tipo_documento, nivel_acceso)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                 nuevo, id_transferencia, id_evaluacion, id_movimiento, u["id_usuario"],
                 almacen.ruta_para(nombre), sha, tipo_documento.strip(), nivel_acceso)
        almacen.guardar(nombre, datos, tipo)
    return uno(cn, SQL_EVI + " WHERE ev.id_evidencia = ?", nuevo)


def ve_el_equipo(cn, id_dispositivo: str, u: dict) -> bool:
    """Misma regla que la ficha del equipo: GEN solo los que entregó, REA/BEN solo los asignados a su organización."""
    if u["id_rol"] == "GEN":
        return bool(uno(cn, """SELECT 1 AS x FROM dispositivo d JOIN lote l ON l.id_lote = d.id_lote
                               JOIN solicitud s ON s.id_solicitud = l.id_solicitud
                               WHERE d.id_dispositivo = ? AND s.id_usuario_generador = ?""", id_dispositivo, u["id_usuario"]))
    if u["id_rol"] in EXTERNOS:
        return bool(uno(cn, "SELECT 1 AS x FROM dispositivo d WHERE d.id_dispositivo = ? AND " + asignado_a_org(),
                        id_dispositivo, u["id_organizacion"]))
    return True


@router.get("/{id}/archivo")
def descargar(id: str, cn=Depends(get_db), u: dict = Depends(usuario_actual)):
    ev = uno(cn, SQL_EVI + " WHERE ev.id_evidencia = ?", id)
    if not ev:
        raise HTTPException(404, "Evidencia no encontrada.")
    # La foto del equipo (Interno) la ve todo el que ve el equipo (recomendación del docente); el resto sigue RN-07.
    foto = es_foto_publica(ev) and ve_el_equipo(cn, ev["id_dispositivo"], u)
    if not foto:
        if u["id_rol"] not in OPERAN:
            raise HTTPException(403, "Su rol no tiene permiso para esta acción.")
        if not puede_ver_evidencia(ev, u):
            raise HTTPException(403, "RN-07: evidencia restringida.")
    if not almacen.tiene_archivo(ev["url_s3"]):
        raise HTTPException(404, "Esta evidencia es un dato de ejemplo y no tiene archivo cargado.")
    archivo = almacen.leer(ev["url_s3"])
    if archivo is None:
        raise HTTPException(404, "No se encontró el archivo.")
    datos, ext = archivo
    tipo = next((t for t, e in config.TIPOS_EVIDENCIA.items() if e == ext), "application/octet-stream")
    return Response(datos, media_type=tipo, headers={"Content-Disposition": f'attachment; filename="{id}{ext}"'})
