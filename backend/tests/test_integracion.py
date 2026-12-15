"""Pruebas de integración: API + SQL Server real (Parte 4 del segundo avance).

Requisitos: la base EcoRaEE_CLOUD creada con 01_DDL, 02_DML y 12_usuarios_demo,
y el archivo backend/.env configurado. Ejecutar desde backend/:
    python -m pytest -v
Las pruebas crean sus propios datos (solicitud, equipos y un centro de acopio de
prueba con capacidad amplia), así que se pueden repetir sin que se llene el
Acopio Campus Norte de la demo. Para dejar la base limpia antes de presentar,
vuelva a ejecutar 01_DDL, 02_DML y 12_usuarios_demo.
"""
import io
import os
import struct
import uuid
import zlib

import httpx
from fastapi.testclient import TestClient

from app.main import app

CLAVE = "EcoRaee2026!"
# Con ECORAEE_URL (p. ej. http://localhost:8000, el gateway de levantar_servicios.py) las mismas pruebas corren por HTTP
# contra los servicios separados, cada uno con su usuario de SQL; sin ella, contra la API en un solo proceso.
c = httpx.Client(base_url=os.environ["ECORAEE_URL"], timeout=60) if os.environ.get("ECORAEE_URL") else TestClient(app)
_tokens: dict[str, str] = {}


def h(correo: str) -> dict:
    if correo not in _tokens:
        r = c.post("/api/auth/login", json={"correo": correo, "password": CLAVE})
        assert r.status_code == 200, r.text
        _tokens[correo] = r.json()["token"]
    return {"Authorization": f"Bearer {_tokens[correo]}"}


ADM, GEN, OPE, TEC, COO, REA = ("admin@ecoraee.test", "gen1@ecoraee.test", "ope1@ecoraee.test",
                                 "tec1@ecoraee.test", "coo1@ecoraee.test", "rec1@ecoraee.test")
TAL, BEN, COO2 = "rea1@ecoraee.test", "ben1@ecoraee.test", "coo2@ecoraee.test"


_centro: list[str] = []


def centro_prueba() -> str:
    """Centro de acopio propio de las pruebas (se crea una vez por ejecución, con 500 lugares)."""
    if not _centro:
        r = c.post("/api/centros", headers=h(ADM), json={"id_tipo_centro": "TC-ACO", "nombre_centro": f"Prueba {uuid.uuid4().hex[:5]}",
                                                        "capacidad_unidades": 500, "capacidad_volumetrica_m3": 50})
        assert r.status_code == 201, r.text
        _centro.append(r.json()["id_centro"])
    return _centro[0]


def png_unico() -> bytes:
    """PNG válido de 1x1 con un texto único (cada evidencia tiene hash distinto)."""
    def chunk(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    txt = b"Comment\x00" + uuid.uuid4().hex.encode()
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"tEXt", txt)
            + chunk(b"IDAT", zlib.compress(b"\x00\x00\x00\x00")) + chunk(b"IEND", b""))


def subir_evidencia(correo, tipo="Foto de prueba", **origen):
    return c.post("/api/evidencias", headers=h(correo),
                  data={"tipo_documento": tipo, **origen},
                  files={"archivo": ("foto.png", io.BytesIO(png_unico()), "image/png")})


# ------------------------------------------------------------------ 1. conexión
def test_health_frontend_backend_bd():
    r = c.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok"}              # anónimo: sin versión ni nombre de la base
    assert c.get("/api/health/detalle").status_code == 401
    assert c.get("/api/health/detalle", headers=h(COO)).status_code == 403
    assert c.get("/api/health/detalle", headers=h(ADM)).json()["base"] in ("EcoRaEE_CLOUD", "ecoraee")
    assert c.get("/").status_code == 200            # el frontend se sirve


# ------------------------------------------------------------------ 2. login y roles (CP-01)
def test_login_incorrecto():
    r = c.post("/api/auth/login", json={"correo": "gen2@ecoraee.test", "password": "otra-clave"})
    assert r.status_code == 401
    assert "incorrectos" in r.json()["detalle"]


def test_login_usuario_inactivo():
    r = c.post("/api/auth/login", json={"correo": "tec2@ecoraee.test", "password": CLAVE})
    assert r.status_code == 401


def test_sin_token():
    assert c.get("/api/dispositivos").status_code == 401


def test_acceso_por_rol():
    assert c.get("/api/auditoria", headers=h(GEN)).status_code == 403
    assert c.post("/api/movimientos", headers=h(TEC), json={"id_dispositivo": "DSP-003",
                  "id_centro_destino": "C-LAB", "ubicacion": "x"}).status_code == 403
    assert c.get("/api/auditoria", headers=h(ADM)).status_code == 200
    # El generador solo ve sus propios equipos
    mios = c.get("/api/dispositivos", headers=h(GEN)).json()
    assert mios and all(d["id_usuario_generador"] == "U-GEN1" for d in mios)


# ------------------------------------------------------------------ 3. CRUD de catálogos
def test_crud_marca():
    r = c.post("/api/catalogos/marcas", headers=h(ADM), json={"nombre_marca": f"Marca {uuid.uuid4().hex[:6]}",
                                                              "categorias": ["CAT-CEL", "CAT-LAP"]})
    assert r.status_code == 201 and r.json()["categorias"] == ["CAT-CEL", "CAT-LAP"]
    id_marca = r.json()["id_marca"]
    marcas = c.get("/api/catalogos/marcas", headers=h(GEN)).json()
    assert next(m for m in marcas if m["id_marca"] == id_marca)["categorias"] == ["CAT-CEL", "CAT-LAP"]
    r = c.put(f"/api/catalogos/marcas/{id_marca}", headers=h(ADM), json={"nombre_marca": f"Editada {uuid.uuid4().hex[:6]}"})
    assert r.status_code == 200 and r.json()["nombre_marca"].startswith("Editada")
    assert c.delete(f"/api/catalogos/marcas/{id_marca}", headers=h(ADM)).status_code == 204
    # Una marca usada por dispositivos no se puede borrar (integridad referencial, CP-04)
    r = c.delete("/api/catalogos/marcas/M-DEL", headers=h(ADM))
    assert r.status_code == 409


