> **RQ reemplazadas por [`spec-analisis-v3.md`](spec-analisis-v3.md).** Este documento queda como antecedente; las preguntas, los análisis y la app vigentes están en ese spec.

# Spec — Análisis RQ1–RQ4 y aplicación Streamlit (fase 2; RQ1 y RQ2 reformuladas)

Continúa `docs/spec-tratamiento-datos.md`. Parte de sus salidas (`data/processed/mediciones_limpias.csv`, `data/processed/muestras.csv`, `poal.e6_censura.aplicar_censura`) y no repite sus decisiones. Las referencias se citan por autor-año. El detalle bibliográfico está en `../reports/Estado del arte calidad costera Chile.md`, sección "La literatura fija umbrales concretos…", que es la base metodológica de este documento.

## 0. Decisiones (salvo las marcadas)
1. Umbrales: coliformes fecales > 1000 NMP/100 mL por norma (RQ1). Para metales y As (RQ2) el criterio es la norma verificada (D.S. 43/2023 u otro) y solo si no se verifica, el P90 nacional etiquetado como tal. Se cargan en `catalogos/normas.csv` con su fuente. La verificación de la norma sigue pendiente del equipo.
2. Escenario de referencia RQ4: LD/2 (`ld2`).
3. Criterios de éxito pre-registrados: RQ3 sensibilidad ≥ 0,5 y PR-AUC > 2 × prevalencia; RQ1 razón de odds de emisario y desembocadura con IC 95 % que excluye 1 y que resiste dejar una bahía fuera, y monitoreo "insuficiente" si P(detección en temporada) < 0,5 en más de la mitad de las estaciones-año de un tipo de sitio (§3); RQ2 una estación está "expuesta" si supera el criterio en ≥ 5 de 6 escenarios de censura, y el perfil de metales es estable si ARI ≥ 0,65 (§4, Anexo A).
4. SOM excluido. Tareas 23 (tendencias) y 24 (D.S. 90) solo si sobra tiempo.
5. Despliegue en Streamlit Community Cloud (Python 3.12 si no hay 3.14); `resultados/` y `modelos/` versionados. Cuenta de GitHub: pendiente; la Tarea 22 deja todo listo para publicar y el push queda para cuando Juan indique la cuenta.
6. **(2026-11-24, falta aprobación del equipo)** RQ1 y RQ2 se reformulan para que las preguntas tengan consecuencias para la salud y la economía de las comunas costeras: RQ1 = riesgo para bañistas y capacidad de detección del monitoreo; RQ2 = exposición de la pesca artesanal a metales y arsénico. Las versiones anteriores (clustering de tipologías y Apriori de co-excedencias) pasan a Anexo A (se reutiliza dentro de RQ2) y Anexo B (opcional). RQ3 y RQ4 no cambian de pregunta.
7. **Datos externos** (2026-11-24): E2 caletas y E3 AMERB **ya descargados** del geoportal público de Subpesca y guardados en `datos_externos/` (481 caletas con pescadores, embarcaciones y especies de 2019; 901 AMERB decretadas). E4 el desembarque en toneladas por caleta **no existe en datos abiertos** (Sernapesca solo lo publica agregado por región o especie): se reemplaza por pescadores, embarcaciones y número de especies. E1 cierres de playa de la Seremi **no están en datos abiertos**: se compilan a mano desde los avisos de la Seremi y la prensa, por lo que sirven como ilustración y no como validación estadística. E5 (norma D.S. 43/2023 verificada, definición oficial de temporada de baño y, si se consigue, lluvias o caudales del Lluta y San José) sigue pendiente del equipo.
8. **Corrección pendiente del pipeline (requiere aprobación antes de tocar código):** 402 filas de agua de mar (280 de 2002, 108 de 2003, 14 de 1997 y 2000; casi todas SGS) tienen el LD informado como valor medido (plomo = 50 µg/L; cobre, zinc y cadmio = 10 µg/L, `censura = ninguna`, `ld` vacío). Deben pasar a `izq` con LD = ese valor en la etapa E5/E6. Afecta metales de 2002–2003 en RQ2, RQ3 y RQ4. Mientras no se corrija, se excluyen con el filtro descrito en `dataset_tratado/LEEME.txt`.

Dato observado al aprobar: en la ventana SGS hay 1.468 muestras con coliformes y 63 > 1000 (4,3 %), no ≈ 2 %.

## 1. Pregunta central y diseño

**Pregunta central.** ¿Qué riesgos para la salud y la economía de las comunas costeras revelan tres décadas de monitoreo costero chileno (POAL), qué parte de ellos alcanza a ver el propio monitoreo y cuáles conclusiones son robustas a la calidad de los datos?

| RQ | Técnica | Pregunta operativa | Unidad | Aporte |
|---|---|---|---|---|
| RQ1 | Modelo de excedencia (logística de Firth) y simulación del calendario de muestreo | ¿Qué fuentes costeras explican la superación de la norma de baño y qué probabilidad tiene el calendario POAL de detectar esos eventos en temporada de baño? | muestra con coliformes fecales | Evalúa si el monitoreo del Estado ve el riesgo al que se expone el bañista; se valida contra cierres de playa de la Seremi (Bourel 2021; Searcy 2018) |
| RQ2 | Clustering de perfiles de metales y As + cruce espacial con caletas y AMERB | ¿En qué zonas el agua supera un criterio de calidad por metales o As y coincide con pesca artesanal? ¿Cuántos pescadores y embarcaciones dependen de ellas y qué tan estable es el resultado? | estación (y caleta) | Exposición potencial de la pesca artesanal, cuantificada y con análisis de robustez (Singh 2004; Hennig 2007) |
| RQ3 | Clasificación | ¿Puede la química que el POAL sigue midiendo después de 2017 anticipar eventos de coliformes fecales > 1000 NMP/100 mL en bahías no vistas? | muestra | Nowcast químico con validación leave-bay-out y área de aplicabilidad (Bourel 2021; Roberts 2017; Meyer & Pebesma 2021) |
| RQ4 | Multiverso de censura | ¿Qué conclusiones de RQ1–RQ3 sobreviven a seis tratamientos de los valores < LD? | escenario | Lleva la evidencia univariada de Helsel 2006 y Antweiler & Taylor 2008 a tres tareas de minería |

El caso Arica es un caso de estudio dentro de RQ1 (Playa Chinchorro y el río San José, §3.4) y de RQ2 (caleta Vítor frente a estaciones urbanas, §4.5). No es una RQ independiente.

