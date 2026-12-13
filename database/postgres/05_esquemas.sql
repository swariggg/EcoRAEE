-- Un esquema por microservicio dentro de la MISMA base (paso previo a una base por servicio).
-- Ejecutar con el usuario administrador después de 01 a 04. Se puede repetir: lo ya movido se salta.
--
-- Qué se conserva (PDF RF-BD-02, RF-BD-07, RNF-04, RN-06): las claves foráneas valen entre esquemas, las transacciones siguen
-- siendo de una sola base (ACID) y ningún dato se copia. Los permisos de 04_usuarios.sql viajan con cada tabla.
-- Qué se gana: cada servicio es dueño de su esquema; se ve en la base qué tablas escribe cada uno.
-- El código no cambia: la base busca las tablas en todos los esquemas (search_path) y las consultas siguen sin prefijo.
-- En public quedan lo transversal: auditoria, las vistas, las funciones de los triggers y los procedimientos.

CREATE SCHEMA IF NOT EXISTS identidad;
CREATE SCHEMA IF NOT EXISTS operacion;
CREATE SCHEMA IF NOT EXISTS evidencias;
CREATE SCHEMA IF NOT EXISTS analitica;
COMMENT ON SCHEMA identidad  IS 'Servicio identidad: usuarios, organizaciones, centros, destinos y catálogos';
COMMENT ON SCHEMA operacion  IS 'Servicio operacion: ciclo de vida del dispositivo (solicitud a tratamiento)';
COMMENT ON SCHEMA evidencias IS 'Servicio evidencias: archivos de respaldo de cada operación';
COMMENT ON SCHEMA analitica  IS 'Servicio analitica: red, flujo máximo, indicadores y alertas';

DO $$
DECLARE
    destino CONSTANT jsonb := '{
      "identidad":  ["organizacion","rol","usuario","tipo_centro","centro","categoria","marca","categoria_marca","condicion",
                     "clasificacion","tipo_destino","compatibilidad_destino","destino"],
      "operacion":  ["estado_dispositivo","solicitud","lote","dispositivo","recoleccion","recepcion","evaluacion","historial",
                     "movimiento","transferencia","tratamiento"],
      "evidencias": ["evidencia"],
      "analitica":  ["nodo","escenario","arista","resultado","resultado_arista","indicador","alerta"]}';
    esquema text;
    tabla text;
BEGIN
    FOR esquema, tabla IN SELECT e.key, jsonb_array_elements_text(e.value) FROM jsonb_each(destino) e LOOP
        IF to_regclass(format('public.%I', tabla)) IS NOT NULL THEN
            EXECUTE format('ALTER TABLE public.%I SET SCHEMA %I', tabla, esquema);
        END IF;
    END LOOP;
END $$;

-- Toda conexión nueva (API, servicios, administrador) encuentra las tablas sin prefijo.
DO $$ BEGIN
    EXECUTE format('ALTER DATABASE %I SET search_path = public, identidad, operacion, evidencias, analitica', current_database());
END $$;
SET search_path = public, identidad, operacion, evidencias, analitica;

-- Los procedimientos y funciones de triggers fijaban search_path = public: se les da la misma lista.
DO $$
DECLARE f record;
BEGIN
    FOR f IN SELECT p.oid::regprocedure AS firma, p.prokind FROM pg_proc p
             WHERE p.pronamespace = 'public'::regnamespace AND p.proconfig IS NOT NULL LOOP
        EXECUTE format('ALTER %s %s SET search_path = public, identidad, operacion, evidencias, analitica',
                       CASE f.prokind WHEN 'p' THEN 'PROCEDURE' ELSE 'FUNCTION' END, f.firma);
    END LOOP;
END $$;

-- Ver los esquemas: los servicios leen datos de referencia de los demás (como antes); escribir sigue siendo solo en lo propio.
GRANT USAGE ON SCHEMA identidad, operacion, evidencias, analitica
    TO app_api, svc_identidad, svc_operacion, svc_evidencias, svc_analitica;

SELECT table_schema AS esquema, count(*) AS tablas FROM information_schema.tables
WHERE table_schema IN ('public', 'identidad', 'operacion', 'evidencias', 'analitica') AND table_type = 'BASE TABLE'
GROUP BY table_schema ORDER BY table_schema;