def test_validaciones():
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro_prueba(),
               "dispositivos": [{"id_categoria": "CAT-LAP", "id_marca": "M-HP", "peso_kg": -2}]})
    assert r.status_code == 422
    assert r.json()["campos"][0]["campo"].endswith("peso_kg")
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": "C-NO-EXISTE",
               "dispositivos": [{"id_categoria": "CAT-LAP", "id_marca": "M-HP", "peso_kg": 2}]})
    assert r.status_code == 400                       # FK inválida


# ------------------------------------------------------------------ 3b. peso en otras unidades (se guarda en kg)
def test_peso_en_otras_unidades_se_guarda_en_kg():
    r = c.get("/api/dispositivos/unidades-peso", headers=h(GEN))
    assert r.status_code == 200 and {u["unidad"] for u in r.json()} == {"kg", "g", "lb"}
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro_prueba(), "dispositivos": [
        {"id_categoria": "CAT-LAP", "id_marca": "M-HP", "peso": 5, "unidad": "lb"},       # 5 lb  = 2,27 kg
        {"id_categoria": "CAT-CEL", "id_marca": "M-SAM", "peso": 180, "unidad": "g"},     # 180 g = 0,18 kg
        {"id_categoria": "CAT-CEL", "id_marca": "M-SAM", "peso": 230, "unidad": "g"},     # 230 g = 0,23 kg
        {"id_categoria": "CAT-LAP", "id_marca": "M-HP", "peso": 2.5}]})                   # sin unidad = kg
    assert r.status_code == 201, r.text
    sol = c.get(f"/api/solicitudes/{r.json()['id_solicitud']}", headers=h(GEN)).json()
    assert sorted(float(d["peso_kg"]) for d in sol["dispositivos"]) == [0.18, 0.23, 2.27, 2.5]
    # editar en libras también convierte
    uno = next(d for d in sol["dispositivos"] if float(d["peso_kg"]) == 2.5)
    r = c.put(f"/api/dispositivos/{uno['id_dispositivo']}", headers=h(GEN),
              json={"id_categoria": "CAT-LAP", "id_marca": "M-HP", "peso": 10, "unidad": "lb"})
    assert r.status_code == 200 and float(r.json()["peso_kg"]) == 4.54
    c.delete(f"/api/solicitudes/{sol['id_solicitud']}", headers=h(GEN))   # no deja lugares reservados
    # fuera de rango después de convertir (2000 lb = 907 kg), unidad desconocida y sin peso
    for malo in ({"peso": 2000, "unidad": "lb"}, {"peso": 3, "unidad": "oz"}, {}):
        r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro_prueba(),
                   "dispositivos": [{"id_categoria": "CAT-LAP", "id_marca": "M-HP", **malo}]})
        assert r.status_code == 422, r.text


# ------------------------------------------------------------------ 3c. no se crea una solicitud si el centro no tiene espacio
def test_solicitud_exige_centro_con_espacio():
    r = c.post("/api/centros", headers=h(ADM), json={"id_tipo_centro": "TC-ACO", "nombre_centro": f"Acopio {uuid.uuid4().hex[:5]}",
                                                    "capacidad_unidades": 1, "capacidad_volumetrica_m3": 1})
    assert r.status_code == 201, r.text
    centro = r.json()["id_centro"]
    equipo = {"id_categoria": "CAT-CEL", "id_marca": "M-SAM", "peso": 180, "unidad": "g"}
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro, "dispositivos": [equipo, equipo]})
    assert r.status_code == 409                       # 2 equipos, 1 lugar
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro, "dispositivos": []})
    assert r.status_code == 422                       # al menos un equipo
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro, "dispositivos": [equipo]})
    assert r.status_code == 201, r.text
    sol = r.json()["id_solicitud"]
    libres = next(x for x in c.get("/api/centros", headers=h(GEN)).json() if x["id_centro"] == centro)["libres"]
    assert libres == 0                                # el equipo pendiente ya reserva el lugar
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro, "dispositivos": [equipo]})
    assert r.status_code == 409                       # centro con 0 libres
    r = c.post(f"/api/solicitudes/{sol}/dispositivos", headers=h(GEN), json=equipo)
    assert r.status_code == 409                       # tampoco se puede agregar otro equipo
    c.delete(f"/api/solicitudes/{sol}", headers=h(GEN))