**Nota sobre RQ4.** El objetivo de RQ1 (coliformes > 1000) casi no depende del tratamiento de los censurados, porque ningún LD de coliformes supera 1000. RQ1 documenta esa invariancia y RQ4 se concentra en RQ2 y RQ3, donde los metales tienen hasta un 50 % de censura.

**Ventanas.**
- Principal: `ventana_principal == True` (laboratorio SGS, 2002–2017; 2012 sin POAL). Solo agua de mar (`muestras.csv` ya lo es).
- Sensibilidad temporal: serie completa 1993–2023, que mezcla seis laboratorios. Se usa como sensibilidad de RQ1 (con `era_lab` como control) y para la prueba de artefacto de laboratorio del Anexo A. Se informa aparte.
- RQ3 entrena con 2006–2017 (SGS con el panel estable) y aplica a 2019–2023 (ANAM).
- Sensibilidad de capa: solo muestras con `es_superficie_0m` (RQ1 y RQ3, escenario de referencia).

**Períodos del Anexo A, usados en RQ2** (cuatrienios alineados con la ventana): P1 2002–2005, P2 2006–2009, P3 2010–2013 (sin 2012), P4 2014–2017. En la serie completa se agregan P0a 1993–1996, P0b 1997–2001 y P5 2019–2023. Estos tres coinciden casi uno a uno con un laboratorio, y por eso sirven para la prueba de artefacto.

**Semilla global:** `SEMILLA = 20261123`. Todo proceso aleatorio la recibe explícitamente.

**Escenario de referencia:** `ld2` (LD/2). Es la práctica habitual de DIRECTEMAR y del `valor_criterio` original. RQ4 pregunta justamente si las conclusiones dependen de esta elección.

## 2. Escenarios de censura (compartidos por RQ1–RQ4)

Los escenarios se aplican a la vista ancha **después** de filtrar la ventana. Cada escenario produce, para cada variable `v`, una columna numérica `v` y mantiene `v__cens` para los ítems de RQ2.

| Escenario | Censura izquierda | Censura derecha (`>1600`) | Base |
|---|---|---|---|
| `ld` | LD | cota (1600) | cota superior, pesimista |
| `ld2` | LD/2 | cota | práctica habitual; referencia |
| `ldraiz2` | LD/√2 | cota | Hornung & Reed 1990, vía Helsel 2006 |
| `binario` | las variables con > 70 % de censura en la ventana pasan a 0/1 (detectado); el resto usa `ld2` | 1 | Antweiler & Taylor 2008: sobre 70 % ningún método recupera la magnitud |
| `na` | NaN (solo detectados) | cota | caso extremo; sesga al alza |
| `estocastica` | extracción de una lognormal truncada en (0, LD), ajustada por ROS robusto con múltiples LD por (variable, laboratorio); M = 5 réplicas con semillas `SEMILLA + m` | cota | Helsel 2012 (ROS); Liu & Brown 2014; Wei 2018 |

Reglas comunes:
- Un valor con `ld_no_informativo == True` (LD > P75 de los detectados) se trata como **NaN** en todos los escenarios, salvo `binario`, donde también es NaN porque no se sabe si fue detectado. El conteo se informa por variable.
- Las fracciones de censura que gatillan `binario` (> 70 %) y la exclusión de magnitud en RQ2 y en el Anexo A (> 70 %) se calculan una sola vez sobre la ventana principal y se guardan en `resultados/comun/censura_por_variable.parquet`, para que todos los escenarios usen la misma lista de variables.
- El escenario `estocastica` usa ROS robusto (posiciones de graficación de Hirsch–Stedinger para múltiples LD; regresión de log(detectados) sobre cuantiles normales). Si un grupo tiene < 5 detectados o < 3 valores distintos, cae a `ld2` y lo registra. Cada réplica se analiza por separado y los resultados se resumen con la media y el rango. Las comparaciones de RQ4 usan las cinco réplicas.
- Queda como opción documentada, no implementada, la "recensura al LD común máximo" (Helsel 2012). RQ3 la usa internamente para armonizar SGS y ANAM (§5.3), pero no forma parte del multiverso.

## 3. RQ1 — Riesgo para bañistas y capacidad de detección del monitoreo

**Pregunta.** ¿Qué fuentes costeras (emisarios, desembocaduras de ríos y zonas portuarias) explican la superación de la norma de baño en el litoral chileno, y qué probabilidad tiene el calendario de muestreo del POAL de detectar esos eventos durante la temporada de baño?

### 3.1 Datos y objetivo
- **Unidad:** muestra de agua de mar con coliformes fecales medidos (`muestras.csv`).
- **Objetivo:** `y = coliformes_fecales > 1000 NMP/100 mL` (D.S. 144/2008; NCh 1333). Un `>1600` cuenta como positivo y un `<LD` como negativo, porque ningún LD de coliformes supera 1000.
- **Ventana principal:** SGS 2002–2017 (63 positivos de 1.468 muestras, 4,3 %). **Sensibilidad:** serie completa 1993–2017 (181 positivos de 5.550, 3,3 %) con `era_lab` como control, porque los laboratorios previos a 2002 no censuran y tienen 10 % de muestras sobre 1000 frente a 2 % en SGS.
- **Umbral alternativo** (sensibilidad): un criterio más estricto que 1000. Su valor y su fuente se verifican contra el texto oficial antes de usarse (decisión abierta, §0).
- Prevalencia por `tipo_sitio` en la serie completa (referencia de partida, a recalcular en la tarea): emisario 12,5 % (13 de 104), desembocadura 5,2 % (13 de 251), portuario 4,8 % (50 de 1.043), industrial 2,1 %, playa_caleta 2,5 %, abierto 2,7 % y control 0 % (0 de 87).
- **Advertencia de diseño:** el efecto "emisario" descansa en pocas estaciones. La estación `030-A-Ar` (Arica, 1993–1996) aporta 7 de las 13 excedencias de ese tipo. Por eso el análisis incluye "dejar una bahía fuera" (§3.2) y el artículo no atribuye el efecto al tipo de sitio en general sin esa prueba.

