-- EcoRAEE Cloud para PostgreSQL: reglas de negocio (triggers), procedimientos y vistas.
-- Equivale a la parte programable de database/01_DDL.sql (SQL Server). Se ejecuta después de 01_esquema.sql.
--
-- Cómo se tradujo lo propio de SQL Server:
--   THROW 50xxx            -> regla(50xxx, mensaje): RAISE EXCEPTION con el número en DETAIL (la API lo lee para dar el error 409).
--   inserted / deleted     -> tablas de transición (REFERENCING NEW/OLD TABLE) en triggers AFTER por sentencia.
--   SESSION_CONTEXT        -> set_config('app.id_usuario', ..., true): vale solo dentro de la transacción.
--   BEGIN TRY / ROLLBACK   -> no hace falta: un error dentro de CALL deshace todo el procedimiento.
--   WITH (UPDLOCK)         -> FOR UPDATE.
-- Los procedimientos y las funciones de los triggers son SECURITY DEFINER: se ejecutan con los permisos de su dueño,
-- como en SQL Server (encadenamiento de propietarios), así el usuario de la API solo necesita EXECUTE.

CREATE FUNCTION regla(codigo INT, mensaje TEXT) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '%', mensaje USING ERRCODE = 'P0001', DETAIL = codigo::text;
END;
$$;

CREATE FUNCTION usuario_sesion() RETURNS varchar
LANGUAGE sql STABLE AS $$ SELECT NULLIF(current_setting('app.id_usuario', true), '') $$;

-- ---------------------------------------------------------------- TRIGGERS

-- RN-01: todo dispositivo nuevo empieza en Registrado y deja su primer cambio en el historial.
CREATE FUNCTION f_dispositivo_registro() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM inserted WHERE estado_actual <> 'Registrado') THEN
        PERFORM regla(50001, 'RN-01: todo dispositivo nuevo debe empezar en estado Registrado.');
    END IF;

    INSERT INTO historial (id_dispositivo, nro_cambio, id_usuario_responsable, estado_anterior, estado_nuevo)
    SELECT i.id_dispositivo, 1, s.id_usuario_generador, NULL, 'Registrado'
    FROM inserted i JOIN lote l ON l.id_lote = i.id_lote JOIN solicitud s ON s.id_solicitud = l.id_solicitud;

    INSERT INTO auditoria (tabla_afectada, operacion, detalle, id_usuario)
    SELECT 'dispositivo', 'INSERT', 'Registro de ' || i.id_dispositivo, s.id_usuario_generador
    FROM inserted i JOIN lote l ON l.id_lote = i.id_lote JOIN solicitud s ON s.id_solicitud = l.id_solicitud;
    RETURN NULL;
END;
$$;
CREATE TRIGGER tr_dispositivo_registro AFTER INSERT ON dispositivo
    REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_dispositivo_registro();

-- RN-01 y CP-03: cada cambio de estado sigue el ciclo de vida y queda en el historial con su responsable.
CREATE FUNCTION f_dispositivo_cambio_estado() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE responsable varchar := usuario_sesion();
BEGIN
    IF EXISTS (
        SELECT 1 FROM inserted i JOIN deleted d ON d.id_dispositivo = i.id_dispositivo
        WHERE i.estado_actual <> d.estado_actual
          AND NOT (   (d.estado_actual = 'Registrado'          AND i.estado_actual = 'Recolectado')
                   OR (d.estado_actual = 'Recolectado'         AND i.estado_actual = 'Evaluado')
                   OR (d.estado_actual = 'Evaluado'            AND i.estado_actual IN ('Reacondicionamiento', 'Reciclaje', 'Disposicion'))
                   OR (d.estado_actual = 'Reacondicionamiento' AND i.estado_actual = 'Asignado')
                   OR (d.estado_actual = 'Reciclaje'           AND i.estado_actual = 'Valorizado')
                   OR (d.estado_actual IN ('Asignado', 'Valorizado', 'Disposicion') AND i.estado_actual = 'Cerrado'))
    ) THEN
        PERFORM regla(50002, 'CP-03: cambio de estado no permitido.');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM inserted i JOIN deleted d ON d.id_dispositivo = i.id_dispositivo
                   WHERE i.estado_actual <> d.estado_actual) THEN
        RETURN NULL;
    END IF;
    IF responsable IS NULL THEN
        PERFORM regla(50003, 'RN-01: falta indicar el usuario responsable del cambio.');
    END IF;

    INSERT INTO historial (id_dispositivo, nro_cambio, id_usuario_responsable, estado_anterior, estado_nuevo)
    SELECT i.id_dispositivo,
           (SELECT MAX(h.nro_cambio) FROM historial h WHERE h.id_dispositivo = i.id_dispositivo) + 1,
           responsable, d.estado_actual, i.estado_actual
    FROM inserted i JOIN deleted d ON d.id_dispositivo = i.id_dispositivo
    WHERE i.estado_actual <> d.estado_actual;

    INSERT INTO auditoria (tabla_afectada, operacion, detalle, id_usuario)
    SELECT 'dispositivo', 'UPDATE', i.id_dispositivo || ': ' || d.estado_actual || ' -> ' || i.estado_actual, responsable
    FROM inserted i JOIN deleted d ON d.id_dispositivo = i.id_dispositivo
    WHERE i.estado_actual <> d.estado_actual;
    RETURN NULL;
