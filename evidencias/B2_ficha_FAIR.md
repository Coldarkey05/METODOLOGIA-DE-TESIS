# B2 · Ficha FAIR mínima del dataset

Metadatos mínimos según Wilkinson et al. (2016). El dataset es la serie nacional mensual de precios de venta al público de cuatro combustibles en el Perú, de enero de 2020 a noviembre de 2026, junto con sus variables exógenas y derivadas.

| Elemento | Valor | Estado |
| --- | --- | --- |
| Identificador | `https://github.com/Coldarkey05/metodologia-de-tesis`, commit `d612025f4d78296b907a2712ef2f1e46d7b81c40` | Parcial: es una URL con commit, no un identificador persistente (DOI) |
| Título | Precios mensuales de venta al público de combustibles en el Perú, 2020–2026, con variables exógenas | Completo |
| Licencia | Pendiente. Propuesta: CC BY 4.0 (datos derivados) y MIT (código), con atribución a Osinergmin, BCRP, EIA y Caldara e Iacoviello | Pendiente: el repositorio no tiene `LICENSE` |
| Formatos abiertos | CSV (UTF-8, separador coma) para intermedios y procesados; JSON para configuración. Crudos en sus formatos de origen: PDF, JSON y XLS | Completo |
| Procedencia | Ver `B3_ficha_recoleccion.md`, el manifiesto `data/raw/manifiesto_descargas.json` (URL, fecha y SHA-256 de cada crudo) y los notebooks 01 → 02 → 03 que transforman crudo → intermedio → procesado | Completo |
| Versión | v1.0, commit `d612025` del 21/12/2026; descarga de crudos del 10/12/2026 | Completo |
| Metadatos de variables | `B2_diccionario_datos.csv` | Completo |
| Cobertura | Temporal: 2020-01 a 2026-11 (83 meses). Espacial: Perú, mediana de los departamentos con precio (umbral ≥ 10 departamentos) | Completo |

## Cómo cumple cada principio

- **Localizable (F):** URL pública con commit fijo. Falta un DOI.
- **Accesible (A):** repositorio público, descargable por HTTPS o `git clone`, sin autenticación.
- **Interoperable (I):** CSV con nombres de variables documentados y unidades explícitas en el diccionario.
- **Reutilizable (R):** procedencia y versión completas. La licencia está pendiente, y sin ella la reutilización legal no está clara.

## Pendiente para cerrar F y R

1. Agregar el archivo `LICENSE`.
2. Publicar una versión en Zenodo, enlazado a GitHub, para obtener un DOI.

Referencia: Wilkinson, M. D., Dumontier, M., Aalbersberg, I. J., et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship. *Scientific Data, 3*, 160018. https://doi.org/10.1038/sdata.2016.18
