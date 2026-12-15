SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
USE EcoRaEE_CLOUD;
GO
-- Este script solo prueba: no deja datos nuevos. Las pruebas que necesitan preparar
-- una transferencia o un movimiento lo hacen dentro de una transacción que se deshace
-- con ROLLBACK, así 04_consultas.sql da el mismo resultado antes y después.
IF OBJECT_ID('tempdb..#resultado_pruebas') IS NOT NULL DROP TABLE #resultado_pruebas;
CREATE TABLE #resultado_pruebas (id_prueba VARCHAR(20), descripcion VARCHAR(200), estado VARCHAR(10), detalle VARCHAR(400));
GO

-- CP-02: no se permiten dispositivos duplicados (código QR único).
BEGIN TRY
    INSERT INTO dispositivo (id_dispositivo, id_categoria, id_marca, id_lote, codigo_qr, peso_kg)
    VALUES ('DSP-999', 'CAT-LAP', 'M-HP', 'L-004', 'QR-ECO-001', 2.0);
    INSERT INTO #resultado_pruebas VALUES ('CP-02', 'Registro duplicado', 'FALLA', 'Se aceptó un QR repetido');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('CP-02', 'Registro duplicado', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- CP-03: transición inválida (Recolectado -> Cerrado).
BEGIN TRY
    EXEC sp_set_session_context 'id_usuario', 'U-COO1';
    UPDATE dispositivo SET estado_actual = 'Cerrado' WHERE id_dispositivo = 'DSP-031';
    INSERT INTO #resultado_pruebas VALUES ('CP-03', 'Transición inválida', 'FALLA', 'Se aceptó Recolectado -> Cerrado');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('CP-03', 'Transición inválida', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- RN-01: el historial no se puede borrar.
BEGIN TRY
    DELETE FROM historial WHERE id_dispositivo = 'DSP-001';
    INSERT INTO #resultado_pruebas VALUES ('RN-01', 'Historial inmutable', 'FALLA', 'Se borró el historial');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('RN-01', 'Historial inmutable', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- RN-02: un técnico inactivo no puede evaluar.
BEGIN TRY
    EXEC sp_registrar_evaluacion 'EV-999', 'DSP-031', 'U-TEC2', 'CON-FUN', 'CL-REU', 'Prueba';
    INSERT INTO #resultado_pruebas VALUES ('RN-02', 'Técnico no autorizado', 'FALLA', 'Se aceptó la evaluación');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('RN-02', 'Técnico no autorizado', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- RN-02 (bis): un coordinador tampoco puede evaluar.
BEGIN TRY
    EXEC sp_registrar_evaluacion 'EV-998', 'DSP-031', 'U-COO1', 'CON-FUN', 'CL-REU', 'Prueba';
    INSERT INTO #resultado_pruebas VALUES ('RN-02b', 'Rol distinto a técnico', 'FALLA', 'Se aceptó la evaluación');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('RN-02b', 'Rol distinto a técnico', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- RN-04: un equipo No recuperable (DSP-009) no puede ir a un beneficiario ni a un reacondicionador.
BEGIN TRY
    EXEC sp_asignar_destino 'TR-990', 'DSP-009', 'D-TAL', 'U-COO1';
    INSERT INTO #resultado_pruebas VALUES ('RN-04', 'No recuperable a reacondicionador', 'FALLA', 'Se aceptó la transferencia');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('RN-04', 'No recuperable a reacondicionador', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- RN-04 (bis): un equipo SIN evaluación (DSP-031) no puede asignarse. Antes era un hueco.
BEGIN TRY
    EXEC sp_asignar_destino 'TR-991', 'DSP-031', 'D-FUN', 'U-COO1';
    INSERT INTO #resultado_pruebas VALUES ('RN-04b', 'Sin evaluación a beneficiario', 'FALLA', 'Se aceptó la transferencia');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('RN-04b', 'Sin evaluación a beneficiario', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- Ciclo: un Reutilizable (DSP-010) no puede saltarse el reacondicionamiento (Evaluado -> Asignado).
