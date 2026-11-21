# Matemática Discreta

Lo que pide el PDF en `/math` (8.2 y 9.1): modelo de red, datasets, algoritmo, pruebas y resultados.

| Entregable | Dónde está |
|---|---|
| Informe: reglas con lógica proposicional y tablas de verdad (RF-MD-01), conjuntos, relaciones y funciones (RF-MD-02), grafo, algoritmo y escenarios | Informe de Discreta en PDF, en esta carpeta |
| Modelo de red G = (V, E) con capacidades (RF-MD-03) | Tablas `nodo`, `arista` y `escenario` de `database/01_esquema.sql`, con datos en `database/02_datos.sql` |
| Dataset | `dataset/red_pequena.csv` (validación manual) y `dataset/ESC-1.csv` a `ESC-5.csv`, exportados de la vista `vw_red` |
| Algoritmo de flujo máximo y corte mínimo (RF-MD-04) | `backend/app/flujo.py` (Edmonds-Karp, el mismo que usa la API); `flujo_maximo.py` lo ejecuta sobre un CSV |
| Lectura desde la base (CP-09) | `ejecutar_desde_bd.py` |
| Pruebas automatizadas (CP-07, CP-08, RN-05) | `tests/test_flujo.py`: 12 pruebas |
| Resultados y comparación de escenarios (RF-MD-05) | `resultados/resultados.txt` y `resultados/pytest.txt`; capturas 10 y 11 de `evidence/segundo-avance/capturas/` |

## Cómo ejecutarlo

Desde la carpeta del repositorio:

```
python -m pytest math/tests -v                      # 12 pruebas, no necesitan la base
python math/flujo_maximo.py math/dataset/ESC-1.csv  # caminos de aumento, flujo y corte de un escenario
python math/ejecutar_desde_bd.py                    # lee vw_red, actualiza dataset/ y resultados/resultados.txt
```

`ejecutar_desde_bd.py` usa la misma conexión que la API (`backend/.env`). Para guardar una ejecución en las tablas `resultado` y `resultado_arista` se usa el botón **Ejecutar algoritmo** de la pantalla Red y flujo máximo.

## Resultados

| Escenario | Flujo máximo | Corte mínimo |
|---|---|---|
| Red pequeña | 14 kg | A→T, L→T |
| ESC-1 Base | 140 kg | LAB→DIS, FUN→T, REC→T |
| ESC-2 Laboratorio ampliado | 145 kg | FUN→T, REC→T, DIS→T |
| ESC-3 Campaña +50 % | 140 kg | LAB→DIS, FUN→T, REC→T |
| ESC-4 Destinos ampliados | 145 kg | NOR→REC, SUR→REC, LAB→TAL, LAB→REC, LAB→DIS |
| ESC-5 Destinos y laboratorio | 180 kg | NOR→LAB, SUR→LAB, NOR→REC, SUR→REC |