END;
$$;
CREATE TRIGGER tr_dispositivo_cambio_estado AFTER UPDATE ON dispositivo
    REFERENCING OLD TABLE AS deleted NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_dispositivo_cambio_estado();

-- El historial no se modifica ni se borra.
CREATE FUNCTION f_historial_protegido() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM regla(50004, 'RN-01: el historial no se puede modificar ni borrar.');
    RETURN NULL;
END;
$$;
CREATE TRIGGER tr_historial_protegido BEFORE UPDATE OR DELETE ON historial
    FOR EACH ROW EXECUTE FUNCTION f_historial_protegido();

-- RN-02: solo un técnico activo registra o cambia una evaluación.
CREATE FUNCTION f_evaluacion_tecnico() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM inserted i JOIN usuario u ON u.id_usuario = i.id_usuario_tecnico
               WHERE u.id_rol <> 'TEC' OR NOT u.activo) THEN
        PERFORM regla(50010, 'RN-02: solo un técnico autorizado puede registrar o cambiar una evaluación.');
    END IF;

    INSERT INTO auditoria (tabla_afectada, operacion, detalle, id_usuario)
    SELECT 'evaluacion', 'INSERT/UPDATE', i.id_dispositivo || ' clasificado como ' || c.nombre_clasificacion, i.id_usuario_tecnico
    FROM inserted i JOIN clasificacion c ON c.id_clasificacion = i.id_clasificacion;
    RETURN NULL;
END;
$$;
CREATE TRIGGER tr_evaluacion_tecnico_ins AFTER INSERT ON evaluacion
    REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_evaluacion_tecnico();
CREATE TRIGGER tr_evaluacion_tecnico_upd AFTER UPDATE ON evaluacion
    REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_evaluacion_tecnico();

-- RN-03: un movimiento no se cierra si falta origen, destino, responsable o evidencia.
CREATE FUNCTION f_movimiento_cierre() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM inserted i
               WHERE i.estado_movimiento = 'Cerrado'
                 AND (i.id_centro_origen IS NULL OR i.id_centro_destino IS NULL OR i.id_usuario_coordinador IS NULL
                      OR NOT EXISTS (SELECT 1 FROM evidencia e WHERE e.id_movimiento = i.id_movimiento))) THEN
        PERFORM regla(50020, 'RN-03: el movimiento no puede cerrarse: falta origen, destino, responsable o evidencia.');
    END IF;
    RETURN NULL;
END;
$$;
CREATE TRIGGER tr_movimiento_cierre_ins AFTER INSERT ON movimiento
    REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_movimiento_cierre();
CREATE TRIGGER tr_movimiento_cierre_upd AFTER UPDATE ON movimiento
    REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_movimiento_cierre();

