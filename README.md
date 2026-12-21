# Predicción de precios mensuales de combustibles en el Perú con un modelo híbrido SARIMA-XGBoost

Repositorio de la tesis de Guiomar Arturo Ponce Vilavila (Escuela Profesional de Ingeniería de Sistemas, Universidad Nacional del Altiplano). Asesor: Fidel Hernesto Ticona Yanqui.

## Objetivo

Desarrollar y evaluar un modelo híbrido de series temporales y aprendizaje automático (SARIMA-XGBoost) para predecir los precios mensuales de venta al público de cuatro combustibles en el mercado peruano, a 1, 2 y 3 meses. El modelo se compara con naive, seasonal naive, ARIMA, SARIMAX, XGBoost y LightGBM.

**Resultado principal:** el híbrido no superó a los modelos simples en el bloque de prueba (diciembre de 2025 a noviembre de 2026).

## Estructura

```
data/raw/                 datos crudos: NO se editan (= datos/crudos/)
  osinergmin_reportes/    83 reportes mensuales PDF de Osinergmin (ene. 2020 – nov. 2026)
  bcrp/  eia/  gpr/       tipo de cambio, Brent e índice GPR
  manifiesto_descargas.json   URL, fecha y SHA-256 de cada crudo
data/manual/              insumos documentados a mano (intervenciones.csv con sus normas)
data/interim/             salidas del notebook 01
data/processed/           salidas del notebook 02 (series, variables, partición)
datos/procesados/         salidas de B5_preparar_analizar.py (dataset tidy con banderas)
resultados/tablas/        tablas del capítulo IV
resultados/figuras/       figuras del borrador
resultados/pronosticos/   pronosticos_OE3.csv (todos los pronósticos) y cache.pkl
01_extraccion_datos.ipynb     descarga y lectura de crudos
02_eda_preprocesamiento.ipynb análisis exploratorio, pruebas y variables
03_modelado_evaluacion.ipynb  modelos, OE1–OE3, Diebold-Mariano, SHAP y sensibilidad
tesis_utils.py            funciones compartidas (semilla 42)
B5_preparar_analizar.py   preparación desde el crudo y análisis con IC y tamaño del efecto
B6_generar_figuras.py     figuras del examen
reproducir.sh             regenera todo con un comando
```

## Ejecución en entorno limpio

```bash
git clone https://github.com/Coldarkey05/metodologia-de-tesis
cd metodologia-de-tesis
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
bash reproducir.sh                # con caché: ~2 min
bash reproducir.sh --desde-cero   # re-estima todos los modelos: 15–60 min
```

En Windows sin bash, ejecuta los comandos de `reproducir.sh` uno por uno.

El notebook 01 no forma parte de la regeneración por defecto: con conexión a internet vuelve a descargar las series del BCRP, la EIA y el GPR y sobrescribe esos crudos. Úsalo solo para crear una nueva versión de los datos, y registra los nuevos hashes.

## Datos y fuentes

- **Osinergmin:** Reporte de Precios Mensuales, Documentos SCOP.
- **BCRP:** BCRPData, serie PN01207PM.
- **EIA:** Europe Brent Spot Price FOB (RBRTE).
- **Índice GPR:** Caldara e Iacoviello (2022).

Las fechas y los hashes de cada descarga están en `data/raw/manifiesto_descargas.json`.

## Licencia

Pendiente de agregar el archivo `LICENSE`. Propuesta: código bajo MIT; datos derivados bajo CC BY 4.0, con atribución a las fuentes originales, cuyos datos conservan sus propias condiciones de uso.

## Cómo citar

Ponce Vilavila, G. A. (2026). *Predicción de precios mensuales de venta al público de combustibles en el mercado peruano mediante un modelo híbrido de series temporales y aprendizaje automático* [Borrador de tesis]. Universidad Nacional del Altiplano. https://github.com/Coldarkey05/metodologia-de-tesis
