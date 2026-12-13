SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
USE EcoRaEE_CLOUD;
GO

-- 10_concurrencia.sql  -  Bloqueos y niveles de aislamiento
-- Se ejecuta en UNA sola ventana, de principio a fin (también con sqlcmd).
-- Al final no quedan transacciones abiertas ni datos nuevos: todo lo que
-- se hace dentro de las transacciones termina en ROLLBACK o es solo lectura.
-- Al final del archivo, comentada, está la variante de DOS ventanas.
-- Para no repetir texto, la consulta de bloqueos siempre es la misma:
-- sys.dm_tran_locks de esta sesión (@@SPID) en esta base, agrupada por
-- tipo de recurso, modo, estado y objeto (con COUNT(*) de cuántos hay).
-- - OBJECT          -> el objeto es la tabla (resource_associated_entity_id = object_id)
-- - KEY / PAGE / RID -> resource_associated_entity_id es un hobt_id; se traduce
-- a tabla e índice con sys.partitions y sys.indexes
-- - DATABASE        -> el bloqueo S que toda conexión tiene sobre la base
-- Se excluyen METADATA, Sch-S y las tablas internas del catálogo (object_id < 100,
-- p. ej. sysschobjs): los toma la propia consulta de bloqueos al traducir nombres
-- (no son de la transacción que se estudia).

SET NOCOUNT ON;
SET TRANSACTION ISOLATION LEVEL READ COMMITTED;

-- Dato de contexto: con READ_COMMITTED_SNAPSHOT apagado (valor por defecto),
-- READ COMMITTED usa bloqueos compartidos (S) para leer.
SELECT name AS base, is_read_committed_snapshot_on, snapshot_isolation_state_desc
FROM sys.databases WHERE name = DB_NAME();
GO

-- a) Traslado sin confirmar: BEGIN TRAN + sp_trasladar_dispositivo, sin COMMIT
-- Dispositivo DSP-003 (cargado en 02_DML, estado Evaluado, en un centro).
-- El procedimiento abre su propia transacción; como ya hay una externa,
-- su COMMIT interno solo baja @@TRANCOUNT de 2 a 1: nada queda confirmado
-- y todos los bloqueos siguen tomados hasta el ROLLBACK de afuera.
DECLARE @destino VARCHAR(20) = (
    SELECT CASE id_centro_actual WHEN 'C-SUR' THEN 'C-NOR' ELSE 'C-SUR' END
    FROM dispositivo WHERE id_dispositivo = 'DSP-003'
);

SELECT 'a) ANTES' AS caso, id_dispositivo, estado_actual, id_centro_actual, @destino AS centro_destino
FROM dispositivo WHERE id_dispositivo = 'DSP-003';

SELECT 'a) ANTES' AS caso, COUNT(*) AS movimientos_totales,
       (SELECT COUNT(*) FROM movimiento WHERE id_dispositivo = 'DSP-003') AS movimientos_dsp003
FROM movimiento;

SELECT 'a) ANTES' AS caso, id_centro, ocupacion_guardada, ocupacion_real
FROM vw_ocupacion_centro ORDER BY id_centro;

BEGIN TRANSACTION;          -- transacción externa: NO se confirma

EXEC sp_trasladar_dispositivo
    @id_dispositivo = 'DSP-003',
    @id_centro_destino = @destino,
    @id_responsable = 'U-COO1';

SELECT 'a) SIN COMMIT' AS caso, @@TRANCOUNT AS transacciones_abiertas;

SELECT 'a) SIN COMMIT' AS caso, id_dispositivo, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-003';

-- Bloqueos que deja el traslado pendiente.
SELECT 'a) SIN COMMIT' AS caso,
       l.resource_type, l.request_mode, l.request_status,
       CASE l.resource_type
            WHEN 'DATABASE' THEN DB_NAME(l.resource_database_id)
            WHEN 'OBJECT'   THEN OBJECT_NAME(l.resource_associated_entity_id, l.resource_database_id)
            ELSE OBJECT_NAME(p.object_id, l.resource_database_id) END AS objeto,
       i.name AS indice,
       COUNT(*) AS cantidad