-- RN-04 y RN-08 sobre transferencias.
CREATE FUNCTION f_transferencia_reglas() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
    -- RN-04: el equipo debe tener evaluación y su clasificación más reciente debe ser compatible con el tipo de destino.
    IF EXISTS (SELECT 1
               FROM inserted i
               JOIN destino de ON de.id_destino = i.id_destino
               LEFT JOIN LATERAL (SELECT e.id_clasificacion FROM evaluacion e
                                  WHERE e.id_dispositivo = i.id_dispositivo
                                  ORDER BY e.fecha_evaluacion DESC, e.id_evaluacion DESC LIMIT 1) ult ON TRUE
               WHERE ult.id_clasificacion IS NULL
                  OR NOT EXISTS (SELECT 1 FROM compatibilidad_destino cd
                                 WHERE cd.id_clasificacion = ult.id_clasificacion
                                   AND cd.id_tipo_destino = de.id_tipo_destino)) THEN
        PERFORM regla(50030, 'RN-04: la clasificación técnica del dispositivo no permite ese destino (o no tiene evaluación).');
    END IF;

    -- RN-08: para cerrar hace falta una evidencia de entrega.
    IF EXISTS (SELECT 1 FROM inserted i
               WHERE i.estado_cierre = 'Cerrado'
                 AND NOT EXISTS (SELECT 1 FROM evidencia e WHERE e.id_transferencia = i.id_transferencia)) THEN
        PERFORM regla(50031, 'RN-08: no se puede cerrar la transferencia sin evidencia de entrega.');
    END IF;

    INSERT INTO auditoria (tabla_afectada, operacion, detalle, id_usuario)
    SELECT 'transferencia', 'INSERT/UPDATE', i.id_dispositivo || ' -> ' || i.id_destino || ' (' || i.estado_cierre || ')',
           i.id_usuario_coordinador
    FROM inserted i;
    RETURN NULL;
END;
$$;
CREATE TRIGGER tr_transferencia_reglas_ins AFTER INSERT ON transferencia
    REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_transferencia_reglas();
CREATE TRIGGER tr_transferencia_reglas_upd AFTER UPDATE ON transferencia
    REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_transferencia_reglas();

-- RN-05: el flujo calculado por una arista no puede superar su capacidad.
CREATE FUNCTION f_resultado_arista_rn05() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM inserted i
               JOIN arista a ON a.id_escenario = i.id_escenario AND a.nro_arista = i.nro_arista
               WHERE i.flujo_kg > a.capacidad_kg) THEN
        PERFORM regla(50040, 'RN-05: el flujo de la arista supera su capacidad.');
    END IF;
    RETURN NULL;
END;
$$;
CREATE TRIGGER tr_resultado_arista_rn05_ins AFTER INSERT ON resultado_arista
    REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_resultado_arista_rn05();
CREATE TRIGGER tr_resultado_arista_rn05_upd AFTER UPDATE ON resultado_arista
    REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_resultado_arista_rn05();

-- Alerta automática: centro al 90 % o más de su capacidad (solo al cruzar el umbral).
CREATE FUNCTION f_centro_alerta() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
    INSERT INTO alerta (id_centro, mensaje)
    SELECT i.id_centro, 'Centro ' || i.nombre_centro || ' casi lleno: '
           || CAST(i.ocupacion_actual_unidades AS VARCHAR(10)) || ' de ' || CAST(i.capacidad_unidades AS VARCHAR(10))
    FROM inserted i JOIN deleted d ON d.id_centro = i.id_centro
    WHERE i.ocupacion_actual_unidades >= 0.9 * i.capacidad_unidades
      AND d.ocupacion_actual_unidades <  0.9 * d.capacidad_unidades;
    RETURN NULL;
END;
$$;
CREATE TRIGGER tr_centro_alerta AFTER UPDATE ON centro
    REFERENCING OLD TABLE AS deleted NEW TABLE AS inserted FOR EACH STATEMENT EXECUTE FUNCTION f_centro_alerta();

-- ---------------------------------------------------------------- PROCEDIMIENTOS

