# RQ1 — Criterio de relevancia

> Tarea 8 (2026-11-30), números de la corrida con datos reales: umbral 1000 NMP/100 ml, capa
> max, fechas exactas, pluviómetro ≤ 30 km, `llovio` = pr3 ≥ 1 mm. Son 3.565 fechas-estación
> con dato de lluvia (pr3), 1.082 de ellas con lluvia, y 151 excedencias (se descartan 547
> fechas sin pr3).
> **Tarea 11:** revisado con la corrida final `uv run python -m poal.analisis.v3` (77 s; ver
> `meta.json`). Cada número de este archivo que está en `rq1/*.parquet`, `rq1/*.json`,
> `robustez.parquet` o `robustez_detalle.json` coincide con esa corrida. Se corrigieron la
> temporada de baño (punto 2), la etiqueta de las estaciones del riesgo absoluto (56, no 55) y
> se agregó cómo se mueve el OR en la robustez.
> La Tarea 9 agrega la robustez con 8 variantes (`robustez.py`, misma corrida real, 52 s); los
> bloques "Robustez" de cada punto son suyos. En ellos, las fechas y excedencias de cada variante
> se cuentan sobre toda su tabla (base: 4.112 fechas y 153 excedencias); el análisis con lluvia de
> la Tarea 8 usa las 151 excedencias que tienen pr3.
> **Revisión final (2026-12-01):** la descomposición agrega el OR crudo sobre la misma muestra
> que el ajuste por estación (`crudo_misma_muestra`), y la priorización manda a "Límite" a las
> crónicas cuyo límite inferior del IC queda a menos de 0,01 sobre el umbral (Puerto Montt).
> Las cifras nuevas salen de `rq1/descomposicion.parquet`, `rq1/prioridad.parquet` y
> `rq1/atributos.json` (`prioridad.multiplicidad`).

1. **Qué decisión habilita y quién la toma.** La SISS y la sanitaria deciden dónde fiscalizar descargas y revisar el colector o el emisario en tiempo seco. DIRECTEMAR decide dónde reincorporar los coliformes fecales al POAL, que dejó de medirlos en 2019. Por conteo salen 5 estaciones crónicas (≥ 10 fechas en seco y límite inferior del IC de Wilson > 0,05):
   - 250-A-Vp Bellavista: 9/30 en seco
   - 150-A-Pa Sur Túnel Bustamante: 8/36
   - 110-A-Pa Punta Cardones: 6/36
   - 140-A-Vp Desembocadura Marga-Marga: 6/37
   - 040-A-Pm Puerto Montt, Frente Sitio 1: 2/11

   Estas 5 estaciones suman 44 de las 151 excedencias.

   Tabla de prioridad (`tabla_prioridad`; "reciente" = año ≥ 2012, todas las fechas):

   | Estación | En seco | Recientes (k/n) | Último año con exc | Intervención |
   |---|---|---|---|---|
   | 250-A-Vp Bellavista | 9/30 | 0/7 | 2011 | Volver a medir antes de fiscalizar (sin excedencias desde 2012) |
   | 150-A-Pa Sur Túnel Bustamante | 8/36 | 3/8 | 2017 | Fiscalizar descargas y revisar colector/emisario |
   | 110-A-Pa Punta Cardones | 6/36 | 0/8 | 2011 | Volver a medir antes de fiscalizar (sin excedencias desde 2012) |
   | 140-A-Vp Marga-Marga | 6/37 | 0/8 | 2011 | Volver a medir antes de fiscalizar (sin excedencias desde 2012) |
   | 040-A-Pm Puerto Montt | 2/11 | 2/9 | 2017 | Límite: confirmar con nuevas mediciones antes de fiscalizar |

   En las cinco, el responsable es "SISS / sanitaria" y la recomendación es reincorporar los coliformes fecales al POAL en esa estación.

   **Robustez de la lista (8 variantes: radio 10 km, lluvia 5 mm, umbral 500 y 2000, solo SGS, solo superficie, sin conflictos de duplicados).** El número de crónicas va de 2 (umbral 2000) a 9 (umbral 500). Cuántas veces es crónica cada estación:

   | Estación | Variantes en que es crónica | Dónde deja de serlo |
   |---|---|---|
   | 250-A-Vp Bellavista | 8 de 8 | en ninguna |
   | 150-A-Pa Sur Túnel Bustamante | 7 de 8 | umbral 2000 |
   | 140-A-Vp Marga-Marga | 7 de 8 | solo SGS |
   | 110-A-Pa Punta Cardones | 6 de 8 | umbral 2000 y solo superficie |
   | 040-A-Pm Puerto Montt | 4 de 8 | umbral 2000, solo SGS, solo superficie y sin conflictos |

   El núcleo estable (7 o más de 8) son Bellavista, Sur Túnel Bustamante y Marga-Marga. Punta Cardones y Puerto Montt dependen de la definición, y por eso se listan, pero no como seguras. Entran en alguna variante, pero no en la base: 050-A-Pa (radio 10 km y umbral 500), 120-A-Sa (umbral 500 y solo superficie), 050-A-Iq y 040-A-Sv (umbral 500) y 120-A-Th Talcahuano (solo SGS).

   La lista base usa 1993–2017 con todos los laboratorios (ver la nota de revisión del spec, § 0.7). Con solo SGS (2002–2017) la lista es 110-A-Pa, 120-A-Th, 150-A-Pa y 250-A-Vp: sale Marga-Marga y Puerto Montt, y entra Talcahuano.
