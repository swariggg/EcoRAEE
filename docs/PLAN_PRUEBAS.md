# Plan y resultados de pruebas (PDF 10.1)

Proyecto: EcoRAEE Cloud · Equipo: Ariana Remache, Elianna Suasnavas, Martín Calahorrano
Última ejecución: 22 de noviembre de 2026, entorno local (SQL Server 2022, API FastAPI, navegador Chromium).

Cada caso tiene identificador, propósito, precondiciones, datos, pasos, resultado esperado, resultado obtenido, evidencia y estado, como pide la sección 10.1. Los casos CP-10 a CP-13 prueban la nube y se ejecutan cuando la solución esté desplegada en AWS; hasta entonces quedan como **Pendiente (AWS)**.

## Precondición común

1. Base recién creada con `database/01_esquema.sql`, `02_datos.sql` y `05_usuarios_demo.sql`.
2. API encendida en `http://localhost:8000` (ver `docs/GUIA_EJECUCION.md`).
3. Usuarios de prueba `@ecoraee.test` con la contraseña de `05_usuarios_demo.sql`.

## Resumen

| ID | Prueba | Estado | Evidencia principal |
|---|---|---|---|
| CP-01 | Acceso por rol | Aprobada | `test_matriz_acceso.py`, `test_acceso_por_rol`, `test_acceso_por_organizacion`, `test_admin_no_opera`, captura 13 |
| CP-02 | Registro y lote | Aprobada | `03_pruebas.sql` (CP-02), `test_ciclo_completo_de_trazabilidad`, captura 03 |
| CP-03 | Transición de estado | Aprobada | `03_pruebas.sql` (CP-03, CP-03b) |
| CP-04 | Integridad referencial | Aprobada | `03_pruebas.sql` (INT-FK, INT-DEL), `test_crud_marca` |
| CP-05 | Transacción | Aprobada | `03_pruebas.sql` (CP-05), `test_rollback_centro_lleno` |
| CP-06 | Optimización SQL | Aprobada | `database/09_indices.sql`, `evidence/segundo-avance/indices.txt` |
| CP-07 | Flujo máximo | Aprobada | `03_pruebas.sql` (CP-07), `math/tests/test_flujo.py`, informe de Discreta, captura 10 |
| CP-08 | Corte mínimo | Aprobada | `03_pruebas.sql` (CP-08), captura 10 y 11 |
| CP-09 | Integración matemática | Aprobada en local; repetir con RDS | `test_flujo_maximo_desde_bd`, `test_indicadores_tablero` |
| CP-10 | Conectividad cloud | Pendiente (AWS) | — |
| CP-11 | IAM | Pendiente (AWS) | Grupos, políticas y roles en `ecoraee-ecs.yaml` |
| CP-12 | IaC | Pendiente (AWS) | — |
| CP-13 | Monitorización | Pendiente (AWS) | — |
| CP-14 | Trazabilidad | Aprobada | `test_ciclo_completo_de_trazabilidad`, captura 12 |
| CP-15 | Usabilidad e inclusión | Aprobada | Revisión con usuarios simulados (abajo), capturas 15 y 16 |

Totales de la última ejecución: 243 pruebas de la API aprobadas y 3 omitidas a propósito (`evidence/segundo-avance/pytest.txt`) y 22 de 22 pruebas SQL (`evidence/segundo-avance/pruebas_sql.txt`).

## Detalle de cada caso

### CP-01 Acceso por rol
- **Propósito:** comprobar que cada rol solo hace lo que permite la matriz de roles (RF-INT-01, RNF-03, RNF-10).
- **Precondiciones:** común.
- **Datos:** gen1 (generador), tec1 (técnico), admin, coo1 y coo2, rea1 y rec1 (entidades externas).
- **Pasos:** iniciar sesión con cada usuario; pedir rutas permitidas y no permitidas (auditoría, movimientos, red, equipos de otra organización); gen1 abre `#/red` en el navegador.
- **Resultado esperado:** permite o deniega según la matriz.
- **Resultado obtenido:** las rutas no permitidas responden 403 y la pantalla muestra "Sin permiso". El generador solo ve sus equipos, las entidades externas solo ven lo asignado a su organización, el administrador no opera el ciclo y un coordinador no confirma una transferencia que él mismo autorizó.
- **Evidencia:** `test_matriz_acceso.py` (7 roles × 28 operaciones, permitido o denegado, y sin token; tabla en `docs/MATRIZ_ACCESO.md`), `test_acceso_por_rol`, `test_acceso_por_organizacion`, `test_separacion_de_funciones`, `test_admin_no_opera`, `test_sin_token`, `test_login_usuario_inactivo`; capturas `13_acceso_denegado.jpg` y `14_entidad_externa.jpg`.
- **Estado:** Aprobada.