-- P1. Recepción: TODOS los equipos de una solicitud entran al centro (RN-06).
CREATE PROCEDURE sp_recibir_solicitud(p_id_recepcion VARCHAR, p_id_solicitud VARCHAR, p_id_operador VARCHAR, p_ubicacion VARCHAR)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE v_centro VARCHAR; v_cantidad INT;
BEGIN
    SELECT id_centro_destino INTO v_centro FROM solicitud
    WHERE id_solicitud = p_id_solicitud AND estado_solicitud = 'Pendiente';
    IF v_centro IS NULL THEN PERFORM regla(50100, 'La solicitud no existe o ya fue recibida.'); END IF;

    SELECT COUNT(*) INTO v_cantidad FROM dispositivo
    WHERE id_lote IN (SELECT id_lote FROM lote WHERE id_solicitud = p_id_solicitud) AND estado_actual = 'Registrado';
    IF v_cantidad = 0 THEN PERFORM regla(50101, 'La solicitud no tiene dispositivos registrados.'); END IF;

    PERFORM set_config('app.id_usuario', p_id_operador, true);

    UPDATE dispositivo
    SET id_centro_actual = v_centro, ubicacion_centro = p_ubicacion,
        fecha_ingreso_centro = LOCALTIMESTAMP, estado_actual = 'Recolectado'
    WHERE id_lote IN (SELECT id_lote FROM lote WHERE id_solicitud = p_id_solicitud) AND estado_actual = 'Registrado';

    UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades + v_cantidad
    WHERE id_centro = v_centro;            -- si no hay espacio, el CHECK falla y se deshace todo

    INSERT INTO recepcion (id_recepcion, id_solicitud, id_usuario_operador, cantidad_recibida)
    VALUES (p_id_recepcion, p_id_solicitud, p_id_operador, v_cantidad);

    UPDATE solicitud SET estado_solicitud = 'Recibida' WHERE id_solicitud = p_id_solicitud;
    UPDATE recoleccion SET fecha_realizada = LOCALTIMESTAMP WHERE id_solicitud = p_id_solicitud;
END;
$$;

-- P2. Evaluación técnica: guarda la evaluación y pasa el equipo a Evaluado.
CREATE PROCEDURE sp_registrar_evaluacion(p_id_evaluacion VARCHAR, p_id_dispositivo VARCHAR, p_id_tecnico VARCHAR,
                                         p_id_condicion VARCHAR, p_id_clasificacion VARCHAR, p_diagnostico VARCHAR)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE v_estado VARCHAR;
BEGIN
    SELECT estado_actual INTO v_estado FROM dispositivo WHERE id_dispositivo = p_id_dispositivo FOR UPDATE;
    IF v_estado IS NULL OR v_estado NOT IN ('Recolectado', 'Evaluado') THEN
        PERFORM regla(50120, 'Solo se evalúan dispositivos en estado Recolectado (o re-evaluar uno Evaluado).');
    END IF;

    PERFORM set_config('app.id_usuario', p_id_tecnico, true);

    INSERT INTO evaluacion (id_evaluacion, id_dispositivo, id_usuario_tecnico, id_condicion, id_clasificacion, diagnostico)
    VALUES (p_id_evaluacion, p_id_dispositivo, p_id_tecnico, p_id_condicion, p_id_clasificacion, p_diagnostico);   -- RN-02

    IF v_estado = 'Recolectado' THEN
        UPDATE dispositivo SET estado_actual = 'Evaluado' WHERE id_dispositivo = p_id_dispositivo;
    END IF;
END;
$$;

-- P3. RN-06: mover un equipo de un centro a otro de forma atómica. El movimiento queda Abierto hasta que el destino confirma.
CREATE PROCEDURE sp_mover_dispositivo(p_id_movimiento VARCHAR, p_id_dispositivo VARCHAR, p_id_centro_destino VARCHAR,
                                      p_ubicacion VARCHAR, p_id_coordinador VARCHAR)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE v_origen VARCHAR; v_filas INT;
BEGIN
    SELECT id_centro_actual INTO v_origen FROM dispositivo WHERE id_dispositivo = p_id_dispositivo FOR UPDATE;
    IF v_origen IS NULL THEN PERFORM regla(50110, 'El dispositivo no está en ningún centro.'); END IF;

    PERFORM set_config('app.id_usuario', p_id_coordinador, true);

    UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades - 1 WHERE id_centro = v_origen;

    UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades + 1
    WHERE id_centro = p_id_centro_destino;    -- centro lleno -> CHECK falla -> se deshace todo (CP-05)
    GET DIAGNOSTICS v_filas = ROW_COUNT;
    IF v_filas = 0 THEN PERFORM regla(50111, 'El centro destino no existe.'); END IF;

    UPDATE dispositivo
    SET id_centro_actual = p_id_centro_destino, ubicacion_centro = p_ubicacion, fecha_ingreso_centro = LOCALTIMESTAMP
    WHERE id_dispositivo = p_id_dispositivo;

    INSERT INTO movimiento (id_movimiento, id_dispositivo, id_centro_origen, id_centro_destino, id_usuario_coordinador)
    VALUES (p_id_movimiento, p_id_dispositivo, v_origen, p_id_centro_destino, p_id_coordinador);
