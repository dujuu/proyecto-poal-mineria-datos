# Spec — Análisis versión 3

Reemplaza las RQ de `spec-analisis.md`. **Se reutilizan de ese spec**: §2 (escenarios de censura), §9 (contrato de resultados, como patrón), §11 (reproducibilidad) y §12 (amenazas).
Evidencia: `../exploracion_v2/research/01–07` y `../exploracion_v2/results/tablas/salida_04_lluvia.txt` (factibilidad de la lluvia).

**Hilo del artículo:** el POAL midió coliformes por 25 años y dejó de hacerlo en 2019. ¿Qué tipo de problema fecal tiene cada bahía (crónico, que se resuelve con obras, o ligado a la lluvia, que se resuelve con avisos)? ¿Y cuánto de lo que dice el dato abierto es confiable?

## 0. Decisiones
1. **RQ1:** ¿la contaminación fecal de cada estación es crónica (ocurre en tiempo seco) o depende de la lluvia previa?
2. ~~RQ2 tipología por clustering~~: eliminada el 2026-11-30 (ver §2).
3. **RQ3** (la antigua RQ4): ¿qué conclusiones del dato abierto cambian según el tratamiento de los valores bajo el LD? Incluye el `valor_criterio` del archivo oficial (LD/2) como un escenario más.
4. **Se descartan:** pesca y metales; coliformes desde la química; Puerto Cristal (es conocido; Sernageomin 2012); priorización del calendario (la vigilancia de playas es de la Seremi).
5. **Lluvia:** CR2 `cr2_prDaily_2018_ghcn` (CC0), en `../datos_externos/cr2_prdaily_2018/`. Pluviómetro: el más cercano con altura ≤ 500 m y a ≤ 30 km que tenga dato completo en la ventana. Variables: `pr1`, `pr3` y `pr7`, la lluvia acumulada de los 1, 3 y 7 días **anteriores** a la fecha (sin incluir el día de muestreo). `llovio = pr3 ≥ 1 mm`.
6. **Correcciones del pipeline**:
   - (a) Fechas de campaña → `fecha_aproximada = True` y `temporada = "desconocida"`.
   - (b) Reclasificación del LD por año.
   - (c) `unidad_incierta` en ANAM.
   Para la lluvia solo sirven las fechas exactas: se excluye `fecha_aproximada == True`.
7. **Ventanas:** RQ1 y RQ2 usan 1993–2017 con `laboratorio_norm` como control ~~(la principal es SGS 2002–2017, la completa es sensibilidad)~~ *(reemplazado por la nota de revisión de abajo)*. RQ3 usa SGS 2002–2017.
   - **Revisión 2026-12-01 (Ruling R21):** la lista base de crónicas de RQ1 (`conteo_estaciones`) usa 1993–2017 con todos los laboratorios y sin control por laboratorio; solo SGS es una variante de robustez (`solo_sgs`), no la ventana principal. Se mantiene así porque el conteo compara cada estación consigo misma y la regla necesita ≥ 10 fechas en seco: con solo SGS quedan 2.947 de las 4.112 fechas y 72 de las 153 excedencias. El laboratorio entra como control donde se estima el efecto de la lluvia (`+laboratorio` en la descomposición y el modelo mixto). La lista solo SGS (110-A-Pa, 120-A-Th, 150-A-Pa y 250-A-Vp) se informa en `rq1/relevancia.md`.
8. `SEMILLA = 20261123`.
9. **Criterio de relevancia**: todo resultado lleva `relevancia.md`.

## 1. RQ1 — ¿Crónica o por lluvia?
- **Unidad:** fecha-estación de agua de mar con coliformes y fecha exacta. `exc` = máximo entre profundidades > 1000 NMP/100 ml. La censura `der` (>1600) cuenta como positiva si su valor ≥ umbral; si no, es indeterminada (Ruling R9). La `izq` con `ld ≤ 1000` es negativa; con `ld > 1000` es NaN.
- **Datos de factibilidad (exploración):** 4.112 fechas-estación con fecha exacta y 153 excedencias. El 87 % tiene lluvia (151 de 153 excedencias); el pluviómetro está a una mediana de 5,8 km.
- **Análisis:**
  1. **Global:** tasa de excedencia con y sin `llovio`, con IC de Wilson; dosis-respuesta en categorías de `pr3` (0, 1–10, > 10 mm); y la **fracción de excedencias que ocurre en seco**.
  2. **Por estación:** logística bayesiana mixta `exc ~ llovio + C(laboratorio_norm)` con intercepto aleatorio por estación y **pendiente aleatoria de `llovio` por estación**. De ahí, por estación: `p_seco` (probabilidad en seco, para SGS) y `or_lluvia` (OR de la lluvia), cada uno con IC 95 %.
  3. **Atribución:** estación **crónica** si el IC de `p_seco` está sobre 0,05; **ligada a lluvia** si el IC de `log(or_lluvia)` está sobre 0. Puede ser ambas cosas.