### 3.2 Parte A — fuentes (modelo de excedencia)
- **Modelo principal:** regresión logística penalizada de Firth, porque hay separación (`control` tiene 0 positivos). Predictores: `tipo_sitio` (referencia `abierto`), temporada de baño (diciembre–marzo) frente al resto, `macrozona` y, en la serie completa, `era_lab`. Se agrega la interacción `macrozona × temporada` para contrastar si la estacionalidad es zonal (lluvias altiplánicas de verano en el norte).
- **Incertidumbre:** razones de odds con IC 95 % por bootstrap agrupado por bahía (`grupo_validacion`, 1.000 remuestreos), porque las muestras de una misma bahía no son independientes.
- **Robustez de la atribución:** (1) "dejar una bahía fuera": se repite el modelo quitando cada bahía con ≥ 1 positivo y se informa el rango de la razón de odds de `emisario` y `desembocadura`; (2) efectos fijos de bahía en las bahías con al menos un positivo, para separar tipo de sitio de la bahía en sí; (3) tratamiento de las 208 estaciones con `tipo_sitio` por defecto (pendiente de revisión del equipo): se repite el modelo con ellas excluidas.
- **Criterio pre-registrado:** "emisario" y "desembocadura" aumentan la excedencia si su razón de odds frente a `abierto` tiene IC 95 % que excluye 1 en la ventana principal y en la serie completa, y si ese resultado se mantiene al dejar fuera cualquier bahía.

### 3.3 Parte B — capacidad de detección del calendario
- **Cobertura (descriptiva, sin supuestos):** por estación y año, número de campañas con coliformes y fracción que cae en temporada de baño (diciembre–marzo; la definición oficial de temporada se verifica con Minsal). Resultado nacional y para Arica. Referencia: en Arica, 5 de las 29 campañas 2002–2017 caen entre diciembre y marzo, y en 3 de ellas todas las muestras estaban bajo el LD.
- **Probabilidad de detección (con supuestos declarados):**
  - Sea f la fracción de tiempo en excedencia de una estación, que se aproxima con la probabilidad de excedencia por muestra estimada en §3.2 para su tipo de sitio, macrozona y temporada. Los eventos duran d días y llegan como un proceso de Poisson con tasa f/d.
  - Con k visitas separadas por más de d días dentro de la temporada, P(detectar al menos un evento) = 1 − (1 − f)^k. Se verifica con una simulación Monte Carlo del calendario real de fechas muestreadas (10.000 réplicas).
  - **d ∈ {2, 7, 14} días** como análisis de sensibilidad. La duración típica de un evento no se conoce con los datos del POAL y se contrasta con la duración de los cierres de la Seremi (§3.4).
  - Supuesto central: la fracción de muestras excedentes es una estimación de la fracción de tiempo en excedencia. Si el muestreo se hace en condiciones no representativas (por ejemplo, tiempo seco), f queda subestimada. Esta limitación va al artículo.
- **Resultado:** P(detección en temporada) por estación y por tipo de sitio, número esperado de eventos no detectados por año, y la lista de estaciones-año con k = 0 visitas en temporada.
- **Criterio pre-registrado (inferencia propia):** el monitoreo se declara insuficiente para un tipo de sitio si P(detección en temporada) < 0,5 en más de la mitad de sus estaciones-año.

### 3.4 Validación externa y caso Arica
- **Cierres de playa de la Seremi de Salud** (dato externo E1). Para cada cierre: ¿existe una muestra POAL a ≤ 5 km y dentro de ± 30 días? Se informa la tabla completa, incluidos los cierres sin muestra.
- **Arica:** cierre de Playa Chinchorro en enero de 2017 (entre la desembocadura del río San José y el emisario) y en febrero de 2025. No hay muestras POAL de Arica en enero de 2017 (2017 tiene campañas en junio y octubre), y 2025 queda fuera del rango del dataset (el último año es 2023). Antes de afirmar cobertura se verifica con el catálogo qué estaciones están a ≤ 5 km de Chinchorro y de la desembocadura del San José: `010-A-Ar` figura como desembocadura, pero hay que confirmar si corresponde al Lluta o al San José.
- **Series de CF** por estación de Arica con los meses de temporada marcados.
- **Contraste lluvias:** si se consigue la precipitación del altiplano o el caudal de los ríos Lluta y San José (dato externo E5), se contrasta con los eventos. Si no se consigue, queda como limitación (falta de forzantes, Searcy 2018).

## 4. RQ2 — Exposición de la pesca artesanal y la extracción de mariscos a metales y arsénico

**Pregunta.** ¿En qué zonas del litoral el agua presenta metales o arsénico sobre un criterio de calidad y coincide con caletas pesqueras y áreas de manejo (AMERB)? ¿Cuántos pescadores y embarcaciones dependen de esas zonas, y qué tan estable es el resultado según el tratamiento de los valores bajo el LD?

### 4.1 Datos y criterio
- **Unidad:** estación (`id_estacion`) en la ventana principal. Sensibilidad: serie completa.
- **Panel:** Cu, Cd, Pb, Hg, Cr, As y Zn, en fracción disuelta (comparable entre SGS 2007+ y ANAM, y es la fracción más relacionada con la biodisponibilidad). Los metales totales entran como sensibilidad (ANAM no los mide). Se excluyen las variables con LD no informativo en la unidad.
- **Atributos por estación y variable:** frecuencia de detección, mediana y P90 (estos dos solo si la censura ≤ 70 %, Antweiler & Taylor 2008) y proporción de campañas sobre el criterio.
- **Criterio de calidad:** el valor de la norma verificada (D.S. 43/2023 y otros criterios de protección de la vida acuática; decisión abierta 1 de §0) con su fuente en `catalogos/normas.csv`. **No se inventan valores.** Si el equipo no logra verificar la norma a tiempo, la pregunta se reformula como "exposición relativa": estaciones en el decil superior nacional de cada variable, etiquetadas `umbral_tipo='p90'`. En ese caso el artículo dice explícitamente que no es una excedencia normativa.

### 4.2 Perfiles de exposición
- Clustering de estaciones según su perfil de metales y As, con la maquinaria del Anexo A (PCA, Ward y k-means, elección de k por silhouette, estabilidad por bootstrap de Hennig 2007).
- Cada perfil se nombra a partir de sus valores y nunca antes de verlos (por ejemplo "As y Cu elevados", "Pb y Zn elevados", "referencia").

### 4.3 Cruce espacial con pesca artesanal
- **Datos externos (ya descargados en `datos_externos/`):** capa de caletas pesqueras artesanales de Subpesca (481 puntos, año 2019, con pescadores, embarcaciones, organizaciones y especies) y capa de AMERB decretadas (901 polígonos). Se filtran las AMERB con vigencia vencida. No hay desembarque en toneladas por caleta en datos abiertos.
- **Asignación:** cada caleta o AMERB se asocia a la estación más cercana dentro de un radio r (distancia geodésica, estaciones con `coord_dudosa == False`). **r = 10 km** como valor principal y {5, 20} km como sensibilidad; no hay estándar, es inferencia propia. Las caletas sin estación dentro de r se informan como "sin cobertura", no como "sin exposición".
- **Salida:** por caleta, la fracción de campañas sobre el criterio, el perfil de exposición, los pescadores (hombres y mujeres), las embarcaciones, las organizaciones y las especies (foto 2019). Agregado por comuna y macrozona: caletas, pescadores y embarcaciones asociados a estaciones expuestas. Cobertura de referencia: 190 de 481 caletas (40 %) tienen una estación a ≤ 10 km, y concentran 51.083 de 87.011 pescadores (59 %).
- **Contingencia:** las regiones VI, VII, IX y XIV no tienen ninguna caleta a ≤ 10 km de una estación, y el resultado de RQ2 no las representa. Si se consigue el anuario de Sernapesca con desembarque por caleta, se agrega como medida adicional de dependencia.

