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
        WHERE i.estado_actual = 'Cerrado'
          AND d.estado_actual <> 'Cerrado'
          AND NOT EXISTS (SELECT 1 FROM transferencia t
                          WHERE t.id_dispositivo = i.id_dispositivo
                            AND t.estado_cierre = 'Cerrado')
    )
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 50005, 'RN-08: no se puede cerrar un dispositivo que no tiene un destino final confirmado.', 1;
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
