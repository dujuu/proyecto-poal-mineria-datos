# Spec — Análisis RQ1–RQ4 y aplicación Streamlit (fase 2, aprobado 2026-11-23)

Continúa `docs/spec-tratamiento-datos.md`. Parte de sus salidas (`data/processed/mediciones_limpias.csv`, `data/processed/muestras.csv`, `poal.e6_censura.aplicar_censura`) y no repite sus decisiones. Las referencias se citan por autor-año. El detalle bibliográfico está en `../reports/Estado del arte calidad costera Chile.md`, sección "La literatura fija umbrales concretos…", que es la base metodológica de este documento.

## 0. Decisiones cerradas (aprobadas por Juan, 2026-11-23)
1. Umbrales RQ2: coliformes fecales > 1000 NMP/100 mL por norma; P90 para el resto hasta que el equipo verifique D.S. 43/2023 (se cargan en `catalogos/normas.csv` con fuente).
2. Escenario de referencia RQ4: LD/2 (`ld2`).
3. Criterios de éxito pre-registrados: RQ3 sensibilidad ≥ 0,5 y PR-AUC > 2 × prevalencia; RQ1 ARI entre escenarios ≥ 0,65; RQ2 regla "sobrevive" si aparece en ≥ 5 de 6 escenarios.
4. SOM excluido. Tareas 23 (tendencias) y 24 (D.S. 90) solo si sobra tiempo.
5. Despliegue en Streamlit Community Cloud (Python 3.12 si no hay 3.14); `resultados/` y `modelos/` versionados. Cuenta de GitHub: pendiente; la Tarea 22 deja todo listo para publicar y el push queda para cuando Juan indique la cuenta.

Dato observado al aprobar: en la ventana SGS hay 1.468 muestras con coliformes y 63 > 1000 (4,3 %), no ≈ 2 %.

## 1. Pregunta central y diseño

**Pregunta central.** ¿Qué patrones de presión antrópica revelan tres décadas de monitoreo costero chileno (POAL) y cuáles son robustos a la calidad de los datos?

| RQ | Técnica | Pregunta operativa | Unidad | Aporte |
|---|---|---|---|---|
| RQ1 | Clustering | ¿Existen tipologías de presión antrópica entre bahías y períodos, y coinciden con las zonas de sacrificio? | bahía × período (y estación × período como sensibilidad) | Primera tipología nacional, multicontaminante y multidécada, con validación interna, de estabilidad y externa cuantitativa (Singh 2004; Hennig 2007) |
| RQ2 | Reglas de asociación | ¿Qué contaminantes exceden juntos la norma o el P90 nacional? | muestra (transacción) | Primera minería de co-excedencias en una red costera, con significancia corregida (Kapraun 2017; Motúzová & Uher 2026) |
| RQ3 | Clasificación | ¿Puede la química que el POAL sigue midiendo después de 2017 anticipar eventos de coliformes fecales > 1000 NMP/100 mL en bahías no vistas? | muestra | Nowcast químico con validación leave-bay-out y área de aplicabilidad (Bourel 2021; Roberts 2017; Meyer & Pebesma 2021) |
| RQ4 | Multiverso de censura | ¿Qué conclusiones de RQ1–RQ3 sobreviven a seis tratamientos de los valores < LD? | escenario | Lleva la evidencia univariada de Helsel 2006 y Antweiler & Taylor 2008 a tres tareas de minería |

El caso Arica (emisario, Golden Omega y pesquera frente a Corazones Control) es un análisis local que ilustra los patrones nacionales. No es una RQ independiente.

**Ventanas.**
- Principal: `ventana_principal == True` (laboratorio SGS, 2002–2017; 2012 sin POAL). Solo agua de mar (`muestras.csv` ya lo es).
- Sensibilidad temporal: serie completa 1993–2023, que mezcla seis laboratorios. Se usa solo para la prueba de "artefacto de laboratorio" (RQ1) y se informa aparte.
- RQ3 entrena con 2006–2017 (SGS con el panel estable) y aplica a 2019–2023 (ANAM).
- Sensibilidad de capa: solo muestras con `es_superficie_0m` (RQ1 y RQ3, escenario de referencia).