FROM sys.dm_tran_locks l
LEFT JOIN sys.partitions p ON p.hobt_id = l.resource_associated_entity_id
                          AND l.resource_type IN ('KEY', 'PAGE', 'RID', 'HOBT')
LEFT JOIN sys.indexes i ON i.object_id = p.object_id AND i.index_id = p.index_id
WHERE l.request_session_id = @@SPID
  AND l.resource_database_id = DB_ID()
  AND l.resource_type <> 'METADATA'
  AND l.request_mode <> 'Sch-S'      -- estabilidad de esquema que toma esta misma consulta
  AND COALESCE(CASE l.resource_type WHEN 'OBJECT' THEN l.resource_associated_entity_id END,
               p.object_id, 999) >= 100   -- tablas internas del catálogo (sysschobjs...)
GROUP BY l.resource_type, l.request_mode, l.request_status,
         CASE l.resource_type
              WHEN 'DATABASE' THEN DB_NAME(l.resource_database_id)
              WHEN 'OBJECT'   THEN OBJECT_NAME(l.resource_associated_entity_id, l.resource_database_id)
              ELSE OBJECT_NAME(p.object_id, l.resource_database_id) END,
         i.name
ORDER BY objeto, l.resource_type, l.request_mode;

-- Lectura de lo que se ve arriba:
-- - dispositivo: X en la KEY de DSP-003 (la fila cambiada) e IX en la tabla/página.
-- Si ya se corrió 09_optimizacion, también hay X en las claves de los índices que
-- incluyen id_centro_actual (la entrada vieja y la nueva de ix_dispositivo_centro_estado).
-- - centro: X en las KEY de los dos centros (ocupación -1 y +1).
-- - movimiento: RangeS-U en cada clave recorrida por el MAX()+1 (más el final del
-- rango) por el UPDLOCK, HOLDLOCK, y RangeX-X en la clave del movimiento
-- insertado: nadie puede insertar otro 'MOV-...' en ese rango hasta que esta
-- transacción termine.
-- - alerta: IX en la tabla, porque el trigger tr_centro_alerta ejecutó su INSERT
-- (sin filas: el centro destino no cruzó el 90 %).
-- Mientras esto siga abierto, otra sesión en READ COMMITTED que lea DSP-003, los
-- centros o movimiento queda esperando (request_status = WAIT en su sesión).

ROLLBACK TRANSACTION;       -- se deshace todo el traslado y se liberan los bloqueos

SELECT 'a) ROLLBACK' AS caso, @@TRANCOUNT AS transacciones_abiertas,
       (SELECT COUNT(*) FROM sys.dm_tran_locks
        WHERE request_session_id = @@SPID AND resource_database_id = DB_ID()
          AND resource_type NOT IN ('DATABASE', 'METADATA') AND request_mode <> 'Sch-S') AS bloqueos_que_quedan;

SELECT 'a) DESPUES' AS caso, id_dispositivo, estado_actual, id_centro_actual
FROM dispositivo WHERE id_dispositivo = 'DSP-003';

SELECT 'a) DESPUES' AS caso, COUNT(*) AS movimientos_totales,
       (SELECT COUNT(*) FROM movimiento WHERE id_dispositivo = 'DSP-003') AS movimientos_dsp003
FROM movimiento;

SELECT 'a) DESPUES' AS caso, id_centro, ocupacion_guardada, ocupacion_real
FROM vw_ocupacion_centro ORDER BY id_centro;
GO

-- b) La misma lectura del inventario en dos niveles de aislamiento
-- Lectura: inventario del centro donde está DSP-003 (vw_inventario).
-- Se mira qué bloqueos siguen tomados DESPUÉS de leer y ANTES del COMMIT.

-- b.1) READ COMMITTED (nivel por defecto de SQL Server)
SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
BEGIN TRANSACTION;

