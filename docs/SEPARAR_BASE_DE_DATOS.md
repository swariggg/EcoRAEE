# Qué cambiaría si cada servicio tuviera su propia base de datos

Hoy hay una sola base (`EcoRaEE_CLOUD`, 33 tablas) con un login por servicio: todos leen todo, cada uno escribe solo en sus tablas.
Separar significa que **un servicio solo puede ver sus propios datos**. Lo que necesite de otro se lo pide por HTTP o lo recibe por eventos.

## 1. Cómo quedarían los datos

| Base | Tablas que posee | Quién la escribe |
|---|---|---|
| identidad | usuario, rol, organizacion, centro, tipo_centro, destino, categoria, marca, categoria_marca, condicion | identidad |
| operacion | solicitud, lote, dispositivo, recoleccion, evaluacion, movimiento, transferencia, tratamiento, estado_dispositivo, auditoria (de operación) | operacion |
| evidencias | evidencia | evidencias |
| analitica | escenario, arista, resultado, resultado_arista, alerta, indicador y copias de lectura | analitica |

## 2. Lo que se rompe y cómo se arregla

1. **Claves foráneas entre bases.** `dispositivo.id_centro → centro`, `solicitud.id_usuario → usuario`, `transferencia.id_destino → destino`, `evidencia.id_transferencia → transferencia` ya no pueden ser FOREIGN KEY. Pasan a ser *referencias blandas* (solo el código, `CTR-001`) y la validación pasa a la API: operación comprueba que el centro existe consultando a identidad, o contra su copia local.
2. **Copias locales de datos de referencia (patrón "read model").** Identidad publica eventos (`usuario.cambiado`, `centro.cambiado`, `destino.cambiado`...) y operación, evidencias y analítica guardan una tabla pequeña con lo que necesitan (`usuario_ref(id, nombre, rol, organizacion, activo)`, `centro_ref(id, nombre, capacidad)`). Así los JOIN de las listas siguen funcionando sin salir de su base. Se acepta *consistencia eventual*: un cambio tarda segundos en verse.
3. **Procedimientos, triggers y vistas que tocan tablas de otro servicio.** Los de operación (`sp_recibir_solicitud`, `sp_cerrar_trazabilidad`, el trigger de cambios de estado) casi no salen de sus tablas y se quedan. Los que leen `centro` (capacidad, RN-06) o `usuario` deben leer la copia local. Las vistas de inventario por centro (`vw_inventario_centro_estado`) se arman en analítica, no en operación.
4. **Auditoría.** `auditoria` hoy recibe inserts de identidad y operación. Cada servicio tendría su propia tabla de auditoría y analítica las junta (vía evento `auditoria.registrada`).
5. **Evidencias necesita saber a qué operación pertenece cada archivo y de qué organización es** (RN-07, RNF-10). Hoy lo resuelve con JOIN a transferencia, evaluación, movimiento y destino. Tendría una tabla `operacion_ref(id_origen, id_dispositivo, id_organizacion)` alimentada por los eventos `transferencia.creada`, `evaluacion.registrada` y `movimiento.creado`.
6. **Analítica (panel, indicadores, flujo máximo)** es lo más afectado: lee casi todo. Se alimenta de eventos o de una carga periódica hacia sus propias tablas. `sp_calcular_indicadores` pasa a leer esas copias.
7. **Transacciones.** Dentro de un servicio nada cambia (ACID). Lo que cruza servicios deja de ser atómico: por ejemplo "crear evidencia + cerrar equipo". Se resuelve con eventos y compensaciones (saga) o aceptando el orden: primero se guarda la evidencia y después operación marca el equipo.
8. **Identificadores.** Se mantienen los códigos de texto (`DSP-001`, `EVI-0001`): ya son únicos en todo el sistema, así que sirven de referencia entre servicios.
9. **Usuarios de SQL.** Cada servicio tendría login solo en su base; desaparece el `GRANT SELECT` sobre todo el esquema.

## 3. Eventos nuevos que harían falta (contrato v1)