### CP-02 Registro y lote
- **Propósito:** registrar dispositivos y lotes sin duplicados (RF-INT-02).
- **Precondiciones:** común.
- **Datos:** una solicitud con dos equipos (una impresora con número de serie y un celular); un QR y un número de serie repetidos.
- **Pasos:** gen1 registra la solicitud; se intenta agregar otro equipo con el mismo número de serie; en SQL se inserta un dispositivo con un QR repetido.
- **Resultado esperado:** persiste datos y evidencia sin duplicados.
- **Resultado obtenido:** la solicitud queda con su lote y sus 2 equipos en estado Registrado; el número de serie repetido responde 409 y el QR repetido lo rechaza la restricción UNIQUE.
- **Evidencia:** `test_ciclo_completo_de_trazabilidad`, `03_pruebas.sql` fila CP-02, captura `03_registro_solicitud.jpg`.
- **Estado:** Aprobada.

### CP-03 Transición de estado
- **Propósito:** aceptar solo los cambios de estado permitidos.
- **Precondiciones:** común.
- **Datos:** un equipo Recolectado que se intenta pasar a Cerrado; un equipo sin reacondicionar que se intenta entregar a un beneficiario.
- **Pasos:** ejecutar `03_pruebas.sql`.
- **Resultado esperado:** solo admite transiciones permitidas.
- **Resultado obtenido:** el trigger rechaza ambas con el mensaje "CP-03: cambio de estado no permitido". La secuencia válida del ciclo completo sí pasa.
- **Evidencia:** `pruebas_sql.txt` filas CP-03 y CP-03b; `test_ciclo_completo_de_trazabilidad`.
- **Estado:** Aprobada.

### CP-04 Integridad referencial
- **Propósito:** proteger los datos relacionados.
- **Precondiciones:** común.
- **Datos:** una categoría con dispositivos, una marca en uso (M-DEL), una categoría que no existe.
- **Pasos:** borrar la categoría y la marca; insertar un dispositivo con una categoría inexistente o una marca que no pertenece a su categoría.
- **Resultado esperado:** protege relaciones o ejecuta la política definida.
- **Resultado obtenido:** las claves foráneas rechazan todo; la API responde 409 al borrar la marca en uso y 400 cuando falta la referencia. Los usuarios no se borran, se desactivan.
- **Evidencia:** `pruebas_sql.txt` filas INT-FK, INT-MARCA, INT-DEL, INT-PK, INT-CHECK; `test_crud_marca`, `test_validaciones`.
- **Estado:** Aprobada.

### CP-05 Transacción
- **Propósito:** demostrar rollback completo ante un fallo durante un movimiento o transferencia (RF-BD-07, RNF-04).
- **Precondiciones:** común; un centro de destino sin espacio.
- **Datos:** equipo en C-NOR que se mueve a un centro lleno.
- **Pasos:** ejecutar el procedimiento de movimiento dentro de la transacción.
- **Resultado esperado:** rollback completo, sin inventario inconsistente.
- **Resultado obtenido:** la restricción de capacidad falla y se revierte todo. La ocupación de origen queda igual (16 antes y 16 después) y el equipo sigue en C-NOR.
- **Evidencia:** `pruebas_sql.txt` fila CP-05; `test_rollback_centro_lleno`; `database/tercer_avance/08_transacciones.sql`.
- **Estado:** Aprobada.