### 4.4 Robustez (se conecta con RQ4)
Se repite con los seis tratamientos de los censurados (§2), con r ∈ {5, 10, 20} km, con total frente a disuelto y con norma frente a P90. Una estación se declara **expuesta** si supera el criterio en ≥ 5 de los 6 escenarios de censura.

### 4.5 Caso Arica
- Caleta Arica (1.301 pescadores, 222 embarcaciones, a 0,4 km de la estación portuaria `060-A-Ar`) frente a Camarones (46 pescadores, `010-A-Cam`) y a las demás estaciones de la ciudad (`150-A-Ar`, `110-A-Ar`, `090-A-Ar`, `160-A-Ar`), con control `170-A-Ar` y `120-A-Ar`. La caleta Vítor (`010-A-Vit`, 2013–2017) tiene estación, pero no figura en la capa de caletas.
- Hipótesis a contrastar: parte del arsénico disuelto del norte tiene origen natural (fondo geoquímico de los ríos). Se contrasta comparando desembocaduras con estaciones control. No se afirma un origen antrópico sin esa comparación. Arica está en el percentil 91 de As disuelto entre comunas.

### 4.6 Limitaciones
- **Es exposición potencial, no concentración en los organismos.** Arica no tiene biota ni sedimento en el POAL (todo el país tiene 133 mediciones de biota, casi todas de Punta Arenas y Chiloé). Los informes de IFOP (moluscos del norte con As sobre 2,0 mg/kg) se usan como contraste cualitativo.
- No se estima riesgo de salud humana: faltan datos de consumo.
- Las cifras de pescadores y embarcaciones son una foto de 2019 y dependen de que la caleta se pueda asignar a una estación (el supuesto de distancia se prueba con 5, 10 y 20 km).

## 5. RQ3 — Clasificación de eventos de coliformes fecales

### 5.1 Objetivos y datos
- **Objetivo principal:** `y = coliformes_fecales > 1000 NMP/100 mL`. Incluye la censura derecha `>1600`. La censura izquierda (por ejemplo `<1,8`) es negativa.
- **Objetivo secundario:** `y = coliformes_fecales detectado` (`censura != 'izq'`), con una prevalencia mucho mayor. Sirve para estabilizar las comparaciones cuando hay pocos positivos.
- **Muestras:** ventana SGS 2006–2017, con coliformes medidos y emparejados en la misma estación y fecha (Boehm 2007). Se espera una prevalencia de ≈ 2 % del objetivo principal, es decir, del orden de 60–90 positivos. Esta cifra se informa como limitación y se calcula con datos reales en la Tarea correspondiente.

### 5.2 Predictores (control de fuga por diseño)
Solo entran variables que el POAL **sigue midiendo en 2019–2023**. Según el conteo sobre el CSV original en agua de mar, ANAM 2019–2023 mide:
- metales disueltos: Cu, Cd, Hg y Pb (840 muestras), Cr (591) y As (840);
- N-amonio (697), fosfato (697) y nitrato (698);
- HAPs individuales e hidrocarburos fijos (≈ 386);
- DBO5 (696).

ANAM **no** mide coliformes, Zn, metales totales, OD, SST, NTK ni aceites y grasas.

- **Regla de selección** (`seleccionar_predictores`): la variable entra si cumple las tres condiciones:
  1. está medida en ≥ 50 % de las muestras de entrenamiento;
  2. está medida en ≥ 50 % de las muestras 2019–2023;
  3. su frecuencia de detección en el entrenamiento es ≥ 5 %.

  Con los conteos de la auditoría se espera el conjunto {`cobre_disuelto`, `cadmio_disuelto`, `mercurio_disuelto`, `plomo_disuelto`, `cromo_disuelto`, `n_amonio`, `fosfato_p`, `n_nitrato`}, más `arsenico_disuelto` si cumple la condición 1 (SGS solo lo tiene en ≈ 1.366 filas).
  - DBO5 queda fuera porque SGS la midió solo 22 veces.
  - Los HAPs individuales quedan fuera porque se espera que no lleguen al 5 % de detección.
- **Contexto permitido:** `temporada`, `tipo_sitio` y `macrozona`. Son atributos generalizables a bahías no vistas.
- **Prohibidos** (un test lo verifica): `id_estacion`, `id_muestra`, `cuerpo_agua`, `grupo_validacion`, `latitud`, `longitud`, `fecha`, `anio`, `campana`, `laboratorio_norm`, `zona_sacrificio` y cualquier columna `coliformes_*`. Las coordenadas y la bahía actúan como identificador (Meyer 2018).
- **Modelo ampliado** (solo 2006–2017, sin aplicación posterior): post-2017 + `solidos_suspendidos`, `oxigeno_disuelto`, `nitrogeno_kjeldahl` y `aceites_grasas`. La diferencia de PR-AUC entre el modelo ampliado y el post-2017 cuantifica la información que se perdió al reducir el protocolo en 2019.
- **Armonización SGS–ANAM:** antes de entrenar, cada predictor se **recensura al LD común** = max(mediana del LD SGS, mediana del LD ANAM). Todo valor bajo ese LD queda como `<LD común` y luego se aplica el escenario. Así el modelo no aprende umbrales que ANAM no puede reproducir. El cambio se registra.
- Para cada predictor se agrega un indicador `v__cens_bin` (1 si `<LD`). Entra solo en el chequeo de artefacto de LD (§5.5), no en el modelo principal.

### 5.3 Validación, modelos y métricas
- **Esquemas de CV**, ambos con 5 pliegues × 10 repeticiones:
  1. `StratifiedGroupKFold(groups=grupo_validacion)`, que deja fuera bahías completas;
  2. `StratifiedKFold`, aleatorio.

  El **optimismo** = PR-AUC(aleatoria) − PR-AUC(agrupada) es un resultado en sí mismo (Roberts 2017; Meyer 2018; Ploton 2020).
  - Con pocos positivos, varios pliegues agrupados pueden quedar sin positivos. Por eso las métricas se calculan sobre las predicciones fuera de pliegue **agrupadas por repetición** y se informa la media ± DE entre repeticiones. Las métricas por pliegue también se guardan.
