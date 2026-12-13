SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
-- a) Carga masiva de datos inventados (>= 5 000 dispositivos con historial)
-- sobre las tablas REALES, respetando FK, CHECK y triggers.
-- b) Tres consultas del negocio:
-- Q1  Historial de un dispositivo (y su variante Q1b: historial por responsable)
-- Q2  Inventario por centro y estado
-- Q3  Dispositivos pendientes de evaluación
-- c) Para cada consulta: lecturas lógicas (SET STATISTICS IO) y plan de
-- ejecución en texto (SET STATISTICS PROFILE) ANTES y DESPUÉS del índice,
-- limpiando la caché de planes (DBCC FREEPROCCACHE) entre mediciones.
-- d) Justificación de las columnas elegidas (comentarios en cada índice).
-- Los índices creados se dejan en la base (sirven para 10 y 11).
USE EcoRaEE_CLOUD;
GO
SET NOCOUNT ON;
GO

-- a) CARGA MASIVA
-- Decisiones (justificación):
-- * Capacidad de centros (CHECK ck_centro_capacidad): los 3 centros de 02
-- tienen 80 unidades en total, imposible recibir miles de equipos. En
-- lugar de inflar su capacidad (no sería realista para un punto de acopio
-- de campus) se crean 4 BODEGAS de consolidación (tipo TC-BOD, ya existe
-- en el catálogo) con 1 500 unidades cada una. Se llenan al ~83 %, por
-- debajo del umbral de alerta del 90 % (tr_centro_alerta). No se crean
-- nodos para ellas, así el modelo de flujo de 02 no cambia.
-- * 120 solicitudes nuevas (S-M001..S-M120), una por lote, 50 equipos cada
-- una = 6 000 dispositivos (DSP-M00001..DSP-M06000).
-- - S-M101..S-M120 (1 000 equipos) quedan Pendientes: equipos en
-- "Registrado" sin centro (aún no se recogen; no ocupan capacidad).
-- - S-M001..S-M100 (5 000 equipos) se reciben con sp_recibir_solicitud
-- (RN-06: suma ocupación, crea la recepción, pasa a "Recolectado").
-- - De ellos, 4 500 se evalúan (evaluación real + paso a "Evaluado") y
-- 500 (S-M091..S-M100) quedan "Recolectado" = pendientes de evaluar.
-- * El historial NO se inserta a mano: lo genera el trigger
-- tr_dispositivo_registro (nro_cambio 1) y tr_dispositivo_cambio_estado
-- (nro 2 y 3), con el responsable tomado de SESSION_CONTEXT, siguiendo el
-- ciclo válido Registrado -> Recolectado -> Evaluado.
-- No se avanza más allá de Evaluado porque Reacondicionamiento/Reciclaje
-- /Cerrado exigen transferencias y evidencias (RN-08); inventarlas en masa
-- dejaría datos incoherentes con las pruebas de 08, 10 y 11.
-- * Se agregan 10 técnicos y 2 operadores ficticios para repartir la
-- responsabilidad (así la consulta Q1b por responsable tiene sentido).
-- * Los identificadores usan el prefijo "M" (DSP-M..., EV-M..., S-M...) para
-- no chocar con los generadores de códigos de 06 (EV-001, MOV-001...).
-- * Bloque protegido con IF NOT EXISTS: si ya se cargó, no se repite.
IF NOT EXISTS (SELECT 1 FROM solicitud WHERE id_solicitud = 'S-M001')
BEGIN
    BEGIN TRY
        BEGIN TRANSACTION;

        -- Usuarios adicionales (técnicos activos y operadores)
        INSERT INTO usuario (id_usuario, id_organizacion, id_rol, nombres, apellidos, correo_institucional, hash_password)
        SELECT 'U-TECM' + RIGHT('0' + CAST(n AS VARCHAR(2)), 2), 'ORG-CS', 'TEC',
               'Técnico', 'Carga ' + CAST(n AS VARCHAR(2)),
               'tecm' + CAST(n AS VARCHAR(2)) + '@ecoraee.test', 'hash_demo'
        FROM (VALUES (1),(2),(3),(4),(5),(6),(7),(8),(9),(10)) v(n);

        INSERT INTO usuario (id_usuario, id_organizacion, id_rol, nombres, apellidos, correo_institucional, hash_password) VALUES
        ('U-OPEM1', 'ORG-CS', 'OPE', 'Operador', 'Bodega Uno', 'opem1@ecoraee.test', 'hash_demo'),
        ('U-OPEM2', 'ORG-CS', 'OPE', 'Operador', 'Bodega Dos', 'opem2@ecoraee.test', 'hash_demo');

        -- Bodegas de consolidación (ver justificación arriba)
        INSERT INTO centro (id_centro, id_tipo_centro, nombre_centro, capacidad_unidades, capacidad_volumetrica_m3) VALUES
        ('C-BM1', 'TC-BOD', 'Bodega de consolidación 1', 1500, 400.00),
        ('C-BM2', 'TC-BOD', 'Bodega de consolidación 2', 1500, 400.00),
        ('C-BM3', 'TC-BOD', 'Bodega de consolidación 3', 1500, 400.00),
        ('C-BM4', 'TC-BOD', 'Bodega de consolidación 4', 1500, 400.00);

        -- 120 solicitudes (25 por bodega entre las recibidas), 1 lote por solicitud
        ;WITH n AS (
            SELECT TOP (120) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS n
            FROM sys.all_objects
        )
        INSERT INTO solicitud (id_solicitud, id_usuario_generador, id_centro_destino, fecha_solicitud, modalidad)
        SELECT 'S-M' + RIGHT('000' + CAST(n AS VARCHAR(3)), 3),
               CASE WHEN n % 2 = 0 THEN 'U-GEN1' ELSE 'U-GEN2' END,
               'C-BM' + CAST(((n - 1) % 4) + 1 AS VARCHAR(1)),
               DATEADD(DAY, -(120 - n), '20261130'),
               CASE WHEN n % 3 = 0 THEN 'Entrega' ELSE 'Recoleccion' END
        FROM n;

        INSERT INTO lote (id_lote, id_solicitud, codigo_lote, fecha_creacion)
        SELECT 'L-M' + RIGHT(id_solicitud, 3), id_solicitud, 'LOTE-M-' + RIGHT(id_solicitud, 3), fecha_solicitud
        FROM solicitud WHERE id_solicitud LIKE 'S-M%';

        -- 6 000 dispositivos con INSERT ... SELECT. La pareja categoría-marca se
        -- toma de categoria_marca (respeta la FK compuesta). El trigger
        -- tr_dispositivo_registro crea el historial nro_cambio = 1.
        ;WITH n AS (
            SELECT TOP (6000) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS n
            FROM sys.all_objects a CROSS JOIN sys.all_objects b
        ), cm AS (
            SELECT id_categoria, id_marca,
                   ROW_NUMBER() OVER (ORDER BY id_categoria, id_marca) - 1 AS k,
                   COUNT(*) OVER () AS total
            FROM categoria_marca
        )
        INSERT INTO dispositivo (id_dispositivo, id_categoria, id_marca, id_lote, numero_serie, modelo,
                                 codigo_qr, peso_kg, fecha_registro)
        SELECT 'DSP-M' + RIGHT('00000' + CAST(n.n AS VARCHAR(5)), 5),
               cm.id_categoria, cm.id_marca,
               'L-M' + RIGHT('000' + CAST(((n.n - 1) / 50) + 1 AS VARCHAR(3)), 3),
               'SNM-' + RIGHT('000000' + CAST(n.n AS VARCHAR(6)), 6),
               'Modelo M' + CAST(n.n % 40 AS VARCHAR(3)),
               'QR-ECO-M' + RIGHT('00000' + CAST(n.n AS VARCHAR(5)), 5),
               CASE cm.id_categoria WHEN 'CAT-LAP' THEN 2.20 WHEN 'CAT-PC' THEN 8.50
                                    WHEN 'CAT-MON' THEN 4.30 WHEN 'CAT-CEL' THEN 0.20
                                    WHEN 'CAT-IMP' THEN 6.00 ELSE 0.60 END + (n.n % 5) * 0.10,
               DATEADD(DAY, -(120 - (((n.n - 1) / 50) + 1)), '20261130')
        FROM n JOIN cm ON cm.k = (n.n * 7) % cm.total;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH;

    -- Recepción de S-M001..S-M100 con el procedimiento del negocio (RN-06).
    -- Genera historial nro_cambio = 2 (Registrado -> Recolectado).
    DECLARE @s INT = 1, @sol VARCHAR(20), @rec VARCHAR(20), @ope VARCHAR(20), @ubi VARCHAR(30);
    WHILE @s <= 100
    BEGIN
        SET @sol = 'S-M'   + RIGHT('000' + CAST(@s AS VARCHAR(3)), 3);
        SET @rec = 'REC-M' + RIGHT('000' + CAST(@s AS VARCHAR(3)), 3);
        SET @ope = CHOOSE((@s % 3) + 1, 'U-OPE1', 'U-OPEM1', 'U-OPEM2');
        SET @ubi = 'Rack ' + CAST(((@s - 1) / 4) + 1 AS VARCHAR(3));
        EXEC sp_recibir_solicitud @rec, @sol, @ope, @ubi;
        SET @s += 1;
    END;

    -- Evaluación de 4 500 equipos (S-M001..S-M090). Primero la evaluación
    -- (tr_evaluacion_tecnico verifica que sea un técnico activo, RN-02)...
    BEGIN TRY
        BEGIN TRANSACTION;

        ;WITH d AS (
            SELECT id_dispositivo, id_categoria,
                   CAST(SUBSTRING(id_dispositivo, 6, 5) AS INT) AS n
            FROM dispositivo
            WHERE id_dispositivo LIKE 'DSP-M%' AND estado_actual = 'Recolectado'
              AND CAST(SUBSTRING(id_dispositivo, 6, 5) AS INT) <= 4500
        )
        INSERT INTO evaluacion (id_evaluacion, id_dispositivo, id_usuario_tecnico, id_condicion,
                                id_clasificacion, diagnostico, fecha_evaluacion)
        SELECT 'EV-M' + RIGHT('00000' + CAST(n AS VARCHAR(5)), 5),
               id_dispositivo,
               'U-TECM' + RIGHT('0' + CAST((n % 10) + 1 AS VARCHAR(2)), 2),
               CHOOSE((n % 5) + 1, 'CON-FUN', 'CON-FME', 'CON-FMA', 'CON-FMA', 'CON-DES'),
               CHOOSE((n % 5) + 1, 'CL-REU',  'CL-REP',  'CL-REC',  'CL-REC',  'CL-NRE'),
               CHOOSE((n % 5) + 1,
                      'Enciende y pasa todas las pruebas de funcionamiento',
                      'Funciona, pero necesita el cambio de una pieza',
                      'No enciende por una falla en la placa principal',
                      'Presenta daño por humedad y corrosión interna',
                      'Tiene daño físico grave y no es seguro repararlo')
               + ' (carga masiva, ' + id_categoria + ').',
               DATEADD(MINUTE, n, '20261101')
        FROM d;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH;

    -- ...y luego el cambio de estado, un técnico a la vez para que el trigger
    -- registre a cada técnico como responsable (historial nro_cambio = 3).
    DECLARE @t INT = 1, @tec VARCHAR(20);
    WHILE @t <= 10
    BEGIN
        SET @tec = 'U-TECM' + RIGHT('0' + CAST(@t AS VARCHAR(2)), 2);
        EXEC sp_set_session_context 'id_usuario', @tec;
        UPDATE d SET estado_actual = 'Evaluado'
        FROM dispositivo d
        WHERE d.id_dispositivo LIKE 'DSP-M%' AND d.estado_actual = 'Recolectado'
          AND EXISTS (SELECT 1 FROM evaluacion e
                      WHERE e.id_dispositivo = d.id_dispositivo AND e.id_usuario_tecnico = @tec);
        SET @t += 1;
    END;
    EXEC sp_set_session_context 'id_usuario', NULL;
