# Accesibilidad y lector de pantalla (riesgo R-IN-02)

## Revisión automática (15-12-2026)

Herramienta: **axe-core 4** sobre Chromium (Playwright), reglas **WCAG 2.0 y 2.1, niveles A y AA**.
Pantallas revisadas (17): login, aviso de privacidad y, por rol, coo1 (inicio, dispositivos, solicitudes, transferencias,
evidencias, indicadores, red, alertas), admin (inicio, usuarios, destinos, catálogos, centros, auditoría) y tec1 (evaluaciones).

| Hallazgo | Qué pasaba | Corrección |
|---|---|---|
| `aria-tooltip-name` (grave) | El globo de las gráficas tenía `role="tooltip"` sin nombre | El globo queda solo visual (`aria-hidden`); cada barra, columna y arco enfocable lleva `role="img"` y un `aria-label` con el mismo texto (`frontend/js/graficas.js`) |
| `label-content-name-mismatch` (grave) | La campana decía «Alertas» pero mostraba un número; las tarjetas de equipos tenían un nombre distinto al texto visible | La campana se lee «4 alertas abiertas» (`frontend/js/app.js`); las tarjetas usan su propio texto visible (`frontend/js/views/dispositivos.js`) |

Resultado después de corregir: **0 incumplimientos** en las 17 pantallas (`evidence/innovacion/auditoria_accesibilidad.json`).
Repetir: `npm i axe-core playwright` y `node evidence/innovacion/auditoria_accesibilidad.js` (con la app en `localhost:8000`,
o `ECORAEE_URL=https://...` para la nube).

## Prueba manual con lector de pantalla (5 minutos, NVDA gratuito en Windows)

La revisión automática no reemplaza escuchar la app. Con NVDA encendido y solo el teclado (Tab, Enter, flechas):

1. Login: debe leer «Correo institucional», «Contraseña» y el botón «Ingresar».
2. Inicio: la campana debe leer el número de alertas; las gráficas deben leer cada valor al pasar con Tab.
3. Dispositivos: cada tarjeta debe leer código, categoría, marca y centro.
4. Subir evidencia: el formulario debe leer cada campo y el mensaje de error de la regla RN-09.

Anotar en `docs/PLAN_PRUEBAS.md` (CP-15) qué pantalla falló, si alguna.