END;
$$;

-- P4. RN-03: cerrar el movimiento cuando el centro destino lo recibe.
CREATE PROCEDURE sp_cerrar_movimiento(p_id_movimiento VARCHAR)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE v_filas INT;
BEGIN
    UPDATE movimiento SET estado_movimiento = 'Cerrado', fecha_recepcion = LOCALTIMESTAMP
    WHERE id_movimiento = p_id_movimiento AND estado_movimiento = 'Abierto';   -- el trigger exige evidencia
    GET DIAGNOSTICS v_filas = ROW_COUNT;
    IF v_filas = 0 THEN PERFORM regla(50112, 'El movimiento no existe o ya estaba cerrado.'); END IF;
END;
$$;

-- P5. Asignar un destino (transferencia). El nuevo estado sale de tipo_destino.
CREATE PROCEDURE sp_asignar_destino(p_id_transferencia VARCHAR, p_id_dispositivo VARCHAR, p_id_destino VARCHAR, p_id_coordinador VARCHAR)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE v_centro VARCHAR; v_estado VARCHAR;
BEGIN
    SELECT id_centro_actual INTO v_centro FROM dispositivo WHERE id_dispositivo = p_id_dispositivo FOR UPDATE;

    SELECT td.estado_resultante INTO v_estado
    FROM destino de JOIN tipo_destino td ON td.id_tipo_destino = de.id_tipo_destino
    WHERE de.id_destino = p_id_destino;
    IF v_estado IS NULL THEN PERFORM regla(50130, 'El destino no existe.'); END IF;

    PERFORM set_config('app.id_usuario', p_id_coordinador, true);

    -- RN-04 lo valida el trigger; el índice parcial impide 2 transferencias abiertas.
    INSERT INTO transferencia (id_transferencia, id_dispositivo, id_destino, id_usuario_coordinador)
    VALUES (p_id_transferencia, p_id_dispositivo, p_id_destino, p_id_coordinador);

    -- Sale del inventario del centro (si todavía estaba en uno).
    IF v_centro IS NOT NULL THEN
        UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades - 1 WHERE id_centro = v_centro;
        UPDATE dispositivo SET id_centro_actual = NULL, ubicacion_centro = NULL, fecha_ingreso_centro = NULL
        WHERE id_dispositivo = p_id_dispositivo;
    END IF;

    -- El trigger de estados valida la transición.
    UPDATE dispositivo SET estado_actual = v_estado WHERE id_dispositivo = p_id_dispositivo;
END;
$$;

-- P6. El reacondicionador o reciclador registra el tratamiento. Reciclaje -> el equipo pasa a Valorizado.
CREATE PROCEDURE sp_registrar_tratamiento(p_id_tratamiento VARCHAR, p_id_transferencia VARCHAR, p_id_responsable VARCHAR,
                                          p_tipo_tratamiento VARCHAR, p_resultado VARCHAR)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE v_dispositivo VARCHAR; v_estado VARCHAR;
BEGIN
    SELECT t.id_dispositivo, d.estado_actual INTO v_dispositivo, v_estado
    FROM transferencia t JOIN dispositivo d ON d.id_dispositivo = t.id_dispositivo
    WHERE t.id_transferencia = p_id_transferencia;

    IF NOT (   (p_tipo_tratamiento = 'Reacondicionamiento'    AND v_estado = 'Reacondicionamiento')
            OR (p_tipo_tratamiento = 'Reciclaje'              AND v_estado = 'Reciclaje')
            OR (p_tipo_tratamiento = 'Disposicion_controlada' AND v_estado = 'Disposicion')) THEN
        PERFORM regla(50140, 'El tipo de tratamiento no corresponde al estado del dispositivo.');
    END IF;

    PERFORM set_config('app.id_usuario', p_id_responsable, true);

    INSERT INTO tratamiento (id_tratamiento, id_transferencia, id_usuario_responsable, tipo_tratamiento, resultado)
    VALUES (p_id_tratamiento, p_id_transferencia, p_id_responsable, p_tipo_tratamiento, p_resultado);

    IF p_tipo_tratamiento = 'Reciclaje' THEN
        UPDATE dispositivo SET estado_actual = 'Valorizado' WHERE id_dispositivo = v_dispositivo;
    END IF;