### CP-06 Optimización SQL
- **Propósito:** comparar una consulta antes y después de crear un índice (RF-BD-06).
- **Precondiciones:** común.
- **Datos:** 200 000 filas sintéticas en una tabla temporal con las columnas de `dispositivo`; consulta de inventario por centro y estado (la que usan el inventario del centro y la alerta RN-06).
- **Pasos:** ejecutar `database/09_indices.sql`. Mide con `SET STATISTICS IO/TIME` y muestra el plan sin índice; crea `ix_inventario_centro_estado (id_centro_actual, estado_actual) INCLUDE (id_categoria, peso_kg)`; repite la medición.
- **Resultado esperado:** el plan o el tiempo mejoran y se justifica.
- **Resultado obtenido:** el plan pasa de *Clustered Index Scan* a *Index Seek*; las lecturas lógicas bajan de 1 459 a 321 (78 % menos) y el tiempo de 27 a 15 ms. El índice cubre la consulta porque incluye las columnas que se suman, y no se lee la tabla completa.
- **Evidencia:** `evidence/segundo-avance/indices.txt`.
- **Estado:** Aprobada.

### CP-07 Flujo máximo
- **Propósito:** que el algoritmo coincida con el cálculo manual (RF-MD-04).
- **Precondiciones:** común; escenario ESC-1 cargado en `02_datos.sql`.
- **Datos:** red ESC-1 de la base; red pequeña del informe de Discreta.
- **Pasos:** ejecutar el algoritmo desde la pantalla Red o con `POST /api/red/escenarios/ESC-1/ejecutar`.
- **Resultado esperado:** coincide con el cálculo manual.
- **Resultado obtenido:** 140 kg en ESC-1, igual al cálculo manual del informe de Discreta.
- **Evidencia:** `pruebas_sql.txt` fila CP-07; `test_flujo_maximo_desde_bd`; `math/tests/test_flujo.py` (red pequeña de 14 kg y los 5 escenarios, 12/12); captura `10_red_flujo_maximo.jpg`.
- **Estado:** Aprobada.

### CP-08 Corte mínimo
- **Propósito:** identificar las aristas críticas (cuello de botella).
- **Precondiciones:** CP-07 ejecutado.
- **Datos:** los 5 escenarios.
- **Pasos:** ejecutar cada escenario y comparar la capacidad del corte con el flujo.
- **Resultado esperado:** identifica aristas críticas.
- **Resultado obtenido:** en los 5 escenarios la capacidad del corte es igual al flujo máximo. Las aristas del corte se marcan en rojo en la red y en Indicadores.
- **Evidencia:** `pruebas_sql.txt` fila CP-08; capturas 10 y 11.
- **Estado:** Aprobada.

### CP-09 Integración matemática
- **Propósito:** que el algoritmo lea la red de la base y devuelva resultados válidos (RF-INT-04).
- **Precondiciones:** común.
- **Datos:** nodos, aristas y capacidades de la base.
- **Pasos:** la API lee el escenario, ejecuta Edmonds-Karp (`backend/app/flujo.py`) y guarda el resultado en `resultado` y `resultado_arista`.
- **Resultado esperado:** el algoritmo procesa y devuelve resultados válidos.
- **Resultado obtenido:** el flujo se guarda y ninguna arista supera su capacidad (RN-05). Indicadores muestra la última ejecución.
- **Evidencia:** `test_flujo_maximo_desde_bd`, `test_indicadores_tablero`, `pruebas_sql.txt` fila RN-05.
- **Estado:** Aprobada en local. Se repite con la base en RDS después del despliegue.

### CP-10 Conectividad cloud
- **Propósito:** frontend, API y RDS se comunican solo por las rutas autorizadas.
- **Pasos previstos:** abrir la aplicación por el ALB; `GET /api/health` responde con la base RDS; intentar conectarse a RDS (1433) desde internet y a la EC2 sin pasar por el ALB.
- **Resultado esperado:** comunicación autorizada; acceso directo restringido.
- **Estado:** Pendiente (AWS).

### CP-11 IAM
- **Propósito:** aplicar mínimo privilegio.
- **Pasos previstos:** con el rol de la EC2, leer y escribir en el bucket de evidencias y leer el secreto (permitido); intentar borrar el bucket o leer otro secreto (denegado).
- **Resultado esperado:** aplica mínimo privilegio.
- **Estado:** Pendiente (AWS). Los grupos, las políticas y los roles por servicio están en `ecoraee-ecs.yaml` y desplegados.

