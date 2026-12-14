# Despliegue en AWS: ECS (EC2 y Fargate) + RDS PostgreSQL

Plantillas: `infrastructure/aws/cloudformation/ecoraee-ecs.yaml` (principal) y `ecoraee-replica.yaml` (destino de la replicación, otra región).
Script de carga de la base: `infrastructure/aws/cargar_postgres.sh`. Región de trabajo: `us-east-1`; réplica: `us-west-2`.
La plantilla anterior (un solo contenedor y SQL Server) se retiró del repositorio; sigue en el historial de Git.

## Orden
1. **Revisar la cuenta** (solo lectura): `aws sts get-caller-identity`, `aws cloudformation list-stacks`, buckets `ecoraee-*`, secretos `ecoraee/*` (un secreto borrado queda 7-30 días "pendiente de eliminación" y bloquea el nombre: `aws secretsmanager delete-secret --force-delete-without-recovery` si hace falta, con permiso de la persona).
2. **Réplica** (us-west-2): `aws cloudformation deploy --region us-west-2 --stack-name ecoraee-replica --template-file infrastructure/aws/cloudformation/ecoraee-replica.yaml`. Salidas: `ReplicaBucketArn`, `ReplicaKmsKeyArn`.
3. **Lista de prefijos de CloudFront**: `aws ec2 describe-managed-prefix-lists --filters Name=prefix-list-name,Values=com.amazonaws.global.cloudfront.origin-facing --query "PrefixLists[0].PrefixListId" --output text`.
4. **Pila principal con 0 tareas** (los repositorios ECR están vacíos): `aws cloudformation deploy --stack-name ecoraee --template-file infrastructure/aws/cloudformation/ecoraee-ecs.yaml --capabilities CAPABILITY_NAMED_IAM --parameter-overrides DesiredTasks=0 CloudFrontPrefixListId=<pl-...> ReplicaBucketArn=<arn> ReplicaKmsKeyArn=<arn>` (`deploy` vuelve a los valores por defecto de los parámetros que no se nombran: repetir siempre todos). Tarda 15-25 min (RDS y CloudFront). La plantilla pesa más de 51 KB: agregar `--s3-bucket <bucket-con-permiso-de-escritura>` al `deploy` (o subirla antes a S3).
5. **Imágenes**: `aws ecr get-login-password | docker login --username AWS --password-stdin <cuenta>.dkr.ecr.us-east-1.amazonaws.com`, `sh docker/construir_imagenes.sh <cuenta>.dkr.ecr.us-east-1.amazonaws.com` (construye y etiqueta) y `docker push` de las cinco (`ecoraee-identidad`, `-operacion`, `-evidencias`, `-analitica`, `-eventos`).
6. **Datos**: desde `backend\` con el entorno virtual, `python ..\database\postgres\exportar_datos.py` genera `database/postgres/03_datos.sql` desde SQL Server local. Subir a `s3://ecoraee-evidencias-<cuenta>/carga/` los cuatro scripts de `database/postgres/` y `cargar_postgres.sh`.
7. **Cargar RDS** (privada): `aws ssm send-command` sobre una EC2 del cluster (etiqueta `Role=ecs`) con `aws s3 cp s3://<bucket>/carga/cargar_postgres.sh . && sudo bash cargar_postgres.sh <bucket> us-east-1 <endpoint-rds>`; leer el resultado con `aws ssm get-command-invocation`.
8. **Frontend**: `aws s3 sync frontend s3://ecoraee-frontend-<cuenta> --delete` y `aws cloudfront create-invalidation --distribution-id <id> --paths "/*"`.
9. **Encender los servicios**: repetir el `deploy` del paso 4 con `DesiredTasks=1`. Los servicios tardan unos minutos en quedar sanos.
10. **Verificar**: `https://<cloudfront>/api/health`, iniciar sesión, y desde `backend\`: `$env:ECORAEE_URL="https://<cloudfront>"; python -m pytest tests/test_integracion.py tests/test_matriz_acceso.py -q`.
11. **Apagar para ahorrar**: `DesiredTasks=0 DesiredCapacity=0 MinSize=0` (RDS, NAT y ALB siguen cobrando ~2 USD/día); borrar la pila al terminar.

## Contraseñas
Las cuentas exportadas traen `hash_demo`. En AWS se calculan los hashes bcrypt fuera de la nube y se actualizan en RDS por SSM (sin pasar las claves por la línea de comandos): el admin con una clave aleatoria larga y las cuentas demo con la clave demo del repositorio.

## Notas de diseño
- Modelo híbrido: identidad, operacion y evidencias corren en ECS sobre EC2 (modo `bridge`, puerto dinámico); analitica y eventos corren en AWS Fargate (modo `awsvpc`, 0,25 vCPU y 512 MB, sin servidores que administrar; sus servicios se llaman `ecoraee-analitica-fg` y `ecoraee-eventos-fg`). Los de EC2 en bridge: el balanceador (reglas por ruta) llega a los contenedores por el SG de ECS en 32768-65535.
- Secretos: un usuario de base por servicio (`ecoraee/rds/svc-*`), inyectados por ECS; la clave JWT es común. Las contraseñas de `04_usuarios.sql` salen de esos secretos al cargar.
- El ALB solo acepta tráfico de CloudFront (lista de prefijos). `/api/*` va por CloudFront para evitar contenido mixto.
- Evidencias: clases de almacenamiento (IA a los 30 días, Glacier IR a los 90) y replicación a otra región. Los objetos de menos de 128 KB no pasan a IA/Glacier (regla de S3).
- No se configuró la página de error de CloudFront (403/404 → error.html): se aplicaría también a las respuestas 403/404 de la API y rompería los mensajes de permiso.

- Fargate: el SG de ECS también deja entrar al puerto 8000 desde el ALB (los target groups de Fargate son de tipo `ip`). La API cierra /docs, /redoc y /openapi.json salvo que se defina DOCS_PUBLICAS=1.

## Los mismos servicios en local con Docker Compose

`docker-compose.microservicios.yml` levanta en tu equipo la misma arquitectura: una puerta nginx (hace de CloudFront y del balanceador: sirve el frontend y reparte `/api/*` por ruta), los 4 servicios de API, cada uno con su Dockerfile y su usuario de base de datos, y PostgreSQL con un esquema por servicio. El servicio de eventos (SNS y SQS) solo corre en AWS.
Pasos: `copy docker\env.microservicios.ejemplo .env.micro` (cambiar las 3 claves; no pisar el `.env` del compose viejo), `python database\postgres\exportar_datos.py` (genera `03_datos.sql` desde SQL Server), `docker compose -f docker-compose.microservicios.yml --env-file .env.micro up --build` y abrir http://localhost:8000.
En AWS no se usa Compose: la plantilla `ecoraee-ecs.yaml` cumple ese papel con una definición de tarea y un servicio ECS por servicio.
