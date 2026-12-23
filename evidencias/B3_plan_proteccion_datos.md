# B3 · Plan de gestión y protección de datos

## Datos personales o sensibles

**El dataset no contiene datos personales.** Todas las variables son agregados públicos:

- precios promedio por departamento, publicados por Osinergmin;
- el tipo de cambio del BCRP;
- el precio del crudo Brent de la EIA;
- el índice de riesgo geopolítico de Caldara e Iacoviello.

Ninguna variable identifica a personas, y tampoco a establecimientos individuales.

## Anonimización

No fue necesaria, porque no hay datos personales.

El archivo de datos abiertos de Osinergmin `precios_combustibles_anonimizados_20260301` (precios por establecimiento) no forma parte del dataset de la tesis. Solo se usó como verificación externa en `B2_validez_confiabilidad.md`. Ese archivo ya viene anonimizado por Osinergmin: el código del local está reemplazado por un hash (`ANON_CO_LOCAL_VENTA`). No se intentó revertir esa anonimización.

## Consentimiento

No aplica, porque no hay participantes humanos. Las fuentes son datos públicos de acceso libre, y su uso se ajusta a las condiciones de cada portal: Osinergmin, BCRP, EIA y el sitio de los autores del índice GPR.

## Almacenamiento y copias de respaldo

| Copia | Ubicación | Contenido |
| --- | --- | --- |
| Principal | Computadora del tesista, carpeta del proyecto | Repositorio completo |
| Respaldo remoto | GitHub, `https://github.com/Coldarkey05/metodologia-de-tesis` (público) | Crudos, intermedios, procesados, notebooks y resultados (commit `d612025`) |
| Verificación de integridad | `data/raw/manifiesto_descargas.json` y `B3_hashes_crudos.txt` | SHA-256 de cada archivo crudo |

## Pendientes declarados

1. **Licencia.** El repositorio no tiene archivo `LICENSE`. Se propone CC BY 4.0 para los datos derivados y MIT para el código, con la atribución a cada fuente original.
2. **Tercera copia.** Falta una copia fuera de línea (disco externo) o un depósito con identificador persistente (Zenodo), que también resolvería el identificador FAIR (`B2_ficha_FAIR.md`).
