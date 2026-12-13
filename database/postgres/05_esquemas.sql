-- Un esquema por servicio dentro de la MISMA base PostgreSQL (paso 1 de docs/SEPARAR_BASE_DE_DATOS.md).
-- Ejecutar con el usuario administrador, conectado a la base ecoraee, DESPUÉS de 01, 02, 03 y 04. Se puede repetir sin problema.
-- Qué hace: (1) crea 4 esquemas, (2) mueve cada tabla al esquema de su servicio dueño, (3) da a cada servicio permiso de uso
-- sobre los esquemas y fija su search_path (su esquema primero) para que las consultas sigan escribiendo "dispositivo" sin prefijo,
-- (4) actualiza el search_path de los procedimientos, funciones de triggers y vistas.
-- Las claves foráneas, los índices, los triggers y los permisos por tabla se mueven con la tabla: la integridad referencial y las
-- transacciones atómicas siguen igual, porque sigue siendo una sola base. Los permisos de escritura de 04_usuarios.sql no cambian.

CREATE SCHEMA IF NOT EXISTS identidad;
CREATE SCHEMA IF NOT EXISTS operacion;
CREATE SCHEMA IF NOT EXISTS evidencias;
CREATE SCHEMA IF NOT EXISTS analitica;

DO $$
DECLARE
    m  TEXT[];
    mapa TEXT[][] := ARRAY[
        ['identidad','usuario'], ['identidad','rol'], ['identidad','organizacion'], ['identidad','centro'],
        ['identidad','tipo_centro'], ['identidad','destino'], ['identidad','tipo_destino'], ['identidad','compatibilidad_destino'],
        ['identidad','categoria'], ['identidad','marca'], ['identidad','categoria_marca'], ['identidad','condicion'],
        ['identidad','clasificacion'],
        ['operacion','solicitud'], ['operacion','lote'], ['operacion','dispositivo'], ['operacion','recoleccion'],
        ['operacion','recepcion'], ['operacion','evaluacion'], ['operacion','historial'], ['operacion','movimiento'],
        ['operacion','transferencia'], ['operacion','tratamiento'], ['operacion','estado_dispositivo'], ['operacion','auditoria'],
        ['evidencias','evidencia'],
        ['analitica','nodo'], ['analitica','escenario'], ['analitica','arista'], ['analitica','resultado'],
        ['analitica','resultado_arista'], ['analitica','indicador'], ['analitica','alerta']
    ];
    i INT;
BEGIN
    FOR i IN 1 .. array_length(mapa, 1) LOOP
        IF EXISTS (SELECT 1 FROM pg_tables WHERE schemaname = 'public' AND tablename = mapa[i][2]) THEN
            EXECUTE format('ALTER TABLE public.%I SET SCHEMA %I', mapa[i][2], mapa[i][1]);
        END IF;
    END LOOP;
END $$;

-- Procedimientos, funciones de triggers y funciones auxiliares: buscan sus tablas en los 4 esquemas.
DO $$
DECLARE r RECORD;
BEGIN
    FOR r IN
        SELECT p.oid, p.proname, pg_get_function_identity_arguments(p.oid) AS args
        FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
          AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e')
    LOOP
        EXECUTE format('ALTER ROUTINE public.%I(%s) SET search_path = public, identidad, operacion, evidencias, analitica', r.proname, r.args);
    END LOOP;
END $$;

-- Valor por defecto de la base (administrador y quien no tenga uno propio).
DO $$ BEGIN
    EXECUTE format('ALTER DATABASE %I SET search_path = public, identidad, operacion, evidencias, analitica', current_database());
END $$;

-- Cada servicio: USAGE en todos los esquemas (lee datos de referencia de los demás, solo lectura salvo lo que dio 04_usuarios.sql)
-- y su propio esquema primero en el search_path.
DO $$
DECLARE s TEXT; r TEXT;
BEGIN
    FOREACH s IN ARRAY ARRAY['identidad','operacion','evidencias','analitica'] LOOP
        r := 'svc_' || s;
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('GRANT USAGE ON SCHEMA identidad, operacion, evidencias, analitica TO %I', r);
            EXECUTE format('ALTER ROLE %I SET search_path = %I, public, identidad, operacion, evidencias, analitica', r, s);
        END IF;
    END LOOP;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_api') THEN
        GRANT USAGE ON SCHEMA identidad, operacion, evidencias, analitica TO app_api;
        ALTER ROLE app_api SET search_path = public, identidad, operacion, evidencias, analitica;
    END IF;
END $$;

-- Comprobación: tablas por esquema.
SELECT schemaname AS esquema, count(*) AS tablas FROM pg_tables
WHERE schemaname IN ('public','identidad','operacion','evidencias','analitica') GROUP BY 1 ORDER BY 1;
