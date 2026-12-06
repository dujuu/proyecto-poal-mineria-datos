# Dónde volver a medir, cuándo avisar y qué dejó de vigilarse: tres decisiones con 25 años del monitoreo costero de Chile (POAL)

<!--
Artículo final del proyecto de Minería de Datos (CC234, Universidad de Tarapacá), equipo 2.
Todas las cifras salen de las tablas de `resultados/v4/` (se cita el archivo en el pie de cada
tabla y figura, o en un comentario como este junto al párrafo). Las cifras de los datos de
entrada salen de `data/processed/registro_preprocesamiento.md`, de `dataset_tratado/LEEME.txt`
y de `datos_externos/cr2_prdaily_2018/LEEME.txt`. El .docx se arma con
`uv run --with python-docx python informe/construir_articulo.py`.
-->

## Resumen

<!-- fuentes: p1/captura.parquet, p1/metricas.parquet, p2/reglas_principal.parquet, p3/resumen_categorias.parquet, p3/mejoras_oficial_razones.parquet, registro_preprocesamiento.md -->

El Programa de Observación del Ambiente Litoral (POAL) mide desde 1993 la calidad del agua en bahías y puertos de Chile, pero en 2019 dejó de medir coliformes fecales y casi la mitad de sus puntos. Con 158.692 mediciones depuradas, la lluvia diaria del CR2 y CRISP-DM, planteamos tres preguntas ligadas a decisiones de la Seremi de Salud, el Ministerio del Medio Ambiente y DIRECTEMAR. En P1 (clasificación, probada en 2010-2017), ningún modelo superó con seguridad a ordenar los puntos por su historial: volver a medir en los 20 peores (de 182) habría cubierto cerca de 17 de 38 episodios sobre la norma de baño, contra unos 4 al azar. En P2 (reglas de asociación con filtro de permutaciones), la lluvia fuerte eleva el riesgo de 2,4 % a 5,8 %, pero el lugar pesa más: 20,8 % en sitios abiertos de la zona central. En P3 (clasificación), un árbol de decisión con lo que se sigue midiendo (fosfato, amonio y nitrato) acertó como el azar (ROC-AUC 0,50), y los 87 puntos eliminados en 2019 pasaban la norma más que los 96 que siguen (3,6 % contra 1,6 %). Además, ninguna de las 373 "mejoras" del archivo oficial resiste el cambio de límite de detección y de método. Mostramos que aquí la calidad del dato, más que el algoritmo, define qué se puede afirmar, y entregamos una lista de puntos donde retomar las mediciones.

**Palabras clave:** monitoreo costero; coliformes fecales; datos censurados; reglas de asociación; calidad de datos; Chile.

## 1. Introducción

**Contexto.** Chile vigila su costa desde hace décadas con una red estatal: el Programa de Observación del Ambiente Litoral (POAL) de la Dirección General del Territorio Marítimo y de Marina Mercante (DIRECTEMAR), que nació del plan nacional de vigilancia de la contaminación acuática de 1987 y llegó a 44 cuerpos de agua, con muestras de agua, sedimento y organismos (DIRECTEMAR, 2008). El Ministerio del Medio Ambiente (MMA) publica hoy esas mediciones como dato abierto, con licencia CC0, para 1993-2023 (MMA, 2026). El archivo tiene 163.066 filas y un laboratorio por año, en una secuencia que calza con la del POAL: Fundación Chile (1993-1996), Ambiotec (1997-1999), Ingemar (2000), CENMA (2001), SGS (2002-2017) y ANAM (2019-2023) (`dataset_tratado/LEEME.txt`; DIRECTEMAR, 2026).

**Relevancia.** Tres decisiones públicas dependen de estos datos. La Autoridad Sanitaria (Seremi de Salud) fiscaliza la norma de baño: coliformes fecales de hasta 1.000 NMP/100 mL en aguas de contacto directo (D.S. 144/2008; NCh 1333). Los municipios piden o financian mediciones en sus playas. El MMA y DIRECTEMAR deciden qué y cómo se mide, y si se puede declarar que la calidad del mar mejoró. Desde 2019 el protocolo del POAL ya no incluye coliformes fecales (DIRECTEMAR, 2021): el indicador sanitario más directo para el baño quedó sin seguimiento, y quien quiera retomarlo necesita saber dónde.

**Antecedentes.** La literatura sobre bahías chilenas sigue el patrón "una bahía, una matriz, uno o pocos contaminantes": Quintero (Parra et al., 2015; Encina-Montoya et al., 2025), Mejillones (Valdés et al., 2005), Coronel (Chandía et al., 2022; González-Saldía et al., 2025). Fuera de Chile, la predicción de bacterias fecales en playas es un campo maduro (Thoe et al., 2014; Bourel et al., 2021; Searcy y Boehm, 2023), y la estadística de datos bajo el límite de detección también (Helsel, 2006; Antweiler y Taylor, 2008).

**Brecha.** En las búsquedas dirigidas del equipo (no una revisión sistemática) no encontramos un análisis de la red POAL completa que responda preguntas de gestión, ni un clasificador de coliformes en agua de mar chilena, ni un estudio que mida cuánto cambia una tendencia de calidad costera según cómo se traten los valores censurados. Tampoco encontramos estudios que comparen un modelo de minería contra la regla que un funcionario aplicaría sin algoritmo.

**Preguntas de investigación.**

- **P1.** ¿Dónde conviene volver a medir la contaminación fecal? ¿Basta con mirar dónde ya se pasó la norma de baño, o un modelo que suma la zona, el tipo de sitio, la época y la lluvia lo hace mejor?
- **P2.** ¿Empeora el agua cuando llueve? ¿Cuánto sube el riesgo absoluto de pasar la norma tras lluvia fuerte, y dónde?
- **P3.** Desde 2019 el programa no mide coliformes. ¿Lo que se sigue midiendo sirve para detectar la contaminación fecal? ¿Qué puntos quedaron sin vigilar?

Las tres preguntas cuentan una sola historia: dónde está el problema, qué lo empeora y por qué hoy nadie lo está viendo. Además, como advertencia de calidad de datos, revisamos si las bajas de contaminantes que muestra el archivo oficial entre 2002 y 2017 son reales o se explican por cambios en la forma de medir.

**Objetivo.** Responder las tres preguntas con técnicas del curso (árbol de decisión, regresión logística, reglas de asociación; y regresión de tendencia para la advertencia de calidad de datos) y con una evaluación que diga, para cada resultado, qué decisión habilita, quién la toma y qué se haría distinto si el resultado fuera otro.

**Contribuciones.** (1) Una evaluación temporal honesta (aprender en el pasado, probar en el futuro, intervalo por punto de muestreo) que muestra que, en los puntos con historia, una regla sin algoritmo basta para priorizar dónde volver a medir, y una lista de 20 puntos para hacerlo. (2) La magnitud del efecto de la lluvia en riesgo absoluto y la evidencia de que el lugar pesa más que la lluvia, con un filtro contra reglas producidas por azar. (3) La evidencia de que las variables que el programa sigue midiendo no reemplazan a los coliformes, y que el recorte de 2019 dejó sin medir justo los puntos que más pasaban la norma. (4) Un conteo serie por serie que muestra que ninguna de las 373 "mejoras" del archivo oficial se puede confirmar, y la causa: el límite de detección y el método cambian en el mismo período. (5) Un caso concreto de la idea de "adecuación al uso" de la calidad de datos: las metacaracterísticas de cada vista minable (censura, clase rara, faltantes estructurales) explican qué se puede afirmar en cada pregunta.

## 2. Trabajos relacionados

**Predicción de contaminación fecal en playas.** La literatura de *nowcasting* predice bacterias indicadoras fecales con variables hidrometeorológicas (lluvia antecedente, marea, oleaje, radiación). En diez playas de California, el sistema operativo alcanzó una sensibilidad mediana de 0,5 y una especificidad de 0,87, y sus autores concluyen que un modelo único para todas las playas es inviable aunque estén cerca (Searcy et al., 2018). En Santa Mónica, un árbol de clasificación predijo el 42 % de los avisos, contra el 28 % del método vigente (Thoe et al., 2014). Searcy y Boehm (2021) mostraron con muestreo de alta frecuencia que el bosque aleatorio fue el mejor de 126 modelos, y Searcy y Boehm (2023), al pronosticar con tres días de antelación, encontraron sensibilidad y especificidad parecidas a las del modelo de **persistencia** (repetir lo último observado), aunque con mayor ROC-AUC: un antecedente directo de nuestra comparación contra una regla simple. Bourel et al. (2021), con coliformes fecales de 21 playas de Uruguay durante 10 años, compararon 52 algoritmos y concluyeron que la exactitud no sirve con clases desbalanceadas. Armand-Ugon et al. (2025) modelaron coliformes en playas de Montevideo y prefirieron el bosque aleatorio por estabilidad. La caída fuera de muestra está documentada: en Louisiana, el indicador de ajuste de una red neuronal bajó de 0,857 a 0,320 al probarla en años independientes (Zhang et al., 2012), y al transferir modelos entre playas la sensibilidad varía entre 0,28 y 0,76 (Elahi et al., 2025). En agua de mar de Rijeka, CatBoost logró R² de 0,71 con validación aparentemente aleatoria, y bajó a cerca de 0,44 en el sitio de buena calidad (Grbčić et al., 2022); en Grecia se informó una exactitud mayor a 99 % con casi todas las muestras "excelentes" (Tselemponis et al., 2023), un ejemplo de lo que no se debe reportar con clases raras (Saito y Rehmsmeier, 2015).

**Lluvia y reglas de asociación en calidad de agua.** Que la lluvia arrastra contaminación fecal a la costa es conocimiento común en esta literatura, donde la lluvia antecedente es uno de los predictores dominantes (Searcy et al., 2018; Thoe et al., 2014). La minería de patrones frecuentes sobre contaminantes es reciente y fluvial: Wang et al. (2024) combinaron Apriori y correlación en el río Dahei, Liu et al. (2025) encontraron co-excedencias con confianza cercana a 0,9 en el Hanjiang y Motúzová y Uher (2026) evaluaron reglas sobre pesticidas con soporte, confianza, lift y convicción. Ninguno prueba si las reglas son distinguibles del azar ni trabaja en agua de mar, y Kapraun et al. (2017) justifican el enfoque transaccional por la explosión de combinaciones posibles.

