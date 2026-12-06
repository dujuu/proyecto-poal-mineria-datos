# Calidad de datos: ¿mejoró el mar entre 2002 y 2017, o cambió la forma de medir? Relevancia

Base: 1.463 series estación × variable de agua de mar (SGS 2002-2017, >= 8 años, al menos un valor detectado; `vista_p3`). Cada serie se evalúa en 5 tratamientos del <LD (oficial, ld, ld2, na, recensura) con la mediana anual: pendiente de Theil-Sen (IC95), regresión lineal de log(valor) contra el año (R²) y Mann-Kendall con Benjamini-Hochberg dentro de cada tratamiento (q < 0,05). Una serie es evaluable en un tratamiento si tiene >= 8 años con dato en él. `posible_artefacto_ld`: la mediana anual del LD (filas censuradas, >= 3 años) baja (pendiente de Theil-Sen < 0) y esa baja es significativa o la serie está censurada en más del 50 %, salvo que la serie igual baje significativamente en `recensura` 2002-2017 (el tratamiento con LD común, pensado justamente para quitar el efecto de un LD que cambia); esa excepción quita 65 banderas (`resumen_categorias.parquet`, columna `artefacto_quitado_por_recensura`). Repetición independiente en 2005-2017 (LD común de `recensura` y BH recalculados en ese período). Sin azar: no se usa semilla.

## Resultados

- Categorías (`resumen_categorias.parquet`): mejora robusta 0, empeora robusta 0, sin tendencia 434, depende del tratamiento 182, no evaluable en todos 847.
- Mejoras creíbles: 0; con el criterio relajado (ver la sección de sensibilidad): 0.
- El archivo oficial muestra 373 bajas significativas; razones (no excluyentes) por las que no se pueden confirmar (`mejoras_oficial_razones.parquet`):

| razon | n | pct |
|---|---|---|
| mejoras en el archivo oficial | 373 | 100,0 |
| no baja en los 5 tratamientos | 373 | 100,0 |
|   cambia de signo según el tratamiento | 146 | 39,1 |
|   sin datos suficientes en algún tratamiento | 227 | 60,9 |
| el límite de detección bajó en la serie | 359 | 96,2 |
|   y no baja con el LD común (posible artefacto del LD) | 294 | 78,8 |
| no sigue bajando en 2005-2017 | 373 | 100,0 |
|   sin datos suficientes en 2005-2017 | 266 | 71,3 |
|   evaluable en 2005-2017 y sin baja significativa | 107 | 28,7 |
| mejora creíble | 0 | 0,0 |
| mejora creíble (criterio relajado) | 0 | 0,0 |

- De las 107 mejoras del archivo oficial que sí se pueden evaluar en 2005-2017, 104 siguen con pendiente negativa en el archivo oficial pero sin significancia (`tendencias.parquet`): la serie corta tiene menos potencia, así que en ellas no se confirma la mejora; no se demuestra que haya desaparecido.
- Tendencias por tratamiento, 2002-2017 (`tendencias.parquet`). El tratamiento `na` (solo detectados) casi nunca reúne 8 años en las variables muy censuradas, y `ld`/`ld2`/`recensura` pierden las filas con LD no informativo (quedan en NaN), por eso evalúan menos series que `oficial`:

| escenario | evaluables | bajan | suben |
|---|---|---|---|
| oficial | 1463 | 373 | 5 |
| ld | 1003 | 218 | 6 |
| ld2 | 1003 | 192 | 4 |
| na | 452 | 0 | 0 |
| recensura | 1003 | 70 | 0 |

## Sensibilidad: qué pasa sin exigir el tratamiento `na`

Que no haya ninguna mejora robusta está forzado por la definición: `na` (solo detectados) no muestra ninguna baja significativa (0 de 452 series evaluables), así que ninguna serie puede bajar en los 5. Por eso se repite sin exigir los 5: una serie cuenta si tiene >= 3 tratamientos evaluables y baja significativamente en todos ellos (una serie evaluable solo en `oficial` no cuenta). Resultado (`sensibilidad_sin_na.parquet`): 69 series (cromo total 35, cadmio total 15, plomo total 11, amonio 7 y sólidos en suspensión 1); como referencia, 70 series bajan en `recensura`. De esas 69: en 64 el LD también cae, y 0 quedan con bandera de artefacto (las demás también bajan con el LD común); 61 no se pueden evaluar en 2005-2017 y las 8 que sí se pueden evaluar no se confirman (0 confirmadas). Mejoras creíbles con este criterio: 0. La restricción que manda no es `na` ni la bandera del LD, sino que no se pueden evaluar después de 2005: los metales totales se dejan de medir en 2011 (`cobertura_variable.parquet`), así que no se distingue una mejora real del cambio de método que se ve en 2004-05.

| variable | n_baja_en_evaluables | con_ld_cae | con_artefacto_ld | sin_datos_post | evaluables_post | confirmadas_post | mejora_creible_relajada |
|---|---|---|---|---|---|---|---|
| cromo_total | 35 | 33 | 0 | 35 | 0 | 0 | 0 |
| cadmio_total | 15 | 15 | 0 | 15 | 0 | 0 | 0 |
| plomo_total | 11 | 9 | 0 | 11 | 0 | 0 | 0 |
| n_amonio | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| solidos_suspendidos | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| total | 69 | 64 | 0 | 61 | 8 | 0 | 0 |

Por variable (`resumen_variable.parquet`; por macrozona en `resumen_macrozona.parquet`):

