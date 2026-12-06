# P3. Por qué importa

Pregunta: desde 2019 no se miden coliformes; ¿lo que se sigue midiendo sirve para detectar la
contaminación fecal?

**Variables vigentes usadas** (`variables_vigentes.parquet`; medidas en agua de mar desde
2019 en al menos 30 estaciones, detectadas en al menos
10 % de esas mediciones y medidas en al menos
20 % de las muestras de 2002-2017): fosfato_p, n_amonio, n_nitrato.
Quedan fuera 28 variables que casi no se detectan o se miden en pocas
estaciones desde 2019 (metales disueltos, HAP y otras)
y 1 que casi no se midió o midieron en 2002-2017 (dbo5). Oxígeno disuelto y sólidos no se
miden desde 2019, y el archivo no trae temperatura.

**Prueba** (`metricas.parquet`; aprender 2002-2009, probar 2010-2017, SGS;
38 excedencias en 1785 mediciones):

| modelo | PR-AUC | ROC-AUC | diferencia de PR-AUC con el historial [IC95, bootstrap por estación] |
|---|---|---|---|
| regla_simple | 0,076 | 0,665 | referencia |
| arbol_vigentes | 0,031 | 0,504 | -0,046 [-0,113; 0,006] |
| arbol_vigentes_historial | 0,037 | 0,585 | -0,039 [-0,099; 0,003] |

**Recorte de 2019** (`recorte_resumen.parquet`): siguen 96
estaciones (1,55 % de muestras sobre la norma), se dejaron
de medir 87 (3,62 %).
Crónicas (>= 3 excedencias): 6 de
8 quedaron sin medir. Desde 2019 hay
58 estaciones nuevas, sin historial de coliformes.

**(a) Decisión que habilita y quién la toma.** Si el protocolo del POAL (DIRECTEMAR y MMA)
debe volver a incluir coliformes fecales y en qué puntos. También le sirve a la Seremi de
Salud, que fiscaliza la norma de baño (DS 144), para saber que el POAL ya no le entrega esa
información.

**(b) Qué se haría distinto según el resultado.** Si las variables vigentes anticiparan las
excedencias (A), se podría seguir sin coliformes usando esas variables como alerta. Si no (B),
el programa hoy no ve la contaminación fecal y hay que volver a medirla, empezando por las
estaciones eliminadas con más episodios (`recorte_estaciones.parquet`) y la lista de P1.

**(c) ¿Se podía sin algoritmo?** El recorte es un conteo, sin algoritmo. Saber si las
variables vigentes reemplazan a los coliformes sí necesita un modelo evaluado en años que no
vio: una correlación sola no dice cuánto se anticipa.

**(d) ¿Ya se sabía?** Que los nutrientes no son un buen sustituto de las bacterias fecales es
esperable (tienen otras fuentes: afloramiento, ríos, acuicultura). Lo nuevo es medirlo con
los datos del propio programa y mostrar qué dejó de vigilarse.

**(e) Cautelas.** Los valores bajo el límite de detección entran como LD/2 y lo no medido
como -1; las variables vigentes se miden en 2002-2017 con el laboratorio SGS y desde 2019
con ANAM (otro laboratorio, otros límites), así que un modelo aprendido con SGS no se puede
aplicar tal cual a 2019+. Que una estación "siga" significa que tiene alguna medición de agua
de mar desde 2019, no que se mida igual que antes.
