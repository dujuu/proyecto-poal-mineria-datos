# P1. Por qué importa

Pregunta: ¿dónde hay que tener más cuidado con el agua de mar y se puede anticipar?

**Prueba principal** (`metricas.parquet`; entrenamiento 2002-2009, prueba 2010-2017, SGS;
38 excedencias en 1785 mediciones;
58 de 182 estaciones sin historial):

| modelo | PR-AUC | ROC-AUC | diferencia de PR-AUC con la regla simple [IC95, bootstrap por estación] |
|---|---|---|---|
| regla_simple | 0,076 | 0,665 | referencia |
| arbol | 0,049 | 0,581 | -0,028 [-0,093; 0,006] |
| logistica | 0,125 | 0,768 | 0,049 [-0,010; 0,117] |
| bosque | 0,094 | 0,736 | 0,018 [-0,013; 0,063] |

**Transferencia** (`transferencia.parquet`; entrenamiento 1993-2001, prueba 2002-2017;
72 excedencias en 2947 mediciones;
96 de 183 estaciones sin historial):

| modelo | PR-AUC | ROC-AUC | diferencia de PR-AUC con la regla simple [IC95, bootstrap por estación] |
|---|---|---|---|
| regla_simple | 0,087 | 0,651 | referencia |
| arbol | 0,084 | 0,585 | -0,003 [-0,014; 0,009] |
| logistica | 0,144 | 0,760 | 0,056 [0,033; 0,092] |
| bosque | 0,112 | 0,725 | 0,024 [-0,025; 0,084] |

Amenaza a la validez de la transferencia: entre ambos períodos cambia el laboratorio
(Fundación Chile, Ambiotec, CENMA, Ingemar -> SGS), por eso el laboratorio no es atributo.

**(a) Decisión que habilita y quién la toma.** Dónde volver a medir coliformes fecales en el
agua de mar (o vigilar con más frecuencia) con un número limitado de puntos. La toman la
Autoridad Sanitaria (Seremi de Salud), que fiscaliza la norma de baño (DS 144), y la
municipalidad que pide o financia mediciones en sus playas. El POAL (DIRECTEMAR/MMA) dejó
de medir coliformes en 2019, así que la lista sirve para decidir dónde retomar.

**(b) Qué se haría distinto según el resultado.** Si un modelo con zona, época y lluvia
superara a la regla (A), convendría programar mediciones según el calendario y la lluvia.
Si no (B), basta una lista fija ordenada por historial. En la prueba principal salió B (ningún modelo supera con seguridad a la regla): basta una lista fija ordenada por historial (`prioridad.parquet`). Pero en la transferencia (con muchos puntos nuevos y cambio de laboratorio) la regresión logística, que suma zona, tipo de sitio, época y lluvia, sí la supera. Esto sugiere usar el historial para los puntos que lo tienen y la zona y el tipo de sitio para decidir sobre los puntos sin historia; no es concluyente porque en la prueba principal la ventaja no se confirma. Los episodios que se escapan
están en `errores.parquet`.

**Chequeos y cautelas.** (1) Durante la revisión se comprobó que la codificación del historial
con "dejar uno fuera" no cambia la conclusión al reemplazarla por una codificación fuera de
pliegue por año: principal, logística +0,048 [-0,010; 0,117], sigue sin superar a la regla;
transferencia, logística +0,052 [0,024; 0,085] (cifras de la revisión, no de las tablas de
`resultados/v4/p1/`). (2) El riesgo por estación de los modelos aprendidos promedia sus
predicciones sobre las filas de 2010-2017 (usa la lluvia y la época de ese período), algo que
la regla simple no recibe; esto favorece levemente a los modelos y puede inflar la cobertura de
la transferencia. (3) El ranking de `prioridad.parquet` no mira cuán reciente es la última
medición: `ultimo_anio_medicion` va a la vista y las estaciones sin mediciones desde
2012 quedan marcadas en `volver_a_medir_primero` (se mantienen en la lista).

**(c) ¿Se podía sin algoritmo?** La regla simple es contar excedencias por punto y ordenar,
sin algoritmo. El aporte de la minería es la evaluación honesta (entrenar en el pasado,
probar en el futuro, intervalo por estación) que dice si los modelos agregan anticipación,
y la cifra de cobertura por número de puntos (`captura.parquet`).

**(d) ¿Ya se sabía?** Que la contaminación fecal se repite en los mismos lugares (bahías
urbanas, emisarios) es conocido por quienes trabajan en el tema; lo nuevo es cuantificar
cuántos episodios cubre una lista de k puntos y qué tanto (o qué tan poco) agregan la zona,
la época y la lluvia sobre el historial.

**(e) Variables que faltaron.** Caudal y estado de emisarios y colectores, rebalses de
alcantarillado, población flotante en verano, marea y oleaje, hora del muestreo, y mediciones
más frecuentes (el POAL mide pocas veces al año por punto). Los datos no identifican al
responsable de una descarga. La lluvia CR2 falta en los puntos sin pluviómetro a <= 30 km.