### CP-12 IaC
- **Propósito:** recrear los recursos principales desde la plantilla.
- **Pasos previstos:** crear la pila con `infrastructure/aws/cloudformation/ecoraee-ecs.yaml` en una cuenta limpia (guía en `docs/DESPLIEGUE_ECS.md`), cargar la base, borrar la pila y crearla otra vez.
- **Resultado esperado:** los recursos principales se recrean sin pasos ocultos.
- **Estado:** Pendiente (AWS). La plantilla pasa `cfn-lint` sin errores.

### CP-13 Monitorización
- **Propósito:** que logs, métricas y alarmas se puedan ver.
- **Pasos previstos:** provocar errores 5xx o subir la CPU de la EC2; revisar el log en CloudWatch Logs, la métrica y el cambio de estado de la alarma.
- **Resultado esperado:** log, métrica y alarma son observables.
- **Estado:** Pendiente (AWS).

### CP-14 Trazabilidad
- **Propósito:** recorrer el ciclo completo y verificar el historial y el destino final (RF-INT-03).
- **Precondiciones:** común.
- **Datos:** la solicitud de CP-02.
- **Pasos:** gen1 registra; ope1 programa y recibe; tec1 evalúa; coo1 asigna el destino; la entidad externa sube la evidencia y confirma; se consulta la ficha del equipo.
- **Resultado esperado:** historial ordenado y destino final verificable.
- **Resultado obtenido:** el historial queda en orden con responsable y fecha, el equipo termina Cerrado con destino y evidencia, y el historial no se puede borrar (RN-01).
- **Evidencia:** `test_ciclo_completo_de_trazabilidad`; `pruebas_sql.txt` filas RN-01, RN-08 y RN-08b; captura `12_trazabilidad_ficha.jpg`.
- **Estado:** Aprobada.

### CP-15 Usabilidad e inclusión
- **Propósito:** detectar barreras de uso y aplicar mejoras (RNF-07).
- **Precondiciones:** común.
- **Datos:** los 11 usuarios de prueba; pantallas de 1280, 390 y 360 px; modo claro y oscuro; conexión 4G lenta simulada.
- **Pasos:** tres rondas de revisión: por usuario, como usuario final y como desarrollador más usuario, con revisión automática de accesibilidad (axe, WCAG 2 AA).
- **Resultado esperado:** identifica barreras y aplica mejoras.
- **Resultado obtenido:** se encontraron las barreras D-04 a D-10 de la tabla de defectos y todas se corrigieron. Para personas con poca alfabetización digital, el operador puede registrar una solicitud a nombre del generador (`test_operador_registra_a_nombre_del_generador`). Las tareas comunes toman de 1 a 3 clics.
- **Evidencia:** capturas `15_inicio_modo_oscuro.jpg` y `16_celular_indicadores.jpg`; tabla de defectos.
- **Estado:** Aprobada.

## Defectos registrados y vueltos a probar

| ID | Defecto | Corrección | Nueva prueba |
|---|---|---|---|
| D-01 | Las pruebas de la API fallaban la segunda vez porque llenaban el Centro Norte | Cada prueba crea su propio centro y cancela lo que abre | pytest dos veces seguidas: aprobado |
| D-02 | El error "peso mayor a 0" no se veía cuando el campo tenía peso y unidad | Validación del formulario corregida | Formulario con peso negativo: aprobado |
| D-03 | Volver a la sección actual no recargaba la pantalla | La ruta se recarga | Recorrido de rutas: aprobado |
| D-04 | No existía modo oscuro | Modo oscuro que sigue al sistema, con botón que se recuerda | axe en modo oscuro: 0 fallas |
| D-05 | A 360 y 390 px el inicio se salía del ancho y había textos menores a 11,5 px | Diseño adaptable y textos más grandes | Revisión a 360 y 390 px: sin desborde |
| D-06 | El buscador desaparecía en pantallas de menos de 960 px | El buscador aparece en el Menú | Búsqueda en celular: aprobado |
| D-07 | Tres avisos de contraste y un botón sin nombre (axe) | Contraste y nombre accesible corregidos | axe en 19 pantallas: 0 fallas |
| D-08 | El lector de pantalla decía "abierto" con el menú del celular cerrado | Estado del menú corregido | Revisión con axe y teclado: aprobado |
| D-09 | El inicio pedía dos veces los mismos datos | Una sola petición | Tiempo de carga del inicio: aprobado |
| D-10 | Poco contraste de los dibujos de equipos en modo claro y oscuro | Fondo neutro y dibujos con relieve | Capturas 04 y 15: aprobado |
| D-11 | En Indicadores los nombres de las aristas se cortaban y los valores no se alineaban | Columnas fijas y leyenda de colores | Captura 11: aprobado |
| D-12 | Con 2037 equipos, `GET /api/dispositivos` tardaba 3 s (p95) porque devolvía toda la lista | La lista se pide de 120 en 120 con "Mostrar 120 más" (parámetro `limite`) | `crecimiento.txt`: p95 de 101 ms, aprobado |
| D-13 | Los permisos de `app_api` escritos en la guía de AWS de la versión 3 no alcanzaban para la API | Script `usuario_app_api.sql` con los permisos reales | Pruebas de la API con `app_api`: aprobado |

