# Plantilla CloudFormation (RF-CL-05, CP-12)

`ecoraee.yaml` crea la arquitectura v3 completa de `../EXPLICACION_AWS.md` en una sola pila.
La plantilla no lleva claves ni contraseñas: Secrets Manager las genera dentro de la cuenta.

## Qué crea

| Bloque | Recursos |
|---|---|
| Red | VPC `10.0.0.0/16`, Internet Gateway, 4 subredes: 2 públicas (`10.0.1.0/24`, `10.0.2.0/24`) y 2 privadas (`10.0.11.0/24`, `10.0.12.0/24`), cada una con su tabla de rutas; un solo NAT Gateway (en la pública A) y endpoint de S3 |
| Seguridad | `SG-ALB` (80 y 443 desde internet), `SG-API` (8000 solo desde el ALB), `SG-DB` (1433 solo desde la API); llave KMS `alias/ecoraee` |
| Secretos | `ecoraee/rds/master` (usuario `admin`), `ecoraee/rds/app` (usuario `app_api`) y `ecoraee/jwt/clave` |
| Base de datos | RDS SQL Server Express `db.t3.micro` en la subred privada A (su subnet group usa las 2 privadas), 20 GB, sin acceso público, copias automáticas de 1 día (lo máximo del plan gratuito; parámetro `BackupRetentionDays`); al borrar la pila deja un snapshot |
| Frontend | Bucket privado `ecoraee-frontend-<cuenta>` y CloudFront delante (HTTPS). CloudFront manda la página desde S3 y todo lo que empieza con `/api/*` al Load Balancer, así que la app y la API salen de la misma dirección y no hace falta CORS |
| Evidencias | Bucket privado `ecoraee-evidencias-<cuenta>` con versiones, cifrado KMS, solo HTTPS y sin permiso de borrar |
| Cómputo | Launch template (Amazon Linux 2023, IMDSv2, disco cifrado), Auto Scaling mín 1, deseado 2, máx 4, regla CPU 60 %, Load Balancer en las subredes públicas |
| IAM: rol de la EC2 | `ecoraee-ec2-api-role` con 2 políticas administradas por AWS (`AmazonSSMManagedInstanceCore`, `CloudWatchAgentServerPolicy`) y 3 políticas propias (customer managed): `EcoRAEE-API-Evidence-RW`, `EcoRAEE-API-SecretRead` y `EcoRAEE-API-Avisos-Publish` |
| IAM: grupos del equipo | `EcoRAEE-Admin`, `EcoRAEE-Frontend` y `EcoRAEE-Backend` (ver la sección 2). Los usuarios se crean a mano en la consola |
| Aviso SNS | Tema `ecoraee-avisos`: manda un correo cuando un coordinador cierra la trazabilidad de un dispositivo (`backend/app/avisos.py`) |
| CloudWatch | Grupo de logs `/ecoraee/api` (30 días), métricas de memoria y disco, alarmas de errores 5xx, instancias no sanas, CPU de RDS y espacio de RDS |
| Costos | Presupuesto mensual con aviso por correo (opcional) |

Cada EC2 nueva instala Docker, clona el repositorio, construye la imagen con el `Dockerfile` de la raíz, escribe los secretos en `/opt/ecoraee/ecoraee.env` (fuera de la imagen) y arranca la API como el contenedor `ecoraee-api`. Los logs quedan en CloudWatch: el de la API en `<instancia>/api` y el de arranque en `<instancia>/arranque`.

## Antes de empezar

1. El repositorio tiene que ser **público** en GitHub (la EC2 lo clona sin credenciales). Si es privado, cambien el parámetro `RepoUrl` por un repositorio público con el mismo código.
2. Región recomendada: `us-east-1`.
3. Cuenta con permisos para crear VPC, EC2, RDS, IAM, KMS, S3, Secrets Manager y CloudWatch.

## 1. Crear la pila (unos 25 minutos)

