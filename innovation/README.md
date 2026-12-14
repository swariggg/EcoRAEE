# Innovación en la Sociedad

Lo que pide el PDF en `/innovation` (8.2 y 9.4): análisis social, indicadores, intervención, escenario futuro y pitch.

| Entregable | Requisito | Estado |
|---|---|---|
| Mapa de actores e intereses, con actores poco visibles | RF-IN-01 | Hecho: informe, sección II; `mapa_poder_interes.png` y su fuente Mermaid editable `mapa_actores.mmd` |
| Comparación top-down y bottom-up | RF-IN-02 | Hecho: informe, sección III |
| Evaluación de privacidad, acceso, propiedad, dependencia tecnológica y justicia ambiental | RF-IN-03 | Hecho: informe, sección IV |
| Matriz de riesgos: acceso, privacidad, poder, propiedad, exclusión y sostenibilidad | RNF-10 | Hecho: informe, sección V (12 riesgos: 3 mitigados, 7 parciales, 2 pendientes) |
| Plan de intervención con indicadores sociales y ambientales | RF-IN-04 | Hecho: informe, sección VII (Circuito Abierto EcoRAEE) |
| Escenario futuro, reflexión crítica, resumen ejecutivo y pitch de 5 minutos en inglés | RF-IN-05 | Hecho: informe (resumen en español y en inglés, secciones VIII y IX, anexo A) y `Grupo_4_Innovacion_Pitch_EN.docx` (todo en inglés) |

Archivos: `Grupo_4_Innovacion_EcoRAEE.docx` (informe APA 7) y `Grupo_4_Innovacion_Pitch_EN.docx` (guion del pitch).

## Decisiones del producto que ya responden a este análisis

El Apéndice B pide que el análisis de innovación cambie al menos una decisión del producto. Estas decisiones ya están en la aplicación y se pueden citar en el análisis:

| Riesgo o barrera | Decisión en la aplicación | Dónde se comprueba |
|---|---|---|
| **Datos personales en laptops, computadores y celulares que salen de la universidad (R-IN-03, decisión DEC-IN-01, nueva)** | **RN-09: no se asigna destino a estos equipos sin el «Acta de borrado de datos» en su evaluación** | `exigir_borrado_de_datos` en `backend/app/routers/procesos.py`; `test_borrado_de_datos_antes_de_salir`, `test_borrado_no_aplica_a_equipos_sin_datos`, `test_borrado_no_tapa_la_regla_de_compatibilidad`; `evidence/innovacion/RN-09_acta_borrado.png` |
| Personas con poca alfabetización digital o sin conexión | El operador puede registrar la solicitud a nombre del generador | `test_operador_registra_a_nombre_del_generador` |
| Privacidad de quien entrega equipos | Las entidades externas solo ven los equipos asignados a su organización | `test_acceso_por_organizacion`, captura 14 |
| Datos personales en reportes | Los indicadores solo muestran totales y porcentajes | `test_indicadores_tablero`, captura 11 |
| Evidencias con información sensible | Cada evidencia tiene un nivel de acceso por rol (RN-07) | Captura 09 |
| Concentración de poder en una sola persona | Un coordinador no puede confirmar una transferencia que él mismo autorizó | `test_separacion_de_funciones` |
| Pérdida de historial | El historial no se puede borrar y los usuarios se desactivan en vez de borrarse | `database/03_pruebas.sql` (RN-01) |
| Acceso desde celular | Diseño adaptable y modo oscuro | Capturas 15 y 16 |

Indicadores ambientales disponibles para la intervención: porcentaje de reutilización, reacondicionamiento, reciclaje y disposición, peso recuperado por categoría y trazabilidad completa (pantalla Indicadores).
