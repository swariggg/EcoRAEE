# Defensa: hacer un cambio y verlo en AWS al instante

Página: https://d2h9oqjy7ja23k.cloudfront.net

## Antes de la defensa (una sola vez)
1. Docker Desktop no hace falta para el frontend; solo internet.
2. Abra PowerShell y escriba `aws sts get-caller-identity`. Debe salir `ecoraee-deploy`. Si da error, escriba `aws configure` y pegue la clave del usuario ecoraee-deploy.
3. Ensaye una vez los pasos de abajo con un cambio pequeño.

## Cambio en lo que se ve (textos, colores, botones)
1. Abra el archivo en `integrador\EcoRAEE\frontend\` (por ejemplo `index.html`, `css\styles.css` o `js\views\...`) y haga el cambio. Guarde.
2. Doble clic en **`Publicar frontend EcoRAEE.bat`** (en el Escritorio).
3. Cuando diga **LISTO**, espere un minuto y en el navegador pulse **Ctrl + F5**.

Qué pasa por dentro: el archivo se sube a S3 (donde vive la página) y CloudFront borra su copia guardada (caché) para entregar la nueva.

## Cambio en lo que hace el sistema (reglas, datos de la API)
1. Haga el cambio en `backend\app\...` (o en `servicios\evidencias`).
2. Con Docker Desktop abierto, en PowerShell dentro de `integrador\EcoRAEE`:
   `.\infrastructure\aws\actualizar.ps1 -Servicio operacion` (cambie `operacion` por el servicio que tocó: identidad, operacion, evidencias, analitica o eventos).
3. Tarda de 3 a 5 minutos: construye la imagen, la sube y ECS reemplaza el contenedor sin apagar la página.

| Si cambió rutas de... | Servicio |
|---|---|
| login, usuarios, catálogos, centros, destinos | identidad |
| solicitudes, dispositivos, evaluaciones, movimientos, transferencias, tratamientos | operacion |
| evidencias | evidencias |
| panel, indicadores, alertas, auditoría, red | analitica |

## Si algo falla
- "Unable to locate credentials": falta la sesión de AWS (paso 2 de arriba).
- La página sigue igual: espere un minuto más y vuelva a pulsar Ctrl + F5.
- Para deshacer: vuelva a poner el texto anterior y publique otra vez.
