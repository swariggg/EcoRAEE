SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
USE EcoRaEE_CLOUD;
GO

CREATE OR ALTER TRIGGER tr_dispositivo_cambio_estado ON dispositivo
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF NOT UPDATE(estado_actual) RETURN;

    IF EXISTS (
        SELECT 1
        FROM inserted i JOIN deleted d ON d.id_dispositivo = i.id_dispositivo
        WHERE i.estado_actual <> d.estado_actual
          AND NOT (   (d.estado_actual = 'Registrado'          AND i.estado_actual = 'Recolectado')
                   OR (d.estado_actual = 'Recolectado'         AND i.estado_actual = 'Evaluado')
                   OR (d.estado_actual = 'Evaluado'            AND i.estado_actual IN ('Reacondicionamiento', 'Reciclaje', 'Disposicion'))
                   OR (d.estado_actual = 'Reacondicionamiento' AND i.estado_actual = 'Asignado')
                   OR (d.estado_actual = 'Reciclaje'           AND i.estado_actual = 'Valorizado')
                   OR (d.estado_actual IN ('Asignado', 'Valorizado', 'Disposicion') AND i.estado_actual = 'Cerrado'))
    )
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 50002, 'CP-03: cambio de estado no permitido.', 1;
    END;

    DECLARE @responsable VARCHAR(20) = CAST(SESSION_CONTEXT(N'id_usuario') AS VARCHAR(20));
    IF @responsable IS NULL
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 50003, 'RN-01: falta indicar el usuario responsable del cambio.', 1;
    END;

    INSERT INTO historial (id_dispositivo, nro_cambio, id_usuario_responsable, estado_anterior, estado_nuevo)
    SELECT i.id_dispositivo,
           (SELECT MAX(h.nro_cambio) FROM historial h WHERE h.id_dispositivo = i.id_dispositivo) + 1,
           @responsable, d.estado_actual, i.estado_actual
    FROM inserted i JOIN deleted d ON d.id_dispositivo = i.id_dispositivo
    WHERE i.estado_actual <> d.estado_actual;

    INSERT INTO auditoria (tabla_afectada, operacion, detalle, id_usuario)
    SELECT 'dispositivo', 'UPDATE', i.id_dispositivo + ': ' + d.estado_actual + ' -> ' + i.estado_actual, @responsable
    FROM inserted i JOIN deleted d ON d.id_dispositivo = i.id_dispositivo
    WHERE i.estado_actual <> d.estado_actual;
END;
GO

BEGIN TRANSACTION;

SELECT 'ANTES' AS momento, id_dispositivo, estado_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-032';

SELECT 'ANTES' AS momento, id_dispositivo, nro_cambio, estado_anterior, estado_nuevo, id_usuario_responsable, fecha_cambio
FROM historial WHERE id_dispositivo = 'DSP-032' ORDER BY nro_cambio;

EXEC sp_set_session_context 'id_usuario', 'U-TEC1';
UPDATE dispositivo SET estado_actual = 'Evaluado' WHERE id_dispositivo = 'DSP-032';

SELECT 'DESPUES' AS momento, id_dispositivo, estado_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-032';

SELECT 'DESPUES' AS momento, id_dispositivo, nro_cambio, estado_anterior, estado_nuevo, id_usuario_responsable, fecha_cambio
FROM historial WHERE id_dispositivo = 'DSP-032' ORDER BY nro_cambio;

ROLLBACK TRANSACTION;
GO

CREATE OR ALTER TRIGGER tr_dispositivo_cierre ON dispositivo
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF NOT UPDATE(estado_actual) RETURN;

    IF EXISTS (
        SELECT 1
        FROM inserted i JOIN deleted d ON d.id_dispositivo = i.id_dispositivo
        OUTER APPLY (SELECT TOP 1 t.estado_cierre
                     FROM transferencia t
                     WHERE t.id_dispositivo = i.id_dispositivo
                     ORDER BY t.fecha_transferencia DESC, t.id_transferencia DESC) ult
        WHERE i.estado_actual = 'Cerrado'
          AND d.estado_actual <> 'Cerrado'
          AND ISNULL(ult.estado_cierre, '') <> 'Cerrado'
    )
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 50005, 'RN-08: no se puede cerrar un dispositivo si su última transferencia (destino final) no está confirmada.', 1;
    END;
