"""Panel: indicadores (RF-INT-05), alertas de capacidad y auditoría."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from ecoraee_comun.db import ejecutar, get_db, todos, uno
from ecoraee_comun.seguridad import EXTERNOS, INTERNOS, asignado_a_org, requiere, usuario_actual

from .. import cache

router = APIRouter(prefix="/api", tags=["Panel, alertas y auditoría"])


@router.get("/panel")
def resumen(cn=Depends(get_db), u: dict = Depends(usuario_actual)):
    if u["id_rol"] == "GEN":
        mios = todos(cn, """SELECT d.estado_actual, COUNT(*) AS n, SUM(d.peso_kg) AS kg
                            FROM dispositivo d JOIN lote l ON l.id_lote = d.id_lote JOIN solicitud s ON s.id_solicitud = l.id_solicitud
                            WHERE s.id_usuario_generador = ? GROUP BY d.estado_actual""", u["id_usuario"])
        return {"por_estado": mios,
                "solicitudes": uno(cn, "SELECT COUNT(*) AS n FROM solicitud WHERE id_usuario_generador = ?", u["id_usuario"])["n"]}
    if u["id_rol"] in EXTERNOS:
        # Entidad externa: solo sus números (RNF-10).
        org = u["id_organizacion"]
        abiertas = """FROM transferencia t JOIN destino de ON de.id_destino = t.id_destino
                      WHERE de.id_organizacion = ? AND t.estado_cierre = 'Pendiente_Evidencia'"""
        return {"externo": True,
                "por_estado": todos(cn, "SELECT d.estado_actual, COUNT(*) AS n, SUM(d.peso_kg) AS kg FROM dispositivo d WHERE "
                                    + asignado_a_org() + " GROUP BY d.estado_actual", org),
                "por_confirmar": uno(cn, "SELECT COUNT(*) AS n " + abiertas, org)["n"],
                "por_tratar": uno(cn, "SELECT COUNT(*) AS n " + abiertas + """ AND NOT EXISTS
                                  (SELECT 1 FROM tratamiento tr WHERE tr.id_transferencia = t.id_transferencia)
                                  AND de.id_tipo_destino <> 'TD-BEN'""", org)["n"]}
    k = uno(cn, """SELECT
        (SELECT COUNT(*) FROM dispositivo) AS total_dispositivos,
        (SELECT COUNT(*) FROM dispositivo WHERE id_centro_actual IS NOT NULL) AS en_inventario,
        (SELECT ISNULL(SUM(peso_kg), 0) FROM dispositivo) AS kg_totales,
        (SELECT ISNULL(SUM(d.peso_kg), 0) FROM dispositivo d WHERE EXISTS (SELECT 1 FROM historial h
             WHERE h.id_dispositivo = d.id_dispositivo AND h.estado_nuevo IN ('Asignado', 'Valorizado'))) AS kg_recuperados,
        (SELECT CAST(100.0 * SUM(CASE WHEN estado_actual = 'Cerrado' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0) AS DECIMAL(5,1)) FROM dispositivo) AS trazabilidad_pct,
        (SELECT CAST(100.0 * SUM(ocupacion_actual_unidades) / SUM(capacidad_unidades) AS DECIMAL(5,1)) FROM centro) AS capacidad_usada_pct,
        (SELECT COUNT(*) FROM solicitud WHERE estado_solicitud = 'Pendiente') AS solicitudes_pendientes,
        (SELECT COUNT(*) FROM transferencia WHERE estado_cierre = 'Pendiente_Evidencia') AS transferencias_abiertas,
        (SELECT COUNT(*) FROM movimiento WHERE estado_movimiento = 'Abierto') AS movimientos_abiertos,
        (SELECT COUNT(*) FROM alerta WHERE estado_alerta = 'Abierta') AS alertas_abiertas""")
    k["por_estado"] = todos(cn, "SELECT estado_actual, COUNT(*) AS n, SUM(peso_kg) AS kg FROM dispositivo GROUP BY estado_actual")
    k["por_clasificacion"] = todos(cn, """SELECT cl.nombre_clasificacion, COUNT(*) AS n
        FROM (SELECT e.id_clasificacion, ROW_NUMBER() OVER (PARTITION BY e.id_dispositivo ORDER BY e.fecha_evaluacion DESC, e.id_evaluacion DESC) AS fila
              FROM evaluacion e) ult
        JOIN clasificacion cl ON cl.id_clasificacion = ult.id_clasificacion WHERE ult.fila = 1 GROUP BY cl.nombre_clasificacion""")
    k["centros"] = todos(cn, """SELECT id_centro, nombre_centro, capacidad_unidades, ocupacion_actual_unidades,
        CAST(100.0 * ocupacion_actual_unidades / capacidad_unidades AS DECIMAL(5,1)) AS ocupacion_pct FROM centro ORDER BY nombre_centro""")
    k["cuellos_botella"] = todos(cn, """SELECT v.id_escenario, v.nombre_origen, v.nombre_destino, v.capacidad_kg, v.flujo_kg
        FROM vw_resultado_flujo v
        WHERE v.en_corte_minimo = 1 AND v.nro_ejecucion = (SELECT MAX(nro_ejecucion) FROM resultado r WHERE r.id_escenario = v.id_escenario)
          AND v.id_escenario = 'ESC-1' ORDER BY v.nro_arista""")
    k["ultimos_cambios"] = todos(cn, """SELECT h.id_dispositivo, h.estado_anterior, h.estado_nuevo, h.fecha_cambio, h.responsable
        FROM vw_trazabilidad h ORDER BY h.fecha_cambio DESC, h.nro_cambio DESC OFFSET 0 ROWS FETCH NEXT 6 ROWS ONLY""")
    return k


@router.get("/indicadores")
def indicadores(periodo: Optional[str] = None, cn=Depends(get_db), _: dict = Depends(requiere(*INTERNOS))):
    if periodo:
        return todos(cn, "SELECT * FROM indicador WHERE periodo = ? ORDER BY nombre", periodo)
    return todos(cn, "SELECT * FROM indicador ORDER BY periodo DESC, nombre")


@router.get("/indicadores/tablero")
def tablero(respuesta: Response, escenario: Optional[str] = None, cn=Depends(get_db), _: dict = Depends(requiere(*INTERNOS))):
    """Métricas mínimas del PDF 10.2 (RF-INT-05). Solo agregados: no devuelve datos personales (RNF-10).
    Es igual para todos los internos, así que se guarda en la caché corta (app/cache.py)."""
    t, hit = cache.obtener(f"tablero:{escenario or ''}", lambda: _calcular_tablero(cn, escenario))
    cache.marcar(respuesta, hit)
    return t


def _calcular_tablero(cn, escenario: Optional[str]) -> dict:
    t = uno(cn, """SELECT COUNT(*) AS total, ISNULL(SUM(peso_kg), 0) AS kg,
        SUM(CASE WHEN estado_actual = 'Cerrado' THEN 1 ELSE 0 END) AS cerrados,
        SUM(CASE WHEN id_centro_actual IS NOT NULL THEN 1 ELSE 0 END) AS en_inventario FROM dispositivo""")
    t["trazabilidad_pct"] = round(100.0 * t["cerrados"] / t["total"], 1) if t["total"] else 0
    # Destino final de cada equipo = su última transferencia (un equipo puede pasar por un taller y luego a un beneficiario).
    t["por_destino"] = todos(cn, """SELECT td.id_tipo_destino, td.nombre_tipo, td.estado_resultante,
            COUNT(ult.id_dispositivo) AS n, ISNULL(SUM(d.peso_kg), 0) AS kg,
            SUM(CASE WHEN ult.estado_cierre = 'Cerrado' THEN 1 ELSE 0 END) AS cerrados
        FROM tipo_destino td
        LEFT JOIN (SELECT t.id_dispositivo, de.id_tipo_destino, t.estado_cierre,
                          ROW_NUMBER() OVER (PARTITION BY t.id_dispositivo ORDER BY t.fecha_transferencia DESC, t.id_transferencia DESC) AS fila
                   FROM transferencia t JOIN destino de ON de.id_destino = t.id_destino) ult
               ON ult.id_tipo_destino = td.id_tipo_destino AND ult.fila = 1
        LEFT JOIN dispositivo d ON d.id_dispositivo = ult.id_dispositivo
        GROUP BY td.id_tipo_destino, td.nombre_tipo, td.estado_resultante ORDER BY td.id_tipo_destino""")
    con_destino = sum(x["n"] for x in t["por_destino"])
    for x in t["por_destino"]:
        x["pct"] = round(100.0 * x["n"] / con_destino, 1) if con_destino else 0
    t["con_destino"] = con_destino
    t["por_categoria"] = todos(cn, """SELECT c.nombre_categoria AS nombre, COUNT(d.id_dispositivo) AS n, ISNULL(SUM(d.peso_kg), 0) AS kg
        FROM categoria c LEFT JOIN dispositivo d ON d.id_categoria = c.id_categoria
        GROUP BY c.nombre_categoria ORDER BY kg DESC, c.nombre_categoria""")
    # Valor de negocio: kg que llegaron y kg que ya tienen destino final confirmado, por mes.
    t["por_periodo"] = todos(cn, """SELECT p.periodo, ISNULL(r.n, 0) AS n_registrados, ISNULL(r.kg, 0) AS kg_registrados,
            ISNULL(g.n, 0) AS n_gestionados, ISNULL(g.kg, 0) AS kg_gestionados
        FROM (SELECT SUBSTRING(CAST(fecha_registro AS VARCHAR(30)), 1, 7) AS periodo FROM dispositivo
              UNION SELECT SUBSTRING(CAST(fecha_confirmacion_cierre AS VARCHAR(30)), 1, 7) FROM transferencia WHERE estado_cierre = 'Cerrado') p
        LEFT JOIN (SELECT SUBSTRING(CAST(fecha_registro AS VARCHAR(30)), 1, 7) AS periodo, COUNT(*) AS n, SUM(peso_kg) AS kg FROM dispositivo GROUP BY SUBSTRING(CAST(fecha_registro AS VARCHAR(30)), 1, 7)) r ON r.periodo = p.periodo
        LEFT JOIN (SELECT SUBSTRING(CAST(c.fecha AS VARCHAR(30)), 1, 7) AS periodo, COUNT(*) AS n, SUM(d.peso_kg) AS kg
                   FROM (SELECT id_dispositivo, MIN(fecha_confirmacion_cierre) AS fecha FROM transferencia WHERE estado_cierre = 'Cerrado' GROUP BY id_dispositivo) c
                   JOIN dispositivo d ON d.id_dispositivo = c.id_dispositivo GROUP BY SUBSTRING(CAST(c.fecha AS VARCHAR(30)), 1, 7)) g ON g.periodo = p.periodo
        WHERE p.periodo IS NOT NULL ORDER BY p.periodo""")
    t["por_estado"] = todos(cn, """SELECT estado_actual AS nombre, COUNT(*) AS n, ISNULL(SUM(peso_kg), 0) AS kg
        FROM dispositivo GROUP BY estado_actual ORDER BY n DESC""")
    t["por_centro"] = todos(cn, """SELECT c.id_centro, c.nombre_centro AS nombre, c.capacidad_unidades, c.ocupacion_actual_unidades,
            CAST(100.0 * c.ocupacion_actual_unidades / NULLIF(c.capacidad_unidades, 0) AS DECIMAL(5,1)) AS ocupacion_pct,
            (SELECT ISNULL(SUM(d.peso_kg), 0) FROM dispositivo d WHERE d.id_centro_actual = c.id_centro) AS kg
        FROM centro c ORDER BY ocupacion_pct DESC, c.nombre_centro""")
    # Red: el escenario pedido o el último que se ejecutó.
    esc = escenario or (uno(cn, "SELECT id_escenario FROM resultado ORDER BY fecha_ejecucion DESC, nro_ejecucion DESC OFFSET 0 ROWS FETCH NEXT 1 ROWS ONLY") or {}).get("id_escenario")
    t["red"] = None
    if esc:
        aristas = todos(cn, """SELECT v.nro_arista, v.nombre_origen, v.nombre_destino, v.capacidad_kg, v.flujo_kg, v.uso_pct, v.saturada,
                v.en_corte_minimo, v.flujo_maximo_kg, v.nro_ejecucion
            FROM vw_resultado_flujo v
            WHERE v.id_escenario = ? AND v.nro_ejecucion = (SELECT MAX(nro_ejecucion) FROM resultado WHERE id_escenario = ?)
            ORDER BY v.uso_pct DESC, v.nro_arista""", esc, esc)
        nombre = uno(cn, "SELECT nombre_escenario FROM escenario WHERE id_escenario = ?", esc)
        t["red"] = {"id_escenario": esc, "nombre": nombre["nombre_escenario"] if nombre else esc,
                    "flujo_maximo_kg": aristas[0]["flujo_maximo_kg"] if aristas else None,
                    "nro_ejecucion": aristas[0]["nro_ejecucion"] if aristas else None, "aristas": aristas}
    t["historico"] = todos(cn, "SELECT nombre, periodo, valor, fecha_calculo FROM indicador ORDER BY periodo DESC, nombre")
    return t


@router.post("/indicadores/calcular")
def calcular(periodo: str = Query(default_factory=lambda: date.today().strftime("%Y-%m"), pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
             cn=Depends(get_db), _: dict = Depends(requiere("COO"))):
    ejecutar(cn, "EXEC sp_calcular_indicadores ?", periodo)
    return todos(cn, "SELECT * FROM indicador WHERE periodo = ? ORDER BY nombre", periodo)


@router.get("/alertas")
def alertas(cn=Depends(get_db), _: dict = Depends(requiere(*INTERNOS))):
    return todos(cn, """SELECT a.*, c.nombre_centro FROM alerta a JOIN centro c ON c.id_centro = a.id_centro
                        ORDER BY CASE a.estado_alerta WHEN 'Abierta' THEN 0 ELSE 1 END, a.fecha DESC""")


@router.post("/alertas/{id}/atender")
def atender(id: int, cn=Depends(get_db), _: dict = Depends(requiere("OPE", "COO"))):
    if ejecutar(cn, "UPDATE alerta SET estado_alerta = 'Atendida' WHERE id_alerta = ? AND estado_alerta = 'Abierta'", id) == 0:
        raise HTTPException(404, "La alerta no existe o ya fue atendida.")
    return uno(cn, "SELECT * FROM alerta WHERE id_alerta = ?", id)


@router.get("/auditoria")
def auditoria(tabla: Optional[str] = None, limite: int = Query(200, ge=1, le=1000),
              cn=Depends(get_db), _: dict = Depends(requiere("ADM"))):
    sql = """SELECT a.*, CONCAT(u.nombres, ' ', u.apellidos) AS usuario FROM auditoria a
             LEFT JOIN usuario u ON u.id_usuario = a.id_usuario"""
    orden = " ORDER BY a.id_auditoria DESC OFFSET 0 ROWS FETCH NEXT ? ROWS ONLY"
    if tabla:
        return todos(cn, sql + " WHERE a.tabla_afectada = ?" + orden, tabla, limite)
    return todos(cn, sql + orden, limite)