**Datos censurados y tendencias.** Helsel (2006) sostiene que reemplazar los valores bajo el límite de detección por una fracción del límite "fabrica datos" y puede inventar tendencias; Helsel y Cohn (1988) extienden los métodos a varios límites de detección, como los que produce un cambio de laboratorio. La evidencia empírica matiza: con valores reales conocidos, ningún método estimó bien con más de 70 % de censura (Antweiler y Taylor, 2008), y con más de 40 % por grupo ninguno comparó grupos de forma fiable (Antweiler, 2015). En aprendizaje automático aplicado a agua, la revisión de Hu et al. (2023) destaca la falta de una metodología estándar de imputación y preprocesamiento, y en agrupamiento la imputación adaptada a la censura cambia la estructura recuperada (Faucheux et al., 2021). No encontramos estudios que lleven esta discusión a la pregunta de gestión "¿mejoró el mar?" con datos de una red costera.

**Monitoreo costero en Chile.** Los estudios indexados son locales y casi siempre en sedimento o testigos: en Quintero el cobre pasa de un fondo cercano a 30 mg/kg a máximos de 283,6 mg/kg (Encina-Montoya et al., 2025); en Coronel el mercurio superficial es hasta unas 10 veces mayor (Chandía et al., 2022) y los coliformes están entre 10 y 100 veces sobre la NCh 1333, con al menos 43 % de origen humano (González-Saldía et al., 2025). En Perú, García-Nolazco et al. (2026) analizaron 17 años y 8 estaciones de la bahía de Samanco. La primera norma secundaria marina del país (D.S. 43/2023) rige solo en Quintero-Puchuncaví. DIRECTEMAR describe su propia base, pero no encontramos análisis de minería sobre ella.

**Calidad de datos y minería.** La línea de Espinosa estudia cómo los criterios de calidad de datos afectan a los clasificadores (Espinosa et al., 2011) y cómo recomendar técnicas a partir de las características del conjunto de datos (Espinosa et al., 2019). Para datos con estructura temporal o espacial, la validación debe imitar el uso previsto (Roberts et al., 2017; Meyer et al., 2018), y la fuga de datos debe controlarse en cada paso (Kaufman et al., 2012). Cuando un modelo se aplica a lugares distintos de los de entrenamiento, conviene declarar su área de aplicabilidad (Meyer y Pebesma, 2021), aunque la validación espacial puede ser pesimista para mapas (Wadoux et al., 2021).

**En qué se diferencia este trabajo.** (i) Usa la red nacional completa y no una bahía. (ii) Compara cada modelo contra la regla que se aplicaría sin algoritmo y reporta como hallazgo cuando el modelo no la supera. (iii) Trata la censura y el cambio de laboratorio como parte de la pregunta y no como ruido a limpiar. (iv) Liga cada resultado a una decisión y a quien la toma. De las 42 referencias citadas, 22 son de los últimos cinco años (2021-2026), 18 de ellas artículos revisados por pares.

## 3. Materiales y métodos

### 3.1 Fuentes de datos

**Tabla 1.** Fuentes de datos.

| Fuente | Procedencia | Período | Registros | Licencia |
|---|---|---|---|---|
| Mediciones de calidad de aguas, sedimentos y biota | Portal Líneas de Base Públicas del MMA; estructura y cronología coinciden con la base POAL de DIRECTEMAR (DIRECTEMAR, 2026) | 1993-2023 (2018 sin datos; 2012 casi vacío) | 163.066 filas, 19 columnas originales | CC0 |
| Precipitación diaria CR2 (`cr2_prDaily_2018_ghcn`) | Centro de Ciencia del Clima y la Resiliencia (CR2), con datos DGA, DMC y GHCN | enero de 1900 a marzo de 2018 | 1.249 pluviómetros, mm/día | CC0 |

Fuentes: `registro_preprocesamiento.md` (sha256 del CSV `e07b77e6...c9f071`), `datos_externos/cr2_prdaily_2018/LEEME.txt`, `resultados/v4/meta.json`.

El archivo del MMA no nombra al POAL ni a DIRECTEMAR en sus metadatos; la atribución se apoya en la coincidencia de períodos, laboratorios y cuerpos de agua con la estandarización publicada por DIRECTEMAR (2026), y queda como supuesto declarado. Tras el preprocesamiento quedan dos vistas: una vista larga de 158.692 filas y 57 columnas (una fila por medición) y una vista de 5.521 muestras de agua de mar (una fila por punto y fecha). De las 130.088 mediciones de agua de mar de la vista larga, 74.309 (57,1 %) están bajo el límite de detección (`dataset_tratado/LEEME.txt`).

### 3.2 Proceso: CRISP-DM

Seguimos CRISP-DM. La **comprensión del negocio** fijó, antes de modelar, la decisión que habilita cada pregunta y quién la toma (archivos `relevancia.md` de cada pregunta). La **comprensión de los datos** midió la censura por laboratorio y año, la cobertura de cada variable y las metacaracterísticas de cada vista. La **preparación** es el flujo E1-E7 (sección 3.3) y la construcción de tres vistas minables. El **modelado** aplica una técnica por pregunta: clasificación (P1 y P3), reglas de asociación (P2) y, para la advertencia de calidad de datos, regresión de tendencia. La **evaluación** usa pruebas diseñadas para la decisión: partición temporal y comparación con una regla simple (P1 y P3), permutaciones contra el azar (P2), cinco tratamientos del <LD y repetición después del cambio de método (tendencias). El **despliegue** es una aplicación web y una lista de puntos priorizados (sección 6).

### 3.3 Preprocesamiento

El preprocesamiento es un flujo de siete etapas; cada regla registra cuántas filas toca y ejemplos (`data/processed/registro_preprocesamiento.md`). Ninguna etapa borra un valor sin dejar una bandera.

**Tabla 2.** Etapas del preprocesamiento y reglas principales.

| Etapa | Qué hace | Reglas principales (filas afectadas) | Filas tras la etapa |
|---|---|---|---|
| E1 Parseo | Separa el texto del laboratorio en operador, valor, límite de detección (LD) y censura | censura izquierda `<LD` (82.433); censura derecha `>1600` (52); coma decimal corregida (349) | 163.066 |
| E2 Enriquecimiento | Une catálogos de laboratorio, estación y parámetro; agrega tiempo | fecha aproximada (21.026), de ellas fecha de campaña (20.231); campaña en mes atípico (1.659); campaña del año anterior (948); cuerpo de agua normalizado (394) | 163.066 |
| E3 Armonización | Matriz, unidad canónica, forma química y unidad por grupo | unidad convertida (9.345); factor de forma (16.804); matriz reasignada (65) y excluida (43) | 163.066 |
| E4 Duplicados | Duplicados exactos y conflictos por clave de medición | duplicados exactos (1.950); formas equivalentes fusionadas (2.133); réplicas a la mediana (153); conflictos exacto/censurado (51) y entre censurados (44) | 158.735 |
| E5 Valores | Escala, censura mal marcada, imposibles, ceros | exacto igual a un LD reclasificado como censurado (5.135 + 1.591 por año); ceros de relleno (214); imposibles (33); escala corregida (11) o inválida (7); unidad incierta en ANAM (1.407) | 158.735 |
| E6 Censura | Marca el LD no informativo (mayor que el percentil 75 de los valores medidos del mismo grupo) | LD no informativo (8.061); grupos sin referencia (42.720) | 158.735 |
| E7 Vistas | Vista larga (sin las filas excluidas) y vista de muestras | — | 158.692 (larga); 5.521 (muestras) |

Fuente: `data/processed/registro_preprocesamiento.md`.

Dos decisiones del preprocesamiento condicionan todo lo que sigue. Las cinco fechas que corresponden a una campaña y no a un día de muestreo (1993-10-01, 1994-04-01, 2008-01-02, 2008-07-02 y 2009-01-01) quedan marcadas como aproximadas, igual que las fechas a nivel de mes de Fundación Chile; de las 21.026 filas con fecha aproximada del registro, 20.231 son de esas cinco fechas y las 795 restantes son fechas a nivel de mes de Fundación Chile (`registro_preprocesamiento.md`). Todas se excluyen en el análisis que use la fecha exacta o la lluvia. Y un valor exacto igual a un LD frecuente del grupo se reclasifica como censurado, porque el laboratorio informó el límite como si fuera un valor medido.

### 3.4 Vistas minables y metacaracterísticas

Cada pregunta tiene su vista. La **vista P1** tiene una fila por punto de muestreo y fecha de agua de mar (máximo entre profundidades), 1993-2017, con la clase `excede` (coliformes fecales > 1.000 NMP/100 mL; el valor `>1600` cuenta como excedencia y el `<LD` como no excedencia). La lluvia de los tres días previos se asigna desde el pluviómetro CR2 más cercano, si está a 30 km o menos. La **vista P2** convierte esas filas con lluvia conocida en transacciones de ítems: lluvia (`seco` < 1 mm, `leve` de 1 a 10 mm, `fuerte` > 10 mm en tres días), estación del año, macrozona, tipo de sitio y `excede=si`. La **vista P3** agrega a cada fila de la vista P1 las variables que el programa sigue midiendo desde 2019 (sección 3.7). La **vista de tendencias** (calidad de datos) reúne las mediciones de agua de mar de SGS 2002-2017 de las series punto × variable con al menos 8 años y al menos un valor detectado.

**Tabla 3.** Metacaracterísticas de las vistas minables.

| Vista | Instancias | Atributos | Clase minoritaria | Nulos faltantes | Nulos estructurales | Atributos con valores atípicos | Correlación máxima | Censurado |
|---|---|---|---|---|---|---|---|---|
| P1 (clasificación) | 4.112 | 10 | 3,7 % | 0,0 % | 13,3 % | 50,0 % | 0,113 | — |
| P2 (asociación) | 3.565 | 23 ítems | — | 0,0 % | 0,0 % | — | — | — |
| Tendencias (calidad de datos) | 34.693 | 10 | — | 10,0 % | 0,0 % | 66,7 % | 0,359 | 50,4 % |