**Períodos para RQ1** (cuatrienios alineados con la ventana): P1 2002–2005, P2 2006–2009, P3 2010–2013 (sin 2012), P4 2014–2017. En la serie completa se agregan P0a 1993–1996, P0b 1997–2001 y P5 2019–2023. Estos tres coinciden casi uno a uno con un laboratorio, y por eso sirven para la prueba de artefacto.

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
- Las fracciones de censura que gatillan `binario` (> 70 %) y la exclusión de magnitud en RQ1 (> 70 %) se calculan una sola vez sobre la ventana principal y se guardan en `resultados/comun/censura_por_variable.parquet`, para que todos los escenarios usen la misma lista de variables.
- El escenario `estocastica` usa ROS robusto (posiciones de graficación de Hirsch–Stedinger para múltiples LD; regresión de log(detectados) sobre cuantiles normales). Si un grupo tiene < 5 detectados o < 3 valores distintos, cae a `ld2` y lo registra. Cada réplica se analiza por separado y los resultados se resumen con la media y el rango. Las comparaciones de RQ4 usan las cinco réplicas.
- Queda como opción documentada, no implementada, la "recensura al LD común máximo" (Helsel 2012). RQ3 la usa internamente para armonizar SGS y ANAM (§5.3), pero no forma parte del multiverso.

## 3. RQ1 — Tipologías de presión antrópica (clustering)

### 3.1 Atributos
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

### 3.2 Algoritmos y elección de k
- Ward (euclídea), k-means (`n_init=50`) y HDBSCAN (`min_cluster_size=5`, `min_samples=3`; deja como ruido las unidades atípicas, Campello 2013). SOM queda opcional (Astel 2007): solo se implementa si sobra tiempo y como cuarta partición en la concordancia.
- k ∈ {2, …, 8} para Ward y k-means. Se calculan silhouette (Rousseeuw 1987), Davies-Bouldin e inercia (codo).
  - **Regla de decisión, fijada antes de ver los resultados:** el k con mayor silhouette entre los que dejan todos los clusters con ≥ 5 unidades. El empate (diferencia < 0,02) se rompe por el menor Davies-Bouldin. El codo se informa como apoyo y no decide.
  - El k elegido para Ward se usa también para k-means, para que la concordancia sea comparable.

### 3.3 Validación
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

## 4. RQ2 — Co-excedencias (reglas de asociación)

### 4.1 Transacciones e ítems
- **Transacción** = muestra (`id_muestra`) de la ventana principal. Se elige la muestra y no la bahía-campaña porque la co-excedencia es un fenómeno de la misma agua en el mismo momento (Kapraun 2017). Como sensibilidad, la transacción se define como estación × campaña.
- **Ítems por variable `v` del panel RQ1** (más `coliformes_fecales`, aunque falte en el panel):
  - `v=excede`: el valor supera el umbral. El umbral es la **norma** si `catalogos/normas.csv` tiene una fila verificada para `v`; si no, es el **P90** de `v` en la ventana, calculado con el escenario activo y la etiqueta `umbral_tipo='p90'`.
    - Coliformes fecales: 1000 NMP/100 mL (D.S. 144/2008 MINSEGPRES; NCh 1333). Un `>1600` cuenta como excede.
    - Valores marinos de D.S. 43/2023 u otras normas: solo entran cuando alguien del equipo los verifica contra el texto oficial y los anota con la fuente (decisión abierta 1). No se inventan valores.
  - `v=<LD`: `censura=='izq'` con LD informativo. Es independiente del escenario y representa la ausencia explícita: la discretización excede/no excede/<LD maneja la censura sin fabricar valores.
  - **Indeterminado:** si la muestra es `<LD` con un LD mayor que el umbral, no se sabe si excede. En ese caso no se genera ningún ítem de `v` y el número de casos se informa.
  - El estado intermedio (detectado y bajo el umbral) no genera ítem, para no producir reglas triviales.
- **Ítems de contexto** (solo en el análisis secundario y solo como antecedentes): `temporada=verano`, `tipo_sitio=<t>`, `zona_sacrificio=si` y `macrozona=<m>`.

