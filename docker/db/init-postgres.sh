#!/bin/sh
# Se ejecuta una sola vez, al crear la base PostgreSQL del compose (docker-entrypoint-initdb.d).
# Orden: esquema, procedimientos y triggers, datos (si existe 03_datos.sql), usuarios por servicio y esquemas por servicio.
set -e
SQL=/database/postgres
psql() { command psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"; }
psql -f "$SQL/01_esquema.sql"
psql -f "$SQL/02_programables.sql"
if [ -f "$SQL/03_datos.sql" ]; then
  psql -f "$SQL/03_datos.sql"
else
  echo "AVISO: no hay database/postgres/03_datos.sql; la base queda vacía. Genérelo con: python database/postgres/exportar_datos.py"
fi
# 04_usuarios.sql trae un marcador de contraseña por usuario: en local todos usan SVC_DB_PASSWORD.
sed "s#PEGAR_AQUI_LA_CLAVE_DE_[A-Za-z0-9/_-]*#$SVC_DB_PASSWORD#" "$SQL/04_usuarios.sql" | psql
[ -f "$SQL/05_esquemas.sql" ] && psql -f "$SQL/05_esquemas.sql"
echo "Base ecoraee lista."