Fuente: `resultados/v4/eda/metacaracteristicas.parquet`.

Las metacaracterísticas anticipan los límites de cada pregunta. En P1 la clase positiva es rara (3,7 %), así que la exactitud no informa y se usa el área bajo la curva precisión-exhaustividad (PR-AUC), cuya línea base es la prevalencia (Saito y Rehmsmeier, 2015). Los nulos estructurales de P1 (13,3 %) son las filas sin pluviómetro a 30 km o menos: no faltan al azar, faltan donde no hay pluviómetro. En la vista de tendencias, la mitad de las mediciones (50,4 %) está bajo el límite de detección; esta cifra es de esa vista y difiere del 57,1 % de todas las mediciones de agua de mar 1993-2023, que incluye otros laboratorios y variables.

### 3.5 P1: clasificación

**Clase y atributos.** Clase `excede`. Atributos: `historial` (tasa de excedencia del punto, suavizada hacia la tasa global con peso m = 10), macrozona, tipo de sitio, estación del año, lluvia de los tres días previos (0 si falta) y una bandera de lluvia faltante. El laboratorio no es atributo, porque coincide con el período y el modelo aprendería diferencias de laboratorio y no de contaminación.

**Modelos y parámetros.** (0) **Regla simple**: ordenar por `historial`, sin algoritmo. (1) **Árbol de decisión** con entropía (ganancia de información, como ID3/C4.5), con profundidad máxima en {2, 3, 4, 5, 6} y mínimo de filas por hoja en {5, 10, 20, 40, 80}, elegidos por PR-AUC media en validación cruzada agrupada por bahía (`GroupKFold`, 5 pliegues, grupo = `grupo_validacion`). (2) **Regresión logística** con pesos balanceados por clase, lluvia transformada con log(1 + x) y atributos numéricos estandarizados. (3) **Bosque aleatorio** de 500 árboles con mínimo 5 filas por hoja. La semilla es 20261123 en todo lo aleatorio. Solo el árbol se ajusta con la grilla: la logística y el bosque usan parámetros fijos y habituales, porque con 34 excedencias de entrenamiento la validación cruzada es muy ruidosa (en el árbol, la desviación de la PR-AUC entre pliegues, 0,139, es más de la mitad de su media, 0,234) y elegir entre muchas configuraciones con ella arriesga sobreajustar la selección. En la prueba principal solo 4 de los 5 pliegues fueron válidos: un pliegue de validación (bahías completas) no tenía ninguna excedencia, y en él la PR-AUC no está definida.

**Diseño experimental.** La **prueba principal** aprende con SGS 2002-2009 (1.162 muestras, 34 excedencias) y comprueba con SGS 2010-2017 (1.785 muestras, 38 excedencias, prevalencia 2,1 %, 182 puntos, 58 de ellos sin historial). La **segunda prueba** (transferencia) aprende con 1993-2001 (1.165 muestras, 81 excedencias; otros laboratorios) y comprueba con 2002-2017 (2.947 muestras, 72 excedencias, 183 puntos, 96 sin historial). Las métricas son PR-AUC (principal) y ROC-AUC. El intervalo de confianza de 95 % de la diferencia de PR-AUC de cada modelo contra la regla se obtiene con 1.000 réplicas *bootstrap* que remuestrean **puntos de muestreo** completos, porque las muestras de un mismo punto no son independientes. Un modelo "supera a la regla" solo si el límite inferior del intervalo es mayor que cero. Para la decisión se mide la **cobertura**: qué fracción de los episodios de la prueba ocurre en los k puntos de mayor riesgo (k = 5, 10, 20, 30), contra k puntos al azar. La matriz de confusión marca como positivas todas las muestras de los 20 puntos de mayor riesgo.

**Control de fuga de datos.** El `historial` se calcula solo con el entrenamiento: dentro del entrenamiento, dejando fuera la propia fila (también en la tasa global); en la prueba, con todo el entrenamiento; los puntos sin historia reciben la tasa global. La etiqueta de una fila de prueba nunca entra en ningún historial. La codificación y el escalado se ajustan dentro de cada `Pipeline` solo con el entrenamiento, y la partición es temporal.

### 3.6 P2: reglas de asociación

Se aplica Apriori (biblioteca `mlxtend`) a las transacciones de la vista P2 y se conservan solo las reglas con consecuente `excede=si`, con antecedentes de hasta 3 ítems. El análisis principal usa SGS 2002-2017 (2.489 muestras con lluvia conocida, tasa base de excedencia 2,8 %); la sensibilidad usa 1993-2017 (3.565 muestras, tasa base 4,2 %).

**Umbrales y su justificación.** Soporte ≥ 0,5 %: el consecuente es raro, y con menos transacciones una regla se apoya en muy pocos episodios. Confianza ≥ 2 × la tasa base: la regla debe al menos duplicar la probabilidad de pasar la norma. Lift ≥ 1,5. Como lift = confianza / tasa base, la condición de confianza equivale a lift ≥ 2 y hace redundante el umbral de lift; por eso se informa una grilla con soportes de 0,25 %, 0,5 % y 1 % y lifts de 1,25, 1,5 y 2, con y sin la condición de confianza. Los umbrales usados en la literatura (soporte de 30 % para co-presencia en Kapraun et al., 2017; confianzas cercanas a 0,9 en Liu et al., 2025) no sirven aquí, porque el consecuente ocurre en menos del 3 % de las muestras; no hay un estándar publicado para co-excedencias raras, así que los umbrales son una decisión declarada y se prueba su sensibilidad.

**Filtro contra el azar.** Se permuta 1.000 veces la etiqueta `excede=si` entre filas (conservando su cantidad), se recalcula el lift de cada regla candidata y el valor p es la fracción de permutaciones con lift mayor o igual al observado; se corrige por comparaciones múltiples con Benjamini-Hochberg y se conservan las reglas con q < 0,05. Además se comprueba si cada regla aparece en 2002-2009 y en 2010-2017 (estabilidad), se calcula el riesgo absoluto con y sin lluvia fuerte por estrato y se prueba con regresión logística (razón de verosimilitud de la interacción lluvia fuerte × factor) si el efecto de la lluvia difiere entre estratos.

### 3.7 P3: clasificación con lo que se sigue midiendo

**Variables vigentes.** Se consideran las variables medidas en agua de mar desde 2019 en al menos 30 estaciones y detectadas en al menos el 10 % de esas mediciones; de ellas se usan las que se midieron en al menos el 20 % de las muestras de 2002-2017. Quedan fosfato, amonio y nitrato. La DBO5 se mide desde 2019 pero casi no se midió en 2002-2017 (0,5 % de las muestras); los metales disueltos y los hidrocarburos aromáticos se detectan en menos del 10 % de las mediciones desde 2019; el oxígeno disuelto y los sólidos no se miden desde 2019, y el archivo no trae temperatura (`resultados/v4/vigilancia/variables_vigentes.parquet`). Un valor bajo el límite de detección entra como LD/2 y lo no medido ese día como −1, sin imputar.

**Modelos y diseño.** Misma clase (`excede`), misma partición temporal (aprender con SGS 2002-2009, comprobar con SGS 2010-2017) y misma referencia que P1 (la regla simple del historial). Se ajustan dos árboles de decisión con entropía: uno solo con las variables vigentes y otro con las variables vigentes más el historial, con la misma grilla de profundidad y hojas elegida por validación cruzada agrupada por bahía. Se informan PR-AUC, ROC-AUC y el intervalo de 95 % de la diferencia con la regla por *bootstrap* de puntos de muestreo (1.000 réplicas).

**Recorte de 2019.** Para cada punto con coliformes en SGS 2002-2017 se registra si tiene alguna medición de agua de mar desde 2019 (sigue) o no (eliminado), su porcentaje de muestras sobre la norma, si es crónico (3 o más episodios) y la distancia en línea recta a la estación vigente más cercana (`recorte_estaciones.parquet`). Esta parte es un conteo, sin algoritmo.

### 3.8 Calidad de datos: tendencias bajo cinco tratamientos del <LD

La unidad es la serie punto × variable (1.463 series). Cada serie se evalúa con cinco tratamientos de los valores censurados: `oficial` (el valor del archivo del MMA, que ya reemplaza los censurados por LD/2), `ld` (el LD), `ld2` (LD/2), `na` (solo valores detectados) y `recensura` (todo valor bajo un **LD común**, el percentil 95 de los LD censurados de la variable, pasa a censurado a ese nivel; así se elimina el efecto de un LD que baja con los años). Sobre la mediana anual se calcula la pendiente de Theil-Sen con su intervalo de 95 %, una regresión lineal del logaritmo contra el año (R²) y la prueba de Mann-Kendall, corregida con Benjamini-Hochberg dentro de cada tratamiento (q < 0,05). Una serie es evaluable en un tratamiento si tiene al menos 8 años con dato.

**Categorías.** *Mejora robusta*: evaluable y con baja significativa en los cinco tratamientos (análogamente *empeora robusta* y *sin tendencia*). *Depende del tratamiento*: los tratamientos evaluables no coinciden. *No evaluable en todos*: coinciden, pero algún tratamiento no reúne 8 años. **Descartes.** *Posible artefacto del LD*: la mediana anual del LD de la serie baja (y esa baja es significativa o la serie está censurada en más del 50 %), salvo que la serie igual baje en `recensura`. *Posible cambio de método*: la baja no se repite en 2005-2017, después del cambio de método que se observa en 2004-2005 (análisis independiente, con LD común y corrección recalculados en ese período). *Mejora creíble* = mejora robusta sin ninguno de los dos descartes. Como análisis de sensibilidad, se relaja la exigencia de los cinco tratamientos: basta con al menos tres tratamientos evaluables y que bajen todos. Este análisis no usa azar.

### 3.9 Herramientas y reproducibilidad

