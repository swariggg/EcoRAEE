/* =====================================================================
   Un usuario de SQL Server por servicio, con el mínimo permiso para su trabajo.
   Reemplaza a app_api cuando la API corre separada en 4 servicios (variable SERVICIO).

   Regla de datos: cada tabla tiene un solo servicio dueño, el único que la puede escribir.
   Todos pueden leer datos de referencia de los demás (un solo RDS), pero nadie puede leer la
   contraseña (hash) de los usuarios salvo identidad. Los procedimientos almacenados escriben
   las tablas del ciclo de vida por encadenamiento de propietarios: el servicio solo necesita EXECUTE.

   Antes de ejecutar: cambie cada PEGAR_AQUI_... por la contraseña de su secreto en Secrets Manager.
   ===================================================================== */
CREATE LOGIN svc_identidad   WITH PASSWORD = 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/svc-identidad';
CREATE LOGIN svc_operacion   WITH PASSWORD = 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/svc-operacion';
CREATE LOGIN svc_evidencias  WITH PASSWORD = 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/svc-evidencias';
CREATE LOGIN svc_analitica   WITH PASSWORD = 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/svc-analitica';
GO
USE EcoRaEE_CLOUD;
GO
CREATE USER svc_identidad  FOR LOGIN svc_identidad;
CREATE USER svc_operacion  FOR LOGIN svc_operacion;
CREATE USER svc_evidencias FOR LOGIN svc_evidencias;
CREATE USER svc_analitica  FOR LOGIN svc_analitica;

-- Lectura: datos de referencia de los demás contextos (centros, catálogos, equipos...).
GRANT SELECT ON SCHEMA::dbo TO svc_identidad, svc_operacion, svc_evidencias, svc_analitica;
-- ...pero solo identidad lee las contraseñas (la usa para iniciar sesión).
DENY SELECT ON usuario(hash_password) TO svc_operacion, svc_evidencias, svc_analitica;

-- identidad: sesión, usuarios, centros, destinos y catálogos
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

-- operacion: solicitudes, lotes, equipos y los procesos del ciclo de vida
GRANT INSERT ON auditoria TO svc_operacion;
GRANT INSERT, UPDATE ON solicitud TO svc_operacion;
GRANT INSERT, DELETE ON lote TO svc_operacion;
GRANT INSERT, UPDATE ON dispositivo TO svc_operacion;
GRANT UPDATE ON evaluacion TO svc_operacion;
GRANT INSERT, UPDATE, DELETE ON recoleccion TO svc_operacion;
GRANT EXECUTE ON OBJECT::sp_recibir_solicitud TO svc_operacion;
GRANT EXECUTE ON OBJECT::sp_registrar_evaluacion TO svc_operacion;
GRANT EXECUTE ON OBJECT::sp_mover_dispositivo TO svc_operacion;
GRANT EXECUTE ON OBJECT::sp_cerrar_movimiento TO svc_operacion;
GRANT EXECUTE ON OBJECT::sp_asignar_destino TO svc_operacion;
GRANT EXECUTE ON OBJECT::sp_confirmar_transferencia TO svc_operacion;
GRANT EXECUTE ON OBJECT::sp_registrar_tratamiento TO svc_operacion;
GRANT EXECUTE ON OBJECT::sp_cerrar_trazabilidad TO svc_operacion;

-- evidencias: solo agrega evidencias (nunca modifica ni borra)
GRANT INSERT ON evidencia TO svc_evidencias;

-- analitica: alertas, escenarios de la red y sus resultados, indicadores
GRANT UPDATE ON alerta TO svc_analitica;
GRANT INSERT, UPDATE, DELETE ON escenario TO svc_analitica;
GRANT INSERT, UPDATE, DELETE ON arista TO svc_analitica;
GRANT DELETE ON resultado TO svc_analitica;
GRANT DELETE ON resultado_arista TO svc_analitica;
GRANT EXECUTE ON OBJECT::sp_guardar_resultado_flujo TO svc_analitica;
GRANT EXECUTE ON OBJECT::sp_calcular_indicadores TO svc_analitica;
GO