BEGIN TRY
    EXEC sp_asignar_destino 'TR-992', 'DSP-010', 'D-FUN', 'U-COO1';
    INSERT INTO #resultado_pruebas VALUES ('CP-03b', 'Beneficiario sin reacondicionar', 'FALLA', 'Se aceptó la transferencia');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('CP-03b', 'Beneficiario sin reacondicionar', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- RN-08: no se confirma una transferencia sin evidencia.
-- La transferencia TR-010 se prepara dentro de la transacción y se deshace al final.
DECLARE @estado VARCHAR(10), @detalle VARCHAR(400);
BEGIN TRANSACTION;
EXEC sp_asignar_destino 'TR-010', 'DSP-010', 'D-TAL', 'U-COO1';   -- válida
BEGIN TRY
    EXEC sp_confirmar_transferencia 'TR-010';
    SELECT @estado = 'FALLA', @detalle = 'Se cerró sin evidencia';
END TRY
BEGIN CATCH
    SELECT @estado = 'OK', @detalle = ERROR_MESSAGE();
END CATCH;
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT INTO #resultado_pruebas VALUES ('RN-08', 'Cierre sin evidencia', @estado, @detalle);
GO

-- RN-08 (bis): no se cierra la trazabilidad si la transferencia final no está confirmada.
DECLARE @estado VARCHAR(10), @detalle VARCHAR(400);
BEGIN TRANSACTION;
EXEC sp_asignar_destino 'TR-010', 'DSP-010', 'D-TAL', 'U-COO1';
BEGIN TRY
    EXEC sp_cerrar_trazabilidad 'DSP-010', 'U-COO1';
    SELECT @estado = 'FALLA', @detalle = 'Se cerró la trazabilidad';
END TRY
BEGIN CATCH
    SELECT @estado = 'OK', @detalle = ERROR_MESSAGE();
END CATCH;
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT INTO #resultado_pruebas VALUES ('RN-08b', 'Cierre sin destino final', @estado, @detalle);
GO

-- Un equipo no puede tener dos transferencias abiertas.
DECLARE @estado VARCHAR(10), @detalle VARCHAR(400);
BEGIN TRANSACTION;
EXEC sp_asignar_destino 'TR-010', 'DSP-010', 'D-TAL', 'U-COO1';
BEGIN TRY
    INSERT INTO transferencia (id_transferencia, id_dispositivo, id_destino, id_usuario_coordinador)
    VALUES ('TR-993', 'DSP-010', 'D-TAL', 'U-COO1');
    SELECT @estado = 'FALLA', @detalle = 'Se aceptó la segunda';
END TRY
BEGIN CATCH
    SELECT @estado = 'OK', @detalle = ERROR_MESSAGE();
END CATCH;
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT INTO #resultado_pruebas VALUES ('TR-UNICA', 'Dos transferencias abiertas', @estado, @detalle);
GO

-- RN-03: un movimiento no se cierra sin evidencia.
-- El movimiento MOV-100 se prepara dentro de la transacción y se deshace al final.
DECLARE @estado VARCHAR(10), @detalle VARCHAR(400);
BEGIN TRANSACTION;
EXEC sp_mover_dispositivo 'MOV-100', 'DSP-012', 'C-LAB', 'Mesa 2', 'U-COO1';
BEGIN TRY
    EXEC sp_cerrar_movimiento 'MOV-100';
    SELECT @estado = 'FALLA', @detalle = 'Se cerró sin evidencia';
END TRY
BEGIN CATCH
    SELECT @estado = 'OK', @detalle = ERROR_MESSAGE();
END CATCH;
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
INSERT INTO #resultado_pruebas VALUES ('RN-03', 'Movimiento sin evidencia', @estado, @detalle);
GO