END;
$$;

-- P7. El destino confirma la recepción: cierra la transferencia (RN-08).
CREATE PROCEDURE sp_confirmar_transferencia(p_id_transferencia VARCHAR)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE v_filas INT;
BEGIN
    UPDATE transferencia SET estado_cierre = 'Cerrado', fecha_confirmacion_cierre = LOCALTIMESTAMP
    WHERE id_transferencia = p_id_transferencia AND estado_cierre = 'Pendiente_Evidencia';   -- el trigger exige evidencia
    GET DIAGNOSTICS v_filas = ROW_COUNT;
    IF v_filas = 0 THEN PERFORM regla(50150, 'La transferencia no existe o ya estaba cerrada.'); END IF;
END;
$$;

-- P8. RN-08: cerrar la trazabilidad. Requiere destino final y la última transferencia confirmada.
CREATE PROCEDURE sp_cerrar_trazabilidad(p_id_dispositivo VARCHAR, p_id_usuario VARCHAR)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM dispositivo
                   WHERE id_dispositivo = p_id_dispositivo AND estado_actual IN ('Asignado', 'Valorizado', 'Disposicion')) THEN
        PERFORM regla(50160, 'RN-08: el dispositivo no tiene un destino final.');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM (SELECT t.estado_cierre FROM transferencia t
                                  WHERE t.id_dispositivo = p_id_dispositivo
                                  ORDER BY t.fecha_transferencia DESC, t.id_transferencia DESC LIMIT 1) ult
                   WHERE ult.estado_cierre = 'Cerrado') THEN
        PERFORM regla(50161, 'RN-08: la transferencia final aún no tiene confirmación de recepción.');
    END IF;

    PERFORM set_config('app.id_usuario', p_id_usuario, true);
    UPDATE dispositivo SET estado_actual = 'Cerrado' WHERE id_dispositivo = p_id_dispositivo;
END;
$$;

-- P9. Indicadores del mes (datos derivados).
CREATE PROCEDURE sp_calcular_indicadores(p_periodo CHAR(7))
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
    INSERT INTO indicador (codigo, nombre, unidad, id_centro, periodo, valor, limite)
    SELECT c.codigo, c.nombre, c.unidad, c.id_centro, p_periodo, c.valor, c.limite
    FROM (
        SELECT 'INV-' || p_periodo AS codigo, 'Equipos en inventario' AS nombre, 'unidades' AS unidad, NULL::varchar AS id_centro,
               COUNT(*)::numeric(12,2) AS valor, NULL::numeric(12,2) AS limite
        FROM dispositivo WHERE id_centro_actual IS NOT NULL
        UNION ALL
        SELECT 'CAP-' || p_periodo, 'Capacidad utilizada (%)', '%', NULL,
               CAST(100.0 * SUM(ocupacion_actual_unidades) / SUM(capacidad_unidades) AS DECIMAL(12,2)), NULL
        FROM centro
        UNION ALL
        SELECT 'TRZ-' || p_periodo, 'Trazabilidad completa (%)', '%', NULL,
               COALESCE(CAST(100.0 * SUM(CASE WHEN estado_actual = 'Cerrado' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0) AS DECIMAL(12,2)), 0), NULL
        FROM dispositivo
        UNION ALL
        SELECT 'KGR-' || p_periodo, 'Kg recuperados (reutilizados + valorizados)', 'kg', NULL, COALESCE(SUM(d.peso_kg), 0), NULL
        FROM dispositivo d
        WHERE EXISTS (SELECT 1 FROM historial h WHERE h.id_dispositivo = d.id_dispositivo
                      AND h.estado_nuevo IN ('Asignado', 'Valorizado'))
        UNION ALL
        SELECT 'CAP-' || c.id_centro || '-' || p_periodo, 'Capacidad utilizada (%)', '%', c.id_centro,
               CAST(100.0 * c.ocupacion_actual_unidades / c.capacidad_unidades AS DECIMAL(12,2)), 80.00
        FROM centro c
        UNION ALL
        SELECT 'PEV-' || c.id_centro || '-' || p_periodo, 'Equipos pendientes de evaluación', 'unidades', c.id_centro,
               (SELECT COUNT(*) FROM dispositivo d WHERE d.id_centro_actual = c.id_centro AND d.estado_actual = 'Recolectado')::numeric(12,2), 5.00
        FROM centro c
    ) c
    ON CONFLICT (codigo) DO UPDATE SET valor = EXCLUDED.valor, fecha_calculo = LOCALTIMESTAMP;

    INSERT INTO alerta (id_centro, id_indicador, mensaje)
    SELECT i.id_centro, i.id_indicador,
           'Indicador ' || i.codigo || ' (' || i.nombre || '): ' || CAST(i.valor AS VARCHAR(20)) || ' ' || i.unidad
           || ' supera el límite de ' || CAST(i.limite AS VARCHAR(20))
    FROM indicador i
    WHERE i.periodo = p_periodo
      AND i.id_centro IS NOT NULL
      AND i.limite IS NOT NULL
      AND i.valor > i.limite
      AND NOT EXISTS (SELECT 1 FROM alerta a WHERE a.id_indicador = i.id_indicador AND a.estado_alerta = 'Abierta');