Python 3.14.10, pandas 2.3.3, NumPy 2.4.6, SciPy 1.17.0, statsmodels 0.15.0, scikit-learn 1.8.0, mlxtend 0.23.4 y pyarrow 22.0.0 (`resultados/v4/meta.json`); Streamlit 1.52.0 para la aplicación y matplotlib 3.11.2 para las figuras de este artículo. Todo el análisis se ejecuta con `uv run python -m poal.analisis.v4` (77,7 s); `meta.json` guarda la semilla, los parámetros (1.000 réplicas *bootstrap* en P1 y P3 y 1.000 permutaciones en P2) y el hash sha256 de cada archivo de entrada. Dos corridas dan resultados idénticos, y el proyecto tiene 363 pruebas automáticas (pytest) que pasan, incluidas pruebas de ausencia de fuga de datos y de reproducibilidad.

## 4. Resultados

### 4.1 P1: ¿dónde conviene volver a medir la contaminación fecal?

**Tabla 4.** Desempeño en la prueba principal (aprende 2002-2009, comprueba 2010-2017) y en la segunda prueba (aprende 1993-2001, comprueba 2002-2017). Diferencia de PR-AUC con la regla simple e intervalo de 95 % por *bootstrap* de puntos de muestreo.

| Modelo | PR-AUC principal | ROC-AUC principal | Diferencia [IC 95 %] principal | PR-AUC segunda | Diferencia [IC 95 %] segunda |
|---|---|---|---|---|---|
| Regla simple (historial) | 0,076 | 0,665 | referencia | 0,087 | referencia |
| Árbol de decisión | 0,049 | 0,581 | −0,028 [−0,093; 0,006] | 0,084 | −0,003 [−0,014; 0,009] |
| Regresión logística | 0,125 | 0,768 | 0,049 [−0,010; 0,117] | 0,144 | 0,056 [0,033; 0,092] |
| Bosque aleatorio | 0,094 | 0,736 | 0,018 [−0,013; 0,063] | 0,112 | 0,024 [−0,025; 0,084] |

Fuentes: `resultados/v4/p1/metricas.parquet` y `resultados/v4/p1/transferencia.parquet`. Prevalencia en la prueba: 2,1 % (principal) y 2,4 % (segunda).

En la prueba principal **ningún modelo supera con seguridad a la regla simple**: los tres intervalos cruzan el cero (Tabla 4). La regresión logística tiene el mayor PR-AUC (0,125 contra 0,076), pero su ventaja puede ser azar con solo 38 episodios.

![Figura 1. Episodios sobre la norma cubiertos al volver a medir en los k puntos de mayor riesgo, contra k puntos al azar. Fuentes: resultados/v4/p1/captura.parquet y transferencia_captura.parquet.](figuras/fig1_p1_captura.png)

La Figura 1 traduce el resultado a la decisión. En la prueba principal, volver a medir en los 10 puntos con peor historial (de 182) habría cubierto 10 de los 38 episodios (26 %), y en 20 puntos cerca de 17 (45 %), revisando el 13 % de las mediciones; 20 puntos al azar cubren cerca de 4 (11 %). La regresión logística y el bosque cubren casi lo mismo (17 de 38 con 20 puntos). En la segunda prueba, con muchos puntos nuevos, la regresión logística con 20 puntos cubre 43 de 72 episodios (60 %) contra 27 (38 %) de la regla; esta ventaja hay que leerla **con cautela** (sección 7). La Figura 2 muestra los intervalos de la Tabla 4, y la Figura 3, las curvas ROC y precisión-exhaustividad: todos los modelos superan la línea base del azar (PR-AUC = prevalencia = 0,021), pero sus curvas se cruzan con la de la regla.

![Figura 2. Ventaja de cada modelo sobre la regla simple en PR-AUC, con intervalo de 95 % por bootstrap de puntos de muestreo. Fuentes: resultados/v4/p1/metricas.parquet y transferencia.parquet.](figuras/fig2_p1_ventaja_prauc.png)

![Figura 3. Curvas ROC y precisión-exhaustividad de la prueba principal. Las curvas se redibujan ajustando de nuevo los mismos modelos con la misma semilla; el script verifica que reproducen las áreas de resultados/v4/p1/metricas.parquet.](figuras/fig3_p1_roc_pr.png)

**Tabla 5.** Matriz de confusión en la prueba principal, marcando como positivas todas las muestras de los 20 puntos de mayor riesgo.

| Modelo | VP | FP | FN | VN | Sensibilidad | Precisión | Especificidad |
|---|---|---|---|---|---|---|---|
| Regla simple | 17 | 212 | 21 | 1.535 | 0,447 | 0,074 | 0,879 |
| Árbol de decisión | 9 | 211 | 29 | 1.536 | 0,237 | 0,041 | 0,879 |
| Regresión logística | 17 | 192 | 21 | 1.555 | 0,447 | 0,081 | 0,890 |
| Bosque aleatorio | 17 | 190 | 21 | 1.557 | 0,447 | 0,082 | 0,891 |

Fuente: `resultados/v4/p1/confusion.parquet`. En la regla simple hay empate de riesgo en el corte del puesto 20, que se rompe por código de estación.

**Hiperparámetros e importancia.** La validación agrupada por bahía eligió un árbol de profundidad 3 con al menos 10 filas por hoja (PR-AUC de validación 0,234, desviación 0,139, 4 pliegues válidos; `cv_arbol.parquet`). El árbol se apoya casi solo en el historial (importancia por entropía 0,986; primavera 0,014): su única hoja positiva agrupa los puntos con historial mayor a 0,24, donde 7 de 13 muestras de entrenamiento pasaron la norma (`arbol.txt`). Es decir, el árbol reaprende la regla simple, pero con escalones gruesos, y por eso rinde menos. En la regresión logística, la importancia por permutación (caída de PR-AUC en la prueba) es mayor para la macrozona (0,091) que para el historial (0,062), seguida por la lluvia (0,039) y el tipo de sitio (0,021); la estación del año no aporta (−0,002) (`importancia.parquet`).

**Análisis de errores.** Con 20 puntos, la regla deja fuera 21 episodios (`errores.parquet`): 7 ocurrieron en puntos sin mediciones en 2002-2009, donde no hay historia que mirar (todos reciben la tasa global y quedan empatados en el corte), y 14 en puntos con historia que quedaron bajo el puesto 20; 10 son de la zona centro-sur y 6 de la sur; 11 en sitios abiertos y 4 en emisarios; 8 ocurrieron con más de 10 mm de lluvia en los tres días previos. La regresión logística también deja fuera 21, pero solo 3 en puntos sin historia: la zona y el tipo de sitio le permiten ordenar los puntos nuevos.

**La lista para decidir.** Con toda la ventana 2002-2017 se ordenan 183 puntos por riesgo estimado (historial suavizado). La Tabla 6 muestra los diez primeros; los 20 prioritarios se reparten en las zonas centro-sur (7), centro (6), sur (4), austral (2) y antártica (1). Uno de los 20 (040-A-Cs, Castro) tiene su última medición en 2011 y conviene volver a medirlo primero; la lista no considera cuán reciente es la última medición, por eso se marca en vez de reordenar.

**Tabla 6.** Diez primeros puntos de la lista de prioridad para volver a medir coliformes fecales.

| Rango | Punto | Comuna | Zona | Tipo de sitio | Excedencias / mediciones | Última excedencia |
|---|---|---|---|---|---|---|
| 1 | 250-A-Vp | Valparaíso | centro | abierto | 10 / 24 | 2011 |
| 2 | 010-A-Th | Talcahuano | centro-sur | emisario | 4 / 9 | 2017 |
| 3 | 150-A-Pa | Valparaíso | centro | abierto | 7 / 25 | 2017 |
| 4 | 110-A-Pa | Valparaíso | centro | abierto | 5 / 25 | 2011 |
| 5 | 070-A-Cs | Castro | sur | abierto | 2 / 7 | 2017 |
| 6 | 040-A-Pm | Puerto Montt | sur | portuario | 4 / 24 | 2017 |
| 7 | 120-A-Th | Talcahuano | centro-sur | industrial | 4 / 27 | 2005 |
| 8 | 020-A-Pm | Puerto Montt | sur | abierto | 1 / 3 | 2017 |
| 9 | 050-A-Pa | Valparaíso | centro | abierto | 3 / 25 | 2013 |
| 10 | 140-A-Vp | Viña del Mar | centro | desembocadura | 3 / 25 | 2011 |

Fuente: `resultados/v4/p1/prioridad.parquet` (lista completa de 183 puntos, con la marca `volver_a_medir_primero`).

### 4.2 P2: ¿empeora cuando llueve?

Apriori produjo 8 reglas candidatas y las 8 sobreviven al filtro de permutaciones (q < 0,05); en la sensibilidad 1993-2017, 9 de 9. Solo una regla menciona la lluvia fuerte; tres mencionan `lluvia=seco` y son reglas de lugar que aparecen también sin lluvia; el resto describe lugar y época.

**Tabla 7.** Reglas `antecedente → excede=si` que sobreviven al filtro contra el azar (SGS 2002-2017; tasa base 2,8 %).

| Antecedente | Muestras con el antecedente | Riesgo sin el antecedente | Riesgo con el antecedente | Lift | q | Estable en 2002-09 y 2010-17 |
|---|---|---|---|---|---|---|
| lluvia fuerte | 325 | 2,4 % | 5,8 % | 2,08 | 0,002 | no |
| zona central | 348 | 1,8 % | 8,9 % | 3,17 | 0,001 | sí |
| seco y zona central | 312 | 2,1 % | 8,0 % | 2,85 | 0,001 | sí |
| primavera y zona central | 150 | 2,3 % | 11,3 % | 4,03 | 0,001 | no |
| zona central y sitio abierto | 120 | 1,9 % | 20,8 % | 7,41 | 0,001 | sí |
| primavera, seco y zona central | 144 | 2,3 % | 11,1 % | 3,95 | 0,001 | no |
| seco, zona central y sitio abierto | 111 | 2,1 % | 18,9 % | 6,73 | 0,001 | sí |
| primavera, zona central y sitio abierto | 47 | 2,3 % | 29,8 % | 10,59 | 0,001 | no |