- **Modelos:**
  - `DummyClassifier(strategy='prior')` como línea base;
  - `LogisticRegression(class_weight='balanced')` con `SimpleImputer(add_indicator=True)` y `StandardScaler`;
  - `RandomForestClassifier(class_weight='balanced_subsample', n_estimators=500)`;
  - `HistGradientBoostingClassifier(class_weight='balanced')`, que admite NaN de forma nativa.

  Todo preprocesamiento (log10, escalado, imputación, codificación one-hot) va **dentro** del `Pipeline`, para que se ajuste solo en cada pliegue de entrenamiento (Kaufman 2012). No se usa SMOTE: se prefiere la ponderación de clases (Bourel 2021).
- **Hiperparámetros:** CV anidada con `GroupKFold(3)` interna y `average_precision` como puntuación, sobre una rejilla pequeña y declarada:
  - logística: C ∈ {0,01; 0,1; 1; 10};
  - RF: `max_depth` ∈ {None, 5, 10}, `min_samples_leaf` ∈ {1, 5, 20};
  - HGB: `learning_rate` ∈ {0,05; 0,1}, `max_depth` ∈ {3, None}, `min_samples_leaf` ∈ {10, 40}.
- **Métricas** (nunca exactitud, Saito & Rehmsmeier 2015):
  - PR-AUC (average precision) con su línea base = prevalencia;
  - ROC-AUC;
  - sensibilidad y especificidad en el umbral elegido;
  - Brier y curva de calibración (10 bins por cuantiles).
- **Umbral:** se elige en las predicciones fuera de pliegue del CV **interno**, como el menor umbral que logra sensibilidad ≥ 0,5. Ese es el objetivo de gestión de "detectar la mitad de los eventos" y es coherente con el rango 0,3–0,76 entre sitios que reportan Searcy 2018 y Elahi 2025. Luego se aplica al pliegue externo.
- **Comparación de modelos:** con el mismo particionado y las mismas semillas para todos. Diferencias de PR-AUC entre repeticiones mediante una prueba de Wilcoxon pareada sobre las 10 repeticiones, informada como descriptiva porque las repeticiones no son independientes.

### 5.4 Interpretabilidad y análisis de errores
- **SHAP:** TreeSHAP (Lundberg 2020) sobre RF y HGB ajustados con todo el entrenamiento. Se informa la media de |SHAP| y un gráfico beeswarm, exportado como datos.
  - Respaldo si `shap` no instala en Python 3.14: importancia por permutación de sklearn, agrupada por variable, con la sustitución anotada en el artículo.
- **Chequeo de artefacto de LD:**
  1. correlación de Spearman entre el valor SHAP de `v` y `v__cens_bin`;
  2. reentrenamiento agregando `v__cens_bin`: si el indicador desplaza al valor en el ranking, la importancia de `v` era la del LD;
  3. reentrenamiento excluyendo las muestras con `ld_no_informativo`.

  Una variable se marca como "importancia dudosa" si (1) da |ρ| > 0,5 o si en (2) el indicador queda por encima del valor.
- **Análisis de errores:** tasas de falsos negativos y falsos positivos en el umbral, por `tipo_sitio`, `macrozona`, `temporada` y bahía, con su n. Se listan las bahías con FN = 100 %.

### 5.5 Aplicación a 2019–2023
- Se ajusta el mejor modelo de la CV agrupada (máximo PR-AUC medio) con todo el entrenamiento y se predicen las muestras ANAM 2019–2023, que son las que ya no miden coliformes.
- **Área de aplicabilidad** (Meyer & Pebesma 2021):
  - índice de disimilitud DI = distancia euclídea mínima a los datos de entrenamiento, en el espacio de predictores estandarizados y ponderados por la media de |SHAP|, dividida por la distancia media entre pares del entrenamiento;
  - umbral = Q3 + 1,5·IQR del DI calculado fuera de pliegue (CV agrupada);
  - `dentro_aoa = DI ≤ umbral`.
- **Producto:** `probabilidad`, `dentro_aoa` y `di` por muestra, agregados por bahía × año como "**mapa de riesgo indicativo**". El resultado no es una prevalencia estimada y el texto y la app lo dicen así.
- **Modelos guardados:** `modelos/rq3_<objetivo>_<modelo>_<escenario>.joblib` más un `.json` con predictores, umbral, versiones, semilla y métricas.

## 6. RQ4 — Multiverso de censura

- **Orquestación:** para cada escenario en {`ld`, `ld2`, `ldraiz2`, `binario`, `na`, `estocastica`×5}, se ejecutan RQ1, RQ2 y RQ3 completos con la misma semilla y se escriben en `resultados/<rq>/<escenario>/`.
- **Métricas de comparación** frente a la referencia `ld2`:
  - **RQ1:** razón de odds de `emisario` y `desembocadura` y su IC por escenario (se espera invariancia, §1), y variación del umbral alternativo.
  - **RQ2:**
    - Jaccard entre los conjuntos de estaciones "expuestas" de cada escenario frente a `ld2`;
    - ARI entre las particiones de perfiles (mismo algoritmo y k) y disimilitud de Procrustes entre las puntuaciones PC1–PC3 (Faucheux 2021; Wei 2018);
    - variación de las caletas, pescadores y toneladas asociados a estaciones expuestas;
    - cambio del k elegido.
  - **RQ3:**
    - media, DE y rango de PR-AUC (CV agrupada) entre escenarios;
    - estabilidad del ranking SHAP mediante la W de Kendall entre escenarios y el τ de Kendall frente a la referencia;
    - variación del optimismo.
- **Criterios de supervivencia**, fijados antes de ver los resultados:

  | Conclusión | Sobrevive si |
  |---|---|
  | "Emisarios y desembocaduras elevan la excedencia de coliformes" (RQ1) | IC 95 % de la razón de odds excluye 1 en todos los escenarios y al dejar fuera cualquier bahía |
  | "La estación E está expuesta a metales o As" (RQ2) | supera el criterio en ≥ 5 de 6 escenarios (en `estocastica`, en ≥ 3 de 5 réplicas) |
  | "Existe el perfil de exposición P" (RQ2) | ARI ≥ 0,65 frente a la referencia en todos los escenarios (Steinley 2004: ≥ 0,65 moderado) y mismo k en ≥ 5 de 6 escenarios |
  | "La química anticipa eventos de CF" | PR-AUC agrupada > 2 × prevalencia en todos los escenarios |
  | "La variable v es la más importante" | top-3 SHAP en todos los escenarios y no marcada como importancia dudosa |
  | "La CV aleatoria es optimista" | optimismo > 0 en todos los escenarios |