1. Consola → **CloudFormation** → **Create stack** → **With new resources** → **Upload a template file** → `ecoraee.yaml`.
2. Nombre de la pila: `ecoraee`.
3. Parámetros: los valores por defecto sirven. `AvisosEmail` (correo del aviso SNS) y `BudgetEmail` (aviso del presupuesto) son opcionales.
4. Al final marquen **I acknowledge that AWS CloudFormation might create IAM resources with custom names** y den **Submit**.
5. Si pusieron `AvisosEmail`, llega un correo de AWS Notifications: den clic en **Confirm subscription**.
6. Esperen `CREATE_COMPLETE`. RDS y CloudFront son lo que más tarda.

Si la creación falla:
1. Borren la pila (**Delete**) y esperen `DELETE_COMPLETE`.
2. En **S3**, si quedó el bucket `ecoraee-evidencias-<cuenta>` (la pila lo conserva a propósito), bórrenlo: está vacío.
3. Corrijan y creen la pila otra vez.

Errores conocidos: si falla `Database` con un mensaje de cifrado no soportado, usen `EncryptDatabase = false`. Si dice *backup retention period exceeds the maximum available to free tier customers*, dejen `BackupRetentionDays = 1`.

## 2. Usuarios y grupos IAM (Parte 5)

La pila ya creó los grupos con sus políticas. Falta crear un usuario por integrante y meterlo en su grupo.

| Usuario | Grupo | Políticas de AWS | Política propia | Qué puede hacer |
|---|---|---|---|---|
| `ariana.remache` | `EcoRAEE-Admin` | `AdministratorAccess` | (ninguna) | Administrar la cuenta, la pila y los usuarios |
| `elianna.suasnavas` | `EcoRAEE-Frontend` | `CloudFrontReadOnlyAccess`, `IAMUserChangePassword` | `EcoRAEE-Frontend-Deploy` | Subir y reemplazar archivos solo en el bucket del frontend y refrescar la caché de CloudFront |
| `martin.calahorrano` | `EcoRAEE-Backend` | `AmazonEC2ReadOnlyAccess`, `AmazonRDSReadOnlyAccess`, `CloudWatchReadOnlyAccess`, `IAMUserChangePassword` | `EcoRAEE-Backend-Operacion` | Entrar por Session Manager solo a las EC2 del proyecto, leer los secretos de la base para cargar los scripts, cambiar el tamaño del Auto Scaling y leer evidencias |

Si prefieren otro reparto entre Elianna y Martín, solo cambien el grupo.

Para cada usuario:
1. **IAM** → **Users** → **Create user** → nombre de la tabla.
2. Marquen **Provide user access to the AWS Management Console** → **I want to create an IAM user** → contraseña autogenerada y **Users must create a new password at next sign-in**.
3. **Add user to group** → su grupo → **Create user**. Guarden la URL de inicio de sesión que aparece y pásensela a cada uno por un medio privado.
4. Cada integrante, al entrar: menú de su nombre → **Security credentials** → **Assign MFA device** (por ejemplo con Google Authenticator).

No creen **access keys** para nadie: todo se hace desde la consola y las EC2 usan su rol. En el código no hay ninguna clave.

**Cómo arranca la API en cada EC2.** Al crearse, la EC2 clona el repositorio, construye la imagen con el `Dockerfile` de la raíz (la misma que se usa en local con Docker) y la ejecuta como el contenedor `ecoraee-api`, con los secretos leídos de Secrets Manager. El primer arranque tarda unos 4 o 5 minutos. Para revisar una instancia por Session Manager: `sudo docker ps` y `sudo docker logs ecoraee-api`; el log también está en CloudWatch, grupo `/ecoraee/api`.

## 3. Cargar la base de datos

La base está en una subred privada. Se entra por una EC2 con **Session Manager**, sin abrir puertos ni usar llaves.