Fuentes: `resultados/v4/p2/reglas_principal.parquet` y `estabilidad_principal.parquet`. El q mínimo alcanzable con 1.000 permutaciones es cercano a 0,001.

La lluvia fuerte **más que duplica** el riesgo (de 2,4 % sin lluvia fuerte a 5,8 % con ella), pero el riesgo sigue siendo bajo: el 94 % de las muestras con lluvia fuerte cumplió la norma. El lugar pesa más: en la zona central se supera la norma en 8,9 % de las muestras, y en sitios abiertos de esa zona en 20,8 %; incluso en días secos, esos sitios superan la norma en 18,9 % de las muestras (Figura 4). La regla de lluvia no es estable: su lift fue 1,80 en 2002-2009 y 2,36 en 2010-2017, y en el primer período no alcanzó el umbral; en cambio, cuatro reglas de lugar se repiten en ambos períodos.

![Figura 4. Riesgo absoluto de pasar la norma según lugar y época, comparado con la lluvia fuerte y con el promedio. Fuente: resultados/v4/p2/reglas_principal.parquet.](figuras/fig4_p2_lugar_vs_lluvia.png)

**Por estrato (exploratorio).** La Figura 5 muestra el riesgo con y sin lluvia fuerte en cada estrato con al menos 30 muestras en ambos grupos. Hay indicios de que la lluvia importa más en invierno (1,8 % a 12,1 %; q = 0,008), en la zona centro-sur (3,7 % a 14,5 %; q = 0,012) y en los puertos (2,2 % a 8,3 %; q = 0,094), pero son pocos casos (8 episodios en invierno, 8 en centro-sur, 4 en puertos). La prueba formal de heterogeneidad no encuentra diferencias entre estratos: p = 0,116 para la estación del año, 0,885 para la macrozona y 0,100 para el tipo de sitio (`heterogeneidad_principal.parquet`). Por eso la tabla por estrato se lee como un conjunto de hipótesis, no como hallazgos. Hay además un punto ciego: en la zona central, donde el riesgo base es mayor, solo 13 muestras tuvieron lluvia fuerte (3 episodios; 23,1 % contra 8,4 %), y quedó fuera de la evaluación.

![Figura 5. Riesgo absoluto de pasar la norma con y sin lluvia fuerte, total y por estrato. Los estratos son exploratorios. Fuente: resultados/v4/p2/lluvia_por_estrato_principal.parquet.](figuras/fig5_p2_lluvia_estratos.png)

**Sensibilidad a los umbrales.** Con soporte de 0,25 % salen entre 14 y 23 reglas según el lift; con 0,5 %, entre 8 y 11; con 1 %, 3 (`grilla_umbrales_principal.parquet`). El resultado de fondo (lugar antes que lluvia) no depende del umbral elegido. **Contraste con el análisis anterior (misma base, otra técnica).** No es una confirmación independiente: el análisis anterior del equipo usa 1993-2017, que contiene la ventana SGS 2002-2017 (`confirmacion_v3.parquet`, no recalculada). Con 3.565 muestras, la razón de odds de la lluvia fuerte es 1,29 en bruto, con un intervalo de 95 % (0,92-1,82) que incluye el 1. En la submuestra donde se puede comparar dentro de un mismo punto (1.289 muestras, 57 puntos), pasa de 1,68 en bruto a 2,07 (1,27-3,36) ajustando por punto; con Mantel-Haenszel estratificado por punto, en su propia muestra (2.613 muestras, 149 puntos), es 2,03 (1,26-3,29). Dentro de un mismo lugar la lluvia pesa más que en la comparación entre lugares, coherente con que el lugar domina.

### 4.3 P3: ¿lo que se sigue midiendo detecta la contaminación fecal?

**Tabla 8.** Desempeño en la prueba 2010-2017 (aprende 2002-2009) de los árboles con las variables vigentes, contra la regla simple del historial. Diferencia de PR-AUC con la regla e intervalo de 95 % por *bootstrap* de puntos de muestreo.

| Modelo | PR-AUC | ROC-AUC | Diferencia [IC 95 %] |
|---|---|---|---|
| Regla simple (historial) | 0,076 | 0,665 | referencia |
| Árbol solo con fosfato, amonio y nitrato | 0,031 | 0,504 | −0,046 [−0,113; 0,006] |
| Árbol con esas variables más el historial | 0,037 | 0,585 | −0,039 [−0,099; 0,003] |

Fuente: `resultados/v4/vigilancia/metricas.parquet`. 38 episodios en 1.785 muestras (prevalencia 2,1 %).

Lo que el programa sigue midiendo **no detecta la contaminación fecal**: el árbol solo con fosfato, amonio y nitrato tiene un ROC-AUC de 0,50, el mismo del azar, y un PR-AUC de 0,031, apenas sobre la prevalencia (0,021). Sumarle esas variables al historial tampoco ayuda: el árbol combinado queda bajo la regla simple (0,585 contra 0,665 de ROC-AUC), aunque el intervalo de la diferencia de PR-AUC cruza el cero. El árbol elegido (profundidad 3, al menos 20 filas por hoja; `arbol.txt`) no tiene ninguna hoja donde la mayoría de las muestras pase la norma.

![Figura 6. Izquierda: capacidad de distinguir los episodios de 2010-2017 de la regla del historial y de los árboles con las variables que se siguen midiendo. Derecha: porcentaje de muestras sobre la norma en 2002-2017 de los puntos que siguen midiéndose y de los que dejaron de medirse en 2019. Fuentes: resultados/v4/vigilancia/metricas.parquet y recorte_resumen.parquet.](figuras/fig6_p3_vigilancia.png)

**Qué dejó de vigilarse.** Desde 2019 no hay ninguna medición de coliformes fecales en el archivo. De los 183 puntos con coliformes en 2002-2017, 87 no tienen ninguna medición de agua de mar desde 2019 y 96 sí; además aparecen 58 puntos nuevos, sin historial de coliformes. Los eliminados no eran los más limpios: pasaban la norma en 3,6 % de las muestras (46 de 1.270), contra 1,6 % (26 de 1.677) los que siguen (Figura 6). De los 8 puntos crónicos (3 o más episodios), 6 ya no se miden. Las tres estaciones eliminadas con más episodios están en Valparaíso (250-A-Vp, 42 % de las muestras sobre la norma; 150-A-Pa, 28 %; 110-A-Pa, 20 %), y la estación vigente más cercana a cada una queda a unos 30 km; Valparaíso y Viña del Mar no tienen ninguna estación desde 2017 (`recorte_estaciones.parquet`). De los 20 puntos prioritarios de P1, 12 quedaron sin medir, entre ellos 6 de los 10 primeros (Tabla 6).

### 4.4 Calidad de datos: ¿mejoró el mar entre 2002 y 2017?

Esta sección no responde una de las tres preguntas: es una advertencia sobre los datos. El archivo oficial muestra muchas bajas de metales y nutrientes, y quien lo lea sin más podría concluir que el mar mejoró. De las 1.463 series, **ninguna mejora ni empeora de forma robusta**: 434 no muestran tendencia en ningún tratamiento, en 182 el resultado depende del tratamiento y 847 no tienen datos suficientes en algún tratamiento (`resumen_categorias.parquet`; Figura 7). Mejoras creíbles: 0.

![Figura 7. Resultado de cada serie (punto × contaminante) en los cinco tratamientos del <LD, por variable, y bajas que muestra el archivo oficial. Fuente: resultados/v4/p3/resumen_variable.parquet.](figuras/fig6_p3_categorias.png)

**Tabla 9.** Series evaluables y con tendencia significativa según el tratamiento del <LD.

| Tratamiento | Evaluables 2002-2017 | Bajan | Suben | Evaluables 2005-2017 | Bajan | Suben |
|---|---|---|---|---|---|---|
| oficial (LD/2 del archivo) | 1.463 | 373 | 5 | 891 | 0 | 0 |
| ld | 1.003 | 218 | 6 | 690 | 91 | 5 |
| ld2 | 1.003 | 192 | 4 | 690 | 64 | 4 |
| na (solo detectados) | 452 | 0 | 0 | 297 | 0 | 0 |
| recensura (LD común) | 1.003 | 70 | 0 | 690 | 0 | 0 |

Fuente: `resultados/v4/p3/tendencias.parquet`.

Las bajas de `ld` (91) y `ld2` (64) en 2005-2017 se concentran en amonio (65 y 58 series) y fosfato (22 y 4), cuyo LD siguió bajando después de 2005 (amonio de 0,039 a 0,023 mg/L; fosfato de 0,065 a 0,0016 mg/L; `ld_variable_anio.parquet`). Con el LD común (`recensura`) desaparecen, así que son atribuibles al cambio del límite de detección y no a una mejora; por qué el archivo oficial tampoco las muestra no lo verificamos.

El archivo oficial muestra 373 bajas significativas en 2002-2017, sobre todo de amonio (84), plomo total (74), cadmio total (73) y cromo total (72). Ninguna resiste (Figura 8): ninguna baja en los cinco tratamientos (en 146 el resultado cambia según el tratamiento y 227 no tienen datos suficientes en alguno); en 359 (96 %) también bajó el límite de detección, y en 294 la baja desaparece con el LD común; y ninguna se confirma en 2005-2017: en 266 de las 373 bajas no hay 8 años de datos en 2005-2017, porque la variable se dejó de medir en 2011, y en las otras 107 no hay baja significativa en ese período. En el cromo total y el plomo total, la mediana del LD pasó de 50 µg/L en 2002-2003 a 0,05 µg/L desde 2006, 1.000 veces menor; en el cadmio total bajó 200 veces (de 10 a 0,05 µg/L) y en el amonio cerca de 1,7 veces (de 0,039 a 0,023 mg/L) (Figura 9; `ld_variable_anio.parquet`). Plomo, cadmio y cromo totales, aceites y grasas y fósforo total no tienen datos después de 2011 (`cobertura_variable.parquet`).

![Figura 8. Por qué no se confirman las 373 bajas del archivo oficial (las razones no son excluyentes). Fuente: resultados/v4/p3/mejoras_oficial_razones.parquet.](figuras/fig7_p3_razones_mejoras.png)