-- CP-05 / RN-06: traslado que falla a mitad -> ROLLBACK completo.
-- Dentro de una transacción se llena el Acopio Sur con equipos del Acopio Norte y
-- el traslado siguiente debe fallar porque ya no hay espacio. Al fallar se deshace todo:
-- el origen no pierde unidades, el equipo sigue en su centro y no queda ningún movimiento.
DECLARE @estado VARCHAR(10), @detalle VARCHAR(400), @error VARCHAR(300);
DECLARE @mv VARCHAR(20), @id VARCHAR(20), @extra VARCHAR(20), @n INT = 0, @lleno BIT = 0;
DECLARE @libres INT = (SELECT capacidad_unidades - ocupacion_actual_unidades FROM centro WHERE id_centro = 'C-SUR');
DECLARE @antes_nor INT = (SELECT ocupacion_actual_unidades FROM centro WHERE id_centro = 'C-NOR');
DECLARE @antes_sur INT = (SELECT ocupacion_actual_unidades FROM centro WHERE id_centro = 'C-SUR');
DECLARE @antes_mov INT = (SELECT COUNT(*) FROM movimiento);
BEGIN TRANSACTION;
BEGIN TRY
    WHILE @n < @libres
    BEGIN
        SET @n += 1;
        SET @mv = 'MOV-P' + CAST(@n AS VARCHAR(3));
        SET @id = (SELECT TOP 1 id_dispositivo FROM dispositivo WHERE id_centro_actual = 'C-NOR' ORDER BY id_dispositivo);
        EXEC sp_mover_dispositivo @mv, @id, 'C-SUR', 'Estante S', 'U-COO1';
    END;
    SET @lleno = 1;
    SET @extra = (SELECT TOP 1 id_dispositivo FROM dispositivo WHERE id_centro_actual = 'C-NOR' ORDER BY id_dispositivo);
    EXEC sp_mover_dispositivo 'MOV-P99', @extra, 'C-SUR', 'Estante S', 'U-COO1';
    SELECT @estado = 'FALLA', @detalle = 'Se superó la capacidad';
END TRY
BEGIN CATCH
    SET @error = ERROR_MESSAGE();
END CATCH;
IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
IF @error IS NOT NULL
BEGIN
    DECLARE @despues_nor INT = (SELECT ocupacion_actual_unidades FROM centro WHERE id_centro = 'C-NOR');
    DECLARE @despues_sur INT = (SELECT ocupacion_actual_unidades FROM centro WHERE id_centro = 'C-SUR');
    DECLARE @despues_mov INT = (SELECT COUNT(*) FROM movimiento);
    DECLARE @centro_eq VARCHAR(20) = (SELECT id_centro_actual FROM dispositivo WHERE id_dispositivo = @extra);
    SELECT @estado = CASE WHEN @lleno = 1 AND @antes_nor = @despues_nor AND @antes_sur = @despues_sur
                           AND @antes_mov = @despues_mov AND @centro_eq = 'C-NOR' THEN 'OK' ELSE 'FALLA' END,
           @detalle = 'Origen antes=' + CAST(@antes_nor AS VARCHAR(5)) + ' después=' + CAST(@despues_nor AS VARCHAR(5))
                      + ', equipo sigue en ' + ISNULL(@centro_eq, '?') + '. ' + @error;
END;
INSERT INTO #resultado_pruebas VALUES ('CP-05', 'Rollback por centro lleno', @estado, @detalle);
GO

-- Dato derivado coherente: ocupación guardada = ocupación real en todos los centros.
INSERT INTO #resultado_pruebas
SELECT 'DERIVADO', 'Ocupación guardada = real',
       CASE WHEN NOT EXISTS (SELECT 1 FROM vw_ocupacion_centro WHERE ocupacion_guardada <> ocupacion_real) THEN 'OK' ELSE 'FALLA' END,
       'Revisa vw_ocupacion_centro';
GO

