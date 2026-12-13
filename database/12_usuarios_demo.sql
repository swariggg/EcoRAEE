/* =====================================================================
   SOLO PARA DEMOSTRACIÓN LOCAL. NO SE CARGA EN AWS.
   02_DML.sql guarda 'hash_demo' como marcador. Este script pone un hash
   bcrypt real para que el login de la aplicación funcione.
   Protección: en Amazon RDS existe la base del sistema 'rdsadmin'; si el script la encuentra se
   niega a correr (corta lo que sigue con SET NOEXEC ON y devuelve error).
   ===================================================================== */
SET NOCOUNT ON;
GO
IF DB_ID('rdsadmin') IS NOT NULL
BEGIN
    RAISERROR('12_usuarios_demo.sql es solo para demostración local y no se ejecuta en Amazon RDS.', 16, 1);
    SET NOEXEC ON;
END
GO
USE EcoRaEE_CLOUD;
GO
-- Segundo coordinador: sirve para probar la separación de funciones (7.6). Quien autoriza una
-- transferencia no confirma su propia entrega; puede confirmarla otro coordinador (6.2).
IF NOT EXISTS (SELECT 1 FROM usuario WHERE id_usuario = 'U-COO2')
    INSERT INTO usuario (id_usuario, id_organizacion, id_rol, nombres, apellidos, correo_institucional, hash_password)
    VALUES ('U-COO2', 'ORG-CS', 'COO', 'Coordinadora', 'Dos', 'coo2@ecoraee.test', 'hash_demo');

UPDATE usuario
SET hash_password = '$2b$12$WGK7HbIVhVB4mimE7eNJl.8UX9.2Q/1L51ogaGn60K9SREkl/riAu'
WHERE hash_password = 'hash_demo';

SELECT id_usuario, correo_institucional, id_rol, activo FROM usuario ORDER BY id_rol, id_usuario;
GO
SET NOEXEC OFF;
GO