![Figura 9. Mediana anual del límite de detección de tres metales totales en SGS (escala logarítmica). Fuente: resultados/v4/p3/ld_variable_anio.parquet.](figuras/fig8_p3_limite_deteccion.png)

**Sensibilidad de la definición.** Que no haya mejoras robustas está forzado en parte por la definición: el tratamiento `na` no muestra ninguna baja (0 de 452 series evaluables), así que ninguna serie puede bajar en los cinco. Al exigir solo tres o más tratamientos evaluables que bajen todos, aparecen 69 series (cromo total 35, cadmio total 15, plomo total 11, amonio 7 y sólidos en suspensión 1). En 64 de ellas el LD también cae; 61 no se pueden evaluar en 2005-2017 y las 8 que sí se pueden evaluar no confirman la baja (`sensibilidad_sin_na.parquet`). Mejoras creíbles con el criterio relajado: 0. La restricción que manda no es la exigencia de `na`, sino que después de 2005 no hay datos para comprobar.

## 5. Discusión

**P1: la minería sirvió para saber que no hacía falta un modelo complejo.** El resultado central de P1 es negativo y útil a la vez. Ningún modelo que suma zona, tipo de sitio, época y lluvia anticipó con seguridad mejor que contar las excedencias de cada punto y ordenar. Esto coincide con Searcy y Boehm (2023), cuyos modelos tuvieron un ROC-AUC mayor que el de persistencia pero sensibilidad y especificidad parecidas: aquí ocurre lo mismo, la regresión logística tiene un ROC-AUC de 0,768 contra 0,665 de la regla, pero con 20 puntos cubre los mismos 17 episodios, sin ganancia operativa. También coincide con la caída fuera de muestra que documentan Zhang et al. (2012) y Elahi et al. (2025). Para la Seremi de Salud y los municipios significa que la decisión "dónde volver a medir coliformes" se puede tomar con una lista fija y transparente: 20 puntos (11 % de los medidos) concentran casi la mitad de los episodios, cuatro veces lo que cubriría el azar. Una lista así se puede explicar a un concejal sin hablar de algoritmos, y eso es una ventaja para que se use. El algoritmo no desaparece: la minería aportó la evaluación honesta (aprender en el pasado, probar en el futuro, intervalo por punto) que permite decir que la lista basta, y la cifra de cobertura por número de puntos, que es lo que un presupuesto necesita. La sensibilidad de la lista con 20 puntos (0,447) cae dentro del rango que la literatura informa para playas no vistas (0,28 a 0,76; Elahi et al., 2025), aunque la comparación es solo orientativa: allí se predice el día, aquí se prioriza el lugar.

Donde no hay historia, la zona y el tipo de sitio sí ayudan. En la segunda prueba, con 96 de 183 puntos nuevos, la regresión logística superó a la regla con un intervalo que no cruza el cero, y el análisis de errores muestra que en la prueba principal deja fuera solo 3 episodios de puntos nuevos, contra 7 de la regla. La recomendación práctica es mixta: historial para los puntos con historia, zona y tipo de sitio para decidir sobre los puntos nuevos. No la presentamos como concluyente, por tres razones que se detallan en la sección 7: en la prueba principal la ventaja no se confirma, entre los dos períodos de la segunda prueba cambia el laboratorio, y el riesgo de los modelos por punto promedia predicciones que usan la lluvia y la época del período de prueba, lo que los favorece levemente.

**P2: llueve y empeora, pero el aviso útil es por lugar, no por lluvia.** La lluvia fuerte más que duplica el riesgo, lo que confirma lo que la literatura de playas da por sabido (Searcy et al., 2018). Lo nuevo es la magnitud absoluta: de 2,4 % a 5,8 %. Un aviso general de "no bañarse después de llover" protegería contra un riesgo que en el 94 % de los casos no se materializa, y gastaría credibilidad en lugares donde la lluvia no cambia nada. En cambio, los sitios abiertos de la zona central pasan la norma en una de cada cinco muestras (20,8 %), y en 18,9 % incluso en días secos. Cuánto agrega la lluvia ahí no se pudo evaluar: solo hubo 13 muestras con lluvia fuerte en la zona central. Para la Seremi de Salud y los municipios, la decisión que respaldan los datos es **focalizar** señalización y vigilancia por lugar. Los indicios de que la lluvia pesa más en invierno, en la zona centro-sur y en los puertos son hipótesis para un muestreo dirigido, no una base para avisos: la prueba de heterogeneidad no los respalda y descansan en 4 a 8 episodios. La comparación dentro de un mismo punto (razón de odds de 2,07 ajustada por punto) apunta en la misma dirección: el lugar explica la mayor parte de la variación y, dentro de él, la lluvia agrega. Apriori aportó enumerar combinaciones sin elegirlas a mano; el resultado dominante también se ve en una tabla de conteos, y lo decimos así.

**P3: hoy el programa no ve la contaminación fecal.** P1 y P2 dicen dónde está el problema y qué lo empeora; P3 muestra que desde 2019 nadie lo está mirando. Que los nutrientes no anticipen las bacterias fecales es esperable, porque tienen otras fuentes (afloramiento costero, ríos, acuicultura), pero aquí queda medido con los datos del propio programa: con fosfato, amonio y nitrato el árbol acierta como el azar. Así, no hay un sustituto barato que permita seguir sin coliformes. El recorte de 2019 agrava el problema: si hubiera seguido el riesgo, se habrían eliminado los puntos más limpios, y fue al revés. Para DIRECTEMAR y el MMA, que deciden qué mide el POAL, la decisión que respaldan los datos es volver a medir coliformes, empezando por las estaciones eliminadas con más episodios (Valparaíso primero) y por la lista de P1; para la Seremi de Salud, es un aviso de que el POAL ya no le entrega esa información. El algoritmo era necesario para la primera parte: una correlación entre nutrientes y coliformes no dice cuánto se anticipa en años que el modelo no vio. El recorte, en cambio, es un conteo, y lo presentamos así.

**Calidad de datos: la pregunta "¿mejoró el mar?" no se puede responder con estos datos, y eso es un hallazgo.** Un gráfico de medianas anuales del archivo oficial muestra 373 bajas. Si el MMA o un municipio lo leyera sin más, podría anunciar que los metales bajaron y relajar el seguimiento. El análisis muestra que esas bajas coinciden en el tiempo con una baja del límite de detección (de hasta 1.000 veces en el cromo y el plomo totales, 200 veces en el cadmio total) y con un cambio de método, y que en 266 de las 373 bajas no hay 8 años de datos en 2005-2017, porque la variable se dejó de medir en 2011. Esto lleva a la práctica lo que Helsel (2006) advierte en teoría: sustituir los censurados por una fracción del LD puede fabricar tendencias, y con LD múltiples (Helsel y Cohn, 1988) el riesgo es mayor. Con el tratamiento `recensura`, que lleva todo a un LD común, solo 70 series bajan (contra 373 en el archivo oficial), y en 2005-2017 ninguna. Con la mitad de los datos censurados, estamos en el régimen donde Antweiler y Taylor (2008) muestran que ningún método recupera bien los estadísticos; por eso no proponemos un método "correcto" de imputación, sino una prueba de robustez entre tratamientos. Para el MMA y DIRECTEMAR, la decisión que habilita es arreglar la medición antes de declarar mejoras: exigir límites de detección bajos y estables, que cada dato traiga su LD (hoy los valores detectados no lo traen), avisar cada cambio de método y no interrumpir variables.

**El hilo común: la calidad del dato decide qué se puede afirmar.** Las respuestas se explican por metacaracterísticas de los datos más que por el algoritmo, que es la idea de adecuación al uso de la línea de calidad de datos de Espinosa et al. (2011; 2019). En P1, la clase rara (3,7 %) y los pocos episodios por punto hacen que los intervalos sean anchos y que un modelo flexible no pueda demostrar ventaja sobre el historial; la coincidencia entre laboratorio y período limita la transferencia. En P2, las filas sin pluviómetro a 30 km o menos (13,3 % de la vista P1) quedan fuera, y la escasez de muestras con lluvia fuerte en la zona central deja un punto ciego justo donde el riesgo es mayor. En P3, la cobertura de las variables es estructural: lo que se mide desde 2019 no es lo que se medía antes, y lo que quedó casi no se detecta. En el análisis de tendencias, el 50,4 % de censura y los LD cambiantes hacen que la tendencia dependa del tratamiento. Si estas metacaracterísticas se hubieran medido antes de elegir técnicas, se habría anticipado que las tendencias no podían ser creíbles y que P1 tendría poca potencia para distinguir modelos. Proponemos que un programa de monitoreo publique, junto a sus datos, estas metacaracterísticas por variable y período, para que quien los use sepa de antemano qué preguntas se pueden responder.

**Tabla 10.** Qué decisión habilita cada resultado y quién la toma.

| Pregunta | Resultado | Decisión que habilita | Quién decide | Si el resultado hubiera sido otro |
|---|---|---|---|---|
| P1 | Ningún modelo supera con seguridad a la regla del historial; 20 puntos cubren casi la mitad de los episodios | Dónde retomar mediciones de coliformes con pocos puntos: lista fija por historial | Seremi de Salud; municipios; DIRECTEMAR/MMA para retomar el POAL | Si un modelo con época y lluvia ganara, convendría programar mediciones según calendario y lluvia |
| P2 | La lluvia fuerte sube el riesgo de 2,4 % a 5,8 %; el lugar pesa más (hasta 20,8 %) | Aviso y vigilancia focalizados por lugar, no un aviso general tras lluvia | Seremi de Salud, con municipios y DIRECTEMAR para la señalización | Si la lluvia subiera el riesgo en todas partes, se justificaría un aviso general |
| P3 | Lo que se sigue midiendo no detecta coliformes (ROC-AUC 0,50); los 87 puntos eliminados en 2019 pasaban la norma más (3,6 % contra 1,6 %) | Volver a medir coliformes, empezando por los puntos eliminados con más episodios | DIRECTEMAR y MMA (protocolo del POAL); Seremi de Salud | Si las variables vigentes anticiparan los episodios, se podría seguir sin coliformes usándolas como alerta |
| Calidad de datos | 0 mejoras creíbles de 1.463 series; las 373 bajas oficiales no se confirman | No declarar mejoras ni relajar el seguimiento; exigir LD estables y trazables | MMA (dueño del dato y de las normas) y DIRECTEMAR (operador del POAL) | Si hubiera mejoras creíbles, se buscaría qué medida las explica y se reasignaría esfuerzo |