# ------------------------------------------------------------------ 3d. marca según categoría y modalidad de entrega
def test_marca_de_la_categoria_y_modalidad():
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro_prueba(), "dispositivos": [
        {"id_categoria": "CAT-CEL", "id_marca": "M-EPS", "peso_kg": 0.2}]})     # Epson no fabrica celulares
    assert r.status_code == 422 and "no corresponde" in r.json()["detalle"]
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro_prueba(), "dispositivos": [
        {"id_categoria": "CAT-CEL", "id_marca": "M-SAM", "peso_kg": 0.2}]})     # sin modalidad = Entrega
    assert r.status_code == 201 and r.json()["modalidad"] == "Entrega"
    sol = r.json()["id_solicitud"]
    r = c.put(f"/api/solicitudes/{sol}/recoleccion", headers=h(OPE),
              json={"id_usuario_operador": "U-OPE1", "fecha_programada": "2030-01-15T09:00:00"})
    assert r.status_code == 409                       # una entrega en el centro no lleva recolección
    r = c.put(f"/api/solicitudes/{sol}", headers=h(GEN), json={"id_centro_destino": centro_prueba(), "modalidad": "Recoleccion"})
    assert r.status_code == 200 and r.json()["modalidad"] == "Recoleccion"
    r = c.put(f"/api/solicitudes/{sol}/recoleccion", headers=h(OPE),
              json={"id_usuario_operador": "U-OPE1", "fecha_programada": "2030-01-15T09:00:00"})
    assert r.status_code == 200
    c.delete(f"/api/solicitudes/{sol}", headers=h(GEN))


# ------------------------------------------------------------------ 4. ciclo completo (CP-14)
def test_ciclo_completo_de_trazabilidad():
    serie = "SN-T" + uuid.uuid4().hex[:8].upper()
    # Generador registra la solicitud con 2 equipos (create)
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro_prueba(), "modalidad": "Recoleccion", "dispositivos": [
        {"id_categoria": "CAT-IMP", "id_marca": "M-EPS", "numero_serie": serie, "modelo": "L3150", "peso_kg": 6.1},
        {"id_categoria": "CAT-CEL", "id_marca": "M-SAM", "modelo": "A10", "peso_kg": 0.2}]})
    assert r.status_code == 201, r.text
    sol = r.json()
    assert sol["estado_solicitud"] == "Pendiente" and sol["n_dispositivos"] == 2
    d1, d2 = (d["id_dispositivo"] for d in sol["dispositivos"])

    # CP-02: no se repite el número de serie
    r = c.post(f"/api/solicitudes/{sol['id_solicitud']}/dispositivos", headers=h(GEN),
               json={"id_categoria": "CAT-IMP", "id_marca": "M-EPS", "numero_serie": serie, "peso_kg": 5})
    assert r.status_code == 409

    # update: corrige el peso mientras está Registrado
    r = c.put(f"/api/dispositivos/{d1}", headers=h(GEN), json={"id_categoria": "CAT-IMP", "id_marca": "M-EPS",
              "numero_serie": serie, "modelo": "L3150", "peso_kg": 6.3})
    assert r.status_code == 200 and float(r.json()["peso_kg"]) == 6.3

    # CP-03: no se puede evaluar un equipo que no fue recolectado
    r = c.post("/api/evaluaciones", headers=h(TEC), json={"id_dispositivo": d1, "id_condicion": "CON-FMA",
               "id_clasificacion": "CL-REC", "diagnostico": "Placa dañada, se recicla"})
    assert r.status_code == 409

    # Operador programa la recolección y recibe la solicitud (sp_recibir_solicitud)
    r = c.put(f"/api/solicitudes/{sol['id_solicitud']}/recoleccion", headers=h(OPE),
              json={"id_usuario_operador": "U-OPE1", "fecha_programada": "2030-01-15T09:00:00"})
    assert r.status_code == 200
    r = c.post(f"/api/solicitudes/{sol['id_solicitud']}/recibir", headers=h(OPE), json={"ubicacion": "Estante T"})
    assert r.status_code == 200, r.text
    assert r.json()["estado_solicitud"] == "Recibida"
    assert all(d["estado_actual"] == "Recolectado" for d in r.json()["dispositivos"])

    # Técnico evalúa (RN-02)
    for disp, cl, co in ((d1, "CL-REC", "CON-FMA"), (d2, "CL-NRE", "CON-DES")):
        r = c.post("/api/evaluaciones", headers=h(TEC), json={"id_dispositivo": disp, "id_condicion": co,
                   "id_clasificacion": cl, "diagnostico": "Diagnóstico de prueba automatizada"})
        assert r.status_code == 201, r.text

    # RN-04: un equipo No recuperable no puede ir a un beneficiario
    r = c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": d2, "id_destino": "D-FUN"})
    assert r.status_code == 409 and "RN-04" in r.json()["detalle"]

    # Movimiento al laboratorio; RN-03: no se cierra sin evidencia
    r = c.post("/api/movimientos", headers=h(COO), json={"id_dispositivo": d1, "id_centro_destino": "C-LAB", "ubicacion": "Mesa T"})
    assert r.status_code == 201, r.text
    mov = r.json()["id_movimiento"]
    r = c.post(f"/api/movimientos/{mov}/cerrar", headers=h(COO))
    assert r.status_code == 409 and "RN-03" in r.json()["detalle"]
    assert subir_evidencia(COO, id_movimiento=mov).status_code == 201
    assert c.post(f"/api/movimientos/{mov}/cerrar", headers=h(COO)).json()["estado_movimiento"] == "Cerrado"

    # Transferencia al gestor de reciclaje, tratamiento y confirmación (RN-08)
    r = c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": d1, "id_destino": "D-REC"})
    assert r.status_code == 201, r.text
    tr = r.json()["id_transferencia"]
    r = c.post("/api/tratamientos", headers=h(REA), json={"id_transferencia": tr, "tipo_tratamiento": "Reciclaje",
               "resultado": "Separación de plásticos y metales"})
    assert r.status_code == 201, r.text
    r = c.post(f"/api/transferencias/{tr}/confirmar", headers=h(REA))
    assert r.status_code == 409 and "RN-08" in r.json()["detalle"]
    assert subir_evidencia(REA, id_transferencia=tr).status_code == 201
    assert c.post(f"/api/transferencias/{tr}/confirmar", headers=h(REA)).json()["estado_cierre"] == "Cerrado"

    # Cierre de la trazabilidad y consulta de la línea de vida
    r = c.post(f"/api/dispositivos/{d1}/cerrar", headers=h(COO))
    assert r.status_code == 200 and r.json()["estado_actual"] == "Cerrado"
    det = c.get(f"/api/dispositivos/{d1}", headers=h(COO)).json()
    assert [x["estado_nuevo"] for x in det["historial"]] == ["Registrado", "Recolectado", "Evaluado", "Reciclaje", "Valorizado", "Cerrado"]
    assert len(det["evidencias"]) == 2

    # Generador consulta su equipo por QR
    assert c.get(f"/api/dispositivos/{det['codigo_qr']}", headers=h(GEN)).json()["estado_actual"] == "Cerrado"