### 4.2 Minería, umbrales y significancia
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
  - **RQ1:**
    - ARI entre las particiones del mismo algoritmo y k sobre las unidades comunes (Faucheux 2021);
    - disimilitud de Procrustes (`scipy.spatial.procrustes`) entre las puntuaciones PC1–PC3 (Wei 2018);
    - cambio del k elegido;
    - Jaccard de estabilidad.
  - **RQ2:**
    - Jaccard entre los conjuntos de reglas seleccionadas, con la regla identificada por el par (antecedente, consecuente) ordenado;
    - variación absoluta de soporte y confianza de las reglas comunes;
    - número de reglas por escenario.
  - **RQ3:**
    - media, DE y rango de PR-AUC (CV agrupada) entre escenarios;
    - estabilidad del ranking SHAP mediante la W de Kendall entre escenarios y el τ de Kendall frente a la referencia;
    - variación del optimismo.
- **Criterios de supervivencia**, fijados antes de ver los resultados:

  | Conclusión | Sobrevive si |
  |---|---|
  | "Existe la tipología de RQ1" | ARI ≥ 0,65 frente a la referencia en todos los escenarios (Steinley 2004: ≥ 0,65 moderado) y mismo k en ≥ 5 de 6 escenarios |
  | "El cluster X se asocia a zonas de sacrificio" | q < 0,05 (Fisher BH) en todos los escenarios |
  | "La regla A→C existe" | seleccionada en ≥ 5 de 6 escenarios (en `estocastica`, en ≥ 3 de 5 réplicas) |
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
  4. Posición de Arica en la tipología RQ1 por período, en las reglas RQ2 que ocurren en Arica y en el riesgo indicativo RQ3 2019–2023.
- **Hipótesis contrastable** (estado del arte): gradiente norte contaminado frente a sur limpio y estacionalidad estival. La comparación con Campos & Lund 1985 es solo cualitativa.

## 8. Opcionales (solo si sobra tiempo)

- **Tendencias con censura:** Mann-Kendall estacional sobre las medianas por bahía y campaña con censura tratada como empate (Helsel 2012), y la pendiente de Akritas–Theil–Sen para las variables con ≤ 70 % de censura. Solo dentro de SGS.
- **Experimento natural D.S. 90/2000:** diferencias en diferencias de CF y N-amonio en estaciones de emisario frente a control, antes y después de la entrada en vigencia de la norma de emisión. La fecha de corte exacta se verifica antes de implementar.
- **SOM** (minisom) como cuarto algoritmo de RQ1.

## 9. Contrato de resultados

Todo análisis escribe en `resultados/`. Esa carpeta se versiona porque la app y el artículo leen los mismos números. Las tablas van en Parquet y los resúmenes en JSON con claves en español.

```
resultados/
  manifiesto.json                 # fecha, semilla, versiones, sha256 de muestras.csv, escenarios, config de cada RQ
  comun/censura_por_variable.parquet
  eda/muestras_app.parquet        # subconjunto de columnas para filtros (sin datos sensibles; datos CC0)
  eda/calidad.parquet             # variable, laboratorio_norm, n, pct_izq, pct_der, ld_mediana, n_ld_distintos, pct_ld_no_informativo
  eda/cobertura.parquet           # grupo_validacion, anio, variable, n
  rq1/panel.json
  rq1/<esc>/{unidades, seleccion_k, estabilidad, concordancia, perfiles}.parquet, {validacion_externa, artefacto, resumen}.json
  rq2/<esc>/{items, reglas, barrido}.parquet, resumen.json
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
| Tipologías de presión (RQ1) | Qué es clustering y por qué; mapa de bahías coloreado por cluster y período; perfiles; métricas k; estabilidad; validación externa y prueba de artefacto; interpretación | algoritmo, período, escenario |
| Co-excedencias (RQ2) | Qué es una regla en palabras; tabla de reglas seleccionadas con lectura en frase ("cuando X excede, Y excede en el 70 % de los casos, 3,2 veces más de lo esperado"); barrido de umbrales; red de ítems | soporte, confianza, consecuente, escenario |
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