SELECT 'b.1) READ COMMITTED' AS caso, nombre_centro, id_dispositivo, nombre_categoria, peso_kg, estado_actual
FROM vw_inventario
WHERE nombre_centro = (SELECT c.nombre_centro FROM centro c JOIN dispositivo d ON d.id_centro_actual = c.id_centro
                       WHERE d.id_dispositivo = 'DSP-003')
ORDER BY id_dispositivo;

SELECT 'b.1) READ COMMITTED' AS caso,
       CASE transaction_isolation_level WHEN 1 THEN 'READ UNCOMMITTED' WHEN 2 THEN 'READ COMMITTED'
            WHEN 3 THEN 'REPEATABLE READ' WHEN 4 THEN 'SERIALIZABLE' WHEN 5 THEN 'SNAPSHOT' END AS nivel_sesion
FROM sys.dm_exec_sessions WHERE session_id = @@SPID;

SELECT 'b.1) READ COMMITTED' AS caso,
       l.resource_type, l.request_mode, l.request_status,
       CASE l.resource_type
            WHEN 'DATABASE' THEN DB_NAME(l.resource_database_id)
            WHEN 'OBJECT'   THEN OBJECT_NAME(l.resource_associated_entity_id, l.resource_database_id)
            ELSE OBJECT_NAME(p.object_id, l.resource_database_id) END AS objeto,
       i.name AS indice,
       COUNT(*) AS cantidad
FROM sys.dm_tran_locks l
LEFT JOIN sys.partitions p ON p.hobt_id = l.resource_associated_entity_id
                          AND l.resource_type IN ('KEY', 'PAGE', 'RID', 'HOBT')
LEFT JOIN sys.indexes i ON i.object_id = p.object_id AND i.index_id = p.index_id
WHERE l.request_session_id = @@SPID
  AND l.resource_database_id = DB_ID()
  AND l.resource_type <> 'METADATA'
  AND l.request_mode <> 'Sch-S'      -- estabilidad de esquema que toma esta misma consulta
  AND COALESCE(CASE l.resource_type WHEN 'OBJECT' THEN l.resource_associated_entity_id END,
               p.object_id, 999) >= 100   -- tablas internas del catálogo (sysschobjs...)
GROUP BY l.resource_type, l.request_mode, l.request_status,
         CASE l.resource_type
              WHEN 'DATABASE' THEN DB_NAME(l.resource_database_id)
              WHEN 'OBJECT'   THEN OBJECT_NAME(l.resource_associated_entity_id, l.resource_database_id)
              ELSE OBJECT_NAME(p.object_id, l.resource_database_id) END,
         i.name
ORDER BY objeto, l.resource_type, l.request_mode;
-- Esperado: solo el S de DATABASE. En READ COMMITTED el bloqueo S de cada fila se
-- suelta apenas se leyó; si otra sesión cambia una fila después, una segunda lectura
-- en esta misma transacción vería otro valor (lectura NO repetible).

COMMIT TRANSACTION;
GO

-- b.2) REPEATABLE READ: la misma consulta
SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;
BEGIN TRANSACTION;

SELECT 'b.2) REPEATABLE READ' AS caso, nombre_centro, id_dispositivo, nombre_categoria, peso_kg, estado_actual
FROM vw_inventario
WHERE nombre_centro = (SELECT c.nombre_centro FROM centro c JOIN dispositivo d ON d.id_centro_actual = c.id_centro
                       WHERE d.id_dispositivo = 'DSP-003')
ORDER BY id_dispositivo;

SELECT 'b.2) REPEATABLE READ' AS caso,
       CASE transaction_isolation_level WHEN 1 THEN 'READ UNCOMMITTED' WHEN 2 THEN 'READ COMMITTED'
            WHEN 3 THEN 'REPEATABLE READ' WHEN 4 THEN 'SERIALIZABLE' WHEN 5 THEN 'SNAPSHOT' END AS nivel_sesion