# ------------------------------------------------------------------ 5. rollback por capacidad (CP-05)
def test_rollback_centro_lleno():
    r = c.post("/api/centros", headers=h(ADM), json={"id_tipo_centro": "TC-BOD", "nombre_centro": f"Bodega {uuid.uuid4().hex[:5]}",
               "capacidad_unidades": 1, "capacidad_volumetrica_m3": 1})
    assert r.status_code == 201
    centro = r.json()["id_centro"]
    evaluados = [d for d in c.get("/api/dispositivos?estado=Evaluado", headers=h(COO)).json() if d["id_centro_actual"]]
    a, b = evaluados[0], evaluados[1]
    assert c.post("/api/movimientos", headers=h(COO), json={"id_dispositivo": a["id_dispositivo"],
                  "id_centro_destino": centro, "ubicacion": "B1"}).status_code == 201
    r = c.post("/api/movimientos", headers=h(COO), json={"id_dispositivo": b["id_dispositivo"],
               "id_centro_destino": centro, "ubicacion": "B2"})
    assert r.status_code == 409 and "RN-06" in r.json()["detalle"]
    # Nada cambió para el segundo equipo
    assert c.get(f"/api/dispositivos/{b['id_dispositivo']}", headers=h(COO)).json()["id_centro_actual"] == b["id_centro_actual"]
    assert c.get(f"/api/centros/{centro}", headers=h(COO)).json()["ocupacion_actual_unidades"] == 1


# ------------------------------------------------------------------ 6. flujo máximo con datos de la BD (CP-07, CP-09)
def test_flujo_maximo_desde_bd():
    r = c.post("/api/red/escenarios/ESC-1/ejecutar", headers=h(COO))
    assert r.status_code == 200, r.text
    res = r.json()
    assert float(res["resultado"]["flujo_maximo_kg"]) == 140
    assert float(res["capacidad_corte"]) == 140                       # flujo máximo = corte mínimo
    corte = {(a["nombre_origen"], a["nombre_destino"]) for a in res["resultado"]["aristas"] if a["en_corte_minimo"]}
    assert ("Laboratorio de Evaluación", "Disposición final") in corte
    esperado = {"ESC-2": 145, "ESC-3": 140, "ESC-4": 145, "ESC-5": 180}
    for esc, valor in esperado.items():
        assert float(c.post(f"/api/red/escenarios/{esc}/ejecutar", headers=h(COO)).json()["resultado"]["flujo_maximo_kg"]) == valor


def test_indicadores_tablero():
    """RF-INT-05: métricas de la sección 10.2, solo para internos y sin datos personales (RNF-10)."""
    c.post("/api/red/escenarios/ESC-1/ejecutar", headers=h(COO))
    r = c.get("/api/indicadores/tablero?escenario=ESC-1", headers=h(COO))
    assert r.status_code == 200, r.text
    t = r.json()
    assert t["total"] > 0 and 0 <= t["trazabilidad_pct"] <= 100
    assert t["cerrados"] <= t["total"] and t["en_inventario"] <= t["total"]
    assert {x["id_tipo_destino"] for x in t["por_destino"]} == {"TD-REA", "TD-BEN", "TD-GES", "TD-DIS"}
    if t["con_destino"]:
        assert abs(sum(x["pct"] for x in t["por_destino"]) - 100) < 0.5
    assert sum(x["n"] for x in t["por_categoria"]) == t["total"]
    assert sum(x["n"] for x in t["por_estado"]) == t["total"]
    assert t["red"]["id_escenario"] == "ESC-1" and float(t["red"]["flujo_maximo_kg"]) == 140
    assert any(a["en_corte_minimo"] for a in t["red"]["aristas"])
    texto = r.text.lower()
    assert "correo" not in texto and "hash" not in texto and "@" not in texto
    assert c.get("/api/indicadores/tablero", headers=h(ADM)).status_code == 200
    for externo in (GEN, REA):
        assert c.get("/api/indicadores/tablero", headers=h(externo)).status_code == 403


def test_crud_escenario():
    r = c.post("/api/red/escenarios", headers=h(COO), json={"nombre_escenario": "Prueba API", "aristas": [
        {"id_nodo_origen": "N-S", "id_nodo_destino": "N-NOR", "capacidad_kg": 50},
        {"id_nodo_origen": "N-NOR", "id_nodo_destino": "N-REC", "capacidad_kg": 30},
        {"id_nodo_origen": "N-REC", "id_nodo_destino": "N-T", "capacidad_kg": 90}]})
    assert r.status_code == 201, r.text
    esc = r.json()["id_escenario"]
    assert float(c.post(f"/api/red/escenarios/{esc}/ejecutar", headers=h(COO)).json()["resultado"]["flujo_maximo_kg"]) == 30
    assert c.delete(f"/api/red/escenarios/{esc}", headers=h(COO)).status_code == 204