2. **Qué haría distinto si sale A y qué si sale B.**
   - Si una estación es crónica, se fiscaliza la fuente en tiempo seco: no hace falta esperar lluvia.
   - Si no lo es, no se prioriza.
   - La lista se compone de datos históricos (1993–2017). Bellavista, Marga-Marga y Punta Cardones no tienen excedencias desde 2012 (0/7, 0/8 y 0/8), así que la acción que corresponde es **volver a medir antes de fiscalizar**. Sur Túnel Bustamante (3/8) tiene excedencias recientes: **fiscalizar**. Puerto Montt también las tiene (2/9), pero está en el **límite** (límite inferior del IC 0,0514, a menos de 0,01 sobre el umbral; ver el punto 5): **confirmar con nuevas mediciones antes de fiscalizar**.
   - **La lluvia tiene un efecto real dentro de la estación, pero no alcanza para un sistema de aviso general.**
     - Comparando cada estación consigo misma, la lluvia (pr3 ≥ 1 mm) aproximadamente duplica la odds de excedencia: OR 2,07 (IC 1,27–3,36) con efecto fijo de estación; 2,03 (1,26–3,29) por Mantel-Haenszel. La significancia de Mantel-Haenszel se pierde en 2 de las 8 variantes de robustez (ver abajo).
     - En riesgo absoluto, en la estación mediana de las 56 que tienen al menos una excedencia (en seco o con lluvia) y al menos una fecha en seco, la tasa en seco es 5,4 % y con lluvia pasa a 10,6 % (IC 6,8–16,1 %; +5 puntos), aplicando el OR de 2,07 a la odds en seco (10,4 % con el OR de Mantel-Haenszel). En la mediana de las crónicas pasa del 18,2 % al 31,5 % (IC 22,0–42,7 %; +13 puntos).
     - Sobre el aviso general ("no bañarse tras lluvia"): en una estación típica, 9 de cada 10 días con lluvia no superan la norma. En temporada de baño (diciembre a marzo; las crónicas no tienen fechas de enero) hay 5 fechas con lluvia de 40 en las crónicas, y las 5 son de Puerto Montt (5 de 9). Las cuatro crónicas de Valparaíso (Bellavista, Marga-Marga, Sur Túnel Bustamante y Punta Cardones) tienen 0 de 31: allí el aviso no se habría activado nunca en temporada.
     - **Aviso general por lluvia en todas las playas: sin utilidad demostrada** (se mantiene el Ruling R10). En la estación típica la lluvia lleva el riesgo de cerca de 5 % a cerca de 11 %: 9 de cada 10 días con lluvia siguen bajo la norma, y la autoridad no haría nada distinto que se pueda defender con estos números.
     - En las crónicas, el riesgo en seco (18 %) ya justifica actuar sobre la fuente. La lluvia lo aumenta, pero no cambia qué se hace.
     - Uso defendible: un **aviso precautorio solo en las estaciones crónicas** después de lluvia, donde el riesgo llega a cerca de 1 en 3. En temporada de baño, con estos datos, solo se habría activado en Puerto Montt. Ese aviso supone que el OR es igual en todas las estaciones, lo que es compatible con la SD de la pendiente aleatoria del mixto (0,30), pero no está probado estación por estación.
     - **Ventana de "X días" para el aviso: sin utilidad demostrada.** Ninguna ventana de días está respaldada como "X días": la comparación por ventanas fue cruda, y por lo tanto diluida.
     - **Robustez del efecto de la lluvia:** el OR de Mantel-Haenszel va de 1,60 a 2,57 en las 8 variantes, siempre sobre 1, y es significativo (p < 0,05) en 6. La significancia se pierde con radio de 10 km (OR 1,66, p 0,072) y con umbral 2000 (OR 1,60, p 0,21), y se mantiene con solo SGS (OR 2,57, p 0,0057; 2.947 fechas y 72 excedencias) y con solo superficie (OR 1,92, p 0,023; 2.818 fechas y 120 excedencias). Solo SGS tiene menos fechas y menos excedencias que el umbral 2000 (4.087 fechas y 77 excedencias) y conserva la significancia, así que el tamaño de la muestra no explica el patrón. Lo que acompaña a la pérdida de significancia es un OR puntual más bajo: 1,60–1,66 en las dos variantes que la pierden, frente a 2,57 con solo SGS. No se identificó por qué el OR baja en esas dos variantes. El OR crudo solo es significativo con lluvia ≥ 5 mm (OR 1,58, p 0,015). La dirección del efecto es estable (OR > 1 en las 8 variantes); su significancia no. No mueve la decisión: el aviso por lluvia sigue siendo solo precautorio y solo en las crónicas.
