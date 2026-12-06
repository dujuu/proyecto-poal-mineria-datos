# P3. Hallazgo

**Desde 2019 el programa no tiene ni una medición de coliformes fecales** (0 filas), y lo que sigue midiendo (fosfato, amonio y nitrato) no sirve para reemplazarlos: un árbol de decisión que aprendió con 2002-2009 solo con esas variables distinguió los episodios sobre la norma de 2010-2017 con un ROC-AUC de 0,50 (0,5 es el azar), contra 0,66 del historial de cada punto. Con el recorte, 87 de 183 estaciones con coliformes en 2002-2017 dejaron de medirse, y no eran las más limpias: pasaban la norma en 3,6 % de las muestras, contra 1,6 % en las que siguen. De las 8 estaciones con 3 o más episodios, 6 ya no se miden. Las eliminadas con más episodios: 250-A-Vp (Valparaíso, 42 %, la vigente más cercana a 30 km); 150-A-Pa (Valparaíso, 28 %, la vigente más cercana a 32 km); 110-A-Pa (Valparaíso, 20 %, la vigente más cercana a 30 km).

Fuentes: `metricas.parquet`, `recorte_resumen.parquet`, `recorte_estaciones.parquet` y `variables_vigentes.parquet`.
