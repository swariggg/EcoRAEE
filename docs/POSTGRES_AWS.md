# PostgreSQL en AWS, SQL Server en local

La base se usa con **dos motores y un solo código**: en tu equipo corre SQL Server (como en los scripts de la entrega) y en AWS corre
PostgreSQL en Amazon RDS. La API, los 4 servicios y el servicio de evidencias en Node eligen el motor con la variable `DB_ENGINE`.
La base sigue siendo una sola y compartida (cada servicio entra con su propio usuario); no se separa en varias.

| | Local | AWS |
|---|---|---|
| Motor | SQL Server 2022 | PostgreSQL 16 (Amazon RDS) |
| `DB_ENGINE` | `sqlserver` (por defecto) | `postgres` |
| Esquema y reglas | `database/01_DDL.sql` … `12_usuarios_demo.sql` (la entrega, no se tocan) | `database/postgres/01_esquema.sql`, `02_programables.sql`, `03_datos.sql`, `04_usuarios.sql` |
| Driver | pyodbc + ODBC Driver 18 | psycopg (Python) y pg (Node) |

## Qué cambia entre un motor y otro

Las 33 tablas, llaves, CHECK, 8 triggers (reglas de negocio), 10 procedimientos y 6 vistas son los mismos; solo cambia la sintaxis.

| SQL Server | PostgreSQL |
|---|---|
| `BIT` / `DATETIME2` / `VARCHAR(MAX)` / `IDENTITY` | `BOOLEAN` / `TIMESTAMP` / `TEXT` / `GENERATED … AS IDENTITY` |
| `THROW 50xxx` en triggers y procedimientos | `regla(50xxx, mensaje)`: la API sigue respondiendo 409 con el mismo código |
| tablas `inserted` y `deleted` | tablas de transición (`REFERENCING NEW/OLD TABLE`) |
| `SESSION_CONTEXT` (responsable del cambio) | `set_config('app.id_usuario', …, true)`, solo dentro de la transacción |
| `EXEC sp_x ?, ?` | `CALL sp_x(…)`; los procedimientos son `SECURITY DEFINER`, así el usuario de la API solo necesita `EXECUTE` |
| `OUTER APPLY` / `TOP` / `FORMAT` / `+` entre textos | consultas reescritas con `ROW_NUMBER`, `FETCH NEXT`, `SUBSTRING(CAST(…))` y `CONCAT`, que funcionan igual en los dos motores |
| `ISNULL`, `LEN`, `LIKE` sin distinguir mayúsculas, `col = 1` en columnas BIT | `COALESCE`, `LENGTH`, `ILIKE`, `col = TRUE` (lo traduce `ecoraee_comun.db`) |

Las rutas de error de PostgreSQL se traducen a las mismas respuestas (409 reglas y duplicados, 400 llaves foráneas, 503 sin conexión).

## Cargar la base en AWS con la línea de comandos

Todo con `aws` y `psql`; no hace falta la consola salvo para ver el estado.