END;
GO

-- Estadísticas al día después de la carga (para que el optimizador vea los 6 000 equipos)
UPDATE STATISTICS dispositivo WITH FULLSCAN;
UPDATE STATISTICS historial   WITH FULLSCAN;
UPDATE STATISTICS evaluacion  WITH FULLSCAN;
GO

-- Resumen de la carga
SELECT (SELECT COUNT(*) FROM dispositivo) AS total_dispositivos,
       (SELECT COUNT(*) FROM historial)   AS total_historial,
       (SELECT COUNT(*) FROM evaluacion)  AS total_evaluaciones,
       (SELECT COUNT(*) FROM dispositivo d
         WHERE NOT EXISTS (SELECT 1 FROM historial h WHERE h.id_dispositivo = d.id_dispositivo)) AS dispositivos_sin_historial;
SELECT estado_actual, COUNT(*) AS cantidad FROM dispositivo GROUP BY estado_actual ORDER BY estado_actual;
SELECT id_centro, capacidad_unidades, ocupacion_guardada, ocupacion_real FROM vw_ocupacion_centro ORDER BY id_centro;
GO

-- Para repetir la medición "antes" si el script se vuelve a correr
DROP INDEX IF EXISTS ix_historial_responsable_estado ON historial;
DROP INDEX IF EXISTS ix_dispositivo_centro_estado    ON dispositivo;
DROP INDEX IF EXISTS ix_dispositivo_estado           ON dispositivo;
DROP INDEX IF EXISTS ix_evaluacion_dispositivo       ON evaluacion;
GO

