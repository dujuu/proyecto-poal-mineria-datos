# Conclusiones del análisis v4 (POAL, agua de mar, Chile)

Tres preguntas que cuentan una sola historia: dónde está el problema, qué lo empeora y por qué
hoy nadie lo está viendo. Todas las cifras salen de los `hallazgo.md` de cada pregunta
(`resultados/v4/p1/hallazgo.md`, `resultados/v4/p2/hallazgo.md`,
`resultados/v4/vigilancia/hallazgo.md`) y del análisis de calidad de datos
(`resultados/v4/p3/hallazgo.md`), y de las tablas que ellos citan; aquí no hay cifras nuevas.

## 1. ¿Dónde conviene volver a medir la contaminación fecal? (`p1/hallazgo.md`)

**Respuesta:** sí, y basta con mirar el historial de cada punto. Aprendiendo con 2002-2009 y
comprobando en 2010-2017, ningún modelo que suma la zona, el tipo de sitio, la época y la lluvia
anticipó con seguridad mejor que ordenar los puntos por dónde ya se había pasado la norma. Volver
a medir en los 10 puntos con peor historial (de 182 medidos) habría cubierto 10 de los 38
episodios en que el mar pasó la norma de baño, y con 20 puntos cerca de 17; 20 puntos al azar
cubrirían cerca de 4. 7 de esos 38 episodios ocurrieron en puntos no medidos en 2002-2009. En una
segunda prueba (aprender con 1993-2001 y comprobar en 2002-2017), con muchos puntos nuevos,
sumar zona, tipo de lugar y lluvia sí ayudó: unos 6 de cada 10 episodios con 20 puntos, contra 4
de cada 10 con solo el historial. La lista de 20 puntos está en `p1/prioridad.parquet`.

**Qué significa:** para la **Seremi de Salud** (que fiscaliza la norma de baño, DS 144) y los
municipios, es una lista fija de dónde retomar mediciones con pocos puntos; no hace falta un
modelo complejo para los puntos con historia, y la zona y el tipo de sitio ayudan para los puntos
sin historia. Para **DIRECTEMAR/MMA**, que dejó de medir coliformes en 2019, es una guía de dónde
retomar. La lista no mira cuán reciente es la última medición: los puntos sin mediciones desde
2012 vienen marcados (`volver_a_medir_primero`) y conviene volver a medirlos primero.

## 2. ¿Empeora cuando llueve? (`p2/hallazgo.md`)

**Respuesta:** un poco, pero pesa más el lugar. La lluvia fuerte (más de 10 mm en los 3 días
previos) más que duplica el riesgo de pasar la norma (2,4 % sin lluvia fuerte a 5,8 % con ella); aun así, 94 % de
las muestras con lluvia fuerte cumplió. En la zona central se supera la norma en 8,9 % de las
muestras, y en sitios abiertos de esa zona en 20,8 %, contra 2,8 % en el total. Hay indicios de
que la lluvia importa más en invierno, en la zona centro-sur y en los puertos, pero son pocos
casos (8 episodios en invierno, 8 en centro-sur) y no hay evidencia formal de que difiera entre
lugares. En la zona central hubo solo 13 muestras con lluvia fuerte.

**Qué significa:** para la **Seremi de Salud**, un aviso general de "no bañarse después de llover"
no queda respaldado por estos datos; lo que más pesa es el lugar (zona central, sitios abiertos;
en estos, 18,9 % de las muestras pasa la norma incluso en días secos, `p2/reglas_principal.parquet`),
así que cualquier aviso conviene focalizarlo. Para **DIRECTEMAR/MMA** y los
municipios, eso apunta a señalizar y medir más en esos lugares.

## 3. Desde 2019 no se miden coliformes: ¿lo que se sigue midiendo sirve para detectar la contaminación fecal? (`vigilancia/hallazgo.md`)

**Respuesta:** no. Desde 2019 el programa no tiene ni una medición de coliformes fecales, y lo
que sigue midiendo (fosfato, amonio y nitrato) no sirve para reemplazarlos: un árbol de decisión
que aprendió con 2002-2009 solo con esas variables distinguió los episodios sobre la norma de
2010-2017 con un ROC-AUC de 0,50, igual que el azar, contra 0,66 del historial de cada punto.
Además, con el recorte de 2019, 87 de 183 estaciones con coliformes en 2002-2017 dejaron de
medirse, y no eran las más limpias: pasaban la norma en 3,6 % de las muestras, contra 1,6 % en
las que siguen. De las 8 estaciones con 3 o más episodios, 6 ya no se miden; las tres peores
están en Valparaíso (42 %, 28 % y 20 % de las muestras sobre la norma) y la estación vigente
más cercana queda a unos 30 km.

