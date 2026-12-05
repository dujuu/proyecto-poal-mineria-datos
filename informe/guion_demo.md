# Guion de la demo (8 a 10 minutos)

Aplicación: `uv run streamlit run app/Inicio.py` (abrir antes, en la página Inicio, con el navegador a pantalla completa y zoom al 110 %). Cada página muestra primero el hallazgo en lenguaje simple y después el detalle: se lee el hallazgo y solo se baja al detalle donde lo indica el guion. Todas las cifras salen de `resultados/v4/` o de `informe/articulo.md`.

Idea que debe quedar al final: **la calidad del dato decide qué se puede afirmar**, y por eso en P1 basta el historial de cada playa para decidir dónde mirar, en P2 la lluvia fuerte sube algo el riesgo pero el lugar pesa más, y en P3 no se puede afirmar que el mar mejoró; incluso ese "con estos datos no alcanza" sirve para decidir.

## Recorrido minuto a minuto

| Min | Bloque | Quién |
|---|---|---|
| 0:00-1:00 | Inicio: problema y tres preguntas | Integrante 1 |
| 1:00-2:00 | Datos y calidad | Integrante 1 |
| 2:00-4:30 | P1 ¿Dónde cuidarse? | Integrante 2 |
| 4:30-6:30 | P2 ¿Empeora cuando llueve? | Integrante 3 |
| 6:30-8:30 | P3 ¿Mejoró el mar? | Integrante 3 (o 1) |
| 8:30-9:30 | Conclusiones y cierre | Integrante 1 |
| 9:30-10:00 | Margen / pasar a preguntas | Todos |

### 0:00-1:00 Inicio (Integrante 1)
- **Mostrar:** página Inicio, secciones "El problema" y "Las tres preguntas"; bajar hasta "A quién le sirve cada respuesta".
- **Decir:** "Tenemos 25 años de monitoreo del mar de Chile (POAL). No quisimos aplicar técnicas por aplicarlas: elegimos tres preguntas que alguien puede usar para decidir y una técnica por pregunta: clasificación para dónde cuidarse, reglas de asociación para la lluvia, tendencias para saber si mejoró." Aclarar quién decide: la norma de baño (DS 144) la fiscaliza la Seremi de Salud; el POAL (DIRECTEMAR/MMA) dejó de medir coliformes en 2019.
- **Filtro:** ninguno.

### 1:00-2:00 Datos y calidad (Integrante 1)
- **Mostrar:** página "Datos y calidad", sección "1. Explorar el agua de mar". Mover el deslizador **Período (años)** y el filtro **Macrozona**; luego bajar a "2. Cómo son los datos de cada pregunta".
- **Señalar:** en la tabla de metacaracterísticas, la clase rara de P1 (3,7 %), los nulos estructurales de P1 (13,3 %) y la censura de P3 (50,4 %). Fuente: `resultados/v4/eda/metacaracteristicas.parquet`.
- **Decir:** "Antes de modelar medimos cómo son los datos. Estas tres cifras anticipan lo que vamos a poder afirmar: clase rara en P1, faltantes donde no hay pluviómetro, y la mitad de P3 bajo el límite de detección."

### 2:00-4:30 P1. ¿Dónde hay que tener más cuidado? (Integrante 2)
- **Mostrar:** página "P1. ¿Dónde hay que tener más cuidado?". Leer el hallazgo de arriba.
- **Widget 1:** selector **Prueba**. Dejar la principal (aprende 2002-2009, comprueba 2010-2017). En "1. ¿Cuántos episodios se cubren si se vuelve a medir en k puntos?" señalar: con 10 puntos de 182 se cubren 10 de 38 episodios, con 20 puntos cerca de 17, y 20 puntos al azar cubrirían cerca de 4 (`captura.parquet`).
- **Bajar a "2. Comparación de modelos":** señalar que la regla simple (ordenar por historial, sin algoritmo) tiene PR-AUC 0,076 y la logística 0,125, pero la diferencia (0,049) tiene intervalo [-0,010; 0,117], que cruza el cero (`metricas.parquet`). Decir: "ningún modelo le gana con seguridad a la regla simple, y lo decimos como resultado".
- **Widget 2:** cambiar **Prueba** a la segunda (aprende 1993-2001, comprueba 2002-2017). Aquí 96 de 183 puntos son nuevos y la logística sí supera a la regla (diferencia 0,056 [0,033; 0,092]; con 20 puntos cubre cerca de 6 de cada 10 episodios contra 4 de cada 10). Advertir: se lee con cautela porque cambia el laboratorio entre períodos (`transferencia.parquet`).
- **Widget 3:** en "5. Puntos prioritarios para volver a medir", mover el filtro **Macrozona** (por ejemplo dejar solo "centro") y marcar/desmarcar **Mostrar solo los 20 prioritarios**. Señalar los primeros (Valparaíso, Talcahuano, Castro, Puerto Montt) y el punto marcado para volver a medir primero (sin mediciones desde 2012).
- **Decir al cerrar:** "Para la Seremi de Salud esto es una lista fija de 20 puntos que cubre casi la mitad de los episodios; se explica a un concejal sin hablar de algoritmos."
- Si sobra tiempo: "4. El árbol de decisión": el árbol solo reaprende la regla simple (importancia del historial 0,986; `arbol.txt`).