Fuentes: `resultados/v4/p1/relevancia.md`, `p2/relevancia.md`, `vigilancia/relevancia.md` y `p3/relevancia.md`.

**¿Se podía sin algoritmo? ¿Ya se sabía?** Lo decimos sin rodeos. Que la contaminación fecal se repite en los mismos lugares y que la lluvia la empeora es conocido por quienes trabajan en el tema; también que los LD de SGS saltan en 2004-2006 se ve en una tabla. Lo que no se sabía, y requirió minería y evaluación cuidadosa, es cuánto cubre una lista de k puntos, que los modelos no la superan con seguridad, la magnitud absoluta del efecto de la lluvia frente al del lugar, que lo que se sigue midiendo no reemplaza a los coliformes y que ninguna de las 373 bajas oficiales sobrevive a pruebas de robustez. En las tres preguntas, la parte "sin algoritmo" (contar, ordenar, tabular) quedó respaldada por una evaluación que dice cuánto se puede confiar en ella.

## 6. Aplicación web

La aplicación, hecha con Streamlit, presenta los resultados para un público no experto y no recalcula nada: lee las tablas de `resultados/v4/` y avisa si falta alguna. Se ejecuta con `uv run streamlit run app/Inicio.py` desde la carpeta del proyecto. Tiene siete páginas: **Inicio** (el problema y las tres preguntas en lenguaje simple, con las fuentes y a quién sirve cada respuesta); **Datos y calidad** (exploración con filtros, metacaracterísticas, censura por laboratorio y año, y lo que corrigió el preprocesamiento); **P1 ¿Dónde volver a medir?** (cobertura por número de puntos, comparación con la regla simple y la lista de prioridad, filtrable por zona); **P2 Lluvia** (riesgo absoluto con y sin lluvia, reglas y estratos marcados como exploratorios); **P3 ¿Lo que se mide hoy la detecta?** (desempeño de los árboles con las variables vigentes, efecto del recorte de 2019 y tabla filtrable de los puntos eliminados con más episodios); **Calidad: ¿mejoró el mar?** (categorías por variable, razones por las que no se confirman las bajas oficiales y límite de detección por año); y **Conclusiones** (respuestas, limitaciones y trabajo futuro). Cada página muestra primero el hallazgo en lenguaje simple y luego el detalle técnico.

## 7. Limitaciones y amenazas a la validez

**Validez interna.** (1) *Laboratorio y período coinciden*: SGS mide desde 2002 y otros laboratorios antes; un cambio entre períodos puede ser un cambio de método. Por eso el laboratorio no es atributo de los modelos, pero la segunda prueba de P1 (aprende con 1993-2001, comprueba con 2002-2017) sigue amenazada por este cambio, y su resultado favorable a la regresión logística se lee con cautela. (2) *Riesgo por punto de los modelos*: promedia las predicciones sobre las filas del período de prueba, que usan la lluvia y la época de ese período, información que la regla simple no recibe; esto favorece levemente a los modelos y puede inflar la cobertura de la segunda prueba (60 % con 20 puntos). (3) *Codificación del historial*: el historial de entrenamiento se calcula dejando fuera la propia fila. Una verificación con codificación fuera de la muestra por año no cambia la conclusión. (4) *Permutaciones de P2*: permutar la etiqueta entre filas ignora el agrupamiento por punto y año, así que los valores p son algo optimistas.

**Validez de conclusión.** P1 tiene 38 episodios en la prueba principal; los intervalos son anchos y una diferencia entre modelos puede ser azar. En P2 hay 70 excedencias en el análisis principal, y los estratos son exploratorios. En P3 hay los mismos 38 episodios de prueba que en P1. En el análisis de tendencias, la ausencia de mejoras robustas está en parte forzada por el tratamiento `na`; por eso se informa la sensibilidad (69 series con el criterio relajado, 0 confirmadas).

**Validez de constructo.** La excedencia se define con un umbral (1.000 NMP/100 mL) y una muestra por día, no con la clasificación sanitaria completa de una playa. El `<LD` se cuenta como no excedencia y el `>1600` como excedencia. La lluvia de tres días se toma del pluviómetro más cercano a 30 km o menos, que puede no representar la cuenca que descarga en el punto. El tipo de sitio de 208 estaciones se asignó por defecto y está pendiente de revisión (`dataset_tratado/LEEME.txt`).

**Validez externa.** El POAL dejó de medir coliformes en 2019, así que no se puede comprobar si la lista de P1 sigue vigente; la lluvia CR2 llega solo hasta marzo de 2018; y los resultados son de puntos del POAL, no de todas las playas del país. La procedencia POAL del archivo del MMA es inferida, no declarada. El modelo de P3 se aprendió con el laboratorio SGS; desde 2019 mide ANAM, con otros límites de detección, así que no se puede aplicar tal cual a los datos nuevos. Que un punto "siga" significa que tiene alguna medición de agua de mar desde 2019, no que se mida igual que antes. Por último, exploramos si el invierno es más sucio: con un umbral bajo (100 NMP/100 mL) aparece en la zona central, pero con la norma de baño (1.000) desaparece, así que no lo informamos como hallazgo.

**Lo que no se hizo.** No se verificaron los valores de las normas aplicables a los metales en agua de mar, así que el análisis de tendencias no compara contra ellas; solo evalúa tendencias. Los datos no identifican al responsable de una descarga, y la asociación con lluvia o lugar no prueba causa. Faltaron variables que la literatura considera importantes: caudal y estado de emisarios y colectores, rebalses de alcantarillado, población flotante en verano, marea, oleaje y hora del muestreo. La revisión de literatura fue dirigida y no sistemática: por eso escribimos "no encontramos" y no "es el primero".

## 8. Conclusiones y trabajo futuro

**P1.** Se puede saber dónde conviene volver a medir, y en los puntos con historia basta su historial: aprendiendo con 2002-2009 y comprobando en 2010-2017, ningún modelo superó con seguridad a ordenar los puntos por dónde ya se había pasado la norma. Volver a medir en los 20 puntos con peor historial (de 182) habría cubierto cerca de 17 de los 38 episodios, contra unos 4 al azar. Pero 7 de esos 38 episodios ocurrieron en puntos sin historia; para ellos, la zona y el tipo de sitio ayudan, con cautela. **P2.** La lluvia fuerte empeora el agua (el riesgo pasa de 2,4 % a 5,8 %), pero pesa más el lugar: en sitios abiertos de la zona central uno de cada cinco muestreos pasa la norma, y casi lo mismo (18,9 %) incluso en días secos. El aviso que respaldan los datos es focalizado por lugar, no general tras la lluvia. **P3.** Lo que el programa sigue midiendo desde 2019 (fosfato, amonio y nitrato) no detecta la contaminación fecal: un árbol de decisión con esas variables acierta como el azar (ROC-AUC 0,50). Y el recorte de 2019 dejó sin medir justo los puntos que más pasaban la norma (3,6 % contra 1,6 % de las muestras; 6 de los 8 puntos crónicos), con Valparaíso y Viña del Mar sin ninguna estación. Hoy el programa no ve la contaminación fecal. **Calidad de datos.** Con estos datos no se puede afirmar que el mar mejoró entre 2002 y 2017: ninguna de las 373 bajas del archivo oficial resiste el cambio de límite de detección y de método.

La conclusión transversal es que, en este monitoreo, la calidad del dato define qué se puede decidir. La minería aportó menos por la sofisticación de los modelos que por la evaluación: comparar contra la regla sin algoritmo, probar en el futuro y repetir el análisis con distintos tratamientos del <LD.

**Trabajo futuro.** (1) Retomar las mediciones de coliformes en los puntos de `prioridad.parquet` y en los puntos eliminados con más episodios (`recorte_estaciones.parquet`), empezando por Valparaíso, y reevaluar la lista con los datos nuevos. (2) Sumar las variables que faltaron (caudal y estado de emisarios, rebalses, población flotante, marea y oleaje, hora del muestreo). (3) Extender la lluvia más allá de 2018 y a más puntos, y confirmar con muestreo dirigido los indicios de invierno, zona centro-sur y puertos. (4) Para las tendencias, exigir límites de detección estables, registrar el LD de cada dato y verificar las normas de metales antes de reevaluar tendencias. (5) Proponer al MMA que publique metacaracterísticas por variable y período (censura, LD, laboratorio, cobertura) junto a los datos abiertos.

## Referencias

Antweiler, R. C. (2015). [Segunda parte de Antweiler y Taylor, 2008] II. Group comparisons. *Environmental Science & Technology*, 49(22), 13439-13446. https://doi.org/10.1021/acs.est.5b02385

Antweiler, R. C. y Taylor, H. E. (2008). Evaluation of statistical treatments of left-censored environmental data using coincident uncensored data sets: I. Summary statistics. *Environmental Science & Technology*, 42(10), 3732-3738. https://doi.org/10.1021/es071301c

Armand-Ugon, P., Goliatt, L., Castro, A. y Gorgoglione, A. (2025). Machine learning for predicting coliform concentrations at Montevideo beaches: identifying key environmental drivers for coastal water quality management. *Earth*, 6(4), 147. https://doi.org/10.3390/earth6040147

Bourel, M., Segura, A. M., Crisci, C., López, G., Sampognaro, L., Vidal, V., Kruk, C., Piccini, C. y Perera, G. (2021). Machine learning methods for imbalanced data set for prediction of faecal contamination in beach waters. *Water Research*, 202, 117450. https://doi.org/10.1016/j.watres.2021.117450