# ------------------------------------------------------------------ 7. usuarios (eliminación lógica)
def test_crud_usuario():
    correo = f"nuevo.{uuid.uuid4().hex[:6]}@ecoraee.test"
    r = c.post("/api/usuarios", headers=h(ADM), json={"id_organizacion": "ORG-CS", "id_rol": "OPE", "nombres": "Ana",
               "apellidos": "Prueba", "correo_institucional": correo, "password": "ClaveSegura1"})
    assert r.status_code == 201, r.text
    uid = r.json()["id_usuario"]
    assert c.post("/api/auth/login", json={"correo": correo, "password": "ClaveSegura1"}).status_code == 200
    assert c.delete(f"/api/usuarios/{uid}", headers=h(ADM)).json()["activo"] is False
    assert c.post("/api/auth/login", json={"correo": correo, "password": "ClaveSegura1"}).status_code == 401


# ------------------------------------------------------------------ 9. acceso por organización y separación de funciones (CP-01)
def _equipo_enviado_al_taller() -> tuple[str, str]:
    """Lleva un equipo nuevo hasta una transferencia abierta al Taller (ORG-TAL), autorizada por coo1."""
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro_prueba(), "modalidad": "Recoleccion",
               "dispositivos": [{"id_categoria": "CAT-LAP", "id_marca": "M-DEL", "peso_kg": 2.1}]})
    assert r.status_code == 201, r.text
    sol, disp = r.json()["id_solicitud"], r.json()["dispositivos"][0]["id_dispositivo"]
    assert c.put(f"/api/solicitudes/{sol}/recoleccion", headers=h(OPE),
                 json={"id_usuario_operador": "U-OPE1", "fecha_programada": "2030-02-01T09:00:00"}).status_code == 200
    assert c.post(f"/api/solicitudes/{sol}/recibir", headers=h(OPE), json={"ubicacion": "Estante O"}).status_code == 200
    r = c.post("/api/evaluaciones", headers=h(TEC), json={"id_dispositivo": disp, "id_condicion": "CON-FME",
               "id_clasificacion": "CL-REP", "diagnostico": "Batería agotada, se puede reparar"})
    assert r.status_code == 201, r.text
    # RN-09: una laptop sale de la universidad solo con el acta de borrado de datos
    assert subir_evidencia(TEC, tipo="Acta de borrado de datos", id_evaluacion=r.json()["id_evaluacion"]).status_code == 201
    r = c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": disp, "id_destino": "D-TAL"})
    assert r.status_code == 201, r.text
    return disp, r.json()["id_transferencia"]


def test_acceso_por_organizacion():
    disp, tr = _equipo_enviado_al_taller()
    # D-21: el gestor de reciclaje no ve la transferencia del taller; el taller sí
    assert tr not in [t["id_transferencia"] for t in c.get("/api/transferencias", headers=h(REA)).json()]
    assert tr in [t["id_transferencia"] for t in c.get("/api/transferencias", headers=h(TAL)).json()]
    # D-22 y D-23: otra organización no registra el tratamiento ni confirma
    r = c.post("/api/tratamientos", headers=h(REA), json={"id_transferencia": tr, "tipo_tratamiento": "Reacondicionamiento",
               "resultado": "Intento de otra organización"})
    assert r.status_code == 403
    assert subir_evidencia(REA, id_transferencia=tr).status_code == 403
    assert c.post(f"/api/transferencias/{tr}/confirmar", headers=h(BEN)).status_code == 403
    # D-24: las entidades externas no ven solicitudes
    assert c.get("/api/solicitudes", headers=h(BEN)).status_code == 403
    assert c.get("/api/solicitudes", headers=h(TAL)).status_code == 403
    # D-25: solo ven los equipos enviados a su organización
    del_taller = [d["id_dispositivo"] for d in c.get("/api/dispositivos", headers=h(TAL)).json()]
    assert disp in del_taller and len(del_taller) < len(c.get("/api/dispositivos", headers=h(COO)).json())
    assert disp not in [d["id_dispositivo"] for d in c.get("/api/dispositivos", headers=h(BEN)).json()]
    assert c.get(f"/api/dispositivos/{disp}", headers=h(BEN)).status_code == 403
    assert c.get(f"/api/dispositivos/{disp}", headers=h(TAL)).status_code == 200
    # D-26: red, escenarios, alertas y la lista de usuarios son internas
    for ruta in ("/api/red/escenarios", "/api/alertas", "/api/usuarios", "/api/destinos"):
        assert c.get(ruta, headers=h(BEN)).status_code == 403, ruta
        assert c.get(ruta, headers=h(TAL)).status_code == 403, ruta
    # El taller sí trabaja su equipo: tratamiento, evidencia y confirmación
    assert c.post("/api/tratamientos", headers=h(TAL), json={"id_transferencia": tr, "tipo_tratamiento": "Reacondicionamiento",
                  "resultado": "Cambio de batería y formateo"}).status_code == 201
    assert subir_evidencia(TAL, id_transferencia=tr).status_code == 201
    assert c.post(f"/api/transferencias/{tr}/confirmar", headers=h(TAL)).json()["estado_cierre"] == "Cerrado"


