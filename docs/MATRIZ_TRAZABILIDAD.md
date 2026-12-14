# Matriz de trazabilidad (PDF 9.6)

Objetivo → requisito → componente → prueba → evidencia. Estado al 22 de noviembre de 2026 (actualizado con S3, RNF-03 y RNF-05).
Objetivos (PDF 2.2): **OE-MD** Matemática Discreta, **OE-CL** Nube, **OE-BD** Bases de Datos, **OE-IN** Innovación, **OE-AE** Arquitectura Empresarial, **OE-INT** Integración.
Estados: **Cumple**, **Parcial** (existe pero falta una parte) y **Pendiente**.

## Integración

| Objetivo | Requisito | Componente | Prueba | Evidencia | Estado |
|---|---|---|---|---|---|
| OE-INT | RF-INT-01 Autenticación y roles | `backend/app/routers/auth.py`, `backend/app/seguridad.py`, `frontend/js/app.js` (menú por rol) | CP-01 | `pytest.txt`; capturas 01, 13 y 14 | Cumple |
| OE-INT | RF-INT-02 Registrar dispositivos, lotes, evidencias, evaluaciones, movimientos y destinos | `routers/solicitudes.py`, `dispositivos.py`, `procesos.py`, `evidencias.py`; tablas `lote`, `dispositivo`, `evaluacion`, `movimiento`, `transferencia`, `evidencia` | CP-02, CP-14 | Capturas 03 a 09 | Cumple |
| OE-INT | RF-INT-03 Línea de trazabilidad | Tabla `historial` y su trigger; ficha del equipo (`frontend/js/views/dispositivos.js`) | CP-14 | Captura 12 | Cumple |
| OE-INT | RF-INT-04 Flujo con datos de la base | `routers/red.py`, `backend/app/flujo.py`, tablas `nodo`, `arista`, `resultado`, `resultado_arista` | CP-07, CP-09 | `pytest.txt`; captura 10 | Cumple |
| OE-INT | RF-INT-05 Indicadores | `GET /api/indicadores/tablero` (`routers/panel.py`), `frontend/js/views/indicadores.js`, tabla `indicador` | `test_indicadores_tablero` | Captura 11 | Cumple |
| OE-INT | RF-INT-06 Repositorio y evidencias reproducibles | `README.md`, `docs/GUIA_EJECUCION.md`, scripts de `database/`, `evidence/generar_capturas.py` | Ejecución desde cero de `docs/PLAN_PRUEBAS.md` | `evidence/segundo-avance/` | Cumple en local; falta la parte de la nube |

## Bases de datos

| Objetivo | Requisito | Componente | Prueba | Evidencia | Estado |
|---|---|---|---|---|---|
| OE-BD | RF-BD-01 Modelos EER, lógico y físico | `database/diagramas/`, `01_esquema.sql` | Revisión del modelo | Diagramas EER y lógico | Cumple |
| OE-BD | RF-BD-02 Tablas, claves y restricciones | `01_esquema.sql` (PK, FK, CHECK, UNIQUE, DEFAULT) | CP-02, CP-04 | `pruebas_sql.txt` (INT-PK, INT-FK, INT-CHECK) | Cumple |
| OE-BD | RF-BD-03 3FN | Diccionario y normalización (`database/entregas/`) | Revisión del documento | Documento de base de datos | Cumple |
| OE-BD | RF-BD-04 Consultas, vistas y joins | `04_consultas.sql`, `tercer_avance/05_vistas.sql` | Ejecución de los scripts | Salida de los scripts | Cumple |
| OE-BD | RF-BD-05 Procedimientos y triggers | `tercer_avance/06_programables.sql`, `07_triggers.sql` | CP-03, reglas RN-01 a RN-08 | `pruebas_sql.txt` | Cumple |
| OE-BD | RF-BD-06 Índices antes y después | `09_indices.sql` | CP-06 | `indices.txt` | Cumple |
| OE-BD | RF-BD-07 ACID, concurrencia y recuperación | `tercer_avance/08_transacciones.sql`, procedimientos con UPDLOCK | CP-05 | `pruebas_sql.txt` (CP-05), `test_rollback_centro_lleno` | Cumple |

## Matemática Discreta

