SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
USE EcoRaEE_CLOUD;
GO

-- 11_respaldo.sql  -  Respaldo completo, borrado a propósito y restauración
-- a) BACKUP DATABASE completo a 'EcoRAEE.bak'. Solo se da el nombre del
-- archivo, así que va a la carpeta de respaldos por defecto de la instancia
-- (InstanceDefaultBackupPath).
-- b) Se borran a propósito los datos de alerta, auditoria e indicador
-- (tablas de registro que ninguna otra tabla referencia). historial NO se
-- toca: su trigger tr_historial_protegido impide borrarlo.
-- c) Se restaura desde el .bak y se comprueba que los conteos vuelven a ser
-- los de antes del borrado.
-- Los conteos se guardan en tablas temporales (#...): viven en tempdb y en
-- esta sesión, por eso sobreviven al RESTORE de EcoRaEE_CLOUD (y se borran
-- solas al cerrar la conexión).

SET NOCOUNT ON;

CREATE TABLE #conteo_respaldo (tabla VARCHAR(30) PRIMARY KEY, filas_antes INT, filas_tras_borrado INT, filas_tras_restore INT);

INSERT INTO #conteo_respaldo (tabla, filas_antes)
SELECT 'alerta', COUNT(*) FROM alerta UNION ALL
SELECT 'auditoria', COUNT(*) FROM auditoria UNION ALL
SELECT 'indicador', COUNT(*) FROM indicador UNION ALL
SELECT 'historial', COUNT(*) FROM historial UNION ALL
SELECT 'dispositivo', COUNT(*) FROM dispositivo UNION ALL
SELECT 'movimiento', COUNT(*) FROM movimiento;

SELECT 'ANTES DEL RESPALDO' AS momento, tabla, filas_antes AS filas FROM #conteo_respaldo ORDER BY tabla;
GO

-- a) Respaldo completo
BACKUP DATABASE EcoRaEE_CLOUD
TO DISK = 'EcoRAEE.bak'
WITH INIT, NAME = 'EcoRaEE_CLOUD - respaldo completo';
GO

-- Dónde quedó el archivo (según el historial de respaldos de msdb).
SELECT TOP (1) 'a) RESPALDO' AS caso, bs.database_name, bs.type AS tipo, bs.backup_finish_date,
       CAST(bs.backup_size / 1048576.0 AS DECIMAL(10,2)) AS tamano_mb, bmf.physical_device_name
FROM msdb.dbo.backupset bs
JOIN msdb.dbo.backupmediafamily bmf ON bmf.media_set_id = bs.media_set_id
WHERE bs.database_name = 'EcoRaEE_CLOUD'
ORDER BY bs.backup_finish_date DESC;
GO

-- b) Borrado a propósito
DELETE FROM alerta;
DELETE FROM auditoria;
DELETE FROM indicador;

-- historial está protegido: el intento se rechaza y no borra nada.
BEGIN TRY
    DELETE FROM historial WHERE id_dispositivo = 'DSP-001';
END TRY
BEGIN CATCH
    SELECT 'b) DELETE historial' AS caso, ERROR_NUMBER() AS numero_error, ERROR_MESSAGE() AS mensaje_error,
           @@TRANCOUNT AS transacciones_abiertas;
END CATCH;

UPDATE c SET filas_tras_borrado = x.filas
FROM #conteo_respaldo c
JOIN (SELECT 'alerta' AS tabla, COUNT(*) AS filas FROM alerta UNION ALL
      SELECT 'auditoria', COUNT(*) FROM auditoria UNION ALL
      SELECT 'indicador', COUNT(*) FROM indicador UNION ALL
      SELECT 'historial', COUNT(*) FROM historial UNION ALL
      SELECT 'dispositivo', COUNT(*) FROM dispositivo UNION ALL
      SELECT 'movimiento', COUNT(*) FROM movimiento) x ON x.tabla = c.tabla;

SELECT 'b) TRAS EL BORRADO' AS momento, tabla, filas_antes, filas_tras_borrado AS filas_que_quedan
FROM #conteo_respaldo ORDER BY tabla;
GO

-- c) Restauración
USE master;
GO

-- Se echa a cualquier otra conexión (deshaciendo lo que tenga abierto) para poder restaurar.
ALTER DATABASE EcoRaEE_CLOUD SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
GO

RESTORE DATABASE EcoRaEE_CLOUD
FROM DISK = 'EcoRAEE.bak'
WITH REPLACE;
GO

ALTER DATABASE EcoRaEE_CLOUD SET MULTI_USER;
GO

SELECT 'c) ESTADO' AS caso, name AS base, state_desc, user_access_desc
FROM sys.databases WHERE name = 'EcoRaEE_CLOUD';
GO

USE EcoRaEE_CLOUD;
GO

UPDATE c SET filas_tras_restore = x.filas
FROM #conteo_respaldo c
JOIN (SELECT 'alerta' AS tabla, COUNT(*) AS filas FROM alerta UNION ALL
      SELECT 'auditoria', COUNT(*) FROM auditoria UNION ALL
      SELECT 'indicador', COUNT(*) FROM indicador UNION ALL
      SELECT 'historial', COUNT(*) FROM historial UNION ALL
      SELECT 'dispositivo', COUNT(*) FROM dispositivo UNION ALL
      SELECT 'movimiento', COUNT(*) FROM movimiento) x ON x.tabla = c.tabla;

SELECT 'c) TRAS EL RESTORE' AS momento, tabla, filas_antes, filas_tras_borrado, filas_tras_restore,
       CASE WHEN filas_tras_restore = filas_antes THEN 'Recuperado' ELSE 'DIFERENTE' END AS resultado
FROM #conteo_respaldo ORDER BY tabla;

SELECT 'c) RESUMEN' AS caso,
       CASE WHEN NOT EXISTS (SELECT 1 FROM #conteo_respaldo WHERE filas_tras_restore <> filas_antes)
            THEN 'Todos los conteos volvieron a los de antes del borrado'
            ELSE 'Hay tablas con conteos distintos' END AS resultado,
       @@TRANCOUNT AS transacciones_abiertas;

-- #conteo_respaldo desaparece sola al cerrar la sesión.
GO