FROM sys.dm_exec_sessions WHERE session_id = @@SPID;

SELECT 'b.2) REPEATABLE READ' AS caso,
       l.resource_type, l.request_mode, l.request_status,
       CASE l.resource_type
            WHEN 'DATABASE' THEN DB_NAME(l.resource_database_id)
            WHEN 'OBJECT'   THEN OBJECT_NAME(l.resource_associated_entity_id, l.resource_database_id)
            ELSE OBJECT_NAME(p.object_id, l.resource_database_id) END AS objeto,
       i.name AS indice,
       COUNT(*) AS cantidad
FROM sys.dm_tran_locks l
LEFT JOIN sys.partitions p ON p.hobt_id = l.resource_associated_entity_id
                          AND l.resource_type IN ('KEY', 'PAGE', 'RID', 'HOBT')
LEFT JOIN sys.indexes i ON i.object_id = p.object_id AND i.index_id = p.index_id
WHERE l.request_session_id = @@SPID
  AND l.resource_database_id = DB_ID()
  AND l.resource_type <> 'METADATA'
  AND l.request_mode <> 'Sch-S'      -- estabilidad de esquema que toma esta misma consulta
  AND COALESCE(CASE l.resource_type WHEN 'OBJECT' THEN l.resource_associated_entity_id END,
               p.object_id, 999) >= 100   -- tablas internas del catálogo (sysschobjs...)
GROUP BY l.resource_type, l.request_mode, l.request_status,
         CASE l.resource_type
              WHEN 'DATABASE' THEN DB_NAME(l.resource_database_id)
              WHEN 'OBJECT'   THEN OBJECT_NAME(l.resource_associated_entity_id, l.resource_database_id)
              ELSE OBJECT_NAME(p.object_id, l.resource_database_id) END,
         i.name
ORDER BY objeto, l.resource_type, l.request_mode;
-- Esperado: además del S de DATABASE, S en las KEY de cada fila leída (dispositivo,
-- centro, categoria) e IS en sus páginas y tablas. La cantidad depende del plan:
-- sin índice por id_centro_actual (solo 01..08) se recorre todo el PK de dispositivo
-- y quedan S en TODAS sus filas (37), no solo en las del centro consultado; con el
-- índice ix_dispositivo_centro_estado de 09_optimizacion se busca por el índice y
-- quedan S solo en las 5 claves del centro en ese índice (más la clave PK de
-- DSP-003, que lee la subconsulta del WHERE). Se mantienen hasta el COMMIT:
-- nadie puede modificar esas filas mientras tanto (la lectura es repetible).
-- No hay bloqueos de RANGO, así que otra sesión SÍ podría insertar un equipo nuevo
-- en ese centro: una segunda lectura podría ver una fila "fantasma". Eso solo lo
-- evita SERIALIZABLE (o HOLDLOCK), que agrega bloqueos RangeS-S.

COMMIT TRANSACTION;
GO

SET TRANSACTION ISOLATION LEVEL READ COMMITTED;   -- se deja la sesión en el nivel por defecto
GO