-- Q1  HISTORIAL DE UN DISPOSITIVO
-- La PK de historial es (id_dispositivo, nro_cambio) y es el índice
-- CLUSTERED: las filas de un mismo dispositivo ya están juntas y ordenadas
-- por nro_cambio. La consulta hace Clustered Index SEEK sin Sort desde el
-- inicio, así que un índice nuevo NO la mejora (se mide para demostrarlo).
-- Por eso se agrega la variante Q1b, que sí necesita índice.
PRINT 'Q1 ANTES (historial de DSP-M01234)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT h.nro_cambio, ISNULL(h.estado_anterior, '(registro)') AS estado_anterior, h.estado_nuevo,
       h.fecha_cambio, u.nombres + ' ' + u.apellidos AS responsable, r.nombre_rol
FROM historial h
JOIN usuario u ON u.id_usuario = h.id_usuario_responsable
JOIN rol r     ON r.id_rol = u.id_rol
WHERE h.id_dispositivo = 'DSP-M01234'
ORDER BY h.nro_cambio;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

-- Q1b  HISTORIAL POR RESPONSABLE (auditoría de un técnico)
-- "¿Qué equipos pasó a Evaluado el técnico U-TECM03 y cuándo?"
-- Sin índice: la columna id_usuario_responsable no es la primera de
-- ningún índice -> Clustered Index SCAN de todo el historial + Sort.
PRINT 'Q1b ANTES (historial por responsable)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT h.id_dispositivo, h.nro_cambio, h.estado_anterior, h.estado_nuevo, h.fecha_cambio
FROM historial h
WHERE h.id_usuario_responsable = 'U-TECM03'
  AND h.estado_nuevo = 'Evaluado'
