# Plantilla CloudFormation (RF-CL-05, CP-12)

`ecoraee.yaml` crea la arquitectura v3 completa de `../EXPLICACION_AWS.md` en una sola pila.
La plantilla no lleva claves ni contraseñas: Secrets Manager las genera dentro de la cuenta.

## Qué crea

| Bloque | Recursos |
|---|---|
| Red | VPC `10.0.0.0/16`, Internet Gateway, 2 subredes públicas (`10.0.1.0/24`, `10.0.2.0/24`), 2 de aplicación (`10.0.11.0/24`, `10.0.12.0/24`), 2 de base de datos (`10.0.21.0/24`, `10.0.22.0/24`), un NAT Gateway en cada zona, tablas de rutas y endpoint de S3 |
| Seguridad | `SG-ALB` (80 y 443 desde internet), `SG-API` (8000 solo desde el ALB), `SG-DB` (1433 solo desde la API); llave KMS `alias/ecoraee` |
| Secretos | `ecoraee/rds/master` (usuario `admin`), `ecoraee/rds/app` (usuario `app_api`) y `ecoraee/jwt/clave` |
| Base de datos | RDS SQL Server Express `db.t3.micro`, 20 GB, sin acceso público, copias 7 días; al borrar la pila deja un snapshot |
| Evidencias | Bucket privado `ecoraee-evidencias-<cuenta>` con versiones, cifrado KMS, solo HTTPS y sin permiso de borrar |
| Cómputo | Launch template (Amazon Linux 2023, IMDSv2, disco cifrado), Auto Scaling mín 1, deseado 2, máx 4, regla CPU 60 %, Load Balancer en las subredes públicas |
| IAM | Rol `ecoraee-ec2-api-role`: Session Manager, agente de CloudWatch, leer y escribir evidencias y leer solo los secretos `ecoraee/rds/app` y `ecoraee/jwt/clave` |
| CloudWatch | Grupo de logs `/ecoraee/api` (30 días), métricas de memoria y disco, alarmas de errores 5xx, instancias no sanas, CPU de RDS y espacio de RDS |
| Costos | Presupuesto mensual con aviso por correo (opcional) |

Cada EC2 nueva instala Python 3.11 y el ODBC Driver 18, clona el repositorio, escribe `backend/.env` con los secretos y arranca la API con systemd. El log de arranque queda en CloudWatch (`<instancia>/arranque`).

## Antes de empezar

1. El repositorio tiene que ser **público** en GitHub (la EC2 lo clona sin credenciales). Si es privado, cambien el parámetro `RepoUrl` por un repositorio público con el mismo código.
2. Región recomendada: `us-east-1`.
3. Cuenta con permisos para crear VPC, EC2, RDS, IAM, KMS, S3, Secrets Manager y CloudWatch.

## 1. Crear la pila (unos 25 minutos)

1. Consola → **CloudFormation** → **Create stack** → **With new resources** → **Upload a template file** → `ecoraee.yaml`.
2. Nombre de la pila: `ecoraee`.
3. Parámetros: los valores por defecto sirven. `BudgetEmail` es opcional (su correo para el aviso del presupuesto).
4. Al final marquen **I acknowledge that AWS CloudFormation might create IAM resources with custom names** y den **Submit**.
5. Esperen `CREATE_COMPLETE`. RDS es lo que más tarda.

Si la creación falla en `Database` con un mensaje de cifrado no soportado, borren la pila y créenla otra vez con `EncryptDatabase = false`.

## 2. Cargar la base de datos

La base está en una subred privada. Se entra por una EC2 con **Session Manager**, sin abrir puertos ni usar llaves.

1. **Secrets Manager** → `ecoraee/rds/master` → **Retrieve secret value**: copien la contraseña de `admin`.
2. **EC2** → una instancia `ecoraee-api` → **Connect** → **Session Manager** → **Connect**.
3. En la terminal:
   ```bash
   sudo -i
   dnf install -y mssql-tools18
   cd /opt/ecoraee/app/database
   export SQLCMDPASSWORD='<contraseña de admin>'
   H=<DbEndpoint de la pestaña Outputs>
   for f in 01_esquema_sin_borrar.sql 02_datos.sql 05_usuarios_demo.sql; do
     /opt/mssql-tools18/bin/sqlcmd -S $H,1433 -U admin -C -b -f 65001 -i $f || break
   done
   ```
4. Usuario de la aplicación: copien la contraseña de `ecoraee/rds/app` y, en la misma terminal:
   ```bash
   cp /opt/ecoraee/app/infrastructure/aws/cloudformation/usuario_app_api.sql ~/u.sql
   nano ~/u.sql      # cambien PEGAR_AQUI_LA_CLAVE_DE_ecoraee/rds/app por la contraseña
   /opt/mssql-tools18/bin/sqlcmd -S $H,1433 -U admin -C -b -i ~/u.sql && rm ~/u.sql
   ```
   El script da `EXECUTE` y `SELECT` en el esquema y solo los `INSERT`, `UPDATE` y `DELETE` que la API usa. Se probó en local: las 20 pruebas de `backend/tests` pasan con `app_api`.
5. No hace falta reiniciar nada: la API abre una conexión nueva en cada consulta.

## 3. Comprobar

- Pestaña **Outputs** → `AppUrl`: abre la pantalla de inicio de sesión. Entren con un usuario demo (por ejemplo `coo1@ecoraee.test`).
- `HealthUrl` responde `{"estado":"ok"...}` cuando la API llega a la base.
- **EC2** → **Target groups** → `ecoraee-api-tg`: las dos instancias en `healthy`.

## 4. Evidencias para el plan de pruebas

| Caso | Qué capturar |
|---|---|
| CP-10 | `AppUrl` abierta y el login funcionando; el target group con instancias sanas; RDS sin acceso público |
| CP-11 | En Session Manager: `aws s3 cp prueba.txt s3://<EvidenceBucketName>/` funciona; `aws s3 rm s3://<EvidenceBucketName>/prueba.txt` y `aws secretsmanager get-secret-value --secret-id ecoraee/rds/master` dan `AccessDenied` |
| CP-12 | La pila en `CREATE_COMPLETE`, la pestaña **Resources**; borrar la pila y crearla otra vez |
| CP-13 | CloudWatch Logs `/ecoraee/api`, la métrica `CPUUtilization` del grupo y una alarma cambiando de estado (por ejemplo, detengan la API de una instancia con `sudo systemctl stop ecoraee-api` y vean `ecoraee-api-ec2-no-sanas`) |

## 5. Costos

Los NAT Gateway y RDS cobran por hora aunque nadie use la app. Al terminar las pruebas del día:
- Bajen el Auto Scaling a mín 0 y deseado 0, o
- borren la pila (RDS deja un snapshot y el bucket de evidencias se conserva; bórrenlos a mano si ya no los necesitan).

## Límites conocidos

- Solo HTTP (puerto 80). HTTPS necesita un dominio y un certificado de ACM.
- RDS en una sola zona (Single-AZ), como dice la arquitectura v3.
- Las evidencias van al bucket S3: la EC2 escribe `EVIDENCE_BUCKET` en `backend/.env` y la API usa el rol IAM (`backend/app/almacen.py`). En local, con `EVIDENCE_BUCKET` vacío, siguen en `backend/uploads`.