- **Salida:** la tabla `resultados/rq4/supervivencia.parquet` (conclusión, rq, escenarios_ok, escenarios_total, sobrevive, detalle) es el resultado central del artículo y de la app.

## 7. Caso Arica

- **Estaciones:**
  - presión: `030-A-Ar` (emisario), `110-A-Ar` (Golden Omega), `150-A-Ar` (pesquera Coloso/TTMM/COMAP) y `010-A-Ar` (desembocadura del Lluta);
  - referencia: `170-A-Ar` (Corazones Control) y `120-A-Ar` (La Lisera).
- **Contenido:**
  1. Series por estación y variable (CF, N-amonio, fosfato, Cu y As disueltos) con los < LD marcados.
  2. **Prueba de signos pareada con censura** para cada estación de presión frente a Corazones, en la misma fecha. El par es + si el valor de presión > control, − si es menor, e indeterminado si el orden no se puede saber, por ejemplo cuando ambos son < LD o uno es < LD con un LD mayor que el otro valor. Se aplica una binomial sobre los pares determinados (Helsel 2012, cap. sobre pruebas pareadas).
  3. Contraste verano frente a resto en CF.
  4. Resultados de Arica en RQ1 (cobertura de temporada y probabilidad de detección, §3.4), en RQ2 (caleta Vítor frente a estaciones urbanas, §4.5) y en el riesgo indicativo de RQ3 2019–2023.
- **Hipótesis contrastable** (estado del arte): gradiente norte contaminado frente a sur limpio y estacionalidad estival. La comparación con Campos & Lund 1985 es solo cualitativa.

## 8. Opcionales (solo si sobra tiempo)

- **Tendencias con censura:** Mann-Kendall estacional sobre las medianas por bahía y campaña con censura tratada como empate (Helsel 2012), y la pendiente de Akritas–Theil–Sen para las variables con ≤ 70 % de censura. Solo dentro de SGS.
- **Experimento natural D.S. 90/2000:** diferencias en diferencias de CF y N-amonio en estaciones de emisario frente a control, antes y después de la entrada en vigencia de la norma de emisión. La fecha de corte exacta se verifica antes de implementar.
- **SOM** (minisom) como cuarto algoritmo del análisis de perfiles (Anexo A).
- **Co-excedencias** (Apriori/FP-growth, Anexo B) como análisis de apoyo de RQ2.

## 9. Contrato de resultados

Todo análisis escribe en `resultados/`. Esa carpeta se versiona porque la app y el artículo leen los mismos números. Las tablas van en Parquet y los resúmenes en JSON con claves en español.

```
resultados/
  manifiesto.json                 # fecha, semilla, versiones, sha256 de muestras.csv, escenarios, config de cada RQ
  comun/censura_por_variable.parquet
  eda/muestras_app.parquet        # subconjunto de columnas para filtros (sin datos sensibles; datos CC0)
  eda/calidad.parquet             # variable, laboratorio_norm, n, pct_izq, pct_der, ld_mediana, n_ld_distintos, pct_ld_no_informativo
  eda/cobertura.parquet           # grupo_validacion, anio, variable, n
  rq1/{modelo_fuentes, loo_bahia, cobertura, deteccion, cierres_seremi}.parquet, resumen.json
  rq2/panel.json
  rq2/<esc>/{estaciones, perfiles, estabilidad}.parquet, resumen.json
  rq2/{caletas_exposicion, cobertura_espacial}.parquet
  anexo_b/<esc>/{items, reglas, barrido}.parquet   # solo si se hace el análisis opcional
  rq3/<esc>/{metricas_cv, oof, curvas, shap, errores, aplicacion_post2017}.parquet, {chequeo_ld, resumen}.json
  rq4/{particiones, procrustes, reglas_jaccard, clasificacion, shap_rangos, supervivencia}.parquet
  arica/{series, pareado, contexto}.parquet
modelos/rq3_*.joblib + .json
```

## 10. Aplicación Streamlit

La app sigue la estructura mínima de la pauta (§4.1 y la figura de §6.2). Es multipágina, con `app/Inicio.py` y `app/pages/`. **Solo lee `resultados/`**: no reentrena ni recalcula modelos pesados. El público son personas no especialistas, así que cada módulo prioriza la interpretación sobre el detalle técnico.

| Página | Contenido | Filtros |
|---|---|---|
| Inicio (Módulo 1) | Problema, pregunta central y RQ1–RQ4 en lenguaje llano, fuente (MMA/POAL-DIRECTEMAR, licencia CC0), objetivos, cómo leer la app | — |
| Exploración (Módulo 2) | Estadísticos descriptivos, distribuciones (log), mapa de estaciones, cobertura bahía × año, calidad: % censura por variable y laboratorio, LD y laboratorios por período, correlaciones (Spearman) | bahía, región/macrozona, período, parámetro, laboratorio |
| Riesgo para bañistas (RQ1) | Qué se pregunta y por qué importa; razones de odds por tipo de sitio con IC y prueba "dejar una bahía fuera"; cobertura de la temporada de baño; probabilidad de detección según la duración del evento; cierres de la Seremi frente al muestreo; interpretación | tipo de sitio, macrozona, temporada, duración del evento |
| Pesca artesanal y exposición (RQ2) | Qué es un perfil de exposición; mapa de estaciones expuestas y de caletas/AMERB; pescadores y embarcaciones asociados; robustez frente a radio, norma y tratamiento de censura; aviso visible de "exposición potencial" | radio, variable, escenario, comuna |
| Riesgo de coliformes (RQ3) | Pregunta; comparación de modelos (PR-AUC con línea base); optimismo aleatoria frente a agrupada; curvas PR/ROC/calibración; SHAP; errores; mapa de riesgo indicativo 2019–2023 con el AOA atenuado y advertencia visible | modelo, objetivo, bahía, año |
| Robustez (RQ4) | Tabla de supervivencia con semáforo; ARI, Jaccard y PR-AUC por escenario; explicación de qué es un "< LD" | escenario |
| Caso Arica | Mapa local, series, prueba pareada, Arica en RQ1–RQ3 | estación, variable |
| Conclusiones y limitaciones (Módulo final) | Hallazgos que sobreviven, recomendaciones de gestión, limitaciones (confusión laboratorio-período, censura, pocos positivos, sin meteorología, procedencia POAL inferida) | — |

- **Comunes:**
  - `app/comun.py` concentra la carga con `@st.cache_data`, la ruta de resultados (configurable con la variable de entorno `POAL_RESULTADOS`, para los tests), la paleta y los textos de ayuda.
  - Gráficos en Plotly.
  - Toda página muestra la fuente y una caja de "cómo leer este gráfico".