ORDER BY h.fecha_cambio DESC;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

-- Q2  INVENTARIO POR CENTRO Y ESTADO (misma consulta de 04 b)
-- Sin índice: Clustered Index SCAN de dispositivo (filas anchas: QR,
-- serie, modelo...) para leer solo 3 columnas.
PRINT 'Q2 ANTES (inventario por centro y estado)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT c.nombre_centro, d.estado_actual, COUNT(*) AS cantidad, SUM(d.peso_kg) AS peso_total_kg,
       c.capacidad_unidades
FROM centro c
JOIN dispositivo d ON d.id_centro_actual = c.id_centro
GROUP BY c.nombre_centro, d.estado_actual, c.capacidad_unidades
ORDER BY c.nombre_centro, d.estado_actual;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

-- Q3  DISPOSITIVOS PENDIENTES DE EVALUACIÓN (lógica de vw_pendiente_evaluacion)
-- Sin índice: SCAN de dispositivo para filtrar estado_actual y SCAN de
-- evaluacion (filas anchas por diagnostico VARCHAR(MAX)) para el NOT EXISTS,
-- porque evaluacion.id_dispositivo es FK pero no tiene índice.
PRINT 'Q3 ANTES (pendientes de evaluación)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT d.id_dispositivo, cat.nombre_categoria, d.peso_kg, c.nombre_centro, d.fecha_ingreso_centro
FROM dispositivo d
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN centro c      ON c.id_centro = d.id_centro_actual
WHERE d.estado_actual = 'Recolectado'
  AND NOT EXISTS (SELECT 1 FROM evaluacion e WHERE e.id_dispositivo = d.id_dispositivo)