## Otras pruebas de requisitos no funcionales

| Requisito | Prueba | Resultado | Evidencia |
|---|---|---|---|
| RNF-01 Rendimiento | `tests/carga.py 200 5`: 7 operaciones, 200 pedidos cada una, 5 a la vez | p95 entre 31 y 72 ms (objetivo ≤ 500 ms) | `carga.txt` |
| RNF-03 Seguridad | `tests/test_matriz_acceso.py`: 7 roles × 28 operaciones y sin token | Todo según la matriz | `docs/MATRIZ_ACCESO.md`, `pytest.txt` |
| RNF-05 Escalabilidad | `tests/crecimiento.py 2000`: 5 centros, 1 categoría y 2000 equipos nuevos solo con la API, sin cambiar código ni esquema | De 37 a 2037 equipos; p95 de todas las operaciones ≤ 109 ms | `crecimiento.txt` |
| RNF-10 Ética y privacidad (RN-09, decisión DEC-IN-01 de Innovación) | `test_borrado_de_datos_antes_de_salir`, `test_borrado_no_aplica_a_equipos_sin_datos`, `test_borrado_no_tapa_la_regla_de_compatibilidad` | Una laptop, PC o celular no recibe destino sin «Acta de borrado de datos» en su evaluación (409 RN-09); un monitor sí; un destino incompatible sigue dando RN-04 | `evidence/innovacion/RN-09_acta_borrado.png`; suite 285 aprobadas, 5 omitidas (15-12-2026, PostgreSQL 16 local) |
| RNF-10 Gestores con licencia (RN-10, decisión DEC-IN-02 de Innovación) | `test_gestor_sin_licencia_no_recibe_equipos` | El administrador no registra un gestor de reciclaje o disposición sin licencia ambiental (422); si hay uno sin licencia en la base, no recibe equipos (409 RN-10) | suite 285 aprobadas, 5 omitidas (15-12-2026, PostgreSQL 16 local) |
| CP-15 Accesibilidad (R-IN-02) | `evidence/innovacion/auditoria_accesibilidad.js` (axe-core, WCAG 2.1 A y AA) | 0 incumplimientos en 17 pantallas de 3 roles | `docs/ACCESIBILIDAD.md`, `evidence/innovacion/auditoria_accesibilidad.json` |
| Evidencias en S3 | `tests/test_evidencias_s3.py` con S3 simulado (moto) | Guarda en `s3://<bucket>/evidencias/`, entrega con RN-07 y no deja la fila si S3 falla | `pytest.txt` |

## Cómo repetir todo

```
sqlcmd ... -i database/01_esquema.sql   (luego 02_datos.sql y 05_usuarios_demo.sql)
sqlcmd ... -i database/03_pruebas.sql    -> 22 de 22 OK
sqlcmd ... -i database/09_indices.sql    -> antes y después del índice
cd backend
pip install -r requirements.txt          (incluye boto3 y moto)
python -m pytest -v                      -> 243 passed, 3 skipped
python tests/carga.py 200 5              -> RNF-01
python tests/crecimiento.py 2000         -> RNF-05 (agrega datos: después vuelva a ejecutar 01, 02 y 05)
cd ..
python -m pytest math/tests -v           -> 12 passed
python evidence/generar_capturas.py      -> capturas de la sección 10.4
```

`03_pruebas.sql` y `pytest` crean registros; vuelva a ejecutar 01, 02 y 05 antes de cada corrida para tener los mismos resultados.