-- CP-07: el flujo máximo guardado por 02_DML.sql coincide con el cálculo a mano (140 kg).
-- CP-08: la suma de capacidades del corte mínimo es igual al flujo máximo en los 5 escenarios.
INSERT INTO #resultado_pruebas
SELECT 'CP-07', 'Flujo máximo ESC-1 = 140 kg',
       CASE WHEN flujo_maximo_kg = 140 THEN 'OK' ELSE 'FALLA' END,
       'Flujo guardado = ' + CAST(flujo_maximo_kg AS VARCHAR(20))
FROM resultado WHERE id_escenario = 'ESC-1' AND nro_ejecucion = 1;

INSERT INTO #resultado_pruebas
SELECT 'CP-08', 'Corte mínimo = flujo máximo',
       CASE WHEN COUNT(*) = 5 AND SUM(CASE WHEN x.corte = x.flujo_maximo_kg THEN 1 ELSE 0 END) = 5 THEN 'OK' ELSE 'FALLA' END,
       'Escenarios donde corte = flujo: ' + CAST(SUM(CASE WHEN x.corte = x.flujo_maximo_kg THEN 1 ELSE 0 END) AS VARCHAR(5)) + ' de 5'
FROM (SELECT id_escenario, nro_ejecucion, flujo_maximo_kg, SUM(CASE WHEN en_corte_minimo = 1 THEN capacidad_kg ELSE 0 END) AS corte
      FROM vw_resultado_flujo GROUP BY id_escenario, nro_ejecucion, flujo_maximo_kg) x;
GO

-- RN-05: no se puede guardar un flujo mayor que la capacidad de la arista.
BEGIN TRY
    EXEC sp_guardar_resultado_flujo 'ESC-1', 999, N'[{"nro_arista":1,"flujo_kg":999,"en_corte_minimo":0}]';
    INSERT INTO #resultado_pruebas VALUES ('RN-05', 'Flujo > capacidad', 'FALLA', 'Se guardó el flujo');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('RN-05', 'Flujo > capacidad', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- INT-PK: clave primaria repetida (el rol 'TEC' ya existe).
BEGIN TRY
    INSERT INTO rol (id_rol, nombre_rol) VALUES ('TEC', 'Otro técnico');
    INSERT INTO #resultado_pruebas VALUES ('INT-PK', 'PK repetida', 'FALLA', 'Se aceptó una PK duplicada');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('INT-PK', 'PK repetida', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- INT-FK: clave foránea inexistente (la categoría 'CAT-XXX' no existe).
BEGIN TRY
    INSERT INTO dispositivo (id_dispositivo, id_categoria, id_marca, id_lote, codigo_qr, peso_kg)
    VALUES ('DSP-998', 'CAT-XXX', 'M-HP', 'L-004', 'QR-ECO-998', 1.0);
    INSERT INTO #resultado_pruebas VALUES ('INT-FK', 'FK inexistente', 'FALLA', 'Se aceptó una categoría que no existe');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('INT-FK', 'FK inexistente', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- INT-MARCA: la marca no corresponde a la categoría (Epson no fabrica celulares).
BEGIN TRY
    INSERT INTO dispositivo (id_dispositivo, id_categoria, id_marca, id_lote, codigo_qr, peso_kg)
    VALUES ('DSP-996', 'CAT-CEL', 'M-EPS', 'L-004', 'QR-ECO-996', 0.2);
    INSERT INTO #resultado_pruebas VALUES ('INT-MARCA', 'Marca fuera de su categoría', 'FALLA', 'Se aceptó un celular Epson');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('INT-MARCA', 'Marca fuera de su categoría', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- INT-CHECK: CHECK incumplido (el peso debe ser mayor que 0).
BEGIN TRY
    INSERT INTO dispositivo (id_dispositivo, id_categoria, id_marca, id_lote, codigo_qr, peso_kg)
    VALUES ('DSP-997', 'CAT-LAP', 'M-HP', 'L-004', 'QR-ECO-997', -2.5);
    INSERT INTO #resultado_pruebas VALUES ('INT-CHECK', 'CHECK incumplido', 'FALLA', 'Se aceptó un peso negativo');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('INT-CHECK', 'CHECK incumplido', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- INT-DEL: borrar un registro con hijos (la categoría Laptop tiene dispositivos).
