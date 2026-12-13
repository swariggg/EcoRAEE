# Aviso de privacidad y datos personales (LOPDP)

Texto visible para las personas usuarias: `frontend/privacidad.html` (enlazado en el login y en el pie de la aplicación).

| Dato | Dónde | Para qué |
|---|---|---|
| Nombres, apellidos | `usuario` | Identificar quién actúa sobre un equipo |
| Correo institucional | `usuario` | Inicio de sesión y avisos SNS |
| Hash de contraseña | `usuario.hash_password` | Autenticación (no reversible) |
| Rol y organización | `usuario` | Control de acceso |
| Actividad | `auditoria` | Trazabilidad (quién, qué, cuándo) |

No se guardan datos sensibles. La IP del cliente solo se usa en memoria para limitar intentos de inicio de sesión.

**Conservación (propuesta, el equipo debe confirmarla):** cuenta activa mientras se use; al darse de baja se desactiva; historial y auditoría 5 años desde la última actividad, luego se anonimizan.
**Derechos:** acceso, rectificación, actualización, eliminación y oposición, solicitados al administrador. Si el dato respalda trazabilidad, se anonimiza en vez de borrarse.
