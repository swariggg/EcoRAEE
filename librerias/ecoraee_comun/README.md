# ecoraee-comun

Librería interna con lo que comparten los servicios de la API: configuración (`config`), conexión a SQL Server (`db`),
sesión y roles (`seguridad`), manejo de errores (`errores`), clientes de AWS (`aws`) y almacenamiento de evidencias (`almacen`).

Instalación en desarrollo (desde la raíz del repositorio): `pip install -e "librerias/ecoraee_comun[aws]"`.
Se ejecuta desde la carpeta `backend/` (ahí busca `.env`, `uploads/` y `../frontend`).