- **Lectura para decidir:**
  - Crónica → fiscalizar descargas y revisar el emisario o colector (SISS, sanitaria).
  - Por lluvia → aviso de no bañarse X días después de llover (Seremi de Salud).
  - **El X sale de los datos:** se compara `pr1`, `pr3` y `pr7`, y se toma la ventana con la mayor asociación.
- **Robustez:**
  - Radio del pluviómetro de 10 y 30 km.
  - Umbral de lluvia de 1 y 5 mm.
  - Umbral de excedencia de 500, 1000 y 2000.
  - Solo SGS frente a la serie completa.
  - Solo superficie frente al máximo entre profundidades.
  - Sin los conflictos de duplicados.
- **Limitaciones:**
  - El pluviómetro no está en la bahía.
  - El muestreo podría evitar los días de lluvia (sesgo de selección): se informa la fracción de muestras con lluvia contra la climatología del mismo pluviómetro en los mismos meses.
  - No hay caudal ni descargas.

## 2. Revisión 2026-11-30
Resultados reales de RQ1: el 64 % de las excedencias ocurre en seco (el 69,7 % de las muestras son en seco), la lluvia sube poco la excedencia (3,9 % frente a 5,0 %, Fisher p = 0,15; OR ajustado 1,63), ninguna ventana de lluvia es significativa y solo 1 estación queda "por lluvia". **La rama "aviso por lluvia" no tiene utilidad demostrada y la tipología por clustering quedaría en dos grupos que una regla simple ya separa.** Decisión:
- **Se elimina la tipología por clustering** (antigua RQ2). RQ1 absorbe la priorización.
- **RQ1 queda así:** ¿en qué estaciones la contaminación fecal es crónica (persiste en tiempo seco) y cuánto agrega la lluvia al riesgo? Herramienta principal: **conteo por estación con IC de Wilson** (estación crónica si tiene ≥ 10 fechas en seco y el IC de Wilson de la tasa en seco tiene límite inferior > 0,05). El modelo mixto de la Tarea 7 se usa solo para (i) el efecto de la lluvia ajustado y (ii) contrastar la lista (Jaccard entre conjuntos de crónicas). El efecto de la lluvia se descompone en crudo, ajustado por laboratorio y ajustado por estación (GLM con y sin cada término, más Mantel-Haenszel por estación), para no atribuir al laboratorio lo que es efecto de composición.
- **Salida para decidir:** tabla priorizada de estaciones crónicas con intervención "fiscalizar descargas / revisar colector o emisario" (SISS, sanitaria) y con la recomendación de reincorporar los coliformes al POAL en esas estaciones (DIRECTEMAR), porque el POAL dejó de medirlos en 2019.
  - **Revisión 2026-12-01 (Ruling R22):** una crónica cuyo límite inferior del IC de Wilson queda a menos de 0,01 sobre el umbral (`MARGEN_LIMITE`) lleva la acción "Límite: confirmar con nuevas mediciones antes de fiscalizar", antes que las demás reglas, porque con ~73 estaciones evaluadas se esperan ~1,8 crónicas por azar (`rq1/atributos.json`, `prioridad.multiplicidad`). Las demás: "Fiscalizar" si hubo excedencias desde 2012 y "Volver a medir antes de fiscalizar" si no las hubo o no hay datos desde 2012.
- **La antigua RQ3 (multiverso del <LD) pasa a ser RQ2.**

## 3. RQ2 (antes RQ3) — ¿Qué del dato abierto es falso por el tratamiento del <LD?
Escenarios: `oficial` (el `valor_criterio` del CSV del MMA: LD/2 redondeado), `ld`, `ld2`, `ldraiz2`, `na`, `binario` y `recensura` (re-censura al p95 de los LD de la variable). Referencia: `recensura`, porque es la única que no depende de que el LD cambie.

| Análisis | Conclusión que se compara |
|---|---|
| Tendencias por estación (Mann-Kendall sobre la mediana anual, SGS 2002–2017, FDR 0,05) | Estaciones con "mejora" o "empeora" significativa |
| Correlaciones de Spearman del panel 2007–2011 | Pares con \|ρ\| ≥ 0,3 y su signo |
| Ranking de bahías por mediana de Cu, Zn y Pb total | Solapamiento del top 10 |
| RQ1 (`exc`) | Se espera invariante (invariante por construcción) |

Salida: el % de conclusiones que cambian respecto de `recensura`, por análisis y escenario, con ejemplos concretos (por ejemplo, "aceites y grasas mejora en N estaciones con `oficial`, y en M con `recensura`").

## 4. App Streamlit (solo lee `resultados/v3/`)
1. Presentación (el problema, las 2 RQ y para quién sirve cada una).
2. Datos y calidad (censura, fechas de campaña, laboratorios, lluvia disponible).
3. RQ1: dónde es crónica (tabla priorizada y mapa con IC de Wilson; efecto de la lluvia crudo y ajustado; contraste conteo frente a modelo).
4. RQ2: qué cambia según el tratamiento del <LD.
5. Conclusiones y limitaciones.