ORDER BY d.fecha_ingreso_centro, d.id_dispositivo;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

-- CREACIÓN DE ÍNDICES

-- Q1b. Clave (id_usuario_responsable, estado_nuevo, fecha_cambio):
-- id_usuario_responsable va primero: es la igualdad más selectiva
-- (~1/10 de los cambios de estado de un técnico) y además es una FK sin
-- índice (también acelera validar el DELETE/UPDATE de un usuario).
-- estado_nuevo: segunda igualdad del WHERE.
-- fecha_cambio: con las dos igualdades fijas las filas salen ya ordenadas
-- por fecha -> desaparece el Sort del ORDER BY.
-- INCLUDE (estado_anterior): es la única columna del SELECT que falta;
-- id_dispositivo y nro_cambio ya viajan en el índice por ser la clave
-- clustered. Así el índice es "cubriente" y no hay Key Lookup.
CREATE NONCLUSTERED INDEX ix_historial_responsable_estado
    ON historial (id_usuario_responsable, estado_nuevo, fecha_cambio)
    INCLUDE (estado_anterior);
GO

-- Q3 (parte 1). FK evaluacion.id_dispositivo: SQL Server no indexa las FK
-- solas. Con este índice el NOT EXISTS es un SEEK por dispositivo en un
-- índice estrecho, sin leer los diagnósticos.
CREATE NONCLUSTERED INDEX ix_evaluacion_dispositivo
    ON evaluacion (id_dispositivo);
GO

-- Q3 (parte 2). Primero SIN INCLUDE, para ver si basta con la clave estado_actual.
CREATE NONCLUSTERED INDEX ix_dispositivo_estado
    ON dispositivo (estado_actual);
GO

-- MEDICIONES DESPUÉS
PRINT 'Q1 DESPUES (sin índice nuevo aplicable: ya usa la PK)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT h.nro_cambio, ISNULL(h.estado_anterior, '(registro)') AS estado_anterior, h.estado_nuevo,
       h.fecha_cambio, u.nombres + ' ' + u.apellidos AS responsable, r.nombre_rol
FROM historial h
JOIN usuario u ON u.id_usuario = h.id_usuario_responsable
JOIN rol r     ON r.id_rol = u.id_rol
WHERE h.id_dispositivo = 'DSP-M01234'
ORDER BY h.nro_cambio;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

PRINT 'Q1b DESPUES (ix_historial_responsable_estado)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT h.id_dispositivo, h.nro_cambio, h.estado_anterior, h.estado_nuevo, h.fecha_cambio
FROM historial h
WHERE h.id_usuario_responsable = 'U-TECM03'
  AND h.estado_nuevo = 'Evaluado'
ORDER BY h.fecha_cambio DESC;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

PRINT 'Q3 DESPUES 1 (ix_evaluacion_dispositivo + ix_dispositivo_estado SIN INCLUDE)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT d.id_dispositivo, cat.nombre_categoria, d.peso_kg, c.nombre_centro, d.fecha_ingreso_centro
FROM dispositivo d
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN centro c      ON c.id_centro = d.id_centro_actual
WHERE d.estado_actual = 'Recolectado'
  AND NOT EXISTS (SELECT 1 FROM evaluacion e WHERE e.id_dispositivo = d.id_dispositivo)
ORDER BY d.fecha_ingreso_centro, d.id_dispositivo;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

-- Q3 (parte 3). Se recrea con INCLUDE de las columnas que pide la consulta
-- (id_categoria, id_centro_actual, peso_kg, fecha_ingreso_centro) para que
-- el índice sea cubriente y no haga falta un Key Lookup por cada fila.
-- id_dispositivo ya viene en el índice (clave clustered).
CREATE NONCLUSTERED INDEX ix_dispositivo_estado
    ON dispositivo (estado_actual)
    INCLUDE (id_categoria, id_centro_actual, peso_kg, fecha_ingreso_centro)
    WITH (DROP_EXISTING = ON);
