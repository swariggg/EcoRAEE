# ecoraee-comun

Versionado semántico: un cambio que rompe a los servicios sube la versión mayor; uno compatible, la menor.
Cada imagen de servicio instala una versión exacta, así que un servicio solo adopta un cambio cuando se reconstruye.

## 1.1.0
- Dos motores de base de datos con el mismo código: `DB_ENGINE=sqlserver` (local, pyodbc) o `DB_ENGINE=postgres` (AWS, psycopg). Nuevas variables `DB_ENGINE`, `DB_PORT`, `DB_SSLMODE`.
- `pyodbc` ya no es dependencia obligatoria: se instala con el extra `[sqlserver]`; PostgreSQL con `[postgres]`.
- `errores` traduce también los errores de PostgreSQL a las mismas respuestas (409, 400, 503).

## 1.0.0
- Primera versión: `config`, `db`, `seguridad`, `errores`, `aws` y `almacen`, antes dentro de `backend/app`.