# ------------------------------------------------------------------ 10. borrado seguro de datos (RN-09, decisión DEC-IN-01 de Innovación)
def _equipo_evaluado(categoria: str, marca: str, clasificacion="CL-REU", condicion="CON-FUN") -> tuple[str, str]:
    r = c.post("/api/solicitudes", headers=h(GEN), json={"id_centro_destino": centro_prueba(), "modalidad": "Entrega",
               "dispositivos": [{"id_categoria": categoria, "id_marca": marca, "peso_kg": 1.5}]})
    assert r.status_code == 201, r.text
    sol, disp = r.json()["id_solicitud"], r.json()["dispositivos"][0]["id_dispositivo"]
    assert c.post(f"/api/solicitudes/{sol}/recibir", headers=h(OPE), json={"ubicacion": "Estante B9"}).status_code == 200
    r = c.post("/api/evaluaciones", headers=h(TEC), json={"id_dispositivo": disp, "id_condicion": condicion,
               "id_clasificacion": clasificacion, "diagnostico": "Diagnóstico de prueba de borrado"})
    assert r.status_code == 201, r.text
    return disp, r.json()["id_evaluacion"]


def test_borrado_de_datos_antes_de_salir():
    disp, ev = _equipo_evaluado("CAT-CEL", "M-SAM")
    # Sin acta de borrado, un celular no se envía al taller externo
    r = c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": disp, "id_destino": "D-TAL"})
    assert r.status_code == 409 and "RN-09" in r.json()["detalle"]
    # Una foto del equipo no reemplaza el acta
    assert subir_evidencia(TEC, id_evaluacion=ev).status_code == 201
    assert c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": disp, "id_destino": "D-TAL"}).status_code == 409
    # Con el acta, la transferencia se registra
    assert subir_evidencia(TEC, tipo="Acta de borrado de datos", id_evaluacion=ev).status_code == 201
    r = c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": disp, "id_destino": "D-TAL"})
    assert r.status_code == 201, r.text


def test_borrado_no_aplica_a_equipos_sin_datos():
    # Un monitor no guarda datos: sale sin acta de borrado
    disp, _ = _equipo_evaluado("CAT-MON", "M-SAM", "CL-REC", "CON-FMA")
    r = c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": disp, "id_destino": "D-REC"})
    assert r.status_code == 201, r.text


def test_borrado_no_tapa_la_regla_de_compatibilidad():
    # Si el destino no es compatible, el error sigue siendo RN-04 (no RN-09)
    disp, _ = _equipo_evaluado("CAT-LAP", "M-DEL", "CL-NRE", "CON-DES")
    r = c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": disp, "id_destino": "D-FUN"})
    assert r.status_code == 409 and "RN-04" in r.json()["detalle"]


def test_gestor_sin_licencia_no_recibe_equipos():
    # RN-10: el administrador no puede registrar un gestor de reciclaje sin licencia ambiental
    gestor = {"id_tipo_destino": "TD-GES", "nombre_entidad": "Gestor de prueba RN-10", "ruc_identificacion": "1790000000099"}
    assert c.post("/api/destinos", headers=h(ADM), json=gestor).status_code == 422
    # Si en la base quedó un gestor sin licencia (dato antiguo), no se le envían equipos
    r = c.post("/api/destinos", headers=h(ADM), json={**gestor, "certificacion_ambiental": "LIC-AMB-0099 (ficticia)"})
    assert r.status_code == 201, r.text
    nuevo = r.json()["id_destino"]
    disp, _ = _equipo_evaluado("CAT-MON", "M-SAM", "CL-REC", "CON-FMA")
    if not os.getenv("ECORAEE_URL"):            # contra un servidor remoto no se toca la base directamente
        from ecoraee_comun.db import conectar, ejecutar
        cn = conectar()
        ejecutar(cn, "UPDATE destino SET certificacion_ambiental = NULL WHERE id_destino = ?", nuevo)
        cn.close()
        r = c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": disp, "id_destino": nuevo})
        assert r.status_code == 409 and "RN-10" in r.json()["detalle"]
    # Con licencia sí recibe
    r = c.post("/api/transferencias", headers=h(COO), json={"id_dispositivo": disp, "id_destino": "D-REC"})
    assert r.status_code == 201, r.text
    assert c.delete(f"/api/destinos/{nuevo}", headers=h(ADM)).status_code == 204


def test_separacion_de_funciones():
    _, tr = _equipo_enviado_al_taller()
    assert subir_evidencia(COO, id_transferencia=tr).status_code == 201
    # D-27: coo1 autorizó la transferencia, no puede confirmar su propia entrega
    r = c.post(f"/api/transferencias/{tr}/confirmar", headers=h(COO))
    assert r.status_code == 403 and "autorizó" in r.json()["detalle"]
    # Otro coordinador sí puede registrar la recepción (6.2)
    assert c.post(f"/api/transferencias/{tr}/confirmar", headers=h(COO2)).json()["estado_cierre"] == "Cerrado"


def test_admin_no_opera():
    # 6.1: el administrador gestiona catálogos, usuarios, roles, centros y parámetros; no opera equipos
    assert c.post("/api/solicitudes", headers=h(ADM), json={"id_centro_destino": centro_prueba(),
                  "dispositivos": [{"id_categoria": "CAT-LAP", "id_marca": "M-DEL", "peso_kg": 2}]}).status_code == 403
    assert subir_evidencia(ADM, id_movimiento="MOV-001").status_code == 403
    # Tampoco ve las pantallas operativas, pero sí el inventario, los centros y la auditoría
    for ruta in ("/api/solicitudes", "/api/movimientos", "/api/transferencias", "/api/evaluaciones", "/api/evidencias"):
        assert c.get(ruta, headers=h(ADM)).status_code == 403, ruta
    for ruta in ("/api/dispositivos", "/api/centros", "/api/usuarios"):
        assert c.get(ruta, headers=h(ADM)).status_code == 200, ruta
    # Los destinos (entidades externas) los gestiona el administrador; el coordinador solo los consulta
    assert c.post("/api/destinos", headers=h(COO), json={}).status_code in (403, 422)
    assert c.get("/api/destinos", headers=h(COO)).status_code == 200


