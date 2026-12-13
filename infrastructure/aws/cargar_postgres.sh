#!/bin/bash
# Carga la base PostgreSQL de EcoRAEE en Amazon RDS. Se ejecuta DENTRO de una EC2 del cluster (Session Manager o SSM Run Command),
# porque RDS es privada. Los scripts se bajan de s3://<bucket de evidencias>/carga/ (01_esquema.sql, 02_programables.sql, 03_datos.sql, 04_usuarios.sql, 05_esquemas.sql).
# Uso:  sudo bash cargar_postgres.sh <bucket-evidencias> <region> <endpoint-rds>
# Las claves salen de Secrets Manager con el rol de la EC2: no se escriben en ningún archivo del repositorio.
set -euo pipefail
BUCKET="$1"; REGION="$2"; HOST="$3"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
for f in 01_esquema.sql 02_programables.sql 03_datos.sql 04_usuarios.sql 05_esquemas.sql; do
  aws s3 cp "s3://$BUCKET/carga/$f" "$D/$f" --region "$REGION" --only-show-errors
done
secreto() { aws secretsmanager get-secret-value --region "$REGION" --secret-id "$1" --query SecretString --output text | python3 -c "import sys,json;print(json.load(sys.stdin)['$2'])"; }
MASTER_USER=$(secreto ecoraee/rds/master username); MASTER_PASS=$(secreto ecoraee/rds/master password)
# 04_usuarios.sql trae un marcador por usuario: se reemplaza por la clave del secreto correspondiente.
for s in app svc-identidad svc-operacion svc-evidencias svc-analitica; do
  CLAVE=$(secreto "ecoraee/rds/$s" password)
  sed -i "s#PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/$s#$CLAVE#" "$D/04_usuarios.sql"
done
grep -q "PEGAR_AQUI_LA_CLAVE" "$D/04_usuarios.sql" && { echo "Quedó un marcador sin reemplazar en 04_usuarios.sql"; exit 1; }
PSQL="docker run --rm -i --network host -v $D:/sql:ro -e PGPASSWORD=$MASTER_PASS -e PGSSLMODE=require postgres:16-alpine psql -h $HOST -U $MASTER_USER -d ecoraee -v ON_ERROR_STOP=1"
$PSQL -f /sql/01_esquema.sql
$PSQL -f /sql/02_programables.sql
$PSQL -f /sql/03_datos.sql
$PSQL -f /sql/04_usuarios.sql
$PSQL -f /sql/05_esquemas.sql
$PSQL -c "SELECT 'usuarios' AS tabla, count(*) FROM usuario UNION ALL SELECT 'dispositivos', count(*) FROM dispositivo UNION ALL SELECT 'historial', count(*) FROM historial;"
echo "Carga terminada."
