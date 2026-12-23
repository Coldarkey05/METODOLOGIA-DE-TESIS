# B2 · Ficha de validez, confiabilidad y control experimental

El «instrumento» de esta tesis no es un cuestionario. Es el procedimiento que lee los precios de los reportes PDF de Osinergmin y construye la serie nacional. Esta ficha documenta qué mide, cómo se comprobó que mide lo que dice, qué controla el protocolo experimental y qué falta.

## Qué mide

El precio mensual de venta al público de cuatro combustibles en el Perú, en soles por galón. Es la mediana de los precios promedio departamentales publicados en la tabla «EESS/GRIFOS» de cada reporte mensual.

## Evidencia de validez

| Tipo | Comprobación | Resultado |
| --- | --- | --- |
| Validez de contenido | Solo se acepta la tabla titulada «EESS/GRIFOS» (venta al público), no las de distribuidores mayoristas ni productores de GLP que aparecen en la misma página | Regla en el código (`leer_reporte`) |
| Validez de la unidad | El GLP se convierte de S/ por litro a S/ por galón solo cuando el nivel de precios (mediana < 4) y la nota al pie del reporte coinciden en que la unidad es el litro | 0 meses discordantes de 83 (`B5_bitacora.csv`, paso 1) |
| Validez concurrente | Comparación con los datos abiertos de Osinergmin por establecimiento (`precios_combustibles_anonimizados_20260301`, parte 1 de 4): mediana de los precios por establecimiento frente a la serie de la tesis | Ver tabla siguiente |
| Plausibilidad | Banderas de anomalía (salto mensual > 30 %, z robusto > 3,5) | 51 y 189 filas marcadas de 7 598; ninguna se borra y excluirlas no cambia la conclusión (`B5_sensibilidad.csv`, S1) |

**Validez concurrente.** Precios en S/ por galón.

| Mes | Combustible | Tesis (mediana departamental) | Datos abiertos (mediana por establecimiento) | Diferencia |
| --- | --- | --- | --- | --- |
| 2026-01 | Diésel B5 S-50 | 14,72 | 14,50 | −1,5 % |
| 2026-01 | Gasohol regular | 14,26 | 13,98 | −2,0 % |
| 2026-01 | Gasohol premium | 15,24 | 14,99 | −1,6 % |
| 2026-02 | Diésel B5 S-50 | 14,64 | 14,50 | −1,0 % |
| 2026-02 | Gasohol regular | 14,25 | 13,99 | −1,8 % |
| 2026-02 | Gasohol premium | 15,55 | 15,39 | −1,0 % |

Las dos fuentes difieren entre 1,0 % y 2,0 %, siempre en el mismo sentido. La diferencia es esperable: la mediana por establecimiento pesa más a Lima, donde hay más grifos y precios más bajos, mientras que la mediana departamental da el mismo peso a cada departamento. El GLP no se compara, porque la columna `glp_g` de los datos abiertos no tiene una unidad documentada que permita compararla.

## Evidencia de confiabilidad (reproducibilidad)

- **Re-lectura determinista.** El notebook 01, ejecutado en un entorno limpio el 21/12/2026, regeneró `data/interim/` sin ninguna diferencia respecto del repositorio (`git diff` vacío en los CSV; `B4_ejecucion_limpia.md`).
- **Lectura independiente.** El script `B5_preparar_analizar.py` lee de nuevo los 83 PDF y reproduce la serie nacional con una diferencia máxima de 0,000000 S/ por galón.
- **Integridad del crudo.** Los 86 archivos crudos coinciden con su SHA-256 registrado al descargar (`B3_hashes_crudos.txt`).

## Control experimental (protocolo del benchmarking)

| Qué se controla | Cómo |
| --- | --- |
| Fuga de información | Partición temporal sin aleatoriedad; variables medidas en t o antes; regresores de SARIMAX rezagados h meses |
| Igualdad de condiciones | Mismo bloque de prueba, mismos orígenes, misma escala MASE y misma rejilla de hiperparámetros para cada configuración |
| Uso único de la prueba | Órdenes, variables e hiperparámetros fijados en validación (`registro_configuracion_modelos.json`) antes de evaluar la prueba |
| Aleatoriedad | Semilla 42 (43 para la rejilla del híbrido) |

## Lo que falta

1. **Cobertura de la validez concurrente.** Solo se usó la parte 1 de 4 del archivo de datos abiertos, y solo para enero y febrero de 2026. Falta ampliarla a las cuatro partes.
2. **Precios de referencia de importación.** No se validaron frente a otra fuente, y tampoco se incorporaron al modelo.
3. **Semillas.** Falta repetir el benchmarking con varias semillas para medir la variabilidad atribuible a la aleatoriedad de XGBoost y LightGBM.