def test_operador_registra_a_nombre_del_generador():
    # Registro asistido en el centro: siempre queda como entrega en el centro
    r = c.post("/api/solicitudes", headers=h(OPE), json={"id_centro_destino": centro_prueba(), "id_usuario_generador": "U-GEN2",
               "modalidad": "Recoleccion", "dispositivos": [{"id_categoria": "CAT-CEL", "id_marca": "M-SAM", "peso_kg": 0.2}]})
    assert r.status_code == 201 and r.json()["modalidad"] == "Entrega" and r.json()["id_usuario_generador"] == "U-GEN2"
    c.delete(f"/api/solicitudes/{r.json()['id_solicitud']}", headers=h(OPE))
    # No se puede registrar a nombre de alguien que no es generador
    r = c.post("/api/solicitudes", headers=h(OPE), json={"id_centro_destino": centro_prueba(), "id_usuario_generador": "U-COO1",
               "dispositivos": [{"id_categoria": "CAT-CEL", "id_marca": "M-SAM", "peso_kg": 0.2}]})
    assert r.status_code == 400


def test_ficha_marca_cuales_evidencias_son_foto():
    """La ficha del equipo indica el tipo de archivo: solo las fotos (JPG/PNG) reemplazan el dibujo."""
    r = subir_evidencia(COO, id_movimiento="MOV-001")
    assert r.status_code == 201, r.text
    ficha = c.get("/api/dispositivos/DSP-001", headers=h(COO)).json()
    nueva = next(e for e in ficha["evidencias"] if e["id_evidencia"] == r.json()["id_evidencia"])
    assert nueva["es_imagen"] is True and nueva["archivo_local"] is True and "url_s3" not in nueva


def test_modelos_registrados_y_aviso_de_serie_repetida():
    """La lista desplegable usa los modelos ya registrados; la serie repetida se avisa antes de guardar."""
    d = c.get("/api/dispositivos/DSP-001", headers=h(COO)).json()
    modelos = c.get(f"/api/dispositivos/modelos?id_marca={d['id_marca']}", headers=h(COO)).json()
    assert d["modelo"] in modelos and modelos == sorted(modelos)
    if d["numero_serie"]:
        r = c.get("/api/dispositivos/serie-existe", params={"serie": d["numero_serie"]}, headers=h(COO)).json()
        assert r == {"existe": True, "id_dispositivo": "DSP-001"}
        assert c.get("/api/dispositivos/serie-existe", params={"serie": d["numero_serie"], "excepto": "DSP-001"}, headers=h(COO)).json()["existe"] is False
    assert c.get("/api/dispositivos/serie-existe", params={"serie": "NO-EXISTE-XYZ"}, headers=h(COO)).json()["existe"] is False


def test_tablero_kg_gestionados_por_mes():
    t = c.get("/api/indicadores/tablero", headers=h(COO)).json()
    assert t["por_periodo"], "debe haber al menos un mes"
    assert sum(p["n_registrados"] for p in t["por_periodo"]) == sum(x["n"] for x in t["por_estado"])
    assert all(p["kg_gestionados"] <= p["kg_registrados"] or p["periodo"] for p in t["por_periodo"])


def test_externos_y_generadores_no_ven_equipos_ajenos_en_centros():
    """Hallazgo de auditoría: la ficha de centro respeta RNF-10 (inventario filtrado, sin kg del centro)."""
    todo = c.get("/api/centros/C-NOR", headers=h(COO)).json()
    assert todo["inventario"] and todo["kg_en_centro"] is not None
    for rol_ in (GEN, REA, BEN):
        vista = c.get("/api/centros/C-NOR", headers=h(rol_)).json()
        assert len(vista["inventario"]) < len(todo["inventario"]) and vista["kg_en_centro"] is None
        assert all(f["kg_en_centro"] is None for f in c.get("/api/centros", headers=h(rol_)).json())
    assert all(f["kg_en_centro"] is not None for f in c.get("/api/centros", headers=h(COO)).json())


def test_serie_existe_no_revela_ids_a_externos():
    d = c.get("/api/dispositivos/DSP-001", headers=h(COO)).json()
    if d["numero_serie"]:
        r = c.get("/api/dispositivos/serie-existe", params={"serie": d["numero_serie"]}, headers=h(GEN)).json()
        assert r == {"existe": True, "id_dispositivo": None}


def test_subida_enorme_se_rechaza_por_content_length():
    r = c.post("/api/evidencias", headers=h(COO), content=b"x" * (7 * 1024 * 1024))
    assert r.status_code == 413



def test_login_tarda_parecido_exista_o_no_el_correo():
    """Auditoría: un correo inexistente también gasta bcrypt, así que el tiempo no delata qué cuentas existen."""
    import time
    def mide(correo):
        t = time.perf_counter(); r = c.post("/api/auth/login", json={"correo": correo, "password": "mala-clave-1"}); return r, time.perf_counter() - t
    r1, t_inexistente = mide(f"nadie-{uuid.uuid4().hex[:6]}@ecoraee.test")
    r2, t_inactivo = mide("tec2@ecoraee.test")
    assert r1.status_code == r2.status_code == 401 and r1.json()["detalle"] == r2.json()["detalle"]
    assert t_inexistente > 0.05 and t_inactivo > 0.05      # sin la simulación respondería en pocos milisegundos


