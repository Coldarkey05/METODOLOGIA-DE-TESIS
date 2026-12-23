# B4 · Registro de ejecución en entorno limpio

- **Fecha:** 21/12/2026, de 15:41 a 15:55 (UTC−5).
- **Repositorio:** https://github.com/Coldarkey05/metodologia-de-tesis, commit `d612025f4d78296b907a2712ef2f1e46d7b81c40` («first commit», 21/12/2026 15:30).
- **Quién lo ejecutó:** Claude (asistente de IA), en una máquina Linux en la nube (ver `B8_declaracion_IA.md`).
- **Entorno:** Python 3.13.18; entorno virtual nuevo (`python -m venv`). Versiones instaladas: `requirements.txt` (pandas 3.1.2, numpy 2.5.5, statsmodels 0.15.0, xgboost 3.5.0, lightgbm 4.7.0, scikit-learn 1.10.0, shap 0.54.1, pdfplumber 0.11.11).
- **Semilla:** 42 (`tesis_utils.SEMILLA`).

## Pasos y resultado

| Paso | Comando | Duración | Resultado |
| --- | --- | --- | --- |
| 1 | `git clone --depth 1` en una carpeta nueva | 6 s | OK |
| 2 | `pip install` de las 14 dependencias del `LEEME.md`, más nbconvert e ipykernel | 38 s | OK. El repositorio no tenía `requirements.txt`: se creó uno con las versiones usadas |
| 3 | `jupyter nbconvert --execute 01_extraccion_datos.ipynb` | 19 s | OK, con 3 advertencias (ver «Qué falló») |
| 4 | `jupyter nbconvert --execute 02_eda_preprocesamiento.ipynb` | 11 s | OK |
| 5 | `jupyter nbconvert --execute 03_modelado_evaluacion.ipynb`, con el caché del repositorio | 38 s | OK; todas las tablas idénticas a las del repositorio |
| 6 | Notebook 03 **desde cero**: se apartó `cache.pkl` y se re-estimaron todos los modelos | 678 s (11,3 min) | OK; ver «Reproducibilidad» |
| 7 | `bash reproducir.sh` en otro clon limpio (notebooks 02 y 03 con caché, más B5 y B6) | 71 s | OK; «Crudos intactos»; B5 y B6 idénticos byte a byte a los entregados |

## Qué falló y cómo se resolvió

1. **Descargas bloqueadas en el notebook 01.** Las descargas del BCRP, la EIA y el GPR fallaron por la red de la máquina (proxy 403). El notebook usó las copias de `data/raw/` y terminó sin errores. **Riesgo encontrado:** esas tres descargas usan `forzar=True`, así que en una máquina con internet *sobrescriben* los crudos con datos más recientes y cambian sus hashes. **Solución:** `reproducir.sh` no ejecuta el notebook 01 y compara los hashes de los crudos antes y después de la ejecución.
2. **Falta `pmdarima`.** Es opcional y no estaba instalado, por eso la columna `D_OCSB` de `tabla_estacionalidad.csv` quedó vacía (antes valía 0). La decisión de estacionalidad no cambió (`D = 0`, `s = 0` en los cuatro combustibles), porque se apoya también en la prueba F.
3. **Falta `requirements.txt`.** El repositorio no lo tenía. Se agregó, con las versiones congeladas de la ejecución limpia.
4. **Cambios sin contenido.** `config_extraccion.json` solo cambió su marca de tiempo (`generado`). Las figuras PNG cambian bytes de metadatos al regenerarse.

## Reproducibilidad del notebook 03 desde cero

Se compararon los 1 932 pronósticos regenerados con los del repositorio:

- **Coincidencias.** Naive, seasonal naive, ARIMA, SARIMAX y LightGBM coinciden exactamente.
- **Diferencias.** 11 pronósticos difieren: 9 del híbrido y 2 de XGBoost, con una diferencia máxima de **0,0155 S/ por galón** (híbrido, gasohol regular, junio de 2026, h = 1).
- **Efecto en las tablas.** El MASE promedio cambia como máximo en 0,001 (híbrido a 1 mes: 3,166 → 3,167). Las tablas de decisión de hipótesis (`tabla_OE3_decision_H3.csv`, `tabla_resumen_hipotesis.csv`) son idénticas.
- **Causa probable.** Las diferencias de versión entre Python 3.14 (ejecución original) y 3.13 (esta), y el paralelismo de XGBoost.
- **Conclusión.** Ninguna cifra del borrador ni ninguna decisión cambia.

## Archivo de resultados brutos

`B4_resultados_brutos.csv` contiene los 1 932 pronósticos tal como salieron de la ejecución desde cero, con el commit y la fecha. El análisis de B5 usa `resultados/pronosticos/pronosticos_OE3.csv` del commit, que es la versión citada en el borrador.
