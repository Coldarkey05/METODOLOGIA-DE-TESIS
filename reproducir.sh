#!/usr/bin/env bash
# Regenera datos procesados, resultados y figuras desde data/raw/ (datos crudos, que no se modifican).
# Uso: bash reproducir.sh               usa el caché de pronósticos si existe
#      bash reproducir.sh --desde-cero   borra el caché y re-estima todos los modelos (15–60 min)
# El notebook 01 NO se ejecuta por defecto: con internet vuelve a descargar BCRP, EIA y GPR con
# forzar=True y sobrescribe esos crudos. Para una nueva versión de los datos, ejecútalo a mano
# y registra los nuevos hashes en el manifiesto.
set -euo pipefail
cd "$(dirname "$0")"
if [[ "${1:-}" == "--desde-cero" ]]; then rm -f resultados/pronosticos/cache.pkl; fi
sha256sum data/raw/*/* > /tmp/crudos_antes.txt
for nb in 02_eda_preprocesamiento 03_modelado_evaluacion; do
  jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=7200 "${nb}.ipynb"
done
mkdir -p evidencias
python -I B5_preparar_analizar.py --repo . --salida evidencias
python -I B6_generar_figuras.py --repo . --salida evidencias
sha256sum data/raw/*/* > evidencias/B3_hashes_crudos_regenerado.txt
cmp -s /tmp/crudos_antes.txt evidencias/B3_hashes_crudos_regenerado.txt && echo "Crudos intactos." || { echo "ATENCIÓN: cambió algún crudo"; exit 1; }
echo "Listo: resultados/ y evidencias/ regenerados."