def test_busqueda_de_dispositivos_por_marca_categoria_y_varias_palabras():
    todos_ = c.get("/api/dispositivos", headers=h(COO)).json()
    assert todos_
    marca = next(d["nombre_marca"] for d in todos_ if d["nombre_marca"])
    por_marca = c.get("/api/dispositivos", headers=h(COO), params={"q": marca.lower()}).json()
    assert por_marca and all(marca.lower() in d["nombre_marca"].lower() or marca.lower() in (d["modelo"] or "").lower()
                             or marca.lower() in (d["nombre_categoria"] or "").lower() for d in por_marca)
    ejemplo = por_marca[0]
    # Varias palabras: marca + categoría del mismo equipo; todas deben coincidir
    dos = c.get("/api/dispositivos", headers=h(COO), params={"q": f"{ejemplo['nombre_marca']} {ejemplo['nombre_categoria']}"}).json()
    assert ejemplo["id_dispositivo"] in [d["id_dispositivo"] for d in dos]
    assert all(d["nombre_marca"] == ejemplo["nombre_marca"] or ejemplo["nombre_marca"] in (d["modelo"] or "") for d in dos)
    assert c.get("/api/dispositivos", headers=h(COO), params={"q": "zzzNoExiste"}).json() == []
    # Un generador solo encuentra entre sus propios equipos
    propios = {d["id_dispositivo"] for d in c.get("/api/dispositivos", headers=h(GEN)).json()}
    assert {d["id_dispositivo"] for d in c.get("/api/dispositivos", headers=h(GEN), params={"q": marca}).json()} <= propios


def test_lista_trae_la_foto_de_evidencia_para_la_tarjeta():
    """La lista de equipos indica la foto (JPG/PNG) más reciente que esa persona puede abrir, para mostrarla en la tarjeta."""
    r = subir_evidencia(COO, id_movimiento="MOV-001")
    assert r.status_code == 201, r.text
    ficha = c.get("/api/dispositivos/DSP-001", headers=h(COO)).json()
    lista = {d["id_dispositivo"]: d for d in c.get("/api/dispositivos?q=DSP-001", headers=h(COO)).json()}
    assert lista["DSP-001"]["foto_evidencia"] == [e for e in ficha["evidencias"] if e["es_imagen"]][-1]["id_evidencia"]
    # La foto del equipo la ve también quien lo entregó (GEN), y los equipos sin foto traen null
    propios = {d["id_dispositivo"]: d for d in c.get("/api/dispositivos?q=DSP-001", headers=h(GEN)).json()}
    assert propios["DSP-001"]["foto_evidencia"] == lista["DSP-001"]["foto_evidencia"]
    assert "foto_evidencia" in c.get("/api/dispositivos?limite=5", headers=h(COO)).json()[0]


def subir_pdf(correo, **origen):
    pdf = b"%PDF-1.4\n% " + uuid.uuid4().hex.encode() + b"\n%%EOF\n"
    return c.post("/api/evidencias", headers=h(correo), data={"tipo_documento": "Acta de prueba", **origen},
                  files={"archivo": ("acta.pdf", io.BytesIO(pdf), "application/pdf")})


def test_la_foto_del_equipo_la_ven_todos_los_que_ven_el_equipo():
    """Recomendación del docente: la foto (JPG/PNG, Interno) es la única evidencia que ve todo el que ve el equipo.
    Las actas (PDF) y lo Restringido siguen con RN-07."""
    foto = subir_evidencia(COO, tipo="Foto del equipo", id_movimiento="MOV-001").json()["id_evidencia"]
    acta = subir_pdf(COO, id_movimiento="MOV-001").json()["id_evidencia"]
    reservada = c.post("/api/evidencias", headers=h(COO), data={"tipo_documento": "Foto reservada", "nivel_acceso": "Restringido",
                       "id_movimiento": "MOV-001"}, files={"archivo": ("f.png", io.BytesIO(png_unico()), "image/png")}).json()["id_evidencia"]
    archivo = lambda quien, ev: c.get(f"/api/evidencias/{ev}/archivo", headers=h(quien)).status_code
    # Quien entregó el equipo (GEN): ve y abre la foto; no el acta ni la foto restringida
    ficha = c.get("/api/dispositivos/DSP-001", headers=h(GEN)).json()
    assert {e["id_evidencia"] for e in ficha["evidencias"]} >= {foto} and not {acta, reservada} & {e["id_evidencia"] for e in ficha["evidencias"]}
    assert (archivo(GEN, foto), archivo(GEN, acta), archivo(GEN, reservada)) == (200, 403, 403)
    # Otro generador no ve el equipo, por eso tampoco su foto
    assert archivo("gen2@ecoraee.test", foto) == 403
    # Administrador: solo la foto
    assert (archivo(ADM, foto), archivo(ADM, acta)) == (200, 403)
    # Entidad externa: la foto solo si el equipo está asignado a su organización (DSP-001 va a ORG-TAL, no a ORG-REC)
    assert (archivo(TAL, foto), archivo(TAL, acta), archivo(REA, foto)) == (200, 403, 403)
    # Internos: todo lo Interno; la restringida solo coordinación (RN-07)
    assert (archivo(TEC, foto), archivo(TEC, acta), archivo(TEC, reservada), archivo(COO2, reservada)) == (200, 200, 403, 200)