`usuario.cambiado`, `centro.cambiado`, `destino.cambiado`, `catalogo.cambiado` (identidad); `solicitud.recibida`, `dispositivo.estado_cambiado`, `evaluacion.registrada`, `movimiento.creado`, `transferencia.creada` (operación); `evidencia.cargada` (evidencias). Todos por SNS → una cola SQS por servicio suscriptor (con DLQ). El servicio Node de eventos ya sigue ese esquema para `dispositivo.cerrado`.

## 4. Pasos para migrar y probar

1. **(HECHO en PostgreSQL, `database/postgres/05_esquemas.sql`)** **Esquemas separados en la misma base** (un esquema por servicio: `identidad.`, `operacion.`...). Prueba barata: si algún servicio falla, es porque tocaba datos ajenos. Casi no cambia el costo ni el despliegue.
2. Reemplazar las FOREIGN KEY entre esquemas por referencias blandas y crear las tablas `*_ref`. Escribir los eventos de referencia y sus consumidores.
3. Pasar cada esquema a **su propia base** (en la misma instancia RDS, mismo costo) y quitar los permisos cruzados. Correr de nuevo la matriz de acceso y las pruebas de integración a través del gateway; añadir pruebas de consistencia (que las copias coincidan con la base dueña tras los eventos).
4. Solo si hace falta aislamiento real, una instancia RDS por servicio (unos 15 USD al mes cada una; el t3.micro actual ya anda corto de memoria).

## 5. Costos y riesgos

- **Trabajo:** el paso 1 es de aproximadamente un día; el paso 2, de dos a tres días; el 3, de un día. Reescribe parte de los scripts de BDD ya entregados (DDL, procedimientos, vistas, triggers), por eso lo ideal es hacerlo en una rama aparte y después del despliegue en AWS.
- **Datos duplicados** (las copias `*_ref`) y **consistencia eventual**: hay que decirlo en la defensa como una decisión consciente.
- **Más piezas que fallan:** colas, reintentos y mensajes repetidos. Los consumidores deben ser idempotentes (el servicio de eventos ya lo es para `dispositivo.cerrado`).

## 6. Llamadas entre servicios (sugerencias)

- **HTTP síncrono entre servicios**, solo para preguntas que necesitan respuesta ahora y no se pueden copiar (por ejemplo, evidencias pregunta a operación "¿existe esta transferencia y de qué organización es?"). Con el mismo JWT reenviado, límite de tiempo corto (2 s), reintento y un valor por defecto seguro (rechazar si no responde).
- **Eventos asíncronos (SNS → SQS)** para avisar hechos ya ocurridos y alimentar copias de lectura. Es lo preferible: no acopla disponibilidad.
- **Descubrimiento:** en ECS, el nombre del servicio por **Service Connect** o por el ALB interno (`http://operacion.ecoraee.local`), nunca direcciones fijas. En local, el gateway.
- **Contratos:** cada llamada usa solo lo que está en `docs/contratos/<servicio>.json`; si el contrato cambia, la prueba avisa.
- **Resiliencia:** tiempos de espera, reintentos con espera creciente, *circuit breaker* simple (si falla 3 veces seguidas, no insistir por 30 s) y mensajes en DLQ para revisión.

## 6. Paso 1 ya implementado (PostgreSQL / AWS)

`database/postgres/05_esquemas.sql` crea los esquemas `identidad`, `operacion`, `evidencias` y `analitica`, mueve cada tabla al de su servicio dueño
(`ALTER TABLE ... SET SCHEMA`; claves foráneas, índices, triggers y permisos viajan con la tabla) y fija el `search_path` de cada login
(su esquema primero), de los procedimientos y de la base. El código no cambia: las consultas siguen diciendo `dispositivo`, sin prefijo.
Se ejecuta al final de la carga (`cargar_postgres.sh`) y se puede repetir. SQL Server local no cambia.
Comprobado: pytest 282 pasa en PostgreSQL con el administrador, y la matriz de acceso y la integración pasan por el gateway con los 4 logins
por servicio (249). `svc_operacion` intenta `UPDATE identidad.usuario` y recibe `permission denied`. `auditoria` queda en `operacion`
aunque identidad también inserta en ella (permiso de solo INSERT).