Chandía, C., Salamanca, M., Hernández, A. y Urrutia, R. (2022). Sediment mercury concentration changes as a response to increased industrial activity in Coronel Bay, Chile. *Marine Pollution Bulletin*, 178, 113630. https://doi.org/10.1016/j.marpolbul.2022.113630

CR2, Centro de Ciencia del Clima y la Resiliencia (2018). Precipitación diaria `cr2_prDaily_2018_ghcn` (datos DGA, DMC y GHCN). Licencia CC0. http://www.cr2.cl/download/cr2_prdaily_2018_ghcn-zip/?wpdmdl=15129

DIRECTEMAR (2008). *Libro POAL 2002-2007*. Dirección General del Territorio Marítimo y de Marina Mercante. https://www.directemar.cl/directemar/site/docs/20251117/20251117122704/libro_poal.pdf

DIRECTEMAR (2021). *Protocolo de muestreo POAL*. https://www.directemar.cl/directemar/site/docs/20210728/20210728122632/protocolo_poal.pdf

DIRECTEMAR (2026). *Estandarización datos POAL 1993-2023*. https://www.directemar.cl/directemar/site/docs/20260114/20260114164231/estandarizacion_datos_poal_1993_2023.pdf

D.S. 43/2023, Ministerio del Medio Ambiente. Norma secundaria de calidad del agua y sedimentos de la bahía de Quintero-Puchuncaví (17 parámetros). https://mma.gob.cl/ministros-aprueban-ineditas-normas-secundarias-de-calidad-del-agua-y-sedimentos-para-la-bahia-de-quintero-puchuncavi/

D.S. 144/2008, MINSEGPRES. Norma de calidad para aguas de recreación con contacto directo (coliformes fecales ≤ 1.000 NMP/100 mL). https://faolex.fao.org/docs/pdf/chi86366.pdf

Elahi, A., Shumway, D., Kowalcyk, M., Shrestha, A., Caragea, D., Caragea, C. y Dorevitch, S. (2025). Machine learning, generalization, and transfer learning for predicting the exceedance of fecal indicator bacteria thresholds at beaches. *Environmental Science & Technology*, 59(42), 22386-22396. https://doi.org/10.1021/acs.est.5c02835

Encina-Montoya, F., Ramírez-Sánchez, E., Oberti-Grassau, C., Gallardo, C., Arias-Melgarejo, C., Esse, C. et al. (2025). Historical trend of ecological risk caused by copper sediment in Quintero Bay, Chile, associated with a copper smelter and refinery. *Marine Pollution Bulletin*, 211, 117410. https://doi.org/10.1016/j.marpolbul.2024.117410

Espinosa, R., Zubcoff, J. y Mazón, J.-N. (2011). A set of experiments to consider data quality criteria in classification techniques for data mining. En *ICCSA 2011*, LNCS 6783, 680-694. Springer. https://doi.org/10.1007/978-3-642-21887-3_51

Espinosa, R., García-Saiz, D., Zorrilla, M., Zubcoff, J. J. y Mazón, J.-N. (2019). S3Mining: A model-driven engineering approach for supporting novice data miners in selecting suitable classifiers. *Computer Standards & Interfaces*, 65, 143-158. https://doi.org/10.1016/j.csi.2019.03.004

Faucheux, L., Resche-Rigon, M., Curis, E., Soumelis, V. y Chevret, S. (2021). Clustering with missing and left-censored data: A simulation study comparing multiple-imputation-based procedures. *Biometrical Journal*, 63, 372-393. https://doi.org/10.1002/bimj.201900366

García-Nolazco, Torres-Cabrera, Avalos-Ramírez y Medina-Moreno (2026). Effects of pollution generated by fish processing and aquaculture activities on the marine ecosystem of Samanco Bay. *Frontiers in Marine Science*, 13. https://doi.org/10.3389/fmars.2026.1706798

González-Saldía, R., Rueda Seguel, I., Bustamante Ramos, B., Fredes Fierro, V. y Muñoz Hernández, J. (2025). Human fecal pollution source tracking in Coronel Bay (Chile) and adjacent wetlands. *Gayana*, 89(2), 99-114. https://doi.org/10.4067/s0717-6538202500020099

Grbčić, L., Družeta, S., Mauša, G., Lipić, T., Lušić, D. V., Alvir, M. et al. (2022). Coastal water quality prediction based on machine learning with feature interpretation and spatio-temporal analysis. *Environmental Modelling & Software*, 155, 105458. https://doi.org/10.1016/j.envsoft.2022.105458

Helsel, D. R. (2006). Fabricating data: How substituting values for nondetects can ruin results, and what can be done about it. *Chemosphere*, 65(11), 2434-2439. https://doi.org/10.1016/j.chemosphere.2006.04.051

Helsel, D. R. y Cohn, T. A. (1988). Estimation of descriptive statistics for multiply censored water quality data. *Water Resources Research*, 24(12), 1997-2004. https://doi.org/10.1029/WR024i012p01997

Hu, X. C., Dai, M., Sun, J. M. y Sunderland, E. M. (2023). The utility of machine learning models for predicting chemical contaminants in drinking water: Promise, challenges, and opportunities. *Current Environmental Health Reports*, 10, 45-60. https://doi.org/10.1007/s40572-022-00389-x

Kapraun, Wambaugh, Ring, Tornero-Velez y Setzer (2017). A Method for Identifying Prevalent Chemical Combinations in the U.S. Population. *Environmental Health Perspectives*, 125. https://doi.org/10.1289/EHP1265

Kaufman, S., Rosset, S., Perlich, C. y Stitelman, O. (2012). Leakage in data mining: formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data*, 6(4), 15. https://doi.org/10.1145/2382577.2382579

Liu, Li, Li, Gao y Lu (2025). Data-driven identification of pollution sources and water quality prediction using Apriori and LSTM models: A case study in the Hanjiang River basin. *Journal of Contaminant Hydrology*, 272, 104570. https://doi.org/10.1016/j.jconhyd.2025.104570

Meyer, H. y Pebesma, E. (2021). Predicting into unknown space? Estimating the area of applicability of spatial prediction models. *Methods in Ecology and Evolution*, 12, 1620-1633. https://doi.org/10.1111/2041-210X.13650

Meyer, H., Reudenbach, C., Hengl, T., Katurji, M. y Nauss, T. (2018). Improving performance of spatio-temporal machine learning models using forward feature selection and target-oriented validation. *Environmental Modelling & Software*, 101, 1-9. https://doi.org/10.1016/j.envsoft.2017.12.001

MMA, Ministerio del Medio Ambiente (2026). Mediciones de calidad de aguas y sedimentos. Portal Líneas de Base Públicas, licencia CC0. https://lineasdebasepublicas.mma.gob.cl/datos_abiertos/dataset/mediciones-de-calidad-de-aguas-y-sedimentos

Motúzová y Uher (2026). A Data Mining Framework for Pesticide Co-Occurrence Analysis Using Association Rules and Hamming Distance in Surface Water Monitoring. *Water*, 18, 2331. https://doi.org/10.3390/w18182331

NCh 1333 Of.78 (mod. 1987). Norma chilena de calidad del agua según su uso. https://ciperchile.cl/pdfs/11-2013/norovirus/NCh1333-1978_Mod-1987.pdf

Parra, S., Bravo, M. A., Quiroz, W., Querol, X. y Paipa, C. (2015). Distribution and pollution assessment of trace elements in marine sediments in the Quintero Bay (Chile). *Marine Pollution Bulletin*, 99, 256-263. https://doi.org/10.1016/j.marpolbul.2015.07.066

Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G. et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40, 913-929. https://doi.org/10.1111/ecog.02881

Saito, T. y Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLoS ONE*, 10(3), e0118432. https://doi.org/10.1371/journal.pone.0118432

Searcy, R. T. y Boehm, A. B. (2021). A day at the beach: enabling coastal water quality prediction with high-frequency sampling and data-driven models. *Environmental Science & Technology*, 55(3), 1908-1918. https://doi.org/10.1021/acs.est.0c06742

Searcy, R. T. y Boehm, A. B. (2023). Know before you go: data-driven beach water quality forecasting. *Environmental Science & Technology*, 57(46), 17930-17939. https://doi.org/10.1021/acs.est.2c05972

Searcy, R. T., Taggart, M., Gold, M. y Boehm, A. B. (2018). Implementation of an automated beach water quality nowcast system at ten California oceanic beaches. *Journal of Environmental Management*, 223, 633-643. https://doi.org/10.1016/j.jenvman.2018.06.058

Thoe, W., Gold, M., Griesbach, A., Grimmer, M., Taggart, M. L. y Boehm, A. B. (2014). Predicting water quality at Santa Monica Beach: evaluation of five different models for public notification of unsafe swimming conditions. *Water Research*, 67, 105-117. https://doi.org/10.1016/j.watres.2014.09.001

Tselemponis, A. et al. (2023). Coastal water quality modelling using *E. coli*, meteorological parameters and machine learning algorithms. *International Journal of Environmental Research and Public Health*, 20(13), 6216. https://doi.org/10.3390/ijerph20136216

Valdés, J., Vargas, G., Sifeddine, A., Ortlieb, L. y Guiñez, M. (2005). Distribution and enrichment evaluation of heavy metals in Mejillones Bay (23°S), Northern Chile: Geochemical and statistical approach. *Marine Pollution Bulletin*, 50, 1558-1568. https://doi.org/10.1016/j.marpolbul.2005.06.024

Wadoux, A. M. J.-C., Heuvelink, G. B. M., de Bruin, S. y Brus, D. J. (2021). Spatial cross-validation is not the right way to evaluate map accuracy. *Ecological Modelling*, 457, 109692. https://doi.org/10.1016/j.ecolmodel.2021.109692

Wang, Xue, Wang, A, Wang y Han (2024). Identification of pollution source and prediction of water quality based on deep learning techniques. *Journal of Contaminant Hydrology*, 261, 104287. https://doi.org/10.1016/j.jconhyd.2023.104287

Zhang, Z., Deng, Z. y Rusch, K. A. (2012). Development of predictive models for determining enterococci levels at Gulf Coast beaches. *Water Research*, 46(2), 465-474. https://doi.org/10.1016/j.watres.2011.11.027
