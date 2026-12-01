# Spec — Tratamiento de datos POAL

Fuente única: CSV original MMA `calidad-de-aguas_-sedimentos-y-biota.csv` (`;`, UTF-8 con BOM, 163.066 × 19, sha256 registrado). El preprocesado de la entrega 1 se descarta.

## Decisiones
- Ventana principal: laboratorio SGS (2002–2017). Serie 1993–2023 solo como sensibilidad (laboratorio 100 % confundido con período).
- RQ3: objetivo principal coliformes fecales > 1000 NMP/100 mL (incluye `>1600`); secundario "detectado".
- Cada dato conserva (valor, LD, censura); ningún valor se sustituye en el pipeline. La sustitución ocurre después, por escenario (RQ4).
- Outliers altos reales no se eliminan (coliformes, metales cerca de faenas).
- Unidad de análisis de la vista minable: muestra = estación + fecha en su **capa más somera** (profundidad mínima registrada ese día; incluye profundidad vacía si es la única). Motivo: 63 % de las estación-fecha no tiene medición a 0 m (82 % tiene una sola profundidad); quedarse con 0 m perdería ~2.000 de 5.524 muestras. Sensibilidad: solo 0 m (3.500 muestras).

## Catálogos curados (versionados en `catalogos/`)
- `parametros.csv` (77 filas): parametro, variable, analito, fraccion, expresado_como, familia, unidad_canonica, factor_forma, aplicar_regla_escala, min_fisico, max_fisico, nota.
  - Factores de forma: Nitrato→N × 0,2259 (= 1/4,427); Amonio→N × 0,7765. Fosfato y P-Fosfato: expresado_como = P (supuesto; Fosfato ≡ Fósforo Total, ratio 1,00 en 1.289 muestras).
  - Unidades canónicas: metales µg/L, nutrientes mg/L, coliformes NMP/100 mL, sólidos/aceites/OD/DBO mg/L, HAPs µg/L, sedimento mg/kg, granulometría %.
  - Límites físicos: Oxígeno Disuelto ≤ 20 mg/L; Sólidos Disueltos (mar) ≤ 45.000 mg/L; granulometría 0–100 %.
  - `aplicar_regla_escala` = False para familia microbiológica.
- `estaciones.csv` (398 filas): cod_estacion, id_estacion, id_sitio, letra, tipo_sitio, macrozona, tipo_cuerpo, grupo_validacion, zona_sacrificio, coord_dudosa, precision_coord.
  - Unificar: 010-A-La → 010-A-Lo; A10-A-Lo → 010-A-Lo; 020-A-La → 020-A-Lo; "020-S- Cd" → 020-S-Cd.
  - coord_dudosa: 060-A-Me, 080-A-Me, 020-A-Lpg, 030-A-Lpg, y toda estación con ≤ 2 decimales.
  - tipo_sitio ∈ {emisario, desembocadura, industrial, portuario, playa_caleta, control, abierto}; por palabras clave + curación manual.
  - zona_sacrificio por comuna: Tocopilla, Mejillones, Huasco, Quintero, Puchuncaví, Coronel.
  - grupo_validacion: VALPARAISO y PLAYA ANCHA → "VALPARAISO-PLAYA ANCHA"; resto = cuerpo_agua.
- `laboratorios.csv` (7 filas): laboratorio, laboratorio_norm (Fundacion/Fundación Chile → Fundación Chile), era_lab, anio_ini, anio_fin.

## Etapas (cada una registra filas entrada/salida/afectadas + ejemplos)
- E1 Parseo: operador (<, >, =), valor, ld; censura ∈ {ninguna, izq, der}; corregir decimal perdido cuando operador '=' y valor_criterio/valor_lab ≈ 0,001 (349 casos). valor_criterio no se usa como valor.
- E2 Catálogos: unir 3 catálogos (falla si hay claves desconocidas); CHANARAL → CHAÑARAL; campaña (enero con semestre 2 → año − 1); fecha_aproximada (Fundación Chile con día 01, o una de las 5 fechas de campaña, 1993-10-01, 1994-04-01, 2008-01-02, 2008-07-02 y 2009-01-01, que no son un día de muestreo confiable; regla `fecha_campana`); temporada ∈ {verano (dic–mar), resto, desconocida}, con `desconocida` en las 5 fechas de campaña; ventana_principal = laboratorio SGS.
- E3 Armonización: unidad canónica + factor de forma; ppm = mg/L, ppb = µg/L; corrección de unidad a nivel de grupo (laboratorio, variable, matriz, unidad_original) contra referencia SGS no degenerada (≥10 exactos y ≥3 valores distintos), ventanas ±0,75 log10 alrededor de ∓3; grupos <10 exactos heredan el factor si el mismo (laboratorio, unidad_original, familia) se corrigió igual en ≥2 grupos; Clorofila a excluida (unidades no confiables). Matriz (antes de elegir unidad): agua (mar o continental) con unidad de sedimento → Sedimento Marino/Continental si letra S, si no excluida=True (se marca, no se borra).
- E4 Duplicados: exactos fuera (1.950); conflicto en (id_estacion, fecha, profundidad, matriz, variable): '=' gana a censurado; entre censurados, menor LD; entre exactos, mediana + bandera replicas.
- E5 Reglas de valores: escala por fila (≥ 1000 × mediana → ÷1000 si cae a ≤ 10 × mediana, si no NA); exacto = LD modal (≥ 20 % de los exactos del grupo variable, matriz, laboratorio) → censura izq (`reclasificado_ld`); segunda pasada por año (`reclasificado_ld_anio`): por (variable, matriz, laboratorio, año), un exacto igual a un LD del grupo pasa a censura izq si esos exactos son ≥ 20 % de los exactos del año y, como guarda de pico, ≥ 2 × los del valor exacto más frecuente que no es un LD (atrapa el LD guardado como valor en un solo año, como SGS 2002–2003 y 2007; no aplica a la familia microbiológica); imposibles → NA; ceros (salvo granulometría) → NA; bandera `unidad_incierta` en las filas de ANAM de una (variable, matriz) cuya mediana entre estaciones del cociente ANAM/SGS es ≥ 10 veces con ≥ 3 estaciones comunes (solo se marca, no se convierte).
- E6 Censura: ld_no_informativo si LD > P75 de los detectados del mismo (variable, matriz, laboratorio); coliformes `>1600` = censura der. Función de escenarios aplicar_censura(metodo ∈ {ld, ld2, ldraiz2, binario, na}).
- E7 Vista minable: tabla larga limpia + tabla ancha de muestras en capa más somera (agua de mar), con columnas `profundidad_muestra` y `es_superficie_0m`, con `{variable}__valor`, `__ld`, `__cens` y contexto (bahía, grupo_validacion, tipo_sitio, zona_sacrificio, macrozona, campaña, temporada, laboratorio, ventana_principal).
