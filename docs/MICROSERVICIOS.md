# Microservicios en EcoRAEE

## Qué hay y cómo se reparte

| Servicio | Responsabilidad | Prefijos de la API | Escribe en |
|---|---|---|---|
| identidad | Sesión, usuarios, centros, destinos, catálogos | `/api/auth` `/api/usuarios` `/api/centros` `/api/destinos` `/api/catalogos` `/api/health` | usuario, rol, centro, destino, catálogos |
| operacion | Solicitudes, equipos, evaluaciones, movimientos, transferencias, tratamientos | `/api/solicitudes` `/api/dispositivos` `/api/evaluaciones` `/api/movimientos` `/api/transferencias` `/api/tratamientos` | tablas del ciclo de vida (vía procedimientos) |
| evidencias (**Node.js**) | Subida y descarga de evidencias (S3 o disco). Misma API que el router de Python, que queda para el modo "todos" | `/api/evidencias` | evidencia |
| analitica | Panel, alertas, indicadores, auditoría, red de flujo | `/api/panel` `/api/alertas` `/api/indicadores` `/api/auditoria` `/api/red` | escenarios y resultados |
| eventos (Node.js) | Consume la cola SQS y avisa por SNS | no expone API (solo `/salud` en 8080) | nada en la base |

La definición vive en `backend/app/servicios.py`. La variable `SERVICIO` decide qué routers carga cada proceso; sin ella (`todos`) la app corre como un solo proceso, igual que antes.

## Propiedades de microservicios

- **Cada uno con su trabajo.** Un router pertenece a un solo servicio. `tests/test_servicios.py` lo verifica.
- **Sin dependencias de código entre servicios.** Ningún router importa a otro; lo compartido vive en módulos neutros (`equipos.py`, `seguridad.py`). Lo verifica un test AST.
- **Caja negra.** Cada servicio solo se conoce por su contrato: rutas HTTP bajo sus prefijos y el evento `v1` (ver `servicios/eventos/README.md`).
- **Políglota.** `eventos` y `evidencias` están en Node.js 22. `eventos` se comunica solo por mensajes (SNS → SQS); `evidencias` por HTTP con el mismo contrato que el router de Python (`servicios/evidencias`, se levanta con `ALTERNOS=evidencias python levantar_servicios.py`). Las pruebas de integración y de matriz de acceso pasan igual contra la versión en Node.
- **Descentralizado en permisos.** Cada servicio tiene su login de SQL (`usuarios_servicios.sql`): lectura compartida, escritura solo en sus tablas, `EXECUTE` solo de sus procedimientos y `DENY SELECT` sobre `usuario.hash_password` salvo identidad.

## Librería común versionada

`librerias/ecoraee_comun` (configuración, base de datos, seguridad, errores, AWS y almacenamiento) es un paquete con versión propia (`CHANGELOG.md`). Cada imagen instala una versión exacta, así que un servicio adopta un cambio solo cuando se reconstruye. En desarrollo: `pip install -e "librerias/ecoraee_comun[aws,sqlserver,postgres]"`. El servicio en Node no la usa: reimplementa la sesión y las reglas de acceso (JWT con el mismo secreto), que es el costo de ser políglota.

## Contratos

`docs/contratos/<servicio>.json` guarda las rutas, parámetros y campos de cada servicio. `tests/test_contratos.py` falla si cambian sin avisar; para actualizarlos a propósito: `cd backend && python -m app.contratos --escribir`.

## Local

```
cd backend
python levantar_servicios.py        # 4 servicios (8101..8104) + gateway en :8000
ECORAEE_URL=http://localhost:8000 python -m pytest tests/test_integracion.py
```
`gateway.py` enruta `/api/*` por prefijo (`servicio_de`) y sirve el frontend. Con `SVC_<NOMBRE>_USER/_PASSWORD` cada servicio entra con su login.

## Imágenes

`sh docker/construir_imagenes.sh [prefijo-ECR]` arma `ecoraee-identidad`, `-operacion`, `-analitica`, `-evidencias` y `-eventos`. Identidad, operación y analítica salen del mismo `Dockerfile` con `ARG SERVICIO`: cada imagen lleva solo los routers de su servicio (sin `gateway.py` ni frontend) y solo las librerías que usa (boto3 solo en operación). Evidencias y eventos tienen su propio Dockerfile de Node. Sin `SERVICIO` sale la imagen completa de siempre (`ecoraee-api`, modo local). La librería común va instalada con versión fija en cada imagen de Python.

## AWS (plan)

Una imagen por servicio en ECR; `SERVICIO` ya viene fijado en cada imagen. El ALB reparte por prefijo (una regla y un target group por servicio) y `eventos` corre como un quinto servicio sin regla de ALB. Eventos: la API publica en SNS `eventos` → SQS (+DLQ) → Node → SNS `avisos` (correo). Sin `EVENTOS_TOPIC_ARN` se conserva el aviso directo. Esto aún no está desplegado.

## Límites honestos

- Los 4 servicios comparten una instancia RDS (no una base por servicio) y pueden leer tablas de otros contextos.
- Identidad, operación y analítica usan Python; evidencias y eventos usan Node.js. La regla de acceso a evidencias existe en dos lenguajes y hay que mantenerlas iguales (lo vigilan las pruebas).
- Las transacciones multi-tabla siguen en procedimientos almacenados de esa base compartida.
