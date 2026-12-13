-- Usuarios de la aplicación en PostgreSQL (Amazon RDS). Equivale a usuario_app_api.sql y usuarios_servicios.sql de SQL Server.
-- Ejecutar con el usuario administrador (postgres), ya conectado a la base ecoraee, después de 01_esquema.sql y 02_programables.sql.
-- Antes: cambie cada PEGAR_AQUI_... por la contraseña de su secreto en Secrets Manager.
--
-- Mínimo privilegio, como en SQL Server: la API solo puede leer y escribir lo que necesita, y los procedimientos y triggers
-- (SECURITY DEFINER) escriben el historial y la auditoría con los permisos de su dueño. Por eso los usuarios solo reciben EXECUTE.

-- En PostgreSQL todos pueden ejecutar procedimientos por defecto: se quita para dar solo los que corresponden.
REVOKE EXECUTE ON ALL PROCEDURES IN SCHEMA public FROM PUBLIC;

-- ---------------------------------------------------------------- app_api: la API en un solo proceso (local o una sola imagen)
CREATE ROLE app_api LOGIN PASSWORD 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/app';
GRANT USAGE ON SCHEMA public TO app_api;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO app_api;
GRANT EXECUTE ON ALL PROCEDURES IN SCHEMA public TO app_api;
GRANT INSERT ON solicitud TO app_api;
GRANT INSERT ON lote TO app_api;
GRANT INSERT ON dispositivo TO app_api;
GRANT INSERT ON evidencia TO app_api;
GRANT INSERT ON auditoria TO app_api;
GRANT INSERT ON usuario TO app_api;
GRANT INSERT ON recoleccion TO app_api;
GRANT INSERT, UPDATE, DELETE ON centro TO app_api;
GRANT INSERT, UPDATE, DELETE ON destino TO app_api;
GRANT INSERT, UPDATE, DELETE ON escenario TO app_api;
GRANT INSERT, UPDATE, DELETE ON arista TO app_api;
GRANT INSERT, DELETE ON categoria_marca TO app_api;
GRANT INSERT, UPDATE, DELETE ON categoria TO app_api;
GRANT INSERT, UPDATE, DELETE ON marca TO app_api;
GRANT INSERT, UPDATE, DELETE ON condicion TO app_api;
GRANT INSERT, UPDATE, DELETE ON tipo_centro TO app_api;
GRANT INSERT, UPDATE, DELETE ON organizacion TO app_api;
GRANT UPDATE ON solicitud TO app_api;
GRANT UPDATE ON dispositivo TO app_api;
GRANT UPDATE ON evaluacion TO app_api;
GRANT UPDATE ON usuario TO app_api;
GRANT UPDATE ON alerta TO app_api;
GRANT UPDATE, DELETE ON recoleccion TO app_api;
GRANT DELETE ON lote TO app_api;
GRANT DELETE ON resultado TO app_api;
GRANT DELETE ON resultado_arista TO app_api;

-- ---------------------------------------------------------------- un usuario por servicio (cada tabla tiene un solo servicio dueño)
CREATE ROLE svc_identidad  LOGIN PASSWORD 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/svc-identidad';
CREATE ROLE svc_operacion  LOGIN PASSWORD 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/svc-operacion';
CREATE ROLE svc_evidencias LOGIN PASSWORD 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/svc-evidencias';
CREATE ROLE svc_analitica  LOGIN PASSWORD 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/svc-analitica';
GRANT USAGE ON SCHEMA public TO svc_identidad, svc_operacion, svc_evidencias, svc_analitica;

-- Lectura de los datos de referencia de los demás contextos...
GRANT SELECT ON ALL TABLES IN SCHEMA public TO svc_identidad;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO svc_operacion, svc_evidencias, svc_analitica;
-- ...pero solo identidad lee las contraseñas (hash): los demás reciben todas las columnas de usuario menos hash_password.
REVOKE SELECT ON usuario FROM svc_operacion, svc_evidencias, svc_analitica;
GRANT SELECT (id_usuario, id_organizacion, id_rol, nombres, apellidos, correo_institucional, activo)
    ON usuario TO svc_operacion, svc_evidencias, svc_analitica;

GRANT INSERT ON auditoria TO svc_identidad;
GRANT INSERT, UPDATE ON usuario TO svc_identidad;
GRANT INSERT, UPDATE, DELETE ON centro TO svc_identidad;
GRANT INSERT, UPDATE, DELETE ON destino TO svc_identidad;
GRANT INSERT, UPDATE, DELETE ON categoria TO svc_identidad;
GRANT INSERT, UPDATE, DELETE ON marca TO svc_identidad;
GRANT INSERT, UPDATE, DELETE ON condicion TO svc_identidad;
GRANT INSERT, UPDATE, DELETE ON tipo_centro TO svc_identidad;
GRANT INSERT, UPDATE, DELETE ON organizacion TO svc_identidad;
GRANT INSERT, DELETE ON categoria_marca TO svc_identidad;
GRANT INSERT ON auditoria TO svc_operacion;
GRANT INSERT, UPDATE ON solicitud TO svc_operacion;
GRANT INSERT, DELETE ON lote TO svc_operacion;
GRANT INSERT, UPDATE ON dispositivo TO svc_operacion;
GRANT UPDATE ON evaluacion TO svc_operacion;
GRANT INSERT, UPDATE, DELETE ON recoleccion TO svc_operacion;
GRANT EXECUTE ON PROCEDURE sp_recibir_solicitud TO svc_operacion;
GRANT EXECUTE ON PROCEDURE sp_registrar_evaluacion TO svc_operacion;
GRANT EXECUTE ON PROCEDURE sp_mover_dispositivo TO svc_operacion;
GRANT EXECUTE ON PROCEDURE sp_cerrar_movimiento TO svc_operacion;
GRANT EXECUTE ON PROCEDURE sp_asignar_destino TO svc_operacion;
GRANT EXECUTE ON PROCEDURE sp_confirmar_transferencia TO svc_operacion;
GRANT EXECUTE ON PROCEDURE sp_registrar_tratamiento TO svc_operacion;
GRANT EXECUTE ON PROCEDURE sp_cerrar_trazabilidad TO svc_operacion;
GRANT INSERT ON evidencia TO svc_evidencias;
GRANT UPDATE ON alerta TO svc_analitica;
GRANT INSERT, UPDATE, DELETE ON escenario TO svc_analitica;
GRANT INSERT, UPDATE, DELETE ON arista TO svc_analitica;
GRANT DELETE ON resultado TO svc_analitica;
GRANT DELETE ON resultado_arista TO svc_analitica;
GRANT EXECUTE ON PROCEDURE sp_guardar_resultado_flujo TO svc_analitica;
GRANT EXECUTE ON PROCEDURE sp_calcular_indicadores TO svc_analitica;