GO

PRINT 'Q3 DESPUES 2 (ix_dispositivo_estado CON INCLUDE)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT d.id_dispositivo, cat.nombre_categoria, d.peso_kg, c.nombre_centro, d.fecha_ingreso_centro
FROM dispositivo d
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN centro c      ON c.id_centro = d.id_centro_actual
WHERE d.estado_actual = 'Recolectado'
  AND NOT EXISTS (SELECT 1 FROM evaluacion e WHERE e.id_dispositivo = d.id_dispositivo)
ORDER BY d.fecha_ingreso_centro, d.id_dispositivo;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

-- Q2. Clave (id_centro_actual, estado_actual) INCLUDE (peso_kg):
-- id_centro_actual es la columna del JOIN y la primera del GROUP BY;
-- estado_actual la segunda: el índice entrega las filas ya agrupadas en
-- ese orden (Stream Aggregate en vez de Hash/Sort).
-- peso_kg solo se suma -> va en INCLUDE (no hace falta ordenarlo).
-- Se lee un índice estrecho (3 columnas) en vez de la tabla completa;
-- los equipos sin centro (NULL) se saltan con un SEEK por rango.
-- También sirve a vw_ocupacion_centro y vw_inventario_centro_estado.
CREATE NONCLUSTERED INDEX ix_dispositivo_centro_estado
    ON dispositivo (id_centro_actual, estado_actual)
    INCLUDE (peso_kg);
GO

PRINT 'Q2 DESPUES (ix_dispositivo_centro_estado)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT c.nombre_centro, d.estado_actual, COUNT(*) AS cantidad, SUM(d.peso_kg) AS peso_total_kg,
       c.capacidad_unidades
FROM centro c
JOIN dispositivo d ON d.id_centro_actual = c.id_centro
GROUP BY c.nombre_centro, d.estado_actual, c.capacidad_unidades
ORDER BY c.nombre_centro, d.estado_actual;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

-- Control final: Q3 con TODOS los índices creados (incluido el de Q2), para
-- comprobar que el índice de Q2 no le quita el plan bueno a Q3.
PRINT 'Q3 FINAL (con todos los índices)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT d.id_dispositivo, cat.nombre_categoria, d.peso_kg, c.nombre_centro, d.fecha_ingreso_centro
FROM dispositivo d
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN centro c      ON c.id_centro = d.id_centro_actual
WHERE d.estado_actual = 'Recolectado'
  AND NOT EXISTS (SELECT 1 FROM evaluacion e WHERE e.id_dispositivo = d.id_dispositivo)
ORDER BY d.fecha_ingreso_centro, d.id_dispositivo;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO
-- Ajuste. Con todos los índices, el optimizador elige para Q3 el índice de Q2
-- (id_centro_actual, estado_actual) porque así resuelve el JOIN con centro y el
-- filtro de estado en el mismo SEEK; pero como ese índice no tiene las demás
-- columnas, hace un Key Lookup por cada uno de los 505 equipos (~2 lecturas c/u).
-- El optimizador subestima las filas (estima ~3 por centro) y cree que los
-- lookups son baratos. Solución: ampliar el INCLUDE del índice de Q2 con las
-- columnas que pide Q3 (id_categoria, fecha_ingreso_centro). El índice sigue
-- siendo estrecho (5 columnas cortas) y queda cubriente para las dos consultas.
CREATE NONCLUSTERED INDEX ix_dispositivo_centro_estado
    ON dispositivo (id_centro_actual, estado_actual)
    INCLUDE (peso_kg, id_categoria, fecha_ingreso_centro)
    WITH (DROP_EXISTING = ON);
GO

PRINT 'Q3 FINAL 2 (ix_dispositivo_centro_estado con INCLUDE ampliado)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT d.id_dispositivo, cat.nombre_categoria, d.peso_kg, c.nombre_centro, d.fecha_ingreso_centro
FROM dispositivo d
JOIN categoria cat ON cat.id_categoria = d.id_categoria
JOIN centro c      ON c.id_centro = d.id_centro_actual
WHERE d.estado_actual = 'Recolectado'
  AND NOT EXISTS (SELECT 1 FROM evaluacion e WHERE e.id_dispositivo = d.id_dispositivo)
