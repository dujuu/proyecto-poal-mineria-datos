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

Reglas de lugar/época sin lluvia (riesgos absolutos, `reglas_principal.parquet`):
- `macrozona=centro` (n=348, 31 excedencias): de 1,8 % sin el antecedente a 8,9 % con él (base 2,8 %), lift 3,17, q 0,001.
- `estacion_anio=primavera & macrozona=centro` (n=150, 17 excedencias): de 2,3 % sin el antecedente a 11,3 % con él (base 2,8 %), lift 4,03, q 0,001.
- `macrozona=centro & tipo_sitio=abierto` (n=120, 25 excedencias): de 1,9 % sin el antecedente a 20,8 % con él (base 2,8 %), lift 7,41, q 0,001.
- `estacion_anio=primavera & macrozona=centro & tipo_sitio=abierto` (n=47, 14 excedencias): de 2,3 % sin el antecedente a 29,8 % con él (base 2,8 %), lift 10,59, q 0,001.

## Riesgo con lluvia fuerte por estrato (EXPLORATORIO, no planificado)

Tabla post hoc, estratos superpuestos (un mismo episodio cuenta en estación, macrozona y tipo de sitio), con corrección BH solo entre estratos mostrados. Solo estratos con >= 30 muestras con y sin lluvia fuerte; el resto está en `lluvia_por_estrato_todos_principal.parquet`.

| estrato | n lluvia fuerte | episodios | riesgo con lluvia fuerte | n sin | episodios | riesgo sin | q |
|---|---|---|---|---|---|---|---|
| total=todos | 325 | 19 | 5,8 % | 2164 | 51 | 2,4 % | 0,008 |
| estacion_anio=invierno | 66 | 8 | 12,1 % | 274 | 5 | 1,8 % | 0,008 |
| estacion_anio=otono | 126 | 5 | 4,0 % | 702 | 17 | 2,4 % | 0,404 |
| estacion_anio=primavera | 109 | 6 | 5,5 % | 923 | 25 | 2,7 % | 0,258 |
| macrozona=austral | 78 | 1 | 1,3 % | 308 | 1 | 0,3 % | 0,404 |
| macrozona=centro_sur | 55 | 8 | 14,5 % | 350 | 13 | 3,7 % | 0,012 |
| macrozona=insular | 33 | 0 | 0,0 % | 97 | 0 | 0,0 % | 1,000 |
| macrozona=sur | 136 | 7 | 5,1 % | 175 | 4 | 2,3 % | 0,316 |
| tipo_sitio=abierto | 209 | 9 | 4,3 % | 1155 | 30 | 2,6 % | 0,294 |
| tipo_sitio=portuario | 48 | 4 | 8,3 % | 410 | 9 | 2,2 % | 0,094 |

Prueba de heterogeneidad (razón de verosimilitud de la interacción lluvia fuerte x factor, regresión logística; niveles con episodios en ambas celdas; `heterogeneidad_principal.parquet`): estacion_anio p = 0,116; macrozona p = 0,885; tipo_sitio p = 0,100. Ninguna es < 0,05: no hay evidencia formal de que el efecto de la lluvia difiera entre estratos, lo que obliga a leer la tabla como indicios.

Punto ciego: en la macrozona centro solo hay 13 muestras con lluvia fuerte (3 episodios; 23,1 % vs 8,4 % sin lluvia fuerte); quedó fuera de la tabla por el mínimo de 30, así que no se evaluó la lluvia donde el riesgo base es mayor.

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

Nota: la descomposición de v3 usa la muestra 1993-2017 (3565 filas), no la ventana SGS 2002-2017 de las reglas.

OR de lluvia (fuerte vs. no) crudo 1,29 (IC95 0,92-1,82); ajustado por laboratorio 1,38 (IC95 0,98-1,95); en la misma muestra con estación: crudo 1,68 (IC95 1,17-2,42), ajustado por estación 2,07 (IC95 1,27-3,36); Mantel-Haenszel 2,03 (IC95 1,26-3,29). Dentro de una misma estación la lluvia pesa más que en el cruce entre estaciones, coherente con que el lugar domina.

## Por qué importa

**(a) Decisión que habilita y quién la toma.** Si conviene un aviso de no bañarse tras lluvia general o focalizado: la Autoridad Sanitaria (Seremi de Salud), que fiscaliza la norma de baño (DS 144), con municipios y DIRECTEMAR/MMA para la señalización. Los datos no identifican al responsable de una descarga.

**(b) Qué se haría distinto.** Si sale que la lluvia sube el riesgo en todos lados: aviso general. Si solo en ciertos lugares/épocas (lo que muestra `lluvia_por_estrato_principal.parquet`): aviso focalizado y vigilancia reforzada solo ahí, sin gastar credibilidad en lugares donde la lluvia no cambia el riesgo.

**(c) ¿Se podía sin algoritmo?** Sí en gran parte: la tabla de riesgo con y sin lluvia fuerte por estrato (`lluvia_por_estrato_*.parquet`) responde lo central con conteos. Apriori sirve para enumerar combinaciones sin elegirlas a mano, y su resultado dominante (lugar, no lluvia) también sale de esa tabla.

**(d) ¿Ya se sabía?** Que la lluvia arrastra contaminación a la costa es conocimiento común; lo nuevo es la magnitud en % absolutos y dónde NO se distingue del azar.

**(e) Variables que faltaron.** Descargas de aguas servidas y su caudal, estado de las plantas de tratamiento, mareas y oleaje, lluvia en horas (no a 3 días), pluviómetro cercano (se descartan filas sin pluviómetro a {RADIO_KM:.0f} km o menos), temperatura y salinidad en el momento de la muestra.

## Cautelas

- Pocos eventos: 70 excedencias en el análisis principal; las tasas de estratos chicos son inestables.
- La permutación de `excede=si` entre filas ignora el agrupamiento por estación y año: los p son anticonservadores.
- Los estratos se exploraron varios a la vez (se corrige con BH) y son asociaciones, no causas.
- El p de permutación mínimo posible es 0,0010; varias reglas lo alcanzan.