3. **¿Se podía responder sin el algoritmo?** Sí, y es lo que se usa: la lista sale de contar con IC de Wilson.
   - **Comparación con el modelo mixto:** Jaccard 0,50 (4 estaciones en común: 250-A-Vp, 150-A-Pa, 140-A-Vp y 040-A-Pm; 5 por conteo y 7 por el modelo). El modelo agrega 030-A-Ar, 010-A-Sv y 010-A-Th, que tienen 7, 3 y 5 fechas en seco; las dos primeras solo se midieron entre 1994 y 1996. El conteo agrega 110-A-Pa, que tiene 6/36 en seco. El modelo no aporta una lista mejor.
   - **Robustez del contraste:** el Jaccard es 0,50 en la base (justo en el borde de 0,5) y con lluvia ≥ 5 mm. En las otras 6 variantes baja a entre 0,17 y 0,43 (radio 10 km 0,25; umbral 500 0,43; umbral 2000 0,33; solo SGS 0,40; solo superficie 0,17; sin conflictos 0,38). El modelo mixto no concuerda con el conteo de forma estable, así que no hay razón para reemplazar el conteo, que es más simple.
   - **Descomposición del OR de la lluvia:**

     | Ajuste | Fechas (estaciones) | OR | IC | p |
     |---|---|---|---|---|
     | Crudo | 3.565 (217) | 1,29 | 0,92–1,82 | 0,14 |
     | + laboratorio | 3.565 (217) | 1,38 | 0,98–1,95 | 0,07 |
     | Crudo en la misma muestra que + estación | 1.289 (57) | 1,68 | 1,17–2,42 | 0,005 |
     | + estación | 1.289 (57) | 2,07 | 1,27–3,36 | 0,003 |
     | Mantel-Haenszel por estación | 2.613 (149) | 2,03 | 1,26–3,29 | 0,004 |

     El crudo y el ajustado por estación no se calculan sobre la misma muestra, así que el paso de 1,29 a 2,07 tiene dos partes:
     1. **Restringir** a las 57 estaciones con fechas con y sin excedencia (las únicas que informan el efecto dentro de la estación): el OR crudo sube de 1,29 a 1,68 (IC 1,17–2,42; p 0,005).
     2. **Ajustar por estación** en esa misma muestra: de 1,68 a 2,07.

     El laboratorio no lo mueve. Los dos pasos son efectos de composición: las estaciones donde más llueve tienen menos excedencias. En el primero, las 160 estaciones que quedan fuera (2.276 fechas) tienen el 31,9 % de sus fechas con lluvia y solo 7 excedencias (0,3 %; todas de 030-A-Ar), y las 57 incluidas (1.289 fechas), el 27,5 % con lluvia y 144 excedencias. En el segundo, ajustar por estación separa esa diferencia entre estaciones (Spearman −0,26 entre la tasa en seco y la fracción de fechas con lluvia) del efecto dentro de cada una. Dentro de cada estación, la lluvia duplica la odds (OR ≈ 2).
   - Este efecto dentro de cada estación es real, pero **solo 57 estaciones tienen fechas con y sin excedencia** y lo informan (58 tienen alguna excedencia; 030-A-Ar las tiene todas). Además, parte de una base baja.