| variable | n_series | mejora robusta | empeora robusta | sin tendencia | depende del tratamiento | no evaluable en todos | mejora_oficial | mejora_creible |
|---|---|---|---|---|---|---|---|---|
| aceites y grasas (`aceites_grasas`) | 60 | 0 | 0 | 0 | 0 | 60 | 26 | 0 |
| cadmio disuelto (`cadmio_disuelto`) | 98 | 0 | 0 | 0 | 0 | 98 | 0 | 0 |
| cadmio total (`cadmio_total`) | 73 | 0 | 0 | 0 | 7 | 66 | 73 | 0 |
| cobre disuelto (`cobre_disuelto`) | 112 | 0 | 0 | 30 | 5 | 77 | 0 | 0 |
| cobre total (`cobre_total`) | 74 | 0 | 0 | 7 | 1 | 66 | 1 | 0 |
| coliformes fecales (`coliformes_fecales`) | 116 | 0 | 0 | 58 | 4 | 54 | 2 | 0 |
| cromo total (`cromo_total`) | 74 | 0 | 0 | 0 | 18 | 56 | 72 | 0 |
| fosfato (`fosfato_p`) | 114 | 0 | 0 | 0 | 39 | 75 | 17 | 0 |
| fósforo total (`fosforo_total`) | 61 | 0 | 0 | 0 | 0 | 61 | 16 | 0 |
| hidrocarburos (`haps_total`) | 3 | 0 | 0 | 0 | 2 | 1 | 2 | 0 |
| amonio (`n_amonio`) | 113 | 0 | 0 | 1 | 82 | 30 | 84 | 0 |
| nitrato (`n_nitrato`) | 115 | 0 | 0 | 112 | 3 | 0 | 1 | 0 |
| nitrógeno orgánico (`nitrogeno_kjeldahl`) | 74 | 0 | 0 | 71 | 0 | 3 | 0 | 0 |
| oxígeno disuelto (`oxigeno_disuelto`) | 14 | 0 | 0 | 13 | 1 | 0 | 1 | 0 |
| plomo disuelto (`plomo_disuelto`) | 103 | 0 | 0 | 0 | 0 | 103 | 0 | 0 |
| plomo total (`plomo_total`) | 74 | 0 | 0 | 0 | 17 | 57 | 74 | 0 |
| sólidos en suspensión (`solidos_suspendidos`) | 111 | 0 | 0 | 90 | 0 | 21 | 1 | 0 |
| zinc total (`zinc_total`) | 74 | 0 | 0 | 52 | 3 | 19 | 3 | 0 |

## (a) Qué decisión habilita y quién la toma

Habilita decidir si se puede declarar que la calidad del agua de mar mejoró (y, por ejemplo, relajar el seguimiento o atribuir el resultado a una medida) o si primero hay que arreglar la medición. La toman el Ministerio del Medio Ambiente (dueño del dato abierto y de las normas secundarias de calidad) y DIRECTEMAR (operador del POAL), al fijar las exigencias a los laboratorios; también la usa cualquier municipio u ONG que lea el archivo oficial para evaluar su costa.

## (b) Qué se haría distinto si sale A o si sale B

- A (hay mejoras creíbles): se podría mostrar dónde bajó cada contaminante y buscar qué medida lo explica, y reasignar esfuerzo de monitoreo hacia donde no mejora.
- B (no hay mejoras creíbles, que es lo que sale: 0): no se puede afirmar que el mar mejoró; las 373 bajas del archivo oficial no se pueden confirmar ni distinguir de un cambio de medición, y la prioridad es exigir límites de detección útiles y estables, reportar el LD de cada medición (hoy los detectados no lo traen), avisar los cambios de método y no interrumpir variables (los metales totales terminan en 2011).

## (c) ¿Se podía sin algoritmo?

En parte. La tabla de LD por año (`ld_variable_anio.parquet`) ya muestra a simple vista los saltos del LD de SGS en 2004-2006, y eso basta para sospechar. Lo que no se ve sin el análisis es cuántas series se afectan, que ninguna baja resista los 5 tratamientos y que en ninguna se confirme la baja en 2005-2017; un gráfico de medianas anuales del archivo oficial, sin esas pruebas, lleva a una conclusión que los datos no sostienen.

## (d) ¿Ya se sabía?

Se sabía que el tratamiento del <LD cambia las tendencias (RQ2 de v3, `resultados/v3/`) y que en 2004-05 se ve un cambio de método de SGS (los metales caen en todas las comunas a la vez). Lo nuevo es el conteo serie por serie con la doble prueba (artefacto del LD y repetición en 2005-2017) y el número de mejoras creíbles que queda. Una exploración previa (no oficial) contaba más series que bajaban en todos los tratamientos; aquí `na` exige 8 años con detectados y no muestra ninguna baja, y sin exigir `na` quedan 69 series, de las cuales 61 no se pueden evaluar en 2005-2017 y 0 se confirman (`sensibilidad_sin_na.parquet`).

## (e) Variables que faltaron

- El LD de los valores detectados (en la larga solo lo traen los censurados).
- Método analítico y equipo por medición (el cambio de 2004-05 se infiere, no se lee).
- Las variables que se dejan de medir antes de 2017 (`cobertura_variable.parquet`): aceites y grasas (hasta 2011), cadmio total (hasta 2011), cobre total (hasta 2011), cromo total (hasta 2011), fósforo total (hasta 2011), hidrocarburos (hasta 2014), nitrógeno orgánico (hasta 2011), plomo total (hasta 2011) y zinc total (hasta 2011).
- Datos después de 2017 con el mismo laboratorio, y cargas de las descargas cercanas para atribuir una mejora a una causa.
