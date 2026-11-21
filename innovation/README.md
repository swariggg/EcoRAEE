# Innovación en la Sociedad

Lo que pide el PDF en `/innovation` (8.2 y 9.4): análisis social, indicadores, intervención, escenario futuro y pitch.

| Entregable | Requisito | Estado |
|---|---|---|
| Mapa de actores e intereses, con actores poco visibles | RF-IN-01 | Pendiente |
| Comparación top-down y bottom-up | RF-IN-02 | Pendiente |
| Evaluación de privacidad, acceso, propiedad, dependencia tecnológica y justicia ambiental | RF-IN-03 | Pendiente |
| Matriz de riesgos: acceso, privacidad, poder, propiedad, exclusión y sostenibilidad | RNF-10 | Pendiente |
| Plan de intervención con indicadores sociales y ambientales | RF-IN-04 | Pendiente |
| Escenario futuro, reflexión crítica, resumen ejecutivo y pitch de 5 minutos en inglés | RF-IN-05 | Pendiente |

## Decisiones del producto que ya responden a este análisis

El Apéndice B pide que el análisis de innovación cambie al menos una decisión del producto. Estas decisiones ya están en la aplicación y se pueden citar en el análisis:

| Riesgo o barrera | Decisión en la aplicación | Dónde se comprueba |
|---|---|---|
| Personas con poca alfabetización digital o sin conexión | El operador puede registrar la solicitud a nombre del generador | `test_operador_registra_a_nombre_del_generador` |
| Privacidad de quien entrega equipos | Las entidades externas solo ven los equipos asignados a su organización | `test_acceso_por_organizacion`, captura 14 |
| Datos personales en reportes | Los indicadores solo muestran totales y porcentajes | `test_indicadores_tablero`, captura 11 |
| Evidencias con información sensible | Cada evidencia tiene un nivel de acceso por rol (RN-07) | Captura 09 |
| Concentración de poder en una sola persona | Un coordinador no puede confirmar una transferencia que él mismo autorizó | `test_separacion_de_funciones` |
| Pérdida de historial | El historial no se puede borrar y los usuarios se desactivan en vez de borrarse | `database/03_pruebas.sql` (RN-01) |
| Acceso desde celular | Diseño adaptable y modo oscuro | Capturas 15 y 16 |

Indicadores ambientales disponibles para la intervención: porcentaje de reutilización, reacondicionamiento, reciclaje y disposición, peso recuperado por categoría y trazabilidad completa (pantalla Indicadores).