BEGIN TRY
    DELETE FROM categoria WHERE id_categoria = 'CAT-LAP';
    INSERT INTO #resultado_pruebas VALUES ('INT-DEL', 'Borrado con hijos', 'FALLA', 'Se borró una categoría con dispositivos');
END TRY
BEGIN CATCH
    INSERT INTO #resultado_pruebas VALUES ('INT-DEL', 'Borrado con hijos', 'OK', ERROR_MESSAGE());
END CATCH;
GO

-- RN-07: las evidencias solo las ven los roles definidos.
-- Se crean dos usuarios de base de datos sin login (uno de rol_consulta y otro de rol_tecnico) dentro
-- de una transacción que se deshace al final. Los resultados se guardan en variables, porque el
-- ROLLBACK también desharía lo insertado en #resultado_pruebas.
DECLARE @r1 VARCHAR(10) = 'FALLA', @d1 VARCHAR(400) = 'rol_consulta pudo leer la tabla evidencia',
        @r2 VARCHAR(10) = 'FALLA', @d2 VARCHAR(400) = '', @r3 VARCHAR(10) = 'FALLA', @d3 VARCHAR(400) = 'rol_tecnico pudo leer la tabla evidencia',
        @internas INT, @vistas INT, @restringidas_vistas INT;
BEGIN TRANSACTION;
CREATE USER prueba_consulta WITHOUT LOGIN;
CREATE USER prueba_tecnico WITHOUT LOGIN;
ALTER ROLE rol_consulta ADD MEMBER prueba_consulta;
ALTER ROLE rol_tecnico ADD MEMBER prueba_tecnico;

EXECUTE AS USER = 'prueba_consulta';
BEGIN TRY
    SELECT @vistas = COUNT(*) FROM evidencia;
END TRY
BEGIN CATCH
    SELECT @r1 = 'OK', @d1 = ERROR_MESSAGE();
END CATCH;
REVERT;

SELECT @internas = COUNT(*) FROM evidencia WHERE nivel_acceso = 'Interno';
EXECUTE AS USER = 'prueba_tecnico';
SELECT @vistas = COUNT(*), @restringidas_vistas = SUM(CASE WHEN nivel_acceso = 'Restringido' THEN 1 ELSE 0 END)
FROM vw_evidencia_interna;
BEGIN TRY
    SELECT @restringidas_vistas = @restringidas_vistas + COUNT(*) FROM evidencia WHERE nivel_acceso = 'Restringido';
END TRY
BEGIN CATCH
    SELECT @r3 = 'OK', @d3 = ERROR_MESSAGE();
END CATCH;
REVERT;
ROLLBACK TRANSACTION;

IF @vistas = @internas AND ISNULL(@restringidas_vistas, 0) = 0 SET @r2 = 'OK';
SET @d2 = 'El técnico ve ' + CAST(@vistas AS VARCHAR(10)) + ' de ' + CAST(@internas AS VARCHAR(10))
        + ' evidencias internas y ' + CAST(ISNULL(@restringidas_vistas, 0) AS VARCHAR(10)) + ' restringidas';
INSERT INTO #resultado_pruebas VALUES ('RN-07', 'Consulta no ve evidencias', @r1, @d1);
INSERT INTO #resultado_pruebas VALUES ('RN-07b', 'Técnico solo ve las internas', @r2, @d2);
INSERT INTO #resultado_pruebas VALUES ('RN-07c', 'Técnico no lee la tabla', @r3, @d3);
GO

SELECT id_prueba, descripcion, estado, LEFT(detalle, 120) AS detalle FROM #resultado_pruebas;
SELECT COUNT(*) AS total, SUM(CASE WHEN estado = 'OK' THEN 1 ELSE 0 END) AS aprobadas FROM #resultado_pruebas;
GO
