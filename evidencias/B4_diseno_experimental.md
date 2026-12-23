# B4 · Diseño experimental (benchmarking de modelos de pronóstico)

**Tipo de estudio.** Comparación cuantitativa de modelos de pronóstico (benchmarking) con validación temporal walk-forward. No hay participantes humanos.

## Hipótesis

| Id | Hipótesis | Criterio para respaldarla (fijado antes de ver la prueba) |
| --- | --- | --- |
| H1 | Incorporar el Brent y el tipo de cambio mejora la predicción | C3 tiene menor MASE que C0 y la prueba de Diebold-Mariano con corrección HLN, unilateral, da p < 0,05 |
| H2 | Las variables derivadas y exógenas mejoran a XGBoost y LightGBM | A1 y A3 tienen menor MASE que A0, con p < 0,05 |
| H3 | El híbrido SARIMA-XGBoost supera a todos los modelos | Menor MASE y p ajustado por Holm < 0,05 frente a cada modelo previsto |

## Variables

- **Factores manipulados:**
  - modelo (siete niveles);
  - configuración de variables: C0–C3 en el OE1 y A0–A3 en el OE2;
  - horizonte: 1, 2 y 3 meses.
- **Unidades de análisis:** cuatro series nacionales mensuales (diésel B5 S-50, gasohol regular, gasohol premium y GLP vehicular).
- **Variable respuesta:** error de pronóstico. La métrica principal es el MASE, con escala igual al error medio del naive antes de la prueba; también se reportan MAE, RMSE y MAPE.

## Condiciones comparadas

| Experimento | Condiciones | Modelos |
| --- | --- | --- |
| OE1 | C0 sin exógenas · C1 Brent · C2 tipo de cambio · C3 ambos | SARIMAX y XGBoost |
| OE2 | A0 historia · A1 + derivadas · A2 + Brent y tipo de cambio · A3 + GPR e intervenciones (ablación acumulativa) | XGBoost y LightGBM |
| OE3 | Naive, seasonal naive, ARIMA (SARIMA sin estacionalidad), SARIMAX, XGBoost, LightGBM e híbrido | Configuración de variables elegida en validación |

## Repeticiones y por qué

- **Partición temporal.** Entrenamiento inicial de 59 meses (ene. 2020 – nov. 2024), validación de 12 (dic. 2024 – nov. 2025) y prueba de 12 (dic. 2025 – nov. 2026).
- **Repeticiones.** Cada combinación de combustible × modelo × horizonte tiene **12 pronósticos fuera de muestra**: un origen por mes del bloque de prueba, con reentrenamiento en ventana expansiva. Son 1 008 pronósticos de prueba en el OE3 (`resultados/pronosticos/pronosticos_OE3.csv`).
- **Por qué 12.** La serie tiene 83 meses. Reservar más meses para la prueba deja muy poco entrenamiento a los modelos de árboles, y reservar menos reduce aún más la potencia. Un año completo cubre todos los meses del calendario.
- **Hiperparámetros.** Búsqueda aleatoria de 24 combinaciones para XGBoost y LightGBM (de 192 y 384 posibles) y de 12 para la corrección del híbrido, elegidas por el menor MASE en validación.
- **Semilla.** Semilla fija 42 en todos los modelos y en el muestreo de la rejilla; la rejilla del híbrido usa 43 para que sus combinaciones no repitan las de XGBoost (`registro_configuracion_modelos.json`). Se corrió **una sola semilla**: la variabilidad por semilla no se estimó (ver amenaza 5).

## Amenazas a la validez

| Tipo | Amenaza | Control o declaración |
| --- | --- | --- |
| Interna | Fuga de información del futuro al modelo | Partición sin aleatoriedad; el bloque de prueba se usó una sola vez; todas las variables se miden en t o antes; en SARIMAX, regresores rezagados h meses; las intervenciones se fechan con las normas, no con los precios |
| Interna | Ajuste desigual de los modelos (unos mejor afinados que otros) | Misma rejilla aleatoria e igual número de combinaciones para cada configuración; selección siempre en validación |
| Externa | El bloque de prueba coincide con un choque extraordinario: 9 de 12 meses desde marzo de 2026 | Declarada. Análisis por subperiodo (antes y después del choque); los resultados no se generalizan a periodos estables |
| Externa | Un solo país y frecuencia mensual | Declarada como límite de alcance |
| De constructo | La mediana departamental sin ponderar representa imperfectamente el «precio al público nacional» | Sensibilidad con la media (notebook 03) y con depuración de anomalías (`B5_sensibilidad.csv`); la conclusión no cambia |
| De constructo | El MASE como única medida de precisión | Se reportan también MAE, RMSE y MAPE, y una pérdida cuadrática en la sensibilidad |
| De conclusión | Baja potencia: 12 pronósticos por prueba | Corrección HLN para muestras pequeñas; se reportan tamaño del efecto e IC por bootstrap de bloques (`B5_resultados.csv`), no solo valores p |
| De conclusión | Comparaciones múltiples en el OE3 | Ajuste de Holm |
| De conclusión | Errores autocorrelacionados en horizontes h > 1 | Varianza de largo plazo con h − 1 rezagos en Diebold-Mariano; bootstrap por bloques de meses |
| De conclusión | Una sola semilla (amenaza 5) | Declarada; pendiente repetir con 5 semillas y reportar el rango |
