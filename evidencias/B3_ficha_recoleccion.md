# B3 · Ficha de recolección de los datos crudos

**Cómo se recolectó.** Los 86 archivos crudos se descargaron de forma automática el 10 de diciembre de 2026, entre las 09:29 y las 09:36, con el notebook `01_extraccion_datos.ipynb`, ejecutado por el tesista Guiomar Arturo Ponce Vilavila. Cada descarga quedó registrada en `data/raw/manifiesto_descargas.json` con su URL de origen, su fecha, su tamaño y su SHA-256. La versión vigente es la del commit `d612025f4d78296b907a2712ef2f1e46d7b81c40` (21/12/2026), y los 86 hashes recalculados coinciden con el manifiesto (`B3_hashes_crudos.txt`).

## Detalle por fuente

| Fuente | Archivos | Carpeta | URL de origen | Formato |
| --- | --- | --- | --- | --- |
| Osinergmin, Reporte de Precios Mensuales (SCOP) | 83 (ene. 2020 – nov. 2026) | `data/raw/osinergmin_reportes/` | `https://www.osinergmin.gob.pe/seccion/centro_documental/hidrocarburos/SCOP/SCOP-DOCS/<año>/...pdf` | PDF |
| BCRP, BCRPData, serie PN01207PM | 1 | `data/raw/bcrp/` | `https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN01207PM/json/2020-1/2026-12` | JSON |
| EIA, Europe Brent Spot Price FOB (RBRTE), mensual | 1 | `data/raw/eia/` | `https://www.eia.gov/dnav/pet/hist_xls/RBRTEm.xls` | XLS |
| Caldara e Iacoviello, índice GPR mensual | 1 | `data/raw/gpr/` | `https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls` | XLS |

## Reglas que se aplican a los crudos

- **Sin edición.** Ningún archivo de `data/raw/` se modifica: las conversiones (por ejemplo, el GLP de soles por litro a soles por galón hasta febrero de 2022) se hacen en código y se guardan en `data/interim/` y `data/processed/`.
- **Nombre de carpeta.** El repositorio usa `data/raw/` en lugar de `datos/crudos/`. No se renombró para no romper las rutas de los notebooks; ambas denominaciones se refieren a la misma carpeta.
- **Fuera de los crudos.** `data/manual/intervenciones.csv` es una tabla construida a mano con las normas (D. S. y fechas) que fechan las variables de intervención. Se trata como insumo manual documentado, no como dato crudo descargado.