### 4:30-6:30 P2. ¿Empeora cuando llueve? (Integrante 3)
- **Mostrar:** página "P2. ¿Empeora cuando llueve?". Leer el hallazgo.
- **Señalar en "1. Reglas que sobreviven y su riesgo":** lluvia fuerte (más de 10 mm en 3 días) sube el riesgo de 2,4 % a 5,8 %, es decir más que duplica, pero el 94 % de las muestras con lluvia fuerte cumplió. En cambio "zona central y sitio abierto" llega a 20,8 %, y 18,9 % incluso en días secos (`reglas_principal.parquet`). "El lugar pesa más que la lluvia."
- **Widget:** en "3. Lluvia fuerte por época, zona y tipo de sitio (exploratorio)", cambiar el selector **Agrupar por** (época, zona, tipo de sitio) y marcar/desmarcar **Incluir todos los años desde 1993**. Señalar invierno (1,8 % a 12,1 %) y centro-sur (3,7 % a 14,5 %), pero con 8 episodios cada uno: son hipótesis, la prueba de heterogeneidad no las respalda (`heterogeneidad_principal.parquet`).
- **Decir:** "Un aviso general de 'no bañarse después de llover' no queda respaldado; lo que respalda es focalizar por lugar. En la zona central hubo solo 13 muestras con lluvia fuerte, así que ahí no podemos decir si después de llover está más o menos segura."
- **Si preguntan por reglas:** sección "2" (cuántas reglas salen según el umbral): con soporte 0,5 % salen entre 8 y 11; el mensaje no cambia (`grilla_umbrales_principal.parquet`).

### 6:30-8:30 P3. ¿Mejoró el mar entre 2002 y 2017? (Integrante 3 o 1)
- **Mostrar:** página "P3. ¿Mejoró el mar entre 2002 y 2017?". Leer el hallazgo.
- **Señalar en "1. Qué pasó con cada contaminante":** de 1.463 series (punto por contaminante) ninguna mejora ni empeora de forma robusta: 434 sin tendencia, 182 dependen del tratamiento, 847 sin datos suficientes (`resumen_categorias.parquet`). El archivo oficial muestra 373 bajas.
- **Widget 1:** en "2. Mira una serie en los 5 tratamientos" elegir **Contaminante** (por ejemplo cromo total), una **Estación** y alternar **Período** entre 2002-2017 y 2005-2017. Señalar que la baja desaparece según el tratamiento del `<LD` y después del cambio de método.
- **Widget 2:** en "3. Las mejoras del archivo oficial que no se sostienen" usar el selector **Ver cómo cambió el límite de detección de** y elegir cromo total: el límite pasó de 50 a 0,05 microgramos por litro (1.000 veces más fino). En 359 de las 373 bajas también bajó el límite de detección (`mejoras_oficial_razones.parquet`, `ld_variable_anio.parquet`).
- **Decir:** "La baja que se ve en el archivo oficial es, en gran parte, el instrumento que se volvió más fino. Por eso decimos 'no se puede afirmar que mejoró', no 'no mejoró'. La decisión útil es para el Ministerio del Medio Ambiente: exigir límites de detección bajos y estables, y que cada dato traiga su límite."

