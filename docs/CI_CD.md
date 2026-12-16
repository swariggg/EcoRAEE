# CI/CD con GitHub Actions (RF-CL-07)

Cada `git push` a `main` dispara el flujo `.github/workflows/desplegar.yml`:

1. **Pruebas.** GitHub levanta un SQL Server 2022 de prueba, carga `01_DDL`, `02_DML` y `12_usuarios_demo`, y corre `pytest` (API, matriz de acceso, contratos, caché, S3/SNS/SQS simulados con moto) y las pruebas de Node (`evidencias`, `eventos`). **Si una prueba falla, no se despliega nada.**
2. **Qué cambió.** Compara el push con el anterior y elige los servicios a publicar:
   - `backend/app/`, `librerias/` o el `Dockerfile` raíz → identidad, operacion y analitica (comparten la librería).
   - `servicios/<nombre>/` → ese servicio.
   - `frontend/` → el frontend.
   - Si se lanza a mano (Actions → CI/CD EcoRAEE → Run workflow), publica todo.
3. **Despliegue de cada servicio (en paralelo).** Construye la imagen, la sube a ECR con dos etiquetas (`latest` y el commit), pide a ECS un despliegue nuevo y espera a que quede estable. ECS no apaga la tarea vieja hasta que la nueva está sana (circuit breaker con rollback).
4. **Frontend.** `aws s3 sync` al bucket `ecoraee-frontend-<cuenta>` e invalidación de CloudFront.

Los cambios solo de documentación (`docs/`, `evidence/`, `*.md`, `*.drawio`) no disparan el flujo.

## Seguridad: sin claves en GitHub

GitHub no guarda claves de AWS. Usa **OIDC**: en cada ejecución GitHub firma un token, y AWS lo cambia por credenciales temporales (1 hora) del rol `ecoraee-github-despliegue`, que se crea con `infrastructure/aws/cloudformation/ecoraee-github.yaml`.

- El rol solo lo puede asumir la rama `main` del repositorio. GitHub firma el token con el nombre y el id del dueño y del repositorio (`repo:swariggg@209639458/EcoRAEE@1443711116:ref:refs/heads/main`), así que ni un repositorio con el mismo nombre creado después podría usarlo. AWS compara ese texto letra por letra.
- Su política `EcoRAEE-CICD-Despliegue` (administrada por el cliente) solo permite subir imágenes a los repositorios `ecoraee-*` de ECR, reiniciar servicios del clúster `ecoraee`, escribir en el bucket del frontend, leer las salidas de la pila `ecoraee` e invalidar CloudFront. No puede tocar RDS, IAM, la VPC ni los secretos.

## Puesta en marcha (una sola vez)

1. Consola de AWS (us-east-1) → CloudFormation → Create stack → With new resources → Upload a template file → `infrastructure/aws/cloudformation/ecoraee-github.yaml`. Nombre de la pila: `ecoraee-github`. Dejar los parámetros por defecto. Marcar "I acknowledge that AWS CloudFormation might create IAM resources with custom names" → Submit.
2. Cuando quede en `CREATE_COMPLETE`: pestaña **Outputs** → copiar `RolArn`.
3. GitHub → repositorio → Settings → Secrets and variables → Actions → pestaña **Variables** → New repository variable: nombre `AWS_ROLE_ARN`, valor el ARN copiado.
4. Hacer push a `main` y seguirlo en la pestaña **Actions**.

## Despliegue manual (sigue disponible)

`infrastructure/aws/actualizar.ps1 -Servicio <nombre>` hace lo mismo desde la PC, con Docker Desktop y la sesión de AWS iniciada.