ORDER BY d.fecha_ingreso_centro, d.id_dispositivo;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

PRINT 'Q2 FINAL (ix_dispositivo_centro_estado con INCLUDE ampliado)';
DBCC FREEPROCCACHE WITH NO_INFOMSGS;
SET STATISTICS IO ON;
SET STATISTICS PROFILE ON;
GO
SELECT c.nombre_centro, d.estado_actual, COUNT(*) AS cantidad, SUM(d.peso_kg) AS peso_total_kg,
       c.capacidad_unidades
FROM centro c
JOIN dispositivo d ON d.id_centro_actual = c.id_centro
GROUP BY c.nombre_centro, d.estado_actual, c.capacidad_unidades
ORDER BY c.nombre_centro, d.estado_actual;
GO
SET STATISTICS PROFILE OFF;
SET STATISTICS IO OFF;
GO

-- RESULTADOS Y CONCLUSIONES (valores medidos en SQL Server 2022 con
-- 6 037 dispositivos y 15 615 filas de historial; ver RESULTADOS_09.md)
-- Lecturas lógicas totales (suma de todas las tablas de la consulta):
-- Q1  historial de un dispositivo .......... 14 -> 14   (sin cambio)
-- Ya usaba Clustered Index SEEK de la PK (id_dispositivo, nro_cambio):
-- 2 lecturas en historial + 6 en usuario + 6 en rol. Las filas salen
-- ordenadas por nro_cambio, sin Sort. Un índice nuevo no aporta nada:
-- la PK clustered ya es el índice ideal (y cubre todas las columnas).
-- Q1b historial por responsable ............ 153 -> 7
-- Clustered Index Scan + Sort  ->  Index Seek (ORDERED BACKWARD), sin Sort.
-- Q2  inventario por centro y estado ....... 175 -> 61 (71 con el INCLUDE ampliado)
-- Clustered Index Scan de dispositivo + Hash Match + Sort
-- ->  Nested Loops + Index Seek en ix_dispositivo_centro_estado +
-- Stream Aggregate, sin Sort (el orden lo da el índice).
-- Q3  pendientes de evaluación ............. 47 140 -> 2 040
-- Antes: Nested Loops Left Anti Semi Join que recorre TODA evaluacion
-- 505 veces (45 955 lecturas) porque la FK no tenía índice.
-- - Solo ix_evaluacion_dispositivo + ix_dispositivo_estado SIN INCLUDE:
-- 2 195. El índice de estado NO se usa (sigue el Clustered Index Scan,
-- 173 lecturas): 505 Key Lookups costarían más que leer la tabla.
-- - Con INCLUDE: Index Seek en ix_dispositivo_estado, 6 lecturas en
-- dispositivo (2 028 en total).
-- - Con todos los índices el optimizador cambió a ix_dispositivo_centro_estado
-- + Key Lookup (1 027 lecturas en dispositivo, 3 049 total); al ampliar el
-- INCLUDE de ese índice queda en 18 lecturas (2 040 total) sin lookups.
-- Las 1 010 lecturas de categoria (505 seeks de 2 páginas sobre un
-- catálogo de 6 filas) son iguales antes y después: categoria ya se busca
-- por su PK y no necesita índice.
-- ix_dispositivo_estado se mantiene: atiende filtros solo por estado (p. ej.
-- conteo de "Cerrado" en 04 d, equipos "Registrado" sin centro) aunque para Q3
-- el optimizador prefiera hoy el índice por centro.
-- Costo: cada índice ocupa espacio y se actualiza en cada INSERT/UPDATE de la
-- tabla; por eso se crearon solo 4 índices, todos para consultas frecuentes.

-- Índices que quedan en la base
SELECT t.name AS tabla, i.name AS indice, i.type_desc
FROM sys.indexes i JOIN sys.tables t ON t.object_id = i.object_id
WHERE i.name LIKE 'ix[_]%'
ORDER BY t.name, i.name;
GO
