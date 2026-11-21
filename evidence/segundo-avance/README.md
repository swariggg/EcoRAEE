# Evidencias del segundo avance

Generadas el 22 de noviembre de 2026 con la base recién creada (scripts 01, 02 y 05) y la API local.
Se pueden volver a generar en cualquier computadora con los comandos de cada fila.

| Archivo | Qué demuestra | Cómo se genera |
|---|---|---|
| `pytest.txt` | 243 pruebas aprobadas: integración (acceso por rol, validaciones, ciclo completo, rollback, flujo máximo, indicadores), evidencias en S3 simulado y la matriz de acceso de RNF-03 | `cd backend` y `python -m pytest -v` |
| `carga.txt` | RNF-01: p50, p95 y p99 de 7 operaciones, 200 pedidos cada una y 5 a la vez; objetivo p95 menor o igual a 500 ms | `cd backend` y `python tests/carga.py 200 5` |
| `crecimiento.txt` | RNF-05: agrega 5 centros, 1 categoría y 2000 equipos solo con la API y compara los tiempos antes y después | `cd backend` y `python tests/crecimiento.py 2000` (después recree la base) |
| `pruebas_sql.txt` | 22 pruebas SQL de reglas de negocio, integridad y transacciones (CP-02 a CP-05, CP-07, CP-08) | `database/03_pruebas.sql` con la base recién creada |
| `indices.txt` | CP-06: la misma consulta sin índice y con índice; plan, lecturas lógicas y tiempo | `database/09_indices.sql` |
| `capturas/` | Pantallas de la sección 10.4 del PDF | `python evidence/generar_capturas.py` |

## Capturas

| Captura | Qué muestra | Requisito o prueba |
|---|---|---|
| `01_login.jpg` | Inicio de sesión | RF-INT-01 |
| `02_inicio_coordinador.jpg` | Inicio del coordinador con cifras y accesos | RF-INT-05 |
| `03_registro_solicitud.jpg` | Registro de equipos en una solicitud | RF-INT-02, CP-02 |
| `04_inventario_dispositivos.jpg` | Inventario de dispositivos | RF-INT-02 |
| `05_inventario_centro.jpg` | Inventario y ocupación de un centro | RN-06 |
| `06_evaluacion.jpg` | Evaluaciones técnicas | RN-02 |
| `07_movimientos.jpg` | Movimientos entre centros | RN-03 |
| `08_transferencias.jpg` | Transferencias a destinos | RN-04, RN-08 |
| `09_evidencias.jpg` | Evidencias con su nivel de acceso | RN-07 |
| `10_red_flujo_maximo.jpg` | Grafo, flujo por arista y corte mínimo | RF-INT-04, CP-07, CP-08 |
| `11_indicadores.jpg` | Trazabilidad, destinos, peso, capacidad y cuellos de botella | RF-INT-05 |
| `12_trazabilidad_ficha.jpg` | Línea de vida de un equipo cerrado | RF-INT-03, CP-14 |
| `13_acceso_denegado.jpg` | Un generador intenta abrir la red y se le niega | CP-01 |
| `14_entidad_externa.jpg` | Un reacondicionador solo ve los equipos asignados a su organización | RNF-10, RN-07 |
| `15_inicio_modo_oscuro.jpg` | Modo oscuro | RNF-07 |
| `16_celular_indicadores.jpg` | Vista en celular | RNF-07 |

El detalle de cada caso de prueba está en `docs/PLAN_PRUEBAS.md` y la matriz en `docs/MATRIZ_TRAZABILIDAD.md`.

Las pruebas y las capturas de este avance se ejecutaron en un entorno local con SQL Server 2022.
Después de correr `pytest`, vuelva a ejecutar 01, 02 y 05 para dejar la base limpia, porque las pruebas crean registros.
