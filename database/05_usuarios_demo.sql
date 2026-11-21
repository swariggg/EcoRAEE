/* =====================================================================
   EcoRAEE Cloud - Contraseñas de los usuarios de prueba (segundo avance)
   Ejecutar después de 02_datos.sql.
   02_datos.sql guarda 'hash_demo' como marcador. Este script pone un hash
   bcrypt real para que el login de la aplicación funcione.
   Contraseña de TODOS los usuarios de prueba: EcoRaee2026!
   (solo para el entorno local; no es una credencial real)
   ===================================================================== */
SET NOCOUNT ON;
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