1. **Secrets Manager** → `ecoraee/rds/master` → **Retrieve secret value**: copien la contraseña de `admin`.
2. **EC2** → una instancia `ecoraee-api` → **Connect** → **Session Manager** → **Connect**.
3. En la terminal:
   ```bash
   sudo -i
   ACCEPT_EULA=Y dnf install -y mssql-tools18
   cd /opt/ecoraee/app/database
   export SQLCMDPASSWORD='<contraseña de admin>'
   H=<DbEndpoint de la pestaña Outputs>
   for f in 01_DDL.sql 02_DML.sql 12_usuarios_demo.sql; do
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

## 4. Subir el frontend al bucket (Parte 1)

Lo hace quien está en `EcoRAEE-Frontend` (o Ariana).

1. **S3** → bucket `ecoraee-frontend-<cuenta>` (está en Outputs como `FrontendBucketName`) → **Upload**.
2. Arrastren **el contenido** de la carpeta `frontend/` (`index.html`, `login.html` y las carpetas `assets`, `css`, `js`), no la carpeta misma → **Upload**.
3. **CloudFront** → la distribución (`DistributionId`) → **Invalidations** → **Create invalidation** → `/*`. Así CloudFront deja de mostrar la versión vieja. Repitan esto cada vez que cambien el frontend.

No hay que cambiar nada en el código: con CloudFront la app llama a `/api/...` en la misma dirección (`frontend/js/api.js` usa `API_BASE = ""`).

## 5. Comprobar

- Pestaña **Outputs** → `AppUrl` (la dirección `https://...cloudfront.net`): abre la pantalla de inicio de sesión. Entren con un usuario demo (por ejemplo `coo1@ecoraee.test`).
- `HealthUrl` responde `{"estado":"ok"...}` cuando la API llega a la base.
- **EC2** → **Target groups** → `ecoraee-api-tg`: las dos instancias en `healthy`.

## 6. Evidencias para el plan de pruebas

| Caso | Qué capturar |
|---|---|
| CP-10 | `AppUrl` abierta y el login funcionando; el target group con instancias sanas; RDS sin acceso público |
| CP-11 | En Session Manager: `aws s3 cp prueba.txt s3://<EvidenceBucketName>/` funciona; `aws s3 rm s3://<EvidenceBucketName>/prueba.txt` y `aws secretsmanager get-secret-value --secret-id ecoraee/rds/master` dan `AccessDenied` |
| CP-12 | La pila en `CREATE_COMPLETE`, la pestaña **Resources**; borrar la pila y crearla otra vez |
| Parte 4 (SNS) | Con `coo1` cierren la trazabilidad de un dispositivo listo para cerrar y muestren el correo que llega |
| Parte 5 (IAM) | Los 3 usuarios en sus grupos; entrar con el usuario de Frontend y ver que puede subir al bucket del frontend pero que **EC2 → Terminate** o **S3 → bucket de evidencias → Delete** dan error de permisos |
| CP-13 | CloudWatch Logs `/ecoraee/api`, la métrica `CPUUtilization` del grupo y una alarma cambiando de estado (por ejemplo, detengan la API de una instancia con `sudo docker stop ecoraee-api` y vean `ecoraee-api-ec2-no-sanas`) |

## 7. Costos

El NAT Gateway y RDS cobran por hora aunque nadie use la app. Al terminar las pruebas del día:
- Bajen el Auto Scaling a mín 0 y deseado 0, o
- borren la pila (RDS deja un snapshot y el bucket de evidencias se conserva; bórrenlos a mano si ya no los necesitan). Antes de borrarla, vacíen el bucket del frontend (**S3** → bucket → **Empty**), porque CloudFormation no borra un bucket con archivos.

CloudFront no cobra por hora: con el tráfico de la clase entra en la capa gratuita.

## Límites conocidos

- El usuario entra por HTTPS a CloudFront. Entre CloudFront y el Load Balancer el tráfico va por HTTP (puerto 80), porque HTTPS en el ALB necesita un dominio propio y un certificado de ACM. La dirección directa del ALB (`AlbUrl`) también abre la app, solo para pruebas.
- RDS en una sola zona (Single-AZ), como dice la arquitectura v3.
- Las evidencias van al bucket S3: la EC2 escribe `EVIDENCE_BUCKET` en `backend/.env` y la API usa el rol IAM (`backend/app/almacen.py`). En local, con `EVIDENCE_BUCKET` vacío, siguen en `backend/uploads`.
