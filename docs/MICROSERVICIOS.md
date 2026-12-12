# Microservicios en EcoRAEE

## Qué hay y cómo se reparte

| Servicio | Responsabilidad | Prefijos de la API | Escribe en |
|---|---|---|---|
| identidad | Sesión, usuarios, centros, destinos, catálogos | `/api/auth` `/api/usuarios` `/api/centros` `/api/destinos` `/api/catalogos` `/api/health` | usuario, rol, centro, destino, catálogos |
| operacion | Solicitudes, equipos, evaluaciones, movimientos, transferencias, tratamientos | `/api/solicitudes` `/api/dispositivos` `/api/evaluaciones` `/api/movimientos` `/api/transferencias` `/api/tratamientos` | tablas del ciclo de vida (vía procedimientos) |
| evidencias | Subida y descarga de evidencias (S3 o disco) | `/api/evidencias` | evidencia |
| analitica | Panel, alertas, indicadores, auditoría, red de flujo | `/api/panel` `/api/alertas` `/api/indicadores` `/api/auditoria` `/api/red` | escenarios y resultados |
| eventos (Node.js) | Consume la cola SQS y avisa por SNS | no expone API (solo `/salud` en 8080) | nada en la base |

La definición vive en `backend/app/servicios.py`. La variable `SERVICIO` decide qué routers carga cada proceso; sin ella (`todos`) la app corre como un solo proceso, igual que antes.

## Propiedades de microservicios

- **Cada uno con su trabajo.** Un router pertenece a un solo servicio. `tests/test_servicios.py` lo verifica.
- **Sin dependencias de código entre servicios.** Ningún router importa a otro; lo compartido vive en módulos neutros (`equipos.py`, `seguridad.py`). Lo verifica un test AST.
- **Caja negra.** Cada servicio solo se conoce por su contrato: rutas HTTP bajo sus prefijos y el evento `v1` (ver `servicios/eventos/README.md`).
- **Políglota.** `eventos` está en Node.js 22 y se comunica con el resto solo por mensajes (SNS → SQS).
- **Descentralizado en permisos.** Cada servicio tiene su login de SQL (`usuarios_servicios.sql`): lectura compartida, escritura solo en sus tablas, `EXECUTE` solo de sus procedimientos y `DENY SELECT` sobre `usuario.hash_password` salvo identidad.

## Local

```
cd backend
python levantar_servicios.py        # 4 servicios (8101..8104) + gateway en :8000
ECORAEE_URL=http://localhost:8000 python -m pytest tests/test_integracion.py
```
`gateway.py` enruta `/api/*` por prefijo (`servicio_de`) y sirve el frontend. Con `SVC_<NOMBRE>_USER/_PASSWORD` cada servicio entra con su login.

## Imágenes

Un solo `Dockerfile` con `ARG SERVICIO` produce una imagen distinta por servicio (`sh docker/construir_imagenes.sh [prefijo-ECR]` arma `ecoraee-identidad`, `-operacion`, `-evidencias` y `-analitica`). Cada imagen lleva solo los routers de su servicio (sin `gateway.py` ni frontend) y solo las librerías que usa (boto3 solo en operación y evidencias). Sin `SERVICIO` sale la imagen completa de siempre (`ecoraee-api`, modo local). El código común (`db.py`, `seguridad.py`, `config.py`...) se copia en las cuatro: es el acoplamiento que se acepta.

## AWS (plan)

Una imagen por servicio en ECR; `SERVICIO` ya viene fijado en cada imagen. El ALB reparte por prefijo (una regla y un target group por servicio) y `eventos` corre como un quinto servicio sin regla de ALB. Eventos: la API publica en SNS `eventos` → SQS (+DLQ) → Node → SNS `avisos` (correo). Sin `EVENTOS_TOPIC_ARN` se conserva el aviso directo. Esto aún no está desplegado.

## Límites honestos

- Los 4 servicios comparten una instancia RDS (no una base por servicio) y pueden leer tablas de otros contextos.
- Los 4 servicios de la API usan el mismo lenguaje; solo `eventos` es distinto.
- Las transacciones multi-tabla siguen en procedimientos almacenados de esa base compartida.