| Objetivo | Requisito | Componente | Prueba | Evidencia | Estado |
|---|---|---|---|---|---|
| OE-MD | RF-MD-01 Cinco reglas con lógica y tablas de verdad | Informe de Discreta; reglas RN implementadas como triggers | Reglas RN de `03_pruebas.sql` | Informe de Discreta (6 tablas de verdad) | Cumple: guardar el PDF del informe en `math/` |
| OE-MD | RF-MD-02 Conjuntos, relaciones y funciones | Informe de Discreta; catálogos de estados, categorías y destinos | Revisión del informe | Informe de Discreta (matrices de K y T, cerradura T*) | Cumple: guardar el PDF del informe en `math/` |
| OE-MD | RF-MD-03 Grafo dirigido con capacidades | Tablas `nodo` y `arista`; `math/dataset/`; `math/ejecutar_desde_bd.py` | CP-09 | Captura 10; `math/resultados/resultados.txt` | Cumple |
| OE-MD | RF-MD-04 Flujo máximo, corte mínimo y cuellos de botella | `backend/app/flujo.py` (Edmonds-Karp), `math/flujo_maximo.py` | CP-07, CP-08, `math/tests/test_flujo.py` | `math/resultados/`; `pruebas_sql.txt`; capturas 10 y 11 | Cumple |
| OE-MD | RF-MD-05 Dos escenarios o más | 5 escenarios en `02_datos.sql` (140 a 180 kg) | CP-08 | Selector de escenarios en Red e Indicadores | Cumple |

## Arquitectura en la Nube

| Objetivo | Requisito | Componente | Prueba | Evidencia | Estado |
|---|---|---|---|---|---|
| OE-CL | RF-CL-01 Frontend publicado | CloudFront + S3 y ALB hacia ECS (`docs/DESPLIEGUE_ECS.md`) | CP-10 | — | Pendiente |
| OE-CL | RF-CL-02 API en EC2 | ASG de EC2 en subredes privadas | CP-10 | — | Pendiente |
| OE-CL | RF-CL-03 VPC pública y privada | Diagrama `Arquitectura_AWS` | CP-10 | Diagrama | Parcial: falta crearla |
| OE-CL | RF-CL-04 IAM de mínimo privilegio | Grupos, políticas y roles por servicio en `ecoraee-ecs.yaml` | CP-11 | Consola de IAM | Desplegado |
| OE-CL | RF-CL-05 CloudFormation | `infrastructure/aws/cloudformation/ecoraee-ecs.yaml` y `ecoraee-replica.yaml` (cfn-lint; desplegadas) y `docs/DESPLIEGUE_ECS.md` | CP-12 | — | Parcial: falta crear la pila |
| OE-CL | RF-CL-06 CloudWatch | Logs, métricas y alarmas | CP-13 | — | Pendiente |
| OE-CL | RF-CL-07 CI/CD, costos, escalado y resiliencia | `docs/DESPLIEGUE_ECS.md`, `infrastructure/aws/actualizar.ps1` | Revisión del documento | Estimación de costos | Parcial |

## Innovación en la Sociedad

| Objetivo | Requisito | Componente | Prueba | Evidencia | Estado |
|---|---|---|---|---|---|
| OE-IN | RF-IN-01 Actores, poder y exclusión | `innovation/Grupo_4_Innovacion_EcoRAEE.docx` (sección II) | Revisión del análisis | `innovation/mapa_poder_interes.png` | Cumple |
| OE-IN | RF-IN-02 Top-down y bottom-up | `innovation/Grupo_4_Innovacion_EcoRAEE.docx` (sección III) | Revisión del análisis | Tablas 3 y 4 del informe | Cumple |
| OE-IN | RF-IN-03 Privacidad, acceso, propiedad y justicia ambiental | Informe, secciones IV a VI; regla RN-09 (DEC-IN-01) en `backend/app/routers/procesos.py` | CP-01, CP-15; `test_borrado_de_datos_antes_de_salir` y 2 pruebas más | Capturas 13 y 14; `evidence/innovacion/RN-09_acta_borrado.png` | Cumple |
| OE-IN | RF-IN-04 Intervención con indicadores | Informe, sección VII (IS-01 a IS-06, IA-01 a IA-05); pantalla Indicadores | `test_indicadores_tablero` | Captura 11 | Cumple (indicadores sociales sin línea base medida) |
| OE-IN | RF-IN-05 Escenario futuro y pitch en inglés | Informe, secciones VIII y IX; `innovation/Grupo_4_Innovacion_Pitch_EN.docx` | Presentación | Guion de 5 minutos | Cumple |

