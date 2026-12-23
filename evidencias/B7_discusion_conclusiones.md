# B7 · Discusión, conclusiones y trabajo futuro

## Discusión

El resultado central contradice a la mayoría de antecedentes recientes. Nasir et al. (2025), Choudhary et al. (2025) y Hasan et al. (2025) encontraron que los híbridos y ensambles con XGBoost superan a los modelos individuales al pronosticar el crudo. Aquí, en cambio, el híbrido SARIMA-XGBoost no fue el más preciso en ninguna combinación de combustible y horizonte, y frente al naive tuvo entre 17 % y 24 % más error a uno y tres meses, con intervalos de confianza que excluyen la igualdad (`B5_resultados.csv`). Monteiro et al. (2025) y Klaar et al. (2023) reportaron mejoras similares en Brasil y México, pero con series largas y estacionales.

La diferencia admite tres explicaciones:

1. **La variable.** Los antecedentes pronostican precios internacionales o mayoristas que se negocian de forma continua. El precio peruano al público se mueve en escalones y depende de decisiones como el FEPC y el ISC.
2. **El tamaño de la muestra.** La corrección no lineal del híbrido aprendió de entre 21 y 46 errores de ARIMA, muy pocos para que XGBoost encuentre estructura que se repita.
3. **El cambio de régimen.** Las variaciones mensuales del bloque de prueba fueron entre 1,9 y 2,9 veces mayores que antes (`B6_fig2.png`). Antes del choque el híbrido fue el segundo mejor modelo; después, el peor.

El resultado coincide con Taskaya-Temizel y Casey (2005), que mostraron que un híbrido no siempre supera a sus componentes, y con la competencia M4, donde el aprendizaje automático puro rindió por debajo de los métodos estadísticos (Makridakis et al., 2020). Sobre el Brent, la escasa ganancia predictiva no contradice a Espinoza Ipanaque (2023) ni a De la Cruz Sandoval et al. (2021): ellos muestran que el traslado existe, pero es cambiante y asimétrico, y por eso es difícil de aprovechar para pronosticar a un mes con datos mensuales.

**Limitaciones reales**

1. Cada prueba se basa en 12 pronósticos, lo que limita la potencia: las mejoras del Brent (hasta 10,5 %) no pueden distinguirse del azar.
2. Nueve de los doce meses de prueba cayeron dentro de un choque extraordinario, así que los resultados describen el desempeño ante una crisis y no en condiciones normales.
3. La serie nacional es una mediana sin ponderar por volumen y no incorpora los precios de referencia de importación, que serían un regresor más directo que el Brent.

*Extensión de la discusión: 386 palabras.*

## Conclusiones

1. **Primera (OE1).** El precio del crudo Brent y el tipo de cambio no mejoraron de forma consistente la predicción de los precios mensuales de venta al público. El Brent llega al precio interno con rezago, pero su información ya está en buena parte en la evolución reciente del propio precio.
2. **Segunda (OE2).** Las variables temporales derivadas y las exógenas no mejoraron de forma consistente a XGBoost ni a LightGBM. Su aporte dependió del combustible y del horizonte, y en el GLP empeoró el pronóstico.
3. **Tercera (OE3).** El modelo híbrido SARIMA-XGBoost no superó a los modelos individuales ni a los de referencia. Los modelos simples fueron los más precisos, y el híbrido, competitivo con precios estables, fue el menos preciso tras el choque de 2026.

## Trabajo futuro

1. **Ampliar la información disponible.** Derivado de las limitaciones 1 y 3: usar series semanales y modelos globales que aprendan de todos los combustibles y departamentos a la vez, y sumar los precios de referencia de importación como regresor.
2. **Híbridos sensibles al régimen.** Derivado de la limitación 2: diseñar híbridos que detecten cambios de régimen y reduzcan su corrección no lineal cuando esta se aleja de la observada en validación, y evaluarlos en un bloque de prueba que incluya meses estables posteriores al choque.
