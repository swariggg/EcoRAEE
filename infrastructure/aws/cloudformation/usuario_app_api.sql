CREATE LOGIN app_api WITH PASSWORD = 'PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/app';
GO
USE EcoRaEE_CLOUD;
GO
CREATE USER app_api FOR LOGIN app_api;
GRANT EXECUTE ON SCHEMA::dbo TO app_api;
GRANT SELECT  ON SCHEMA::dbo TO app_api;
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
GO