END;
$$;

-- P10. Guarda una ejecución del algoritmo de flujo máximo (la llama el módulo /math).
-- Recibe el flujo por arista como JSON: [{"nro_arista":1,"flujo_kg":40,"en_corte_minimo":1}, ...]
CREATE PROCEDURE sp_guardar_resultado_flujo(p_id_escenario VARCHAR, p_flujo_maximo_kg NUMERIC, p_aristas_json TEXT)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE v_nro INT;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtext('resultado:' || p_id_escenario));   -- como UPDLOCK, HOLDLOCK: dos ejecuciones no repiten número
    SELECT COALESCE(MAX(nro_ejecucion), 0) + 1 INTO v_nro FROM resultado WHERE id_escenario = p_id_escenario;

    INSERT INTO resultado (id_escenario, nro_ejecucion, flujo_maximo_kg) VALUES (p_id_escenario, v_nro, p_flujo_maximo_kg);

    INSERT INTO resultado_arista (id_escenario, nro_ejecucion, nro_arista, flujo_kg, en_corte_minimo)
    SELECT p_id_escenario, v_nro, (j->>'nro_arista')::int, (j->>'flujo_kg')::numeric(10,2),
           COALESCE((j->>'en_corte_minimo')::boolean, FALSE)          -- RN-05 por trigger
    FROM jsonb_array_elements(p_aristas_json::jsonb) j;
END;
$$;

-- ---------------------------------------------------------------- VISTAS

CREATE VIEW vw_trazabilidad AS
SELECT h.id_dispositivo, h.nro_cambio, h.estado_anterior, h.estado_nuevo, h.fecha_cambio,
       u.nombres || ' ' || u.apellidos AS responsable, r.nombre_rol
FROM historial h
JOIN usuario u ON u.id_usuario = h.id_usuario_responsable
JOIN rol r ON r.id_rol = u.id_rol;

CREATE VIEW vw_inventario AS
SELECT c.nombre_centro, d.id_dispositivo, cat.nombre_categoria, d.peso_kg,
       d.ubicacion_centro, d.estado_actual, d.fecha_ingreso_centro
FROM dispositivo d
JOIN centro c ON c.id_centro = d.id_centro_actual
JOIN categoria cat ON cat.id_categoria = d.id_categoria;

CREATE VIEW vw_ocupacion_centro AS
SELECT c.id_centro, c.nombre_centro, c.capacidad_unidades,
       c.ocupacion_actual_unidades AS ocupacion_guardada,
       (SELECT COUNT(*) FROM dispositivo d WHERE d.id_centro_actual = c.id_centro) AS ocupacion_real,
       (SELECT COALESCE(SUM(d.peso_kg), 0) FROM dispositivo d WHERE d.id_centro_actual = c.id_centro) AS kg_en_centro
FROM centro c;

CREATE VIEW vw_oferta_kg_centro AS
SELECT n.id_nodo, c.id_centro, c.nombre_centro,
       COALESCE(SUM(d.peso_kg), 0) AS kg_pendientes
FROM centro c
JOIN nodo n ON n.id_centro = c.id_centro
LEFT JOIN dispositivo d ON d.id_centro_actual = c.id_centro AND d.estado_actual = 'Evaluado'
GROUP BY n.id_nodo, c.id_centro, c.nombre_centro;

