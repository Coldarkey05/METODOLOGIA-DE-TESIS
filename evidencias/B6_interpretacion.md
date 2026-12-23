# B6 · Interpretación de las figuras

## Figura 1 (`B6_fig1.png`): error de cada modelo relativo al naive, con IC 95 %

- **Lo observado.** En el bloque de prueba (dic. 2025 – nov. 2026), ningún modelo tiene su intervalo completo por debajo de 1. ARIMA queda cerca del naive a 1 y 2 meses (razón 0,96 [0,84; 1,14] y 0,97 [0,86; 1,08]). El híbrido queda por encima de 1 a 1 mes (1,17 [1,02; 1,41]) y a 3 meses (1,24 [1,08; 1,60]); a 2 meses su intervalo toca el 1 (1,08 [0,99; 1,22]).
- **Lo inferido.** Con estos 48 pronósticos por horizonte no hay evidencia de que algún modelo supere al naive. El híbrido tuvo más error que el naive a 1 y 3 meses, con un efecto moderado (entre 17 % y 24 % más error). Es una inferencia condicionada a un año de prueba que incluye el choque de 2026: no prueba que el híbrido sea peor en cualquier periodo.

*Nota: los intervalos de la figura salen de un remuestreo bootstrap propio y pueden diferir en el segundo decimal de los de `B5_resultados.csv`. Los textos del bloque 7 citan los de B5.*

## Figura 2 (`B6_fig2.png`): distribución de las variaciones mensuales por departamento

- **Lo observado.** Antes de la prueba, la mitad central de las variaciones mensuales está entre −2 % y +2,5 %. En la prueba, el rango intercuartílico se amplía hasta +6 % a +8 % en el diésel y los gasoholes, y la variación absoluta media pasa de 2,6 % a 7,7 % en el diésel (`B6_fig2_datos.csv`). El GLP cambia menos.
- **Lo inferido.** El bloque de prueba pertenece a otro régimen de volatilidad que el periodo con el que se entrenaron los modelos. Esa diferencia de distribución es una explicación plausible, aunque no probada, de por qué los modelos que aprenden patrones del pasado (XGBoost y el híbrido) perdieron frente al naive.