**1. En tu equipo: exportar los datos de SQL Server** (desde `backend\`, con el entorno virtual activo y el `.env` apuntando a tu base):

```
python ..\database\postgres\exportar_datos.py
```

Escribe `database\postgres\03_datos.sql` y muestra cuántas filas salió de cada tabla. Para cargar solo los datos de demostración, hazlo desde
una base limpia (`01_DDL`, `02_DML` y `12_usuarios_demo`); si usas la base donde corriste las pruebas también viajan los centros de prueba.

**2. Crear la instancia RDS PostgreSQL** (usa la subred y el grupo de seguridad de la base que ya tenías: solo debe aceptar el puerto 5432 desde el grupo de la API):

```
aws rds create-db-instance --db-instance-identifier ecoraee-pg --engine postgres --engine-version 16 ^
  --db-instance-class db.t3.micro --allocated-storage 20 --db-name ecoraee ^
  --master-username postgres --manage-master-user-password ^
  --db-subnet-group-name <grupo-de-subredes> --vpc-security-group-ids <sg-de-la-base> ^
  --no-publicly-accessible --backup-retention-period 1 --storage-encrypted
aws rds wait db-instance-available --db-instance-identifier ecoraee-pg
aws rds describe-db-instances --db-instance-identifier ecoraee-pg --query "DBInstances[0].[Endpoint.Address,MasterUserSecret.SecretArn]"
```

`--manage-master-user-password` guarda la contraseña del administrador en Secrets Manager. La cuenta gratuita limita los respaldos a 1 día.

**3. Subir los archivos y cargarlos desde una EC2** (la base no es pública; se entra por Session Manager como la vez anterior):

```
aws s3 cp database\postgres s3://<bucket-de-evidencias>/carga/ --recursive --exclude "*.py" --exclude "*.md"
```

En la EC2 (Session Manager):

```
sudo dnf install -y postgresql15     # cliente psql de Amazon Linux 2023; sirve para un servidor PostgreSQL 16
aws s3 cp s3://<bucket-de-evidencias>/carga/ . --recursive
export PGPASSWORD=$(aws secretsmanager get-secret-value --secret-id <SecretArn> --query SecretString --output text | python3 -c "import sys,json;print(json.load(sys.stdin)['password'])")
export PGSSLMODE=require
psql -h <endpoint> -U postgres -d ecoraee -v ON_ERROR_STOP=1 -f 01_esquema.sql
psql -h <endpoint> -U postgres -d ecoraee -v ON_ERROR_STOP=1 -f 02_programables.sql
psql -h <endpoint> -U postgres -d ecoraee -v ON_ERROR_STOP=1 -f 03_datos.sql
```

Antes del paso `04_usuarios.sql` cambia cada `PEGAR_AQUI_...` por la clave de su secreto (`ecoraee/rds/app`, `ecoraee/rds/svc-*`) y ejecútalo igual.
`03_datos.sql` apaga los triggers durante la carga (el historial y la auditoría ya vienen en los datos) y los vuelve a encender al final.

**4. Verificar**: compara con lo que imprimió el exportador.

```
psql -h <endpoint> -U postgres -d ecoraee -c "SELECT (SELECT COUNT(*) FROM dispositivo) AS dispositivos, (SELECT COUNT(*) FROM historial) AS historial, (SELECT COUNT(*) FROM auditoria) AS auditoria"
```

**5. Apuntar la API** (variables del `.env` en la EC2 o de la definición de la tarea en ECS):

```
DB_ENGINE=postgres
DB_SERVER=<endpoint>
DB_NAME=ecoraee
DB_USER=app_api          # o svc_identidad, svc_operacion, svc_evidencias, svc_analitica en cada servicio
DB_PASSWORD=<clave del secreto>
DB_SSLMODE=require
```

## Cómo se probó

La misma batería (`python -m pytest`, 275 pruebas) pasa en los dos motores; la de integración y la matriz de acceso también pasan por el gateway con
los 4 servicios, cada uno con su usuario de base (`svc_*`) y evidencias en Node, en SQL Server y en PostgreSQL 16. Para repetirlo contra PostgreSQL local:

```
docker run -d --name pg -e POSTGRES_PASSWORD=clave -e POSTGRES_DB=ecoraee -p 5432:5432 postgres:16
psql -h localhost -U postgres -d ecoraee -f database/postgres/01_esquema.sql   (y 02_programables, 03_datos)
set DB_ENGINE=postgres & set DB_USER=postgres & set DB_PASSWORD=clave & python -m pytest
```

## Lo que no cambia ni se traduce

- Los scripts de la entrega de la base (`01_DDL` … `12_usuarios_demo`, incluidos `09_optimizacion`, `10_concurrencia` y `11_respaldo`) siguen siendo de SQL Server. En PostgreSQL los índices de `09` están en `02_programables.sql`, y el respaldo es el automático de RDS.
- En PostgreSQL los textos únicos distinguen mayúsculas (en SQL Server no); la API compara correos con `LOWER` y las búsquedas usan `ILIKE`, así que no se nota en la aplicación.
- La plantilla CloudFormation `ecoraee.yaml` todavía crea RDS con `sqlserver-ex`. Con este camino la base se crea con la CLI; pasar la plantilla a `postgres` va junto con la plantilla de ECS.
