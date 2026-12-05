# P2: ¿Empeora cuando llueve? Relevancia

Base: 2489 muestras con lluvia conocida (SGS 2002-2017), tasa base de excedencia 2,8 %; sensibilidad 1993-2017: 3565 muestras, tasa base 4,2 %. Reglas del tipo `antecedente -> excede=si`, con soporte >= 0,5 %, confianza >= 2 x la tasa base y lift >= 1,5 (como lift = confianza / tasa base, la condición de confianza equivale a lift >= 2 y el umbral 1,5 no agrega nada; la grilla muestra ambas lecturas). Anti-azar: 1000 permutaciones de `excede=si`, Benjamini-Hochberg, q < 0,05.

## Resultados

- Reglas candidatas: 8; sobreviven al filtro anti-azar: 8 (`reglas_principal.parquet`, `reglas_candidatas_principal.parquet`).
- Sensibilidad 1993-2017: 9 candidatas, 9 sobreviven (`reglas_sensibilidad.parquet`).
- Estables en 2002-09 y 2010-17: 4 de 8 (`estabilidad_principal.parquet`).
- Reglas sobrevivientes con lluvia fuerte: 1; con `lluvia=seco`: 3 (son reglas de lugar, p. ej. macrozona centro, que aparecen también sin lluvia); el resto no menciona la lluvia. El filtro anti-azar solo dice que el lift no es azar, no que la lluvia lo cause.
- `lluvia=fuerte`: de 2,4 % sin el antecedente a 5,8 % con él (tasa base 2,8 %), lift 2,08, q 0,002; lift 1,80 en 2002-09 y 2,36 en 2010-17 (no estable).
- `lluvia=seco & macrozona=centro`: de 2,1 % sin el antecedente a 8,0 % con él (tasa base 2,8 %), lift 2,85, q 0,001; lift 3,66 en 2002-09 y 2,02 en 2010-17 (estable).
- `estacion_anio=primavera & lluvia=seco & macrozona=centro`: de 2,3 % sin el antecedente a 11,1 % con él (tasa base 2,8 %), lift 3,95, q 0,001; lift 5,16 en 2002-09 y 2,82 en 2010-17 (no estable).
- `lluvia=seco & macrozona=centro & tipo_sitio=abierto`: de 2,1 % sin el antecedente a 18,9 % con él (tasa base 2,8 %), lift 6,73, q 0,001; lift 8,67 en 2002-09 y 4,90 en 2010-17 (estable).

## Grilla de umbrales (análisis principal)

| soporte min | lift min | reglas sin condición de confianza | reglas con confianza >= 2 x base |
|---|---|---|---|
| 0,25 % | 1,25 | 23 | 14 |
| 0,25 % | 1,50 | 19 | 14 |
| 0,25 % | 2,00 | 14 | 14 |
| 0,50 % | 1,25 | 11 | 8 |
| 0,50 % | 1,50 | 9 | 8 |
| 0,50 % | 2,00 | 8 | 8 |
| 1,00 % | 1,25 | 3 | 3 |
| 1,00 % | 1,50 | 3 | 3 |
| 1,00 % | 2,00 | 3 | 3 |

Fuente: `grilla_umbrales_principal.parquet`.

## Confirmación con v3 (`confirmacion_v3.parquet`, no recalculado)

OR de lluvia (fuerte vs. no) crudo 1,29 (IC95 0,92-1,82); ajustado por laboratorio 1,38 (IC95 0,98-1,95); en la misma muestra con estación: crudo 1,68 (IC95 1,17-2,42), ajustado por estación 2,07 (IC95 1,27-3,36); Mantel-Haenszel 2,03 (IC95 1,26-3,29). Dentro de una misma estación la lluvia pesa más que en el cruce entre estaciones, coherente con que el lugar domina.

## Por qué importa

**(a) Decisión que habilita y quién la toma.** Si conviene un aviso de no bañarse tras lluvia general o focalizado: la Autoridad Sanitaria (Seremi de Salud), que fiscaliza la norma de baño (DS 144), con municipios y DIRECTEMAR/MMA para la señalización. Los datos no identifican al responsable de una descarga.

**(b) Qué se haría distinto.** Si sale que la lluvia sube el riesgo en todos lados: aviso general. Si solo en ciertos lugares/épocas (lo que muestra `lluvia_por_estrato_principal.parquet`): aviso focalizado y vigilancia reforzada solo ahí, sin gastar credibilidad en lugares donde la lluvia no cambia el riesgo.

**(c) ¿Se podía sin algoritmo?** Sí en gran parte: la tabla de riesgo con y sin lluvia fuerte por estrato (`lluvia_por_estrato_*.parquet`) responde lo central con conteos. Apriori sirve para enumerar combinaciones sin elegirlas a mano, y su resultado dominante (lugar, no lluvia) también sale de esa tabla.

**(d) ¿Ya se sabía?** Que la lluvia arrastra contaminación a la costa es conocimiento común; lo nuevo es la magnitud en % absolutos y dónde NO se distingue del azar.

**(e) Variables que faltaron.** Descargas de aguas servidas y su caudal, estado de las plantas de tratamiento, mareas y oleaje, lluvia en horas (no a 3 días), pluviómetro cercano (se descartan filas a más de 30 km), temperatura y salinidad en el momento de la muestra.

## Cautelas

- Pocos eventos: pocas reglas tienen decenas de excedencias; las tasas de estratos chicos son inestables.
- Los estratos se exploraron varios a la vez (se corrige con BH) y son asociaciones, no causas.
- El p de permutación mínimo posible es 0,0010; varias reglas lo alcanzan.