-- c) ¿Qué nivel usar en las transferencias y qué problema evita?
-- Usamos READ COMMITTED (el nivel por defecto) en toda la sesión y subimos el
-- aislamiento SOLO donde hace falta, con hints dentro de los procedimientos:
-- - READ COMMITTED evita la LECTURA SUCIA: un coordinador nunca ve un traslado o
-- una asignación que otro todavía no confirmó (y que podría terminar en
-- ROLLBACK, como en el caso a).
-- - WITH (UPDLOCK) al leer el dispositivo (sp_trasladar_dispositivo,
-- sp_asignar_destino, sp_evaluar_dispositivo): toma un bloqueo U sobre esa fila
-- y lo mantiene hasta el fin de la transacción. Para esa fila equivale a
-- REPEATABLE READ: evita la LECTURA NO REPETIBLE y la actualización perdida
-- (dos coordinadores leen el mismo centro/estado, los dos deciden y uno pisa al
-- otro; con UPDLOCK el segundo espera a que el primero termine).
-- - WITH (UPDLOCK, HOLDLOCK) en el MAX()+1 de movimiento/evaluacion: HOLDLOCK es
-- SERIALIZABLE para esa tabla, toma bloqueos de RANGO (RangeS-U, visibles en el
-- caso a) y evita el FANTASMA: otra sesión no puede insertar 'MOV-011' entre que
-- leímos el MAX y que insertamos, así que dos traslados simultáneos nunca
-- calculan el mismo código (no hay error de clave duplicada).
-- No usamos SERIALIZABLE (ni REPEATABLE READ) para toda la transacción porque
-- dejaría bloqueos S/rango sobre todo lo que se lee (inventario, centros,
-- catálogos) hasta el COMMIT: más esperas y más riesgo de deadlock entre
-- coordinadores, sin ganar nada, porque las filas críticas ya están protegidas
-- por los hints. Problemas que evitamos: lectura sucia (por el nivel), lectura
-- no repetible (UPDLOCK) y fantasma en la numeración (UPDLOCK, HOLDLOCK).

-- Comprobación final: sin transacciones abiertas, sin bloqueos de filas y sin datos nuevos.
SELECT 'FIN' AS caso, @@TRANCOUNT AS transacciones_abiertas,
       (SELECT COUNT(*) FROM sys.dm_tran_locks
        WHERE request_session_id = @@SPID AND resource_database_id = DB_ID()
          AND resource_type NOT IN ('DATABASE', 'METADATA') AND request_mode <> 'Sch-S') AS bloqueos_que_quedan;
-- (en otra sentencia: mientras una consulta lee una tabla tiene un IS momentáneo sobre ella)
SELECT 'FIN' AS caso,
       (SELECT id_centro_actual FROM dispositivo WHERE id_dispositivo = 'DSP-003') AS centro_dsp003,
       (SELECT COUNT(*) FROM movimiento WHERE id_dispositivo = 'DSP-003') AS movimientos_dsp003,
       (SELECT COUNT(*) FROM movimiento) AS movimientos_totales;
GO

-- VARIANTE EN DOS VENTANAS (opcional; abrir dos consultas en SSMS)
-- ---- VENTANA 1
-- USE EcoRaEE_CLOUD;
-- BEGIN TRANSACTION;
-- EXEC sp_trasladar_dispositivo @id_dispositivo = 'DSP-003',
-- @id_centro_destino = 'C-SUR', @id_responsable = 'U-COO1';
-- SELECT @@SPID AS sesion_1, @@TRANCOUNT AS abiertas;   -- 1: no se confirma
-- -- (no ejecutar nada más todavía)
-- ---- VENTANA 2 (READ COMMITTED)
-- USE EcoRaEE_CLOUD;
-- SELECT id_dispositivo, id_centro_actual FROM dispositivo
-- WHERE id_dispositivo = 'DSP-003';                     -- se queda esperando
-- ---- VENTANA 1 (mientras la 2 espera)
-- SELECT request_session_id, resource_type, request_mode, request_status,
-- resource_description
-- FROM sys.dm_tran_locks
-- WHERE resource_database_id = DB_ID() AND resource_type = 'KEY'
-- ORDER BY request_session_id;
-- -- sesión 1: X GRANT en la KEY de DSP-003 / sesión 2: S WAIT en la misma KEY
-- SELECT session_id, blocking_session_id, wait_type, wait_time
-- FROM sys.dm_exec_requests WHERE blocking_session_id <> 0;   -- LCK_M_S
-- ROLLBACK TRANSACTION;                                -- la ventana 2 se libera
-- ---- VENTANA 2
-- -- La consulta termina y muestra el centro ORIGINAL (no hubo lectura sucia).
-- -- Con SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED (o WITH (NOLOCK)) no
-- -- habría esperado y habría mostrado 'C-SUR': una lectura sucia de un traslado
-- -- que después se deshizo.