### 8:30-9:30 Conclusiones (Integrante 1)
- **Mostrar:** página "Conclusiones y limitaciones".
- **Decir (tres frases):** (1) P1: una regla sin algoritmo basta para priorizar donde hay historia; zona y tipo de sitio ayudan donde no la hay. (2) P2: la lluvia ayuda a explicar pero pesa menos que el lugar. (3) P3: con estos datos no se puede afirmar mejora, y la causa es la calidad del dato. Cerrar con el hilo común: las metacaracterísticas (clase rara, censura, faltantes estructurales) explicaron qué se podía afirmar en cada pregunta, y por eso proponemos que el MMA las publique junto a los datos.
- Mencionar limitaciones: 38 episodios en P1, laboratorio coincide con período, lluvia solo hasta marzo de 2018, y el POAL no mide coliformes desde 2019.

## Plan B si la aplicación falla

1. Intentar una vez más: cerrar la terminal y ejecutar `uv run streamlit run app/Inicio.py` desde la carpeta `proyecto_poal`. No gastar más de 30 segundos.
2. Abrir `informe/articulo.docx` (o `informe/articulo.md`) y mostrar las figuras, que son las mismas tablas de `resultados/v4/`. Las imágenes sueltas están en `informe/figuras/`:
   - P1: `fig1_p1_captura.png` (episodios cubiertos por k puntos), `fig2_p1_ventaja_prauc.png` (ventaja sobre la regla con intervalo), `fig3_p1_roc_pr.png`.
   - P2: `fig4_p2_lugar_vs_lluvia.png` (lugar contra lluvia), `fig5_p2_lluvia_estratos.png`.
   - P3: `fig6_p3_categorias.png`, `fig7_p3_razones_mejoras.png`, `fig8_p3_limite_deteccion.png`.
3. Mismo orden y mismos mensajes; en lugar de mover filtros, apuntar a la figura. La lista de 20 puntos se muestra con la Tabla 6 del artículo.

## Preguntas probables del profesor y respuestas

**1. ¿Por qué estas técnicas y no otras?**
Elegimos una técnica según la decisión de cada pregunta. P1 pide ordenar puntos y comparar contra una alternativa: clasificación (árbol, logística, bosque) contra una regla simple. P2 pide combinaciones de condiciones y su riesgo absoluto: Apriori con filtro de permutaciones. P3 pide una tendencia con datos censurados: Theil-Sen y Mann-Kendall bajo cinco tratamientos del `<LD`. Y en dos de tres casos el resultado fue que la técnica compleja no agregó mucho (`informe/articulo.md`, sección 5).

**2. ¿Cómo trataron el desbalance de clases?**
La clase positiva es rara: 3,7 % en la vista P1 y 2,1 % en la prueba principal (`resultados/v4/eda/metacaracteristicas.parquet`; Tabla 4 del artículo). Por eso no se usa exactitud: se usa PR-AUC, cuya línea base es la prevalencia (0,021), y la cobertura de episodios por número de puntos, que es lo que un presupuesto necesita. La regresión logística usa pesos balanceados por clase. Los intervalos son bootstrap por punto de muestreo.

**3. ¿Hay fuga de datos?**
La controlamos paso a paso (artículo, 3.5): el historial de cada punto se calcula solo con el entrenamiento y, dentro del entrenamiento, dejando fuera la propia fila; en la prueba usa todo el entrenamiento y la etiqueta de la prueba nunca entra. La codificación y el escalado van dentro de un `Pipeline` ajustado solo con entrenamiento; la partición es temporal (aprender 2002-2009, probar 2010-2017) y la validación cruzada es agrupada por bahía. Hay pruebas automáticas de ausencia de fuga y reproducibilidad (355 pruebas, `resultados/v4/meta.json`).

**4. ¿Por qué no usaron SMOTE?**
Es una decisión de diseño, no un resultado medido: no probamos SMOTE. Con 34 excedencias de entrenamiento, generar casos sintéticos interpolaría muy pocos episodios reales y daría una falsa sensación de más datos; además la validación cruzada ya es muy ruidosa (desviación de la PR-AUC del árbol 0,139 contra media 0,234, `cv_arbol.parquet`). Preferimos pesos por clase, una métrica que respeta la prevalencia y el intervalo por punto, que muestra cuánta incertidumbre hay realmente. Si hubiera más episodios, sería el siguiente ajuste a probar.

**5. El laboratorio coincide con el período: ¿no están aprendiendo el laboratorio?**
Es la amenaza de validez interna principal (artículo, sección 7). Por eso el laboratorio no es atributo de los modelos. Aun así, en la segunda prueba (aprende 1993-2001 con otros laboratorios, comprueba 2002-2017 con SGS) un cambio de método puede parecer un cambio de contaminación, y por eso su resultado favorable a la logística (0,056 [0,033; 0,092]; `transferencia.parquet`) lo presentamos con cautela. La prueba principal (todo SGS) no tiene ese problema, y ahí la ventaja no se confirma.

