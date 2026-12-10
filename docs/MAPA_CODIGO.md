# Mapa del código: "si piden X, se cambia Y"

Guía para ubicar rápido dónde tocar durante la defensa. Frontend en JavaScript puro (sin compilar): se edita el archivo y se recarga la página (Ctrl + F5). Backend en FastAPI.

## Cómo viaja una acción (ejemplo: registrar una evaluación)
1. El botón vive en la pantalla (`frontend/js/views/dispositivos.js`) y llama a una función de `frontend/js/acciones.js`.
2. Esa función abre un formulario (`formulario()` en `js/ui.js`) y manda los datos con `api.post(...)` (`js/api.js`, agrega el token).
3. La API la recibe en un router (`backend/app/routers/procesos.py`), revisa el rol (`requiere(...)` en `seguridad.py`) y llama a un procedimiento almacenado de la base.
4. Las reglas de negocio (RN-xx) las aplican los triggers y procedimientos de SQL Server; los errores vuelven traducidos (`errores.py`).

## Frontend: qué archivo tocar
| Si piden... | Archivo |
|---|---|
| Agregar o quitar una opción del menú, o quién la ve | `js/app.js` → lista `MENU` (ruta, texto, ícono, roles) y `VISTAS` |
| Una pantalla nueva | crear `js/views/nueva.js` con `export async function render(vista, ctx)` y registrarla en `VISTAS` y `MENU` |
| Cambiar colores, fuentes, tamaños | `css/styles.css`, variables al inicio (`--g900` magenta, `--azul`, `--oro`) |
| Textos o campos de un formulario | la función que llama a `formulario({ campos: [...] })`: `js/acciones.js` (evaluar, mover, asignar destino, subir evidencia) o la vista (`solicitudes.js`, `dispositivos.js`) |
| Una lista de centros, destinos, catálogos o usuarios | `js/views/centros.js`, `destinos.js`, `catalogos.js`, `usuarios.js` (usan `crud.js`) |
| Columnas de una tabla | la vista, en la llamada a `tabla(filas, [{ t: "Título", v: (fila) => ... }])` |
| Ficha de un equipo (línea de vida, foto, evidencias) | `js/views/dispositivos.js`, función `detalle` |
| Dibujos de las categorías o íconos | `js/ilustraciones.js` |
| Mensajes "Estás perdido" | `js/app.js` (`paginaPerdida`) y `error.html` |
| Login | `login.html`, `js/login.js` y el bloque "inicio de sesión" de `styles.css` |
| Modo oscuro | bloque `:root[data-tema=oscuro]` de `styles.css` |
| Cambió un archivo y el navegador no lo ve | subir el número `?v=` en todos los `import` y en los `.html` |

## Backend: qué archivo tocar
| Si piden... | Archivo |
|---|---|
| Un campo nuevo en un formulario | la tabla en `database/01_DDL.sql`, el modelo (`BaseModel`) y el `INSERT/UPDATE` del router correspondiente, más el campo en el frontend |
| Quién puede hacer una acción | el `requiere("ROL", ...)` del endpoint; las listas de roles están en `seguridad.py` |
| Ciclo de vida del equipo | `routers/dispositivos.py` (registro, ficha, cierre) y `routers/procesos.py` (evaluación, movimiento, transferencia, tratamiento) |
| Solicitudes, lotes y recepción | `routers/solicitudes.py` |
| Usuarios, centros y destinos | `routers/admin.py`; catálogos en `routers/catalogos.py` |
| Evidencias (subir, ver, restricciones) | `routers/evidencias.py` y `almacen.py` (disco local o S3) |
| Tablero, indicadores y alertas | `routers/panel.py` |
| Red y flujo máximo | `routers/red.py` y el algoritmo en `flujo.py` |
| Aviso por correo (SNS) | `avisos.py` |
| Mensajes de error de la base | `errores.py` |
| Variables de configuración | `config.py` (se llenan con `.env` en local y con Secrets Manager en AWS) |

## Pruebas
`cd backend && python -m pytest` (necesita la base cargada con `01_DDL`, `02_DML` y `12_usuarios_demo`). `tests/test_integracion.py` recorre el ciclo completo; `tests/test_matriz_acceso.py` revisa quién puede qué.
