# Matriz de acceso (RNF-03)

El PDF pide para RNF-03 una **matriz de acceso y pruebas permitidas/denegadas**. Esta es la matriz. La prueba automática que la comprueba es `backend/tests/test_matriz_acceso.py`: 7 roles × 28 operaciones, y además cada operación sin token. Resultado: todo pasa (ver `evidence/segundo-avance/pytest.txt`).

Roles: **ADM** administrador, **GEN** generador, **OPE** operador de acopio, **TEC** técnico evaluador, **COO** coordinador logístico, **REA** reacondicionador o reciclador, **BEN** beneficiario.
✔ = permitido · ✘ = denegado (403). Sin token, todas responden 401.

| Operación | ADM | GEN | OPE | TEC | COO | REA | BEN |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Ver dispositivos (`GET /api/dispositivos`) | ✔ | ✔¹ | ✔ | ✔ | ✔ | ✔² | ✔² |
| Ver centros y catálogos | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| Crear o editar catálogos y centros | ✔ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| Ver destinos | ✔ | ✘ | ✘ | ✘ | ✔ | ✘ | ✘ |
| Crear o editar destinos | ✔ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| Ver usuarios | ✔ | ✘ | ✔ | ✘ | ✔ | ✘ | ✘ |
| Crear o editar usuarios | ✔ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| Auditoría | ✔ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ |
| Ver solicitudes | ✘ | ✔¹ | ✔ | ✔ | ✔ | ✘ | ✘ |
| Registrar solicitudes | ✘ | ✔ | ✔³ | ✘ | ✘ | ✘ | ✘ |
| Recibir en el centro | ✘ | ✘ | ✔ | ✘ | ✘ | ✘ | ✘ |
| Ver evaluaciones, movimientos y transferencias | ✘ | ✘ | ✔ | ✔ | ✔ | ✔² | ✔² |
| Evaluar equipos | ✘ | ✘ | ✘ | ✔ | ✘ | ✘ | ✘ |
| Mover entre centros | ✘ | ✘ | ✘ | ✘ | ✔ | ✘ | ✘ |
| Asignar destino (transferencia) | ✘ | ✘ | ✘ | ✘ | ✔ | ✘ | ✘ |
| Registrar tratamiento | ✘ | ✘ | ✘ | ✘ | ✘ | ✔² | ✘ |
| Ver evidencias | ✘ | ✘ | ✔⁴ | ✔⁴ | ✔ | ✔²⁴ | ✔²⁴ |
| Ver la foto del equipo (JPG o PNG, nivel Interno) | ✔⁵ | ✔¹⁵ | ✔ | ✔ | ✔ | ✔²⁵ | ✔²⁵ |
| Subir evidencias | ✘ | ✘ | ✔ | ✔ | ✔ | ✔² | ✔² |
| Indicadores y alertas | ✔ | ✘ | ✔ | ✔ | ✔ | ✘ | ✘ |
| Calcular indicadores | ✘ | ✘ | ✘ | ✘ | ✔ | ✘ | ✘ |
| Ver la red y los escenarios | ✔ | ✘ | ✔ | ✔ | ✔ | ✘ | ✘ |
| Crear escenarios y ejecutar el flujo | ✘ | ✘ | ✘ | ✘ | ✔ | ✘ | ✘ |
| Cerrar la trazabilidad | ✘ | ✘ | ✘ | ✘ | ✔ | ✘ | ✘ |

1. El generador solo ve sus propias solicitudes y equipos (`test_acceso_por_rol`).
2. Las entidades externas solo ven lo asignado a su organización (`test_acceso_por_organizacion`).
3. El operador registra a nombre de un generador (registro asistido, `test_operador_registra_a_nombre_del_generador`).
4. RN-07: las evidencias restringidas solo las ven el coordinador y quien las subió.
5. Recomendación del docente: la foto del equipo es la única evidencia que ve todo el que puede ver ese equipo, también quien lo entregó, el administrador y la entidad externa a la que se asignó. Las actas y certificados (PDF) y lo Restringido siguen con RN-07 (`test_la_foto_del_equipo_la_ven_todos_los_que_ven_el_equipo`).

Separación de funciones: el coordinador que autoriza una transferencia no puede confirmarla él mismo (`test_separacion_de_funciones`). El administrador no opera equipos (`test_admin_no_opera`).

## Otros controles de seguridad

| Control | Dónde | Prueba |
|---|---|---|
| Contraseñas con bcrypt (costo 12) | `backend/app/seguridad.py` | CP-01 |
| Token JWT con vencimiento (120 min) | `seguridad.py`, `JWT_MINUTOS` | `test_sin_token` |
| Límite de intentos de inicio de sesión por minuto | `seguridad.py` | CP-01 |
| Usuario inactivo no entra | `routers/auth.py` | `test_login_usuario_inactivo` |
| Consultas siempre con parámetros `?` (sin inyección SQL) | `backend/app/db.py` y routers | Revisión de código |
| Usuario de base `app_api` con mínimo privilegio | `infrastructure/aws/cloudformation/usuario_app_api.sql` | Las 22 pruebas de integración pasan con ese usuario |
| Evidencias validadas por firma de archivo (JPG, PNG, PDF), 5 MB máx. y hash SHA-256 | `routers/evidencias.py` | `test_ciclo_completo_de_trazabilidad` |

## Lo que se completa en AWS

| Control | Cómo | Prueba |
|---|---|---|
| Secretos protegidos | Secrets Manager con llave KMS; la EC2 los lee con su rol, nada en el repositorio | CP-11 |
| Restricción de red | Subredes privadas para EC2 y RDS; `SG-API` solo desde el ALB y `SG-DB` solo desde la API | CP-10 |
| Mínimo privilegio en IAM | Rol de la EC2 limitado al bucket y a dos secretos | CP-11 |
| Cifrado en tránsito | API ↔ RDS con `Encrypt=yes`; S3 solo por HTTPS. Navegador ↔ ALB: HTTP, porque HTTPS necesita un dominio y un certificado de ACM | CP-10 |