**Qué significa:** para **DIRECTEMAR y el MMA**, que deciden qué mide el POAL, hoy el programa
no ve la contaminación fecal y no hay un sustituto barato: hay que volver a medir coliformes,
empezando por las estaciones eliminadas con más episodios (`vigilancia/recorte_estaciones.parquet`)
y la lista de P1. Para la **Seremi de Salud**, es un aviso de que el POAL ya no le entrega esa
información.

## Advertencia de calidad de datos: ¿mejoró el mar entre 2002 y 2017? (`p3/hallazgo.md`)

**Respuesta:** con estos datos no se puede afirmar. De 1.463 combinaciones de lugar y
contaminante, ninguna baja resiste todas las pruebas y ninguna subió de forma clara. El archivo
oficial muestra 373 bajas, pero en 359 de ellas también bajó el límite de detección del
laboratorio (en el cromo total, de 50 a 0,05 microgramos por litro); ninguna se puede confirmar
tras el cambio de método de 2004-2005, y en 266 no hay cómo revisarlo porque varios metales,
aceites y grasas y fósforo total se dejaron de medir después de 2011.

**Qué significa:** para **MMA y DIRECTEMAR**, antes de declarar una mejora (o relajar el
seguimiento) hay que arreglar la medición: límites de detección bajos y estables, que cada dato
traiga su límite y que se avise cada cambio de método. Para la **Seremi de Salud**, el resultado
no cambia la fiscalización de coliformes, pero advierte que las "mejoras" oficiales de metales y
nutrientes no son concluyentes.

## Limitaciones

- **El laboratorio coincide con el período:** SGS desde 2002, otros laboratorios antes; un
  cambio entre períodos puede ser cambio de método y no del mar (por eso el laboratorio no es
  atributo de los modelos, pero la transferencia de P1 sigue amenazada).
- **Pocos episodios:** 38 excedencias en la prueba principal de P1; los intervalos son anchos y
  una diferencia entre modelos puede ser azar. Los estratos de lluvia de P2 son pocos casos y
  exploratorios.
- **Lluvia solo hasta 2018** (CR2) y solo donde hay pluviómetro a 30 km o menos.
- **Sin coliformes desde 2019:** el POAL dejó de medirlos; no se puede comprobar el presente.
  El modelo de P3 se aprendió con el laboratorio SGS (2002-2017); desde 2019 mide ANAM, con
  otros límites, así que no se puede aplicar tal cual a los datos nuevos.
- **Invierno:** con un umbral bajo (100 NMP/100 mL) el invierno parece más sucio en la zona
  central, pero con la norma de baño (1.000) la diferencia desaparece; no se usó como hallazgo.
- **Más de la mitad de los datos del análisis de tendencias está bajo el límite de detección (<LD):** 50,4 % de las
  mediciones de la vista de P3 (`eda/metacaracteristicas.md`); el tratamiento del <LD cambia
  conclusiones, por eso se evalúan 5 tratamientos.
- **Normas de metales sin verificar:** no se verificaron los valores de las normas aplicables a
  los metales, así que no se comparó contra ellas.
- **No comprobable después de 2005** para los metales: el cambio de método y la suspensión de
  mediciones impiden verificar las bajas.
- Los datos no identifican al responsable de una descarga; la asociación con lluvia o lugar no
  prueba causa.

## Trabajo futuro

- Retomar mediciones de coliformes en los puntos de `p1/prioridad.parquet` y en las estaciones
  eliminadas con más episodios (`vigilancia/recorte_estaciones.parquet`), empezando por
  Valparaíso, y re-evaluar con datos nuevos.
- Sumar variables que faltaron: caudal y estado de emisarios, rebalses de alcantarillado,
  población flotante en verano, marea y oleaje, hora del muestreo.
- Extender la lluvia más allá de 2018 y a más puntos.
- Para las tendencias: exigir límites de detección estables y verificar las normas de metales antes de
  reevaluar.
- Confirmar con más mediciones los indicios de invierno, centro-sur y puertos de P2.