## Arquitectura Empresarial

| Objetivo | Requisito | Componente | Prueba | Evidencia | Estado |
|---|---|---|---|---|---|
| OE-AE | RF-AE-01 Contexto, actores, capacidades y propuesta de valor | `docs/arquitectura-empresarial/` (AEI-01) | Revisión | Documento AEI-01 | Cumple |
| OE-AE | RF-AE-02 AS-IS y TO-BE | AEI-01 (AS-IS), AEI-02 (TO-BE) | Revisión | Documentos AEI-01 y AEI-02 | Cumple |
| OE-AE | RF-AE-03 BPMN | AEI-02, diagramas | Revisión | Diagramas de AEI-02 | Cumple |
| OE-AE | RF-AE-04 Vistas de negocio, datos, aplicaciones y tecnología | AEI-02 (D1 a D5) | Revisión | Documento AEI-02 | Cumple |
| OE-AE | RF-AE-05 Marco y brechas | AEI-02 (brechas B-01 a B-08) | Revisión | Documento AEI-02 | Cumple |
| OE-AE | RF-AE-06 Hoja de ruta y gobierno | AEI-02 (INI-01 a INI-07) | Revisión | Documento AEI-02 | Parcial: confirmar el acta del ARB |

## Requisitos no funcionales

| Objetivo | Requisito | Componente | Prueba | Evidencia | Estado |
|---|---|---|---|---|---|
| OE-INT | RNF-01 Rendimiento (p95 ≤ 500 ms) | API e índices | `backend/tests/carga.py` | `carga.txt` (p95 entre 26 y 97 ms) | Cumple en local; repetir en AWS |
| OE-CL | RNF-02 Disponibilidad | ALB y ASG en dos zonas (diseño) | Prueba o simulación controlada | — | Pendiente |
| OE-CL, OE-INT | RNF-03 Seguridad | JWT, bcrypt, roles, usuario `app_api`; en AWS: secretos, red privada y cifrado en tránsito | CP-01, CP-10, CP-11, `test_matriz_acceso.py` | `docs/MATRIZ_ACCESO.md`; `pytest.txt` | Parcial: la parte local cumple; falta la parte de AWS |
| OE-BD | RNF-04 Integridad | Restricciones, triggers, transacciones y auditoría | CP-04, CP-05 | `pruebas_sql.txt` | Cumple |
| OE-CL | RNF-05 Escalabilidad | Catálogos de centros y categorías por API; lista de dispositivos paginada; ASG | Escenario de crecimiento (`backend/tests/crecimiento.py`) | `crecimiento.txt` (de 37 a 2037 equipos, p95 ≤ 109 ms) | Parcial: falta el autoescalado en AWS |
| OE-INT | RNF-06 Mantenibilidad | Código por módulos, `.env`, scripts versionados, guía | Ejecución desde cero | `docs/GUIA_EJECUCION.md` | Cumple |
| OE-IN, OE-INT | RNF-07 Usabilidad y acceso | Diseño adaptable, modo oscuro, registro asistido | CP-15 | Capturas 15 y 16 | Cumple |
| OE-CL | RNF-08 Costos | Estimación en `docs/DESPLIEGUE_ECS.md`; presupuesto y etiquetas | Revisión | — | Parcial |
| OE-CL, OE-BD | RNF-09 Reproducibilidad | Scripts 01, 02 y 05; `infrastructure/aws/cloudformation/ecoraee-ecs.yaml` | CP-12; ejecución desde cero | `evidence/segundo-avance/` | Parcial: la base sí se recrea; la plantilla está lista, falta probarla en AWS |
| OE-IN | RNF-10 Ética y privacidad | Datos ficticios, acceso por organización, indicadores sin datos personales | CP-01, `test_indicadores_tablero` | Captura 14 | Parcial: falta la matriz de riesgos |