4. **¿Ya se sabía?**
   - Que las playas urbanas de Valparaíso y Viña del Mar (Marga-Marga) tienen problemas fecales asociados a colectores y emisarios es conocido. Viene de estudios antiguos y del estado del arte de la propuesta; la fuente no se verificó en esta tarea.
   - Lo nuevo es la cuantificación con los datos del POAL: qué estaciones superan el umbral en tiempo seco con un IC que excluye el 5 %, y que tres de ellas no tienen excedencias desde 2012.
   - También es nuevo que el efecto global de la lluvia aparece solo al comparar dentro de cada estación, y no por el laboratorio.
   - La estabilidad de la lista frente a las 8 variantes es un resultado propio de este análisis; no se buscó una referencia externa con la que compararla.
5. **Variables que faltaron y cómo podrían cambiar la conclusión.**
   - **Rebalses y caudal de colectores y de los esteros**, como el Marga-Marga. Un rebalse en seco convertiría lo "crónico" en eventos puntuales.
   - **Obras de saneamiento con fecha**, como emisarios nuevos. Podrían explicar que no haya excedencias desde 2012 en Valparaíso.
   - Datos posteriores a 2017: el POAL dejó de medir coliformes en 2019.
   - Marea y oleaje.
   - Un pluviómetro en la propia bahía (la mediana de distancia es de unos 6 km).
   - En el norte casi no hay fechas con lluvia: 0,3 % en la macrozona norte y 3,7 % en el norte chico. El efecto de la lluvia no se puede evaluar allí.
   - Las estaciones con menos de 10 fechas en seco no entran en la lista, aunque tengan muchas excedencias: Arica 030-A-Ar (7/7), Talcahuano 010-A-Th (2/5 en seco y 4/9 desde 2013). Talcahuano es la candidata más clara a volver a medir.
   - **Multiplicidad.** La regla se aplica a 73 estaciones con al menos 10 fechas en seco. Si todas tuvieran la tasa base en seco (97/2.483 = 3,9 %), se esperarían 1,8 crónicas por azar (suma, sobre esas 73, de la probabilidad binomial de que el límite inferior de Wilson supere 0,05). Puerto Montt 040-A-Pm (2/11, límite inferior 0,0514) no se distingue de la tasa base (P(X ≥ 2 | n = 11, p = 3,9 %) = 0,066) y es crónica solo en 4 de 8 variantes; las otras cuatro tienen p ≤ 0,003. Por eso la priorización la deja en "Límite: confirmar con nuevas mediciones antes de fiscalizar" (regla: límite inferior a menos de 0,01 sobre el umbral). Las cifras están en `rq1/atributos.json` (`prioridad.multiplicidad`) y en la columna `p_tasa_base` de `rq1/prioridad.parquet`.
   - **Robustez:** el radio de 10 km deja sin pluviómetro 1.470 de 4.112 fechas (con 30 km eran 547), y "solo SGS" conserva 2.947 fechas con 72 excedencias. La significancia del efecto de la lluvia se pierde con radio de 10 km y con umbral 2000, pero no con solo SGS ni con solo superficie; el tamaño de la muestra no explica ese patrón: en las dos que la pierden el OR de Mantel-Haenszel baja a 1,66 (radio 10 km) y 1,60 (umbral 2000), y con solo SGS sube a 2,57. Un pluviómetro en la bahía, el caudal o los rebalses permitirían distinguir si el OR ≈ 2 es efecto real o de la distancia al pluviómetro.
