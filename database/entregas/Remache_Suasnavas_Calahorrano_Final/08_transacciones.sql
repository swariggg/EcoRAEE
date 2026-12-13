SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
USE EcoRaEE_CLOUD;
GO

-- Propiedad ACID que se demuestra: atomicidad.
-- Un traslado tiene dos partes: cambiar el centro del dispositivo y registrar el movimiento.
-- a) Sin errores, las dos partes se guardan juntas con COMMIT.
-- b) El responsable nulo hace fallar el INSERT del movimiento y el ROLLBACK deshace también
-- el cambio de centro: el dispositivo y sus movimientos quedan igual que antes.
-- c) El mismo error sin transacción deja el traslado a medias: el dispositivo ya cambió de
-- centro pero no existe el movimiento. Eso es lo que la transacción evita.
-- Con esto también se cuida la CONSISTENCIA: la base nunca queda con un dispositivo
-- en un centro sin el movimiento que explique cómo llegó ahí.

DECLARE @destino VARCHAR(20) = (
    SELECT CASE id_centro_actual WHEN 'C-NOR' THEN 'C-SUR' ELSE 'C-NOR' END
    FROM dispositivo WHERE id_dispositivo = 'DSP-010'
);

SELECT 'a) ANTES' AS caso, id_dispositivo, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-010';

SELECT 'a) ANTES' AS caso, id_movimiento, id_centro_origen, id_centro_destino, id_usuario_coordinador, estado_movimiento
FROM movimiento WHERE id_dispositivo = 'DSP-010' ORDER BY id_movimiento;

SELECT 'a) ANTES' AS caso, id_centro, ocupacion_guardada, ocupacion_real
FROM vw_ocupacion_centro ORDER BY id_centro;

EXEC sp_trasladar_dispositivo
    @id_dispositivo = 'DSP-010',
    @id_centro_destino = @destino,
    @id_responsable = 'U-COO1';

SELECT 'a) COMMIT' AS resultado, @@TRANCOUNT AS transacciones_abiertas;

SELECT 'a) DESPUES' AS caso, id_dispositivo, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-010';

SELECT 'a) DESPUES' AS caso, id_movimiento, id_centro_origen, id_centro_destino, id_usuario_coordinador, estado_movimiento
FROM movimiento WHERE id_dispositivo = 'DSP-010' ORDER BY id_movimiento;

SELECT 'a) DESPUES' AS caso, id_centro, ocupacion_guardada, ocupacion_real
FROM vw_ocupacion_centro ORDER BY id_centro;
GO

DECLARE @destino VARCHAR(20) = (
    SELECT CASE id_centro_actual WHEN 'C-NOR' THEN 'C-SUR' ELSE 'C-NOR' END
    FROM dispositivo WHERE id_dispositivo = 'DSP-010'
);

SELECT 'b) ANTES' AS caso, id_dispositivo, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-010';

SELECT 'b) ANTES' AS caso, id_movimiento, id_centro_origen, id_centro_destino, id_usuario_coordinador, estado_movimiento
FROM movimiento WHERE id_dispositivo = 'DSP-010' ORDER BY id_movimiento;

SELECT 'b) ANTES' AS caso, id_centro, ocupacion_guardada, ocupacion_real
FROM vw_ocupacion_centro ORDER BY id_centro;

BEGIN TRY
    EXEC sp_trasladar_dispositivo
        @id_dispositivo = 'DSP-010',
        @id_centro_destino = @destino,
        @id_responsable = NULL;
END TRY
BEGIN CATCH
    SELECT 'b) ROLLBACK' AS resultado, ERROR_NUMBER() AS numero_error, ERROR_MESSAGE() AS mensaje_error,
           @@TRANCOUNT AS transacciones_abiertas;
END CATCH;

SELECT 'b) DESPUES' AS caso, id_dispositivo, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-010';

SELECT 'b) DESPUES' AS caso, id_movimiento, id_centro_origen, id_centro_destino, id_usuario_coordinador, estado_movimiento
FROM movimiento WHERE id_dispositivo = 'DSP-010' ORDER BY id_movimiento;

SELECT 'b) DESPUES' AS caso, id_centro, ocupacion_guardada, ocupacion_real
FROM vw_ocupacion_centro ORDER BY id_centro;
GO

DECLARE @origen VARCHAR(20) = (SELECT id_centro_actual FROM dispositivo WHERE id_dispositivo = 'DSP-010');
DECLARE @destino VARCHAR(20) = CASE @origen WHEN 'C-NOR' THEN 'C-SUR' ELSE 'C-NOR' END;

SELECT 'c) ANTES' AS caso, id_dispositivo, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-010';

SELECT 'c) ANTES' AS caso, id_movimiento, id_centro_origen, id_centro_destino, id_usuario_coordinador, estado_movimiento
FROM movimiento WHERE id_dispositivo = 'DSP-010' ORDER BY id_movimiento;

SELECT 'c) ANTES' AS caso, id_centro, ocupacion_guardada, ocupacion_real
FROM vw_ocupacion_centro ORDER BY id_centro;

BEGIN TRY
    UPDATE dispositivo
    SET id_centro_actual = @destino, ubicacion_centro = NULL, fecha_ingreso_centro = SYSDATETIME()
    WHERE id_dispositivo = 'DSP-010';

    UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades - 1
    WHERE id_centro = @origen;

    UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades + 1
    WHERE id_centro = @destino;

    INSERT INTO movimiento (id_movimiento, id_dispositivo, id_centro_origen, id_centro_destino, id_usuario_coordinador)
    VALUES ('MOV-SIN-TX', 'DSP-010', @origen, @destino, NULL);
END TRY
BEGIN CATCH
    SELECT 'c) SIN TRANSACCION' AS resultado, ERROR_NUMBER() AS numero_error, ERROR_MESSAGE() AS mensaje_error,
           @@TRANCOUNT AS transacciones_abiertas;
END CATCH;

SELECT 'c) DESPUES' AS caso, id_dispositivo, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-010';

SELECT 'c) DESPUES' AS caso, id_movimiento, id_centro_origen, id_centro_destino, id_usuario_coordinador, estado_movimiento
FROM movimiento WHERE id_dispositivo = 'DSP-010' ORDER BY id_movimiento;

SELECT 'c) DESPUES' AS caso, id_centro, ocupacion_guardada, ocupacion_real
FROM vw_ocupacion_centro ORDER BY id_centro;

UPDATE dispositivo
SET id_centro_actual = @origen, fecha_ingreso_centro = SYSDATETIME()
WHERE id_dispositivo = 'DSP-010';

UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades + 1
WHERE id_centro = @origen;

UPDATE centro SET ocupacion_actual_unidades = ocupacion_actual_unidades - 1
WHERE id_centro = @destino;

SELECT 'c) CORREGIDO A MANO' AS caso, id_dispositivo, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-010';

SELECT 'c) CORREGIDO A MANO' AS caso, id_centro, ocupacion_guardada, ocupacion_real
FROM vw_ocupacion_centro ORDER BY id_centro;
GO