- **Despliegue:** Streamlit Community Cloud desde el repo de GitHub, con `requirements.txt` exportado por uv en la raíz y `resultados/` versionado.
  - Si Community Cloud no ofrece Python 3.14, se fija la versión más alta disponible en la configuración del despliegue y se verifica que las versiones fijadas instalen (decisión abierta).

## 11. Reproducibilidad

- `uv run python -m poal` (fase 1) → `uv run python -m poal.analisis --todo` (fase 2) → `uv run streamlit run app/Inicio.py`.
- `requirements.txt` exportado con `uv export --no-hashes --no-dev --format requirements-txt`.
- `manifiesto.json` con versiones de las bibliotecas, semilla, configuración y hash de las entradas.
- Modelos entrenados en `modelos/`.
- README con instrucciones de instalación, ejecución y despliegue.
- La configuración de cada RQ vive en `src/poal/analisis/config.py`, como constantes con nombre, y se copia al manifiesto.

## 12. Amenazas a la validez (para el artículo)

1. **Laboratorio confundido con período**: se mitiga con la ventana SGS y la prueba de artefacto.
2. **Múltiples LD dentro de SGS**: se mitiga con `ld_no_informativo` y el multiverso.
3. **Pocos positivos en RQ3**: se informa la prevalencia y la varianza entre repeticiones, y se usa el objetivo secundario.
4. **Faltan forzantes meteorológicos**, que son los predictores clásicos de FIB (Searcy 2018).
5. **El cambio de laboratorio en 2019 es un cambio de dominio**: se mitiga con el LD común y el AOA.
6. **Umbrales de Apriori sin estándar**: se mitiga con el barrido y la significancia.
7. **La brecha bibliográfica se documentó con búsquedas dirigidas**: el artículo escribe "no encontramos" y no "es el primero".
8. **La procedencia POAL es inferida.**
9. **Efecto "emisario" sostenido por pocas estaciones** (030-A-Ar aporta 7 de 13 excedencias): se mitiga con "dejar una bahía fuera" y se informa el rango.
10. **Supuesto de duración de los eventos y de f ≈ fracción de muestras excedentes** en la probabilidad de detección: se mitiga con el barrido de d y se contrasta con la duración de los cierres de la Seremi.
11. **Exposición potencial, no concentración en mariscos**: Arica no tiene biota ni sedimento en el POAL.
12. **Dependencia de datos externos**: caletas y AMERB ya están descargadas. Siguen pendientes los cierres de playa de la Seremi (compilación manual) y la verificación de la norma (§4.1 tiene una reformulación a exposición relativa).
13. **LD informado como valor medido en 2002–2003** (decisión 8 de §0): hasta corregirlo, sesga metales de esos años.
14. **208 estaciones con `tipo_sitio` por defecto** (pendiente del equipo): se mitiga con la sensibilidad que las excluye (§3.2).


## 13. Anexo A — Tipologías de presión (diseño previo de RQ1; ahora es el método de perfiles de RQ2)

> Este anexo conserva el diseño original. Se reutiliza en RQ2 (§4.2) para agrupar estaciones por perfil de metales. Las subsecciones se numeran 13.x. El panel de variables y las atribuciones a "RQ1" de este anexo se leen como "el análisis de tipologías".

### 13.1 Atributos
- **Unidad principal:** bahía (`grupo_validacion`) × período. Se exigen ≥ 3 muestras en la unidad. Agregar por bahía y período, y no por muestra, evita mezclar campañas y suaviza la variabilidad extrema entre muestras (Singh 2004; Shrestha & Kazama 2007; la agregación es inferencia propia).
- **Unidad de sensibilidad:** estación (`id_estacion`) × período. Se usa para validar contra `tipo_sitio`, que es un atributo de estación.
- **Panel de variables:** variables de agua de mar presentes en ≥ 90 % de las unidades de la ventana principal, excluyendo:
  - el miembro redundante de cada par marcado en E5 (se conserva `fosforo_total` y se descarta `fosfato_p`);
  - las variables con 100 % de censura.

  La lista resultante se congela en `resultados/rq1/panel.json`. Con la auditoría se esperan unas 14 variables: metales totales y disueltos, nutrientes (N-amonio, N-nitrato, P total, NTK), coliformes fecales, aceites y grasas, HAPs, sólidos suspendidos y OD.
- **Atributos por variable `v` y unidad:**
  - `fd_v`: frecuencia de detección = proporción de muestras con `censura != 'izq'`, sin contar las de LD no informativo. Es independiente del escenario y no requiere imputar.
  - `med_v` y `p90_v`: mediana y percentil 90 de los valores del escenario. **Solo** se calculan para variables con ≤ 70 % de censura en la ventana (Antweiler & Taylor 2008). Si la censura es mayor, la variable entra únicamente con `fd_v`.
- **Transformación:** log10(x + c), donde c es la mitad del mínimo positivo de la variable. Luego z-score entre unidades y PCA, reteniendo las componentes que acumulan ≥ 80 % de la varianza, para reducir la colinealidad (Singh 2004). El clustering opera sobre las puntuaciones PCA.
- **Faltantes:** se excluye la unidad a la que le falte algún atributo del panel y se informa el número de unidades excluidas. No se imputa a nivel de unidad.

### 13.2 Algoritmos y elección de k
- Ward (euclídea), k-means (`n_init=50`) y HDBSCAN (`min_cluster_size=5`, `min_samples=3`; deja como ruido las unidades atípicas, Campello 2013). SOM queda opcional (Astel 2007): solo se implementa si sobra tiempo y como cuarta partición en la concordancia.
- k ∈ {2, …, 8} para Ward y k-means. Se calculan silhouette (Rousseeuw 1987), Davies-Bouldin e inercia (codo).
  - **Regla de decisión, fijada antes de ver los resultados:** el k con mayor silhouette entre los que dejan todos los clusters con ≥ 5 unidades. El empate (diferencia < 0,02) se rompe por el menor Davies-Bouldin. El codo se informa como apoyo y no decide.
  - El k elegido para Ward se usa también para k-means, para que la concordancia sea comparable.

### 13.3 Validación
- **Interna:** silhouette, Davies-Bouldin y Calinski-Harabasz del k elegido.
- **Estabilidad (Hennig 2007):** B = 200 remuestreos bootstrap de las unidades. En cada uno se vuelve a agrupar con el mismo k y, para cada cluster original, se toma el máximo Jaccard frente a los clusters del remuestreo.
  - Clasificación por Jaccard medio: ≥ 0,75 estable; 0,60–0,75 indica patrón; ≤ 0,50 disuelto. Estos umbrales hay que verificarlos contra el texto de Hennig 2007 antes de redactar.