**6. ¿Y si el modelo no le gana a la regla simple? Eso pasó.**
Es el hallazgo, no un fallo. En la prueba principal los tres intervalos cruzan el cero (árbol -0,028; logística 0,049; bosque 0,018; `metricas.parquet`). Con 20 puntos la regla cubre 17 de 38 episodios y la logística también 17 (`confusion.parquet`). La lección operativa: se puede decidir con una lista fija y transparente, y se ahorra el costo de mantener un modelo. El mismo patrón lo encontraron Searcy y Boehm (2023) contra persistencia. No ajustamos hasta que "saliera" ventaja: reportamos lo que dio, y dónde sí ayuda (puntos nuevos, 7 episodios sin historia contra solo 3 con la logística; `errores.parquet`).

**7. ¿Por qué solo tres preguntas?**
Porque cada una tiene que dejar una decisión, un responsable y una prueba honesta, y cada una tiene su `relevancia.md` con: decisión, qué se haría si sale A o B, si se podía sin algoritmo, si ya se sabía y qué variables faltaron. Preferimos pocas preguntas bien defendidas (38 episodios, 70 excedencias, 1.463 series) a muchas con evidencia delgada. Lo no cubierto está en el trabajo futuro (artículo, sección 8).

**8. ¿Para qué sirve y quién decide?**
P1: la Seremi de Salud y los municipios deciden dónde retomar mediciones; DIRECTEMAR/MMA, que dejó de medir en 2019, dónde retomar el monitoreo (`resultados/v4/p1/relevancia.md`). P2: focalizar señalización y vigilancia por lugar, no avisos generales por lluvia. P3: el MMA debe exigir límites de detección estables. Los datos no identifican al responsable de una descarga y no prueban causa.

**9. Si logística ya existe y es mejor en ROC-AUC, ¿por qué Apriori en P2?**
Responden preguntas distintas. La logística de P1 ordena puntos para decidir dónde volver a medir. En P2 la pregunta es qué condiciones, solas o combinadas, elevan el riesgo y cuánto en términos absolutos (de 2,4 % a 5,8 %), y Apriori enumera combinaciones sin que las elijamos a mano. Además filtramos con permutaciones contra el azar: las 8 reglas candidatas sobreviven (q < 0,05). Pero somos honestos: el resultado dominante también se ve en una tabla de conteos (artículo, sección 5), y la regla de lluvia no es estable entre períodos (lift 1,80 y 2,36).

**10. ¿Por qué dicen "no se puede afirmar que mejoró" y no "no mejoró"?**
Porque ausencia de evidencia no es evidencia de ausencia. De 1.463 series ninguna baja resiste todas las pruebas, pero 847 no tienen datos suficientes en algún tratamiento y 266 de las bajas oficiales no se pueden revisar porque esas variables dejaron de medirse después de 2011 (`p3/hallazgo.md`). Tampoco subió nada de forma clara. Decir "no mejoró" sería afirmar algo que los datos no permiten.

**11. ¿Qué relación tiene con la línea de calidad de datos y metacaracterísticas?**
Es el hilo del trabajo (Espinosa et al., 2011; 2019). Medimos metacaracterísticas por vista (clase rara 3,7 %, nulos estructurales 13,3 %, censura 50,4 %; Tabla 3) y ellas explican qué se podía afirmar: en P1, pocos episodios y clase rara dan intervalos anchos y poca potencia para distinguir modelos; en P2, filas sin pluviómetro quedan fuera y hay un punto ciego en la zona central; en P3, la censura y el límite de detección cambiante vuelven la tendencia dependiente del tratamiento. Si se hubieran medido antes, habríamos anticipado que P3 no daría una tendencia creíble. Proponemos que el MMA las publique junto a los datos.

**12. ¿Qué no pudieron hacer o qué faltó?**
No verificamos las normas de metales en agua de mar, así que P3 no compara contra norma; la lluvia llega solo hasta marzo de 2018; el tipo de sitio de 208 estaciones se asignó por defecto; y faltaron caudal de emisarios, rebalses, población flotante, marea, oleaje y hora (artículo, sección 7).
