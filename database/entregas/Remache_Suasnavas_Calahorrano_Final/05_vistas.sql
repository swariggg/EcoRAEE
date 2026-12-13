SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
USE EcoRaEE_CLOUD;
GO

CREATE OR ALTER VIEW vw_estado_dispositivo AS
SELECT d.id_dispositivo,
       cat.nombre_categoria AS categoria,
       m.nombre_marca AS marca,
       d.modelo,
       d.estado_actual,
       d.id_centro_actual AS id_centro,
       ISNULL(c.nombre_centro, 'Sin centro') AS centro,
       CASE WHEN d.estado_actual = 'Cerrado' THEN 'Si' ELSE 'No' END AS trazabilidad_cerrada
FROM dispositivo d
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN marca m ON m.id_marca = d.id_marca
LEFT JOIN centro c ON c.id_centro = d.id_centro_actual;
GO

SELECT id_dispositivo, categoria, marca, modelo, estado_actual, centro, trazabilidad_cerrada
FROM vw_estado_dispositivo
ORDER BY id_dispositivo;
GO

SELECT id_dispositivo, categoria, estado_actual, centro
FROM vw_estado_dispositivo
WHERE trazabilidad_cerrada = 'Si'
ORDER BY id_dispositivo;
GO

CREATE OR ALTER VIEW vw_inventario_centro_estado AS
SELECT c.id_centro,
       c.nombre_centro AS centro,
       d.estado_actual,
       COUNT(*) AS cantidad_dispositivos,
       SUM(d.peso_kg) AS peso_total_kg
FROM dispositivo d
JOIN centro c ON c.id_centro = d.id_centro_actual
GROUP BY c.id_centro, c.nombre_centro, d.estado_actual;
GO

SELECT centro, estado_actual, cantidad_dispositivos, peso_total_kg
FROM vw_inventario_centro_estado
ORDER BY centro, estado_actual;
GO

CREATE OR ALTER VIEW vw_pendiente_evaluacion AS
SELECT d.id_dispositivo,
       cat.nombre_categoria AS categoria,
       m.nombre_marca AS marca,
       d.modelo,
       c.nombre_centro AS centro,
       d.ubicacion_centro,
       d.fecha_ingreso_centro,
       DATEDIFF(DAY, d.fecha_ingreso_centro, SYSDATETIME()) AS dias_en_espera
FROM dispositivo d
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN marca m ON m.id_marca = d.id_marca
JOIN centro c ON c.id_centro = d.id_centro_actual
WHERE d.estado_actual = 'Recolectado'
  AND NOT EXISTS (SELECT 1 FROM evaluacion e WHERE e.id_dispositivo = d.id_dispositivo);
GO

SELECT id_dispositivo, categoria, marca, modelo, centro, ubicacion_centro, fecha_ingreso_centro, dias_en_espera
FROM vw_pendiente_evaluacion
ORDER BY fecha_ingreso_centro, id_dispositivo;
GO
