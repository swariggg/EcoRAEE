SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
USE EcoRaEE_CLOUD;
GO

CREATE OR ALTER PROCEDURE sp_evaluar_dispositivo
    @id_dispositivo VARCHAR(20),
    @id_tecnico VARCHAR(20),
    @id_clasificacion VARCHAR(20),
    @id_condicion VARCHAR(20),
    @diagnostico VARCHAR(500) = 'Sin observaciones'
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @estado VARCHAR(30), @numero INT, @id_evaluacion VARCHAR(20);
    BEGIN TRY
        BEGIN TRANSACTION;

        SELECT @estado = estado_actual
        FROM dispositivo WITH (UPDLOCK)
        WHERE id_dispositivo = @id_dispositivo;

        IF @estado IS NULL
            THROW 50200, 'El dispositivo no existe.', 1;
        IF @estado NOT IN ('Recolectado', 'Evaluado')
            THROW 50201, 'Solo se evalúan dispositivos recibidos en un centro (estado Recolectado o Evaluado).', 1;

        SELECT @numero = ISNULL(MAX(TRY_CAST(SUBSTRING(id_evaluacion, 4, 17) AS INT)), 0) + 1
        FROM evaluacion WITH (UPDLOCK, HOLDLOCK)
        WHERE id_evaluacion LIKE 'EV-%';
        SET @id_evaluacion = 'EV-' + FORMAT(@numero, '000');

        EXEC sp_set_session_context 'id_usuario', @id_tecnico;

        INSERT INTO evaluacion (id_evaluacion, id_dispositivo, id_usuario_tecnico, id_condicion, id_clasificacion, diagnostico)
        VALUES (@id_evaluacion, @id_dispositivo, @id_tecnico, @id_condicion, @id_clasificacion, @diagnostico);

        IF @estado = 'Recolectado'
            UPDATE dispositivo SET estado_actual = 'Evaluado' WHERE id_dispositivo = @id_dispositivo;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

SELECT id_dispositivo, estado_actual FROM dispositivo WHERE id_dispositivo = 'DSP-031';

EXEC sp_evaluar_dispositivo
    @id_dispositivo = 'DSP-031',
    @id_tecnico = 'U-TEC1',
    @id_clasificacion = 'CL-REP',
    @id_condicion = 'CON-FME',
    @diagnostico = 'Enciende, la batería no carga';

SELECT id_dispositivo, estado_actual FROM dispositivo WHERE id_dispositivo = 'DSP-031';

SELECT e.id_evaluacion, e.id_dispositivo, e.id_usuario_tecnico, c.nombre_clasificacion, e.diagnostico, e.fecha_evaluacion
FROM evaluacion e
JOIN clasificacion c ON c.id_clasificacion = e.id_clasificacion
WHERE e.id_dispositivo = 'DSP-031'
ORDER BY e.fecha_evaluacion;
GO

CREATE OR ALTER PROCEDURE sp_trasladar_dispositivo
    @id_dispositivo VARCHAR(20),
    @id_centro_destino VARCHAR(20),
    @id_responsable VARCHAR(20)
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @id_centro_origen VARCHAR(20), @numero INT, @id_movimiento VARCHAR(20);
    BEGIN TRY
        BEGIN TRANSACTION;

        SELECT @id_centro_origen = id_centro_actual
        FROM dispositivo WITH (UPDLOCK)
        WHERE id_dispositivo = @id_dispositivo;

        IF @id_centro_origen IS NULL
            THROW 50210, 'El dispositivo no existe o no está en ningún centro.', 1;
        IF NOT EXISTS (SELECT 1 FROM centro WHERE id_centro = @id_centro_destino)
            THROW 50211, 'El centro destino no existe.', 1;
        IF @id_centro_origen = @id_centro_destino
            THROW 50212, 'El dispositivo ya está en ese centro.', 1;

        SELECT @numero = ISNULL(MAX(TRY_CAST(SUBSTRING(id_movimiento, 5, 16) AS INT)), 0) + 1
        FROM movimiento WITH (UPDLOCK, HOLDLOCK)
        WHERE id_movimiento LIKE 'MOV-%';
        SET @id_movimiento = 'MOV-' + FORMAT(@numero, '000');

        UPDATE dispositivo
        SET id_centro_actual = @id_centro_destino,
            ubicacion_centro = NULL,
            fecha_ingreso_centro = SYSDATETIME()
        WHERE id_dispositivo = @id_dispositivo;

        UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades - 1
        WHERE id_centro = @id_centro_origen;

        UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades + 1
        WHERE id_centro = @id_centro_destino;

        INSERT INTO movimiento (id_movimiento, id_dispositivo, id_centro_origen, id_centro_destino, id_usuario_coordinador)
        VALUES (@id_movimiento, @id_dispositivo, @id_centro_origen, @id_centro_destino, @id_responsable);

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

DECLARE @destino VARCHAR(20) = (
    SELECT CASE id_centro_actual WHEN 'C-NOR' THEN 'C-LAB' ELSE 'C-NOR' END
    FROM dispositivo WHERE id_dispositivo = 'DSP-009'
);

SELECT id_dispositivo, id_centro_actual FROM dispositivo WHERE id_dispositivo = 'DSP-009';

EXEC sp_trasladar_dispositivo
    @id_dispositivo = 'DSP-009',
    @id_centro_destino = @destino,
    @id_responsable = 'U-COO1';

SELECT id_dispositivo, id_centro_actual FROM dispositivo WHERE id_dispositivo = 'DSP-009';

SELECT id_movimiento, id_dispositivo, id_centro_origen, id_centro_destino, id_usuario_coordinador, fecha_salida, estado_movimiento
FROM movimiento
WHERE id_dispositivo = 'DSP-009'
ORDER BY fecha_salida;
GO

CREATE OR ALTER FUNCTION fn_dias_sin_cerrar (@id_dispositivo VARCHAR(20))
RETURNS INT
AS
BEGIN
    DECLARE @inicio DATETIME2, @fin DATETIME2;

    SELECT @inicio = fecha_registro
    FROM dispositivo
    WHERE id_dispositivo = @id_dispositivo;

    SELECT @fin = MAX(fecha_cambio)
    FROM historial
    WHERE id_dispositivo = @id_dispositivo AND estado_nuevo = 'Cerrado';

    RETURN DATEDIFF(DAY, @inicio, ISNULL(@fin, SYSDATETIME()));
END;
GO

SELECT dbo.fn_dias_sin_cerrar('DSP-010') AS dias_sin_cerrar;

SELECT id_dispositivo, estado_actual, fecha_registro,
       dbo.fn_dias_sin_cerrar(id_dispositivo) AS dias_sin_cerrar
FROM dispositivo
WHERE estado_actual <> 'Cerrado'
ORDER BY dias_sin_cerrar DESC, id_dispositivo;
GO