- **Concordancia entre algoritmos:** ARI entre pares Ward/k-means/HDBSCAN. En las comparaciones con HDBSCAN se excluye el ruido y se informa el número de unidades consideradas.
- **Externa:**
  - Clusters × `zona_sacrificio` de la bahía: ARI, NMI, una prueba de Fisher 2×2 por cluster frente al resto con corrección de Benjamini–Hochberg, y una prueba global por permutación de la NMI (9999 permutaciones).
  - En la unidad estación × período, clusters × `tipo_sitio`: NMI más un perfil de residuos estandarizados de chi² por celda.
- **Confusor oceanográfico (macrozona):** permutación de `zona_sacrificio` **dentro** de cada macrozona. Si la asociación cluster–zona de sacrificio desaparece bajo esa permutación estratificada, el patrón se atribuye a la oceanografía norte/sur y no a la presión. También se informa la NMI(cluster, macrozona).
- **Prueba de artefacto de laboratorio:**
  1. **Serie completa:** se agrupa con el mismo procedimiento sobre P0a–P5. Luego se predice `era_lab` a partir de la etiqueta de cluster con una regresión logística one-hot y CV agrupada por bahía, y se compara la exactitud balanceada contra la línea base de permutación.
     - Se declara **artefacto** si NMI(cluster, era_lab) > NMI(cluster, bahía) o si la predicción de `era_lab` supera al percentil 95 de la línea base de permutación.
  2. **Dentro de SGS:** índice de persistencia = proporción de bahías cuya etiqueta se mantiene en ≥ 75 % de sus períodos. Se compara la NMI(cluster, período) con la NMI(cluster, bahía). Si domina el período, el patrón es temporal o de régimen de LD, no espacial.
- **Caracterización:** perfil de cada cluster con la mediana de los z de cada atributo y la `fd`. Cada cluster se nombra con un rótulo interpretativo (por ejemplo "aguas servidas urbanas", "metales minero-portuarios", "carga orgánica industrial-pesquera", "referencia"), siempre a partir del perfil y nunca antes de verlo. Se enumeran las bahías de cada cluster por período.

## 14. Anexo B — Co-excedencias (diseño previo de RQ2; opcional)

> Ya no es una pregunta de investigación. Se conserva como análisis opcional si sobra tiempo. Sus umbrales dependen de la verificación de la norma (§0).

### 14.1 Transacciones e ítems
- **Transacción** = muestra (`id_muestra`) de la ventana principal. Se elige la muestra y no la bahía-campaña porque la co-excedencia es un fenómeno de la misma agua en el mismo momento (Kapraun 2017). Como sensibilidad, la transacción se define como estación × campaña.
- **Ítems por variable `v` del panel RQ1** (más `coliformes_fecales`, aunque falte en el panel):
  - `v=excede`: el valor supera el umbral. El umbral es la **norma** si `catalogos/normas.csv` tiene una fila verificada para `v`; si no, es el **P90** de `v` en la ventana, calculado con el escenario activo y la etiqueta `umbral_tipo='p90'`.
    - Coliformes fecales: 1000 NMP/100 mL (D.S. 144/2008 MINSEGPRES; NCh 1333). Un `>1600` cuenta como excede.
    - Valores marinos de D.S. 43/2023 u otras normas: solo entran cuando alguien del equipo los verifica contra el texto oficial y los anota con la fuente (decisión abierta 1). No se inventan valores.
  - `v=<LD`: `censura=='izq'` con LD informativo. Es independiente del escenario y representa la ausencia explícita: la discretización excede/no excede/<LD maneja la censura sin fabricar valores.
  - **Indeterminado:** si la muestra es `<LD` con un LD mayor que el umbral, no se sabe si excede. En ese caso no se genera ningún ítem de `v` y el número de casos se informa.
  - El estado intermedio (detectado y bajo el umbral) no genera ítem, para no producir reglas triviales.
- **Ítems de contexto** (solo en el análisis secundario y solo como antecedentes): `temporada=verano`, `tipo_sitio=<t>`, `zona_sacrificio=si` y `macrozona=<m>`.

### 14.2 Minería, umbrales y significancia
- FP-growth de mlxtend. Se elige frente a Apriori porque da el mismo resultado más rápido. En el texto se describe como "algoritmo de conjuntos frecuentes (Apriori/FP-growth)". El largo máximo de itemset es 4.
- **Configuración principal:**
  - Soporte ≥ 0,05: con ítems definidos por P90 cada ítem tiene soporte ≈ 0,10, así que 0,05 exige que al menos la mitad de las excedencias coincidan.
  - Confianza ≥ 0,6 y lift > 1.
  - Las tres son inferencia propia, porque no hay un estándar publicado para co-excedencias (tabla del estado del arte).
- **Configuración de eventos raros:** para los ítems de norma (coliformes > 1000 tiene prevalencia de ≈ 2 % en SGS), soporte ≥ 0,01 y conteo absoluto ≥ 10 transacciones.
- **Barrido de umbrales:** soporte ∈ {0,01; 0,02; 0,05; 0,10} × confianza ∈ {0,6; 0,7; 0,8}. Para cada combinación se registra el número de reglas y de reglas significativas. Este barrido cumple la exigencia del curso de informar la "cantidad de reglas generadas".
- **Significancia:** para cada regla A→C, prueba exacta de Fisher unilateral (asociación positiva) sobre la tabla 2×2 de A frente a C, con corrección de Benjamini–Hochberg sobre todas las reglas candidatas (q < 0,05).
  - Robustez: prueba de permutación que baraja la columna del consecuente dentro de cada `campana`, lo que preserva la estructura temporal, con 999 permutaciones. Solo se aplica a las reglas seleccionadas.
- **Métricas informadas:** soporte, confianza, lift, convicción (Brin 1997), conteo, p y q.
- **Estrategia de selección:**
  1. q < 0,05;
  2. poda de redundancia: se descarta A∪{x}→C si su confianza no supera a la de A→C en ≥ 0,05 (mejora mínima, Bayardo 1999);
  3. el consecuente debe ser un ítem de contaminante, nunca de contexto;
  4. se ordena por lift y se informan las 20 primeras más todas las que tienen como consecuente `coliformes_fecales=excede`.
- **Interpretación:** cada regla seleccionada se contrasta con la tipología de RQ1 (¿en qué clusters ocurre?) y con fuentes conocidas (por ejemplo, el par Cu–As junto a la fundición en Quintero, Parra 2015).
