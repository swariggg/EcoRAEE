# Tecnología del frontend

El frontend de EcoRAEE Cloud está hecho con **JavaScript puro (Vanilla JS)**: no usa jQuery ni React ni ningún otro framework, y no necesita compilar nada.

| Aspecto | Cómo está resuelto |
|---|---|
| Lenguaje | JavaScript moderno con módulos ES (`import` / `export`), HTML5 y CSS3 |
| Estructura | Una sola página (SPA): `index.html` carga `js/app.js`, que dibuja el menú según el rol y cada sección desde `js/views/*.js` |
| Rutas | Por hash (`#/dispositivos/DSP-001`); una dirección inexistente o sin permiso muestra "Estás perdido" con un botón para volver al inicio |
| Comunicación con el backend | `fetch` a la API REST (`/api/...`) con el token JWT en el encabezado; el cliente está en `js/api.js` |
| Estilos | `css/styles.css` con variables CSS, modo claro y oscuro |
| Íconos e ilustraciones | SVG propios en `js/ilustraciones.js` |
| Publicación | Archivos estáticos: en local los sirve FastAPI; en AWS irán a un bucket de S3 detrás de CloudFront |
| Página de error | `error.html` (404), usada por FastAPI en local y como página de error de CloudFront en AWS |