END;
GO

EXEC sp_settriggerorder
    @triggername = 'tr_dispositivo_cierre',
    @order = 'First',
    @stmttype = 'UPDATE';
GO

SELECT 'ANTES' AS momento, id_dispositivo, estado_actual, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-010';

SELECT 'ANTES' AS momento, id_dispositivo, nro_cambio, estado_anterior, estado_nuevo
FROM historial WHERE id_dispositivo = 'DSP-010' ORDER BY nro_cambio;

SELECT 'ANTES' AS momento, COUNT(*) AS transferencias_del_dispositivo
FROM transferencia WHERE id_dispositivo = 'DSP-010';

BEGIN TRY
    EXEC sp_set_session_context 'id_usuario', 'U-COO1';
    UPDATE dispositivo SET estado_actual = 'Cerrado' WHERE id_dispositivo = 'DSP-010';
END TRY
BEGIN CATCH
    SELECT ERROR_NUMBER() AS numero_error, ERROR_MESSAGE() AS mensaje_error;
END CATCH;

SELECT 'DESPUES' AS momento, id_dispositivo, estado_actual, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-010';

SELECT 'DESPUES' AS momento, id_dispositivo, nro_cambio, estado_anterior, estado_nuevo
FROM historial WHERE id_dispositivo = 'DSP-010' ORDER BY nro_cambio;
GO

BEGIN TRANSACTION;

EXEC sp_asignar_destino 'TR-901', 'DSP-006', 'D-TAL', 'U-COO1';
EXEC sp_registrar_tratamiento 'TRT-901', 'TR-901', 'U-REA1', 'Reacondicionamiento', 'Prueba del cierre';
INSERT INTO evidencia (id_evidencia, id_transferencia, id_usuario_carga, url_s3, hash_sha256, tipo_documento)
VALUES ('EVI-TR-901', 'TR-901', 'U-REA1', 's3://ecoraee-evidencias/tr/TR-901.pdf', CONVERT(CHAR(64), HASHBYTES('SHA2_256', 'TR-901'), 2), 'Acta de recepción');
EXEC sp_confirmar_transferencia 'TR-901';
EXEC sp_asignar_destino 'TR-902', 'DSP-006', 'D-FUN', 'U-COO1';

SELECT 'ANTES' AS momento, id_dispositivo, estado_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-006';

SELECT 'ANTES' AS momento, t.id_transferencia, t.id_destino, de.nombre_entidad, t.estado_cierre
FROM transferencia t JOIN destino de ON de.id_destino = t.id_destino
WHERE t.id_dispositivo = 'DSP-006' ORDER BY t.fecha_transferencia, t.id_transferencia;

BEGIN TRY
    EXEC sp_set_session_context 'id_usuario', 'U-COO1';
    UPDATE dispositivo SET estado_actual = 'Cerrado' WHERE id_dispositivo = 'DSP-006';
    SELECT 'SE CERRO' AS resultado, id_dispositivo, estado_actual FROM dispositivo WHERE id_dispositivo = 'DSP-006';
END TRY
BEGIN CATCH
    SELECT ERROR_NUMBER() AS numero_error, ERROR_MESSAGE() AS mensaje_error;
END CATCH;

IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;

SELECT 'DESPUES' AS momento, id_dispositivo, estado_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-006';

SELECT 'DESPUES' AS momento, COUNT(*) AS transferencias_del_dispositivo
FROM transferencia WHERE id_dispositivo = 'DSP-006';
GO