CREATE VIEW vw_red AS
SELECT a.id_escenario, e.id_nodo_fuente, e.id_nodo_sumidero, a.nro_arista,
       a.id_nodo_origen, n_o.nombre_nodo AS nombre_origen,
       a.id_nodo_destino, n_d.nombre_nodo AS nombre_destino, a.capacidad_kg
FROM arista a
JOIN escenario e ON e.id_escenario = a.id_escenario
JOIN nodo n_o ON n_o.id_nodo = a.id_nodo_origen
JOIN nodo n_d ON n_d.id_nodo = a.id_nodo_destino;

CREATE VIEW vw_resultado_flujo AS
SELECT r.id_escenario, r.nro_ejecucion, r.flujo_maximo_kg, ra.nro_arista,
       v.nombre_origen, v.nombre_destino, v.capacidad_kg, ra.flujo_kg,
       CAST(100.0 * ra.flujo_kg / v.capacidad_kg AS DECIMAL(5,1)) AS uso_pct,
       CASE WHEN ra.flujo_kg = v.capacidad_kg THEN 1 ELSE 0 END AS saturada,
       ra.en_corte_minimo
FROM resultado r
JOIN resultado_arista ra ON ra.id_escenario = r.id_escenario AND ra.nro_ejecucion = r.nro_ejecucion
JOIN vw_red v ON v.id_escenario = ra.id_escenario AND v.nro_arista = ra.nro_arista;

-- ---------------------------------------------------------------- ÍNDICES (los mismos de 09_optimizacion.sql)

CREATE INDEX ix_historial_responsable_estado ON historial (id_usuario_responsable, estado_nuevo, fecha_cambio) INCLUDE (estado_anterior);
CREATE INDEX ix_evaluacion_dispositivo ON evaluacion (id_dispositivo);
CREATE INDEX ix_dispositivo_estado ON dispositivo (estado_actual);
CREATE INDEX ix_dispositivo_centro_estado ON dispositivo (id_centro_actual, estado_actual) INCLUDE (peso_kg);

-- ---------------------------------------------------------------- ROLES (RN-07, mínimo privilegio)

CREATE ROLE rol_operador NOLOGIN;
CREATE ROLE rol_tecnico NOLOGIN;
CREATE ROLE rol_coordinador NOLOGIN;
CREATE ROLE rol_destino NOLOGIN;        -- reacondicionador / reciclador
CREATE ROLE rol_consulta NOLOGIN;
GRANT EXECUTE ON PROCEDURE sp_recibir_solicitud TO rol_operador;
GRANT EXECUTE ON PROCEDURE sp_registrar_tratamiento TO rol_destino;
GRANT SELECT ON vw_inventario TO rol_operador;
GRANT EXECUTE ON PROCEDURE sp_registrar_evaluacion TO rol_tecnico;
GRANT INSERT ON evidencia TO rol_tecnico;
-- RN-07: el técnico solo lee las evidencias 'Interno' (las 'Restringido' son del coordinador).
CREATE VIEW vw_evidencia_interna AS
SELECT id_evidencia, id_transferencia, id_evaluacion, id_movimiento, id_usuario_carga,
       url_s3, hash_sha256, tipo_documento, nivel_acceso, fecha_carga
FROM evidencia
WHERE nivel_acceso = 'Interno';
GRANT SELECT ON vw_evidencia_interna TO rol_tecnico;
GRANT SELECT ON evidencia TO rol_coordinador;
GRANT EXECUTE ON PROCEDURE sp_mover_dispositivo TO rol_coordinador;
GRANT EXECUTE ON PROCEDURE sp_cerrar_movimiento TO rol_coordinador;
GRANT EXECUTE ON PROCEDURE sp_asignar_destino TO rol_coordinador;
GRANT EXECUTE ON PROCEDURE sp_confirmar_transferencia TO rol_coordinador;
GRANT EXECUTE ON PROCEDURE sp_cerrar_trazabilidad TO rol_coordinador;
GRANT SELECT ON vw_red TO rol_coordinador;
GRANT SELECT ON vw_resultado_flujo TO rol_coordinador;
GRANT SELECT ON vw_trazabilidad TO rol_consulta;
GRANT SELECT ON estado_dispositivo TO rol_operador, rol_tecnico, rol_coordinador, rol_destino, rol_consulta;
