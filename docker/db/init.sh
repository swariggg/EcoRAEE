#!/bin/bash
# Prepara la base EcoRaEE_CLOUD la primera vez que se levanta el contenedor de SQL Server.
# Si la base ya existe no hace nada, así los datos no se pierden al reiniciar.
set -euo pipefail
SQL="/opt/mssql-tools18/bin/sqlcmd -S db -U sa -P $MSSQL_SA_PASSWORD -C -I -f 65001 -b"

echo "Esperando a SQL Server..."
for i in $(seq 1 60); do
  $SQL -Q "SELECT 1" >/dev/null 2>&1 && break
  sleep 2
done

if [ "$($SQL -h -1 -W -Q "SET NOCOUNT ON; SELECT CASE WHEN DB_ID('EcoRaEE_CLOUD') IS NULL THEN 0 ELSE 1 END")" = "1" ]; then
  echo "La base EcoRaEE_CLOUD ya existe: no se vuelve a cargar."
  exit 0
fi

for f in 01_DDL.sql 02_DML.sql 12_usuarios_demo.sql; do
  echo "Ejecutando $f"
  $SQL -i "/database/$f" >/dev/null
done

# Usuario de la aplicación con permisos mínimos (el mismo script que se usa en AWS).
echo "Creando el usuario app_api"
sed "s/PEGAR_AQUI_LA_CLAVE_DE_ecoraee\/rds\/app/${APP_DB_PASSWORD}/" /aws/usuario_app_api.sql > /tmp/app_api.sql
$SQL -i /tmp/app_api.sql >/dev/null
echo "Base lista."
