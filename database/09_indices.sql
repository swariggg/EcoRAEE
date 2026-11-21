USE EcoRaEE_CLOUD;
SET NOCOUNT ON;
GO
SELECT TOP (200000)
       CONCAT('X-', ROW_NUMBER() OVER (ORDER BY (SELECT NULL))) AS id_dispositivo,
       d.id_categoria, d.id_centro_actual, d.estado_actual, d.peso_kg, d.fecha_registro
INTO #inventario
FROM dispositivo d CROSS JOIN dispositivo d2 CROSS JOIN (SELECT TOP 200 1 AS n FROM sys.all_objects) x;
ALTER TABLE #inventario ADD CONSTRAINT pk_inventario PRIMARY KEY (id_dispositivo);
SELECT COUNT(*) AS filas_de_prueba FROM #inventario;
GO
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS TIME ON;
PRINT '--- ANTES: sin indice ---';
SELECT id_categoria, COUNT(*) AS equipos, SUM(peso_kg) AS kg
FROM #inventario
WHERE id_centro_actual = 'C-NOR' AND estado_actual = 'Evaluado'
GROUP BY id_categoria;
SET STATISTICS TIME OFF;
SET STATISTICS IO OFF;
SET STATISTICS PROFILE ON;
SELECT id_categoria, COUNT(*) AS equipos, SUM(peso_kg) AS kg
FROM #inventario
WHERE id_centro_actual = 'C-NOR' AND estado_actual = 'Evaluado'
GROUP BY id_categoria;
SET STATISTICS PROFILE OFF;
GO
CREATE INDEX ix_inventario_centro_estado ON #inventario (id_centro_actual, estado_actual) INCLUDE (id_categoria, peso_kg);
GO
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS TIME ON;
PRINT '--- DESPUES: con indice ix_inventario_centro_estado ---';
SELECT id_categoria, COUNT(*) AS equipos, SUM(peso_kg) AS kg
FROM #inventario
WHERE id_centro_actual = 'C-NOR' AND estado_actual = 'Evaluado'
GROUP BY id_categoria;
SET STATISTICS TIME OFF;
SET STATISTICS IO OFF;
SET STATISTICS PROFILE ON;
SELECT id_categoria, COUNT(*) AS equipos, SUM(peso_kg) AS kg
FROM #inventario
WHERE id_centro_actual = 'C-NOR' AND estado_actual = 'Evaluado'
GROUP BY id_categoria;
SET STATISTICS PROFILE OFF;
GO
GO
