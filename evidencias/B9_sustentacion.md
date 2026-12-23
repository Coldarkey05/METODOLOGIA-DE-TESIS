# B9 · Esquema de la sustentación (5 minutos)

| Tiempo | Parte | Qué decir |
| --- | --- | --- |
| 0:00–0:45 | **Problema** | El precio de los combustibles en el Perú depende del crudo, del tipo de cambio y de decisiones como el FEPC y el ISC. Quien lo necesita solo tiene información descriptiva. Pregunta: ¿un híbrido SARIMA-XGBoost pronostica mejor que modelos simples, a 1, 2 y 3 meses? |
| 0:45–2:00 | **Método** | 83 meses (ene. 2020 – nov. 2026) leídos de 83 reportes oficiales de Osinergmin, con un hash por archivo. Siete modelos. Prueba reservada de 12 meses, walk-forward con ventana expansiva y Diebold-Mariano con corrección HLN y ajuste de Holm. |
| 2:00–3:30 | **Resultado principal con incertidumbre** | El híbrido no fue el mejor en ninguna de 12 combinaciones. Frente al naive tuvo 1,17 veces su error a 1 mes (IC 95 %: 1,02–1,41) y 1,24 veces a 3 meses (1,08–1,61). Ningún modelo tiene su intervalo completo por debajo del naive (`B6_fig1.png`). La conclusión se mantiene con la serie de medias, con la depuración alternativa y con la pérdida cuadrática. |
| 3:30–4:15 | **Limitación principal** | Solo 12 pronósticos por prueba, y 9 de esos 12 meses cayeron dentro del choque de 2026. Los resultados describen el desempeño ante una crisis, no en condiciones normales. |
| 4:15–5:00 | **Siguiente paso** | Probar híbridos que detecten cambios de régimen y apaguen la corrección no lineal, con datos semanales y modelos globales, y evaluarlos en meses estables posteriores al choque. |

## Preguntas difíciles anticipadas

1. **«Si el híbrido perdió, ¿la tesis fracasó?»** No. La hipótesis se planteó con un criterio exigente y se evaluó con honestidad. El resultado negativo es informativo: en series mensuales cortas y expuestas a choques, la complejidad no garantiza precisión. Coincide además con Taskaya-Temizel y Casey (2005) y con la competencia M4.
2. **«¿No eligieron un periodo de prueba desfavorable?»** El bloque de prueba se fijó antes de ver resultados: los últimos 12 meses disponibles. Excluir el choque después de ver los errores sería elegir datos a conveniencia. En su lugar, el análisis por subperiodos muestra que antes del choque el híbrido fue el segundo mejor modelo (MASE 0,67) y después el peor (6,43).
3. **«¿Cómo sé que sus números son reproducibles?»** Los 86 crudos coinciden con sus hashes del manifiesto. Desde los PDF, el script B5 reproduce exactamente la serie usada por los modelos (diferencia máxima 0). Los notebooks corren en un entorno limpio desde un clon del repositorio (`B4_ejecucion_limpia.md`).
