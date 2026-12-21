# Notebooks de la tesis: orden de ejecución

Coloca todos estos archivos en la carpeta `notebooks/` de tu proyecto. `tesis_utils.py` debe estar en la misma carpeta que los notebooks.

| Orden | Archivo                           | Qué hace                                                                     -                                 | Tiempo aprox.        |
|-------|-----------------------------------|-------------------------------------------------------------------------------- ----------------------------------|----------------------|
|   1   | `01_extraccion_datos.ipynb`       | Descarga los reportes de Osinergmin, el tipo de cambio del BCRP, el Brent y el índice GPR                        | 5–15 min (descargas) |
|   2   | `02_eda_preprocesamiento.ipynb`   | Calidad, descriptivos, figuras, STL, ADF/KPSS, estacionalidad, correlaciones, Bai-Perron, variables y partición | 1–2 min              |
|   3   | `03_modelado_evaluacion.ipynb`    | SARIMA, SARIMAX, XGBoost, LightGBM e híbrido; OE1, OE2, OE3, Diebold-Mariano con Holm, SHAP y sensibilidad     | 15–40 min            |

## Instalación (una vez)

```
pip install pandas numpy scipy statsmodels matplotlib xgboost lightgbm scikit-learn joblib requests xlrd openpyxl pdfplumber
pip install pmdarima   # opcional: prueba OCSB de estacionalidad
```

## Antes del notebook 03

- Completa o revisa `data/manual/intervenciones.csv` (fechas del FEPC y prórroga del ISC de 2022).
- Si transcribes precios de referencia en `data/manual/precios_referencia_semanal.csv`, usa en la columna `producto` las claves `diesel_b5_s50`, `gasohol_regular`, `gasohol_premium` o `glp`.
- Si cambias datos o intervenciones después de correr el 03, pon `REEJECUTAR = True` (o borra `resultados/pronosticos/cache.pkl`).

## Salidas

- `resultados/tablas/`: todas las tablas del Capítulo IV en CSV.
- `resultados/figuras/`: figuras en PNG a 300 ppp.
- `resultados/pronosticos/pronosticos_OE3.csv`: cada pronóstico de validación y prueba.
- `resultados/tablas/registro_configuracion_modelos.json`: órdenes, configuraciones e hiperparámetros elegidos (para el anexo).
