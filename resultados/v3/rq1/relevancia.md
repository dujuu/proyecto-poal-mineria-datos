# RQ1 — Criterio de relevancia

> Tarea 8 (2026-11-30), números de la corrida con datos reales: umbral 1000 NMP/100 ml, capa
> max, fechas exactas, pluviómetro ≤ 30 km, `llovio` = pr3 ≥ 1 mm. Son 3.565 fechas-estación
> con lluvia y 151 excedencias (se descartan 547 fechas sin pr3). La Tarea 11 revisa este
> archivo con la corrida final.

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
   | 040-A-Pm Puerto Montt | 2/11 | 2/9 | 2017 | Fiscalizar descargas y revisar colector/emisario |

   En las cinco, el responsable es "SISS / sanitaria" y la recomendación es reincorporar los coliformes fecales al POAL en esa estación.
2. **Qué haría distinto si sale A y qué si sale B.**
   - Si una estación es crónica, se fiscaliza la fuente en tiempo seco: no hace falta esperar lluvia.
   - Si no lo es, no se prioriza.
   - La lista se compone de datos históricos (1993–2017). Bellavista, Marga-Marga y Punta Cardones no tienen excedencias desde 2012 (0/7, 0/8 y 0/8), así que la acción que corresponde es **volver a medir antes de fiscalizar**. Sur Túnel Bustamante (3/8) y Puerto Montt (2/9) sí tienen excedencias recientes: **fiscalizar**.
   - **La lluvia tiene un efecto real dentro de la estación, pero no alcanza para un sistema de aviso general.**
     - Comparando cada estación consigo misma, la lluvia (pr3 ≥ 1 mm) aproximadamente duplica la odds de excedencia: OR 2,07 (IC 1,27–3,36) con efecto fijo de estación; 2,03 (1,26–3,29) por Mantel-Haenszel.
     - En riesgo absoluto, en la estación mediana de las 55 que tienen excedencias y fechas en seco, la probabilidad pasa del 5,3 % en seco al 10,3 % con lluvia (IC 6,6–15,7 %; +5 puntos). En la mediana de las crónicas pasa del 18,2 % al 31,5 % (IC 22,0–42,7 %; +13 puntos).
     - Sobre el aviso general ("no bañarse tras lluvia"): en una estación típica, 9 de cada 10 días con lluvia no superan la norma. En temporada de baño casi no llueve en las crónicas de Valparaíso (dic, feb y mar: 5 de 40 fechas con lluvia), así que el aviso rara vez se activaría.
     - En las crónicas, el riesgo en seco (18 %) ya justifica actuar sobre la fuente. La lluvia lo aumenta, pero no cambia qué se hace.
     - Uso defendible: un **aviso precautorio solo en las estaciones crónicas** después de lluvia, donde el riesgo llega a cerca de 1 en 3. Ese aviso supone que el OR es igual en todas las estaciones, lo que es compatible con la SD de la pendiente aleatoria del mixto (0,30), pero no está probado estación por estación.
     - Ninguna ventana de días está respaldada como "X días": la comparación por ventanas fue cruda, y por lo tanto diluida.
3. **¿Se podía responder sin el algoritmo?** Sí, y es lo que se usa: la lista sale de contar con IC de Wilson.
   - **Comparación con el modelo mixto:** Jaccard 0,50 (4 estaciones en común: 250-A-Vp, 150-A-Pa, 140-A-Vp y 040-A-Pm; 5 por conteo y 7 por el modelo). El modelo agrega 030-A-Ar, 010-A-Sv y 010-A-Th, que tienen 7, 3 y 5 fechas en seco; las dos primeras solo se midieron entre 1994 y 1996. El conteo agrega 110-A-Pa, que tiene 6/36 en seco. El modelo no aporta una lista mejor.
   - **Descomposición del OR de la lluvia:**

     | Ajuste | OR | IC | p |
     |---|---|---|---|
     | Crudo | 1,29 | 0,92–1,82 | 0,14 |
     | + laboratorio | 1,38 | 0,98–1,95 | 0,07 |
     | + estación | 2,07 | 1,27–3,36 | 0,003 |
     | Mantel-Haenszel por estación | 2,03 | 1,26–3,29 | 0,004 |

     El efecto lo destapa la **estación**, no el laboratorio. Es un efecto de composición: las estaciones donde más llueve (el sur) tienen menos excedencias, con Spearman −0,26 entre la tasa en seco y la fracción de fechas con lluvia. En cambio, dentro de cada estación, la lluvia duplica la odds (OR ≈ 2).
   - Este efecto dentro de cada estación es real, pero **solo 57 estaciones tienen alguna excedencia** que lo informe. Además, parte de una base baja.
4. **¿Ya se sabía?**
   - Que las playas urbanas de Valparaíso y Viña del Mar (Marga-Marga) tienen problemas fecales asociados a colectores y emisarios es conocido. Viene de estudios antiguos y del estado del arte de la propuesta; la fuente no se verificó en esta tarea.
   - Lo nuevo es la cuantificación con los datos del POAL: qué estaciones superan el umbral en tiempo seco con un IC que excluye el 5 %, y que tres de ellas no tienen excedencias desde 2012.
   - También es nuevo que el efecto global de la lluvia aparece solo al comparar dentro de cada estación, y no por el laboratorio.
5. **Variables que faltaron y cómo podrían cambiar la conclusión.**
   - **Rebalses y caudal de colectores y de los esteros**, como el Marga-Marga. Un rebalse en seco convertiría lo "crónico" en eventos puntuales.
   - **Obras de saneamiento con fecha**, como emisarios nuevos. Podrían explicar que no haya excedencias desde 2012 en Valparaíso.
   - Datos posteriores a 2017: el POAL dejó de medir coliformes en 2019.
   - Marea y oleaje.
   - Un pluviómetro en la propia bahía (la mediana de distancia es de unos 6 km).
   - En el norte casi no hay fechas con lluvia: 0,3 % en la macrozona norte y 3,7 % en el norte chico. El efecto de la lluvia no se puede evaluar allí.
   - Las estaciones con menos de 10 fechas en seco no entran en la lista, aunque tengan muchas excedencias: Arica 030-A-Ar (7/7), Talcahuano 010-A-Th (2/5 en seco y 4/9 desde 2013). Talcahuano es la candidata más clara a volver a medir.
