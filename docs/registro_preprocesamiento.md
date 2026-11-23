# Registro de preprocesamiento

- Fecha de ejecución: 2026-11-23
- Archivo de entrada: `calidad-de-aguas_-sedimentos-y-biota.csv`
- sha256: `e07b77e6beaea22c6fbc2d6d796ec855227b85a242ad14eed5c64edd12c9f071`

## Filas por etapa

| etapa | filas tras la etapa |
|---|---|
| lectura | 163.066 |
| E1 parseo | 163.066 |
| E2 enriquecimiento | 163.066 |
| E3 armonización | 163.066 |
| E4 duplicados | 158.735 |
| E5 valores | 158.735 |
| E6 censura | 158.735 |
| E7 vista larga | 158.692 |
| E7 vista muestras | 5.521 |

## Reglas aplicadas

| etapa | regla | n_filas | ejemplos |
|---|---|---|---|
| E1 | censura_izq | 82433 | parametro=Hidrocarburo aromático policíclico (HAPs), valor_lab=<10, valor_criterio=5.0 / parametro=Cromo Total, valor_lab=<50, valor_criterio=25.0 / parametro=Plomo Total, valor_lab=<50, valor_criterio=25.0 |
| E1 | censura_der | 52 | parametro=Coliformes Fecales, valor_lab=>1600, valor_criterio=800.0 / parametro=Coliformes Fecales, valor_lab=>1600, valor_criterio=800.0 / parametro=Coliformes Fecales, valor_lab=>1600, valor_criterio=800.0 |
| E1 | decimal_corregido | 349 | parametro=Amonio, valor_lab=1846, valor_criterio=1.846 / parametro=Amonio, valor_lab=2054, valor_criterio=2.054 / parametro=Amonio, valor_lab=4069, valor_criterio=4.069 |
| E2 | cuerpo_agua_normalizado | 394 | cod_estacion=040-A-Ch, fecha=1993-10-01, laboratorio=Fundacion Chile, cuerpo_agua=CHANARAL, semestre=2 / cod_estacion=040-A-Ch, fecha=1993-10-01, laboratorio=Fundacion Chile, cuerpo_agua=CHANARAL, semestre=2 / cod_estacion=040-A-Ch, fecha=1993-10-01, laboratorio=Fundacion Chile, cuerpo_agua=CHANARAL, semestre=2 |
| E2 | campana_anio_anterior | 948 | cod_estacion=070-A-Lv, fecha=2008-01-02, laboratorio=SGS, cuerpo_agua=LAGO VILLARRICA, semestre=2 / cod_estacion=070-A-Lv, fecha=2008-01-02, laboratorio=SGS, cuerpo_agua=LAGO VILLARRICA, semestre=2 / cod_estacion=070-A-Lv, fecha=2008-01-02, laboratorio=SGS, cuerpo_agua=LAGO VILLARRICA, semestre=2 |
| E2 | fecha_aproximada | 9652 | cod_estacion=100-A-Rv, fecha=1993-10-01, laboratorio=Fundacion Chile, cuerpo_agua=RIO VALDIVIA, semestre=2 / cod_estacion=100-A-Rv, fecha=1993-10-01, laboratorio=Fundacion Chile, cuerpo_agua=RIO VALDIVIA, semestre=2 / cod_estacion=100-A-Rv, fecha=1993-10-01, laboratorio=Fundacion Chile, cuerpo_agua=RIO VALDIVIA, semestre=2 |
| E2 | fuera_ventana_principal | 44176 | cod_estacion=100-A-Rv, fecha=1993-10-01, laboratorio=Fundacion Chile, cuerpo_agua=RIO VALDIVIA, semestre=2 / cod_estacion=100-A-Rv, fecha=1993-10-01, laboratorio=Fundacion Chile, cuerpo_agua=RIO VALDIVIA, semestre=2 / cod_estacion=100-A-Rv, fecha=1993-10-01, laboratorio=Fundacion Chile, cuerpo_agua=RIO VALDIVIA, semestre=2 |
| E3 | matriz_reasignada | 65 | cod_estacion=058-S-Cb, fecha=2019-04-26 00:00:00, laboratorio=ANAM, parametro=Cadmio Total, matriz_original=Agua de Mar, unidad_original=mg/kg, valor_lab=<0.1 / cod_estacion=058-S-Cb, fecha=2019-04-26 00:00:00, laboratorio=ANAM, parametro=Cobre Total, matriz_original=Agua de Mar, unidad_original=mg/kg, valor_lab=6.27 / cod_estacion=058-S-Cb, fecha=2019-04-26 00:00:00, laboratorio=ANAM, parametro=Plomo Total, matriz_original=Agua de Mar, unidad_original=mg/kg, valor_lab=<1.2 |
| E3 | matriz_excluida | 43 | cod_estacion=010-A-Pn, fecha=2016-04-21 00:00:00, laboratorio=SGS, parametro=Grava Muy Fina 20mm, matriz_original=Agua de Mar, unidad_original=%, valor_lab=3 / cod_estacion=010-A-Pn, fecha=2016-04-21 00:00:00, laboratorio=SGS, parametro=Fósforo Total, matriz_original=Agua de Mar, unidad_original=mg/kg, valor_lab=106 / cod_estacion=010-A-Pn, fecha=2016-04-21 00:00:00, laboratorio=SGS, parametro=Fango, matriz_original=Agua de Mar, unidad_original=%, valor_lab=91.8 |
| E3 | unidad_convertida | 9345 | cod_estacion=100-A-Rv, fecha=1993-10-01 00:00:00, laboratorio=Fundacion Chile, parametro=Nitrógeno Amonio, matriz_original=Agua Continental, unidad_original=ppm, valor_lab=0.02, unidad_canonica=mg/L / cod_estacion=100-A-Rv, fecha=1993-10-01 00:00:00, laboratorio=Fundacion Chile, parametro=Nitrito, matriz_original=Agua Continental, unidad_original=ppm, valor_lab=0.005, unidad_canonica=mg/L / cod_estacion=100-A-Ll, fecha=1993-10-01 00:00:00, laboratorio=Fundacion Chile, parametro=Nitrito, matriz_original=Agua Continental, unidad_original=ppm, valor_lab=0.005, unidad_canonica=mg/L |
| E3 | factor_forma | 11310 | cod_estacion=100-A-Rv, fecha=1993-10-01 00:00:00, laboratorio=Fundacion Chile, parametro=Amonio, matriz_original=Agua Continental, unidad_original=mg/L, valor_lab=0.03 / cod_estacion=080-A-To, fecha=1993-10-01 00:00:00, laboratorio=Fundacion Chile, parametro=Amonio, matriz_original=Agua de Mar, unidad_original=mg/L, valor_lab=0.1 / cod_estacion=100-A-Sv, fecha=1993-10-01 00:00:00, laboratorio=Fundacion Chile, parametro=Amonio, matriz_original=Agua de Mar, unidad_original=mg/L, valor_lab=0.26 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=arena_fina, matriz=Sedimento Continental, unidad_original=%, n_exactos=41, mediana_log10=0.966 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=arena_gruesa, matriz=Sedimento Continental, unidad_original=%, n_exactos=41, mediana_log10=0.36 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=arena_media, matriz=Sedimento Continental, unidad_original=%, n_exactos=41, mediana_log10=0.899 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=arena_muy_fina, matriz=Sedimento Continental, unidad_original=%, n_exactos=41, mediana_log10=1.217 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=arena_muy_gruesa, matriz=Sedimento Continental, unidad_original=%, n_exactos=41, mediana_log10=-0.337 |
| E3 | unidad_grupo_x1000 | 36 | laboratorio_norm=ANAM, variable=arsenico_disuelto, matriz=Agua Continental, unidad_original=ug/L, n_exactos=29, mediana_log10=-3.06, ref_log10=0.041, d=-3.102 |
| E3 | unidad_grupo_x1000 | 253 | laboratorio_norm=ANAM, variable=arsenico_disuelto, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=115, mediana_log10=-3.0, ref_log10=0.041, d=-3.041 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=arsenico_total, matriz=Sedimento Continental, unidad_original=mg/kg, n_exactos=14, mediana_log10=1.292 |
| E3 | fuera_de_ventana | 587 | laboratorio_norm=ANAM, variable=cadmio_disuelto, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=12, mediana_log10=0.0, ref_log10=-0.959, d=0.959 |
| E3 | referencia_degenerada | 13 | laboratorio_norm=ANAM, variable=cadmio_total, matriz=Biotas, unidad_original=mg/kg, n_exactos=11, ref_n=1, ref_distintos=1 |
| E3 | fuera_de_ventana | 17 | laboratorio_norm=ANAM, variable=carbono_organico_total, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=17, mediana_log10=0.377, ref_log10=2.519, d=-2.142 |
| E3 | sin_referencia | 34 | laboratorio_norm=ANAM, variable=carbono_organico_total, matriz=Sedimento Continental, unidad_original=%, n_exactos=34, mediana_log10=0.09 |
| E3 | referencia_degenerada | 59 | laboratorio_norm=ANAM, variable=carbono_organico_total, matriz=Sedimento Marino, unidad_original=%, n_exactos=59, ref_n=8, ref_distintos=8 |
| E3 | fuera_de_ventana | 36 | laboratorio_norm=ANAM, variable=cobre_disuelto, matriz=Agua Continental, unidad_original=ug/L, n_exactos=11, mediana_log10=-2.092, ref_log10=-0.027, d=-2.065 |
| E3 | unidad_grupo_x1000 | 253 | laboratorio_norm=ANAM, variable=cobre_disuelto, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=38, mediana_log10=-2.398, ref_log10=0.021, d=-2.419 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=cobre_total, matriz=Sedimento Continental, unidad_original=mg/kg, n_exactos=32, mediana_log10=1.101 |
| E3 | unidad_grupo_x1000 | 18 | laboratorio_norm=ANAM, variable=cromo_disuelto, matriz=Agua Continental, unidad_original=ug/L, n_exactos=15, mediana_log10=-3.092, ref_log10=-0.426, d=-2.666 |
| E3 | sin_referencia | 39 | laboratorio_norm=ANAM, variable=cromo_total, matriz=Sedimento Continental, unidad_original=mg/kg, n_exactos=30, mediana_log10=1.114 |
| E3 | referencia_degenerada | 696 | laboratorio_norm=ANAM, variable=dbo5, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=100, ref_n=5, ref_distintos=5 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=fango, matriz=Sedimento Continental, unidad_original=%, n_exactos=41, mediana_log10=1.314 |
| E3 | fuera_de_ventana | 79 | laboratorio_norm=ANAM, variable=fango, matriz=Sedimento Marino, unidad_original=%, n_exactos=78, mediana_log10=-0.114, ref_log10=0.887, d=-1.001 |
| E3 | sin_referencia | 386 | laboratorio_norm=ANAM, variable=fluoranteno, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=11, mediana_log10=-0.237 |
| E3 | sin_referencia | 16 | laboratorio_norm=ANAM, variable=fluoreno, matriz=Sedimento Marino, unidad_original=mg/kg, n_exactos=16, mediana_log10=-0.523 |
| E3 | fuera_de_ventana | 165 | laboratorio_norm=ANAM, variable=fosfato_p, matriz=Agua Continental, unidad_original=mg/L, n_exactos=97, mediana_log10=-2.046, ref_log10=-0.699, d=-1.347 |
| E3 | fuera_de_ventana | 69 | laboratorio_norm=ANAM, variable=fosforo_total, matriz=Agua Continental, unidad_original=mg/L, n_exactos=50, mediana_log10=-2.523, ref_log10=-1.495, d=-1.028 |
| E3 | sin_referencia | 40 | laboratorio_norm=ANAM, variable=fosforo_total, matriz=Sedimento Continental, unidad_original=mg/kg, n_exactos=40, mediana_log10=2.661 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=grava_muy_fina, matriz=Sedimento Continental, unidad_original=%, n_exactos=37, mediana_log10=-0.337 |
| E3 | sin_referencia | 387 | laboratorio_norm=ANAM, variable=hidrocarburos_fijos, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=56, mediana_log10=0.301 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=materia_organica, matriz=Sedimento Continental, unidad_original=%, n_exactos=41, mediana_log10=0.334 |
| E3 | sin_referencia | 40 | laboratorio_norm=ANAM, variable=mercurio_total, matriz=Sedimento Continental, unidad_original=mg/kg, n_exactos=10, mediana_log10=-1.261 |
| E3 | unidad_grupo_x1000 | 129 | laboratorio_norm=ANAM, variable=n_amonio, matriz=Agua Continental, unidad_original=ug/L, n_exactos=101, mediana_log10=-4.748, ref_log10=-1.411, d=-3.337 |
| E3 | unidad_grupo_div1000 | 209 | laboratorio_norm=ANAM, variable=n_amonio, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=71, mediana_log10=1.746, ref_log10=-1.265, d=3.01 |
| E3 | fuera_de_ventana | 62 | laboratorio_norm=ANAM, variable=nitrogeno_kjeldahl, matriz=Agua Continental, unidad_original=mg/L, n_exactos=48, mediana_log10=-1.659, ref_log10=-0.523, d=-1.137 |
| E3 | sin_referencia | 75 | laboratorio_norm=ANAM, variable=nitrogeno_total, matriz=Agua Continental, unidad_original=mg/L, n_exactos=71, mediana_log10=-1.301 |
| E3 | sin_referencia | 15 | laboratorio_norm=ANAM, variable=nitrogeno_total, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=15, mediana_log10=0.0 |
| E3 | sin_referencia | 34 | laboratorio_norm=ANAM, variable=nitrogeno_total, matriz=Sedimento Continental, unidad_original=mg/kg, n_exactos=33, mediana_log10=2.447 |
| E3 | sin_referencia | 59 | laboratorio_norm=ANAM, variable=nitrogeno_total, matriz=Sedimento Marino, unidad_original=mg/kg, n_exactos=58, mediana_log10=2.538 |
| E3 | sin_referencia | 18 | laboratorio_norm=ANAM, variable=nitrogeno_total, matriz=Sedimento Marino, unidad_original=ppm, n_exactos=16, mediana_log10=2.448 |
| E3 | unidad_grupo_x1000 | 254 | laboratorio_norm=ANAM, variable=plomo_disuelto, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=13, mediana_log10=-3.0, ref_log10=-0.367, d=-2.633 |
| E3 | sin_referencia | 41 | laboratorio_norm=ANAM, variable=plomo_total, matriz=Sedimento Continental, unidad_original=mg/kg, n_exactos=21, mediana_log10=1.169 |
| E3 | fuera_de_ventana | 89 | laboratorio_norm=Ambiotec, variable=cromo_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=89, mediana_log10=1.176, ref_log10=-0.056, d=1.232 |
| E3 | fuera_de_ventana | 252 | laboratorio_norm=Ambiotec, variable=cromo_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=252, mediana_log10=1.563, ref_log10=-0.18, d=1.743 |
| E3 | referencia_degenerada | 89 | laboratorio_norm=Ambiotec, variable=mercurio_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=89, ref_n=118, ref_distintos=1 |
| E3 | referencia_degenerada | 252 | laboratorio_norm=Ambiotec, variable=mercurio_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=252, ref_n=723, ref_distintos=2 |
| E3 | fuera_de_ventana | 268 | laboratorio_norm=Ambiotec, variable=n_nitrato, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=268, mediana_log10=-1.198, ref_log10=-0.31, d=-0.888 |
| E3 | fuera_de_ventana | 89 | laboratorio_norm=Ambiotec, variable=nitrogeno_kjeldahl, matriz=Agua Continental, unidad_original=mg/L, n_exactos=89, mediana_log10=0.267, ref_log10=-0.523, d=0.79 |
| E3 | fuera_de_ventana | 258 | laboratorio_norm=Ambiotec, variable=nitrogeno_kjeldahl, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=258, mediana_log10=0.343, ref_log10=-0.469, d=0.811 |
| E3 | fuera_de_ventana | 22 | laboratorio_norm=CENMA, variable=cobre_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=22, mediana_log10=0.859, ref_log10=0.004, d=0.854 |
| E3 | referencia_degenerada | 22 | laboratorio_norm=CENMA, variable=mercurio_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=22, ref_n=118, ref_distintos=1 |
| E3 | referencia_degenerada | 152 | laboratorio_norm=CENMA, variable=mercurio_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=152, ref_n=723, ref_distintos=2 |
| E3 | fuera_de_ventana | 22 | laboratorio_norm=CENMA, variable=plomo_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=22, mediana_log10=0.701, ref_log10=-0.229, d=0.93 |
| E3 | fuera_de_ventana | 152 | laboratorio_norm=CENMA, variable=plomo_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=152, mediana_log10=0.983, ref_log10=-0.174, d=1.157 |
| E3 | fuera_de_ventana | 221 | laboratorio_norm=Fundación Chile, variable=cromo_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=221, mediana_log10=1.176, ref_log10=-0.056, d=1.232 |
| E3 | fuera_de_ventana | 809 | laboratorio_norm=Fundación Chile, variable=cromo_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=809, mediana_log10=1.653, ref_log10=-0.18, d=1.834 |
| E3 | referencia_degenerada | 221 | laboratorio_norm=Fundación Chile, variable=mercurio_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=221, ref_n=118, ref_distintos=1 |
| E3 | referencia_degenerada | 810 | laboratorio_norm=Fundación Chile, variable=mercurio_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=810, ref_n=723, ref_distintos=2 |
| E3 | fuera_de_ventana | 220 | laboratorio_norm=Fundación Chile, variable=n_nitrato, matriz=Agua Continental, unidad_original=mg/L, n_exactos=220, mediana_log10=-2.0, ref_log10=-0.854, d=-1.146 |
| E3 | fuera_de_ventana | 220 | laboratorio_norm=Fundación Chile, variable=n_nitrato, matriz=Agua Continental, unidad_original=ppm, n_exactos=220, mediana_log10=-1.947, ref_log10=-0.854, d=-1.093 |
| E3 | fuera_de_ventana | 221 | laboratorio_norm=Fundación Chile, variable=nitrito, matriz=Agua Continental, unidad_original=ppm, n_exactos=221, mediana_log10=-2.301, ref_log10=-1.222, d=-1.079 |
| E3 | fuera_de_ventana | 221 | laboratorio_norm=Fundación Chile, variable=zinc_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=221, mediana_log10=1.405, ref_log10=0.535, d=0.87 |
| E3 | fuera_de_ventana | 808 | laboratorio_norm=Fundación Chile, variable=zinc_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=808, mediana_log10=1.627, ref_log10=0.619, d=1.008 |
| E3 | fuera_de_ventana | 16 | laboratorio_norm=Ingemar, variable=aceites_grasas, matriz=Agua Continental, unidad_original=mg/L, n_exactos=16, mediana_log10=0.0, ref_log10=0.845, d=-0.845 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=aceites_grasas, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=106, mediana_log10=0.0, ref_log10=0.903, d=-0.903 |
| E3 | fuera_de_ventana | 38 | laboratorio_norm=Ingemar, variable=cadmio_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=38, mediana_log10=0.699, ref_log10=-0.854, d=1.553 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=cadmio_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=106, mediana_log10=0.699, ref_log10=-0.699, d=1.398 |
| E3 | fuera_de_ventana | 38 | laboratorio_norm=Ingemar, variable=cobre_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=38, mediana_log10=1.0, ref_log10=0.004, d=0.996 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=cobre_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=106, mediana_log10=1.778, ref_log10=0.083, d=1.695 |
| E3 | fuera_de_ventana | 38 | laboratorio_norm=Ingemar, variable=cromo_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=38, mediana_log10=1.0, ref_log10=-0.056, d=1.056 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=cromo_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=106, mediana_log10=1.0, ref_log10=-0.18, d=1.18 |
| E3 | fuera_de_ventana | 38 | laboratorio_norm=Ingemar, variable=fosfato_p, matriz=Agua Continental, unidad_original=mg/L, n_exactos=38, mediana_log10=-2.301, ref_log10=-0.699, d=-1.602 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=fosfato_p, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=106, mediana_log10=-2.301, ref_log10=-0.699, d=-1.602 |
| E3 | fuera_de_ventana | 38 | laboratorio_norm=Ingemar, variable=fosforo_total, matriz=Agua Continental, unidad_original=mg/L, n_exactos=38, mediana_log10=-2.301, ref_log10=-1.495, d=-0.806 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=fosforo_total, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=106, mediana_log10=-2.301, ref_log10=-0.959, d=-1.342 |
| E3 | referencia_degenerada | 38 | laboratorio_norm=Ingemar, variable=mercurio_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=38, ref_n=118, ref_distintos=1 |
| E3 | referencia_degenerada | 106 | laboratorio_norm=Ingemar, variable=mercurio_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=106, ref_n=723, ref_distintos=2 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=n_amonio, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=106, mediana_log10=-2.11, ref_log10=-1.265, d=-0.845 |
| E3 | fuera_de_ventana | 38 | laboratorio_norm=Ingemar, variable=n_nitrato, matriz=Agua Continental, unidad_original=ppm, n_exactos=38, mediana_log10=-1.692, ref_log10=-0.854, d=-0.838 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=n_nitrato, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=106, mediana_log10=-1.191, ref_log10=-0.31, d=-0.882 |
| E3 | fuera_de_ventana | 38 | laboratorio_norm=Ingemar, variable=nitrogeno_kjeldahl, matriz=Agua Continental, unidad_original=mg/L, n_exactos=38, mediana_log10=0.328, ref_log10=-0.523, d=0.851 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=nitrogeno_kjeldahl, matriz=Agua de Mar, unidad_original=mg/L, n_exactos=106, mediana_log10=0.364, ref_log10=-0.469, d=0.832 |
| E3 | fuera_de_ventana | 38 | laboratorio_norm=Ingemar, variable=plomo_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=38, mediana_log10=1.477, ref_log10=-0.229, d=1.706 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=plomo_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=106, mediana_log10=1.477, ref_log10=-0.174, d=1.651 |
| E3 | fuera_de_ventana | 38 | laboratorio_norm=Ingemar, variable=zinc_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=38, mediana_log10=1.477, ref_log10=0.535, d=0.942 |
| E3 | fuera_de_ventana | 106 | laboratorio_norm=Ingemar, variable=zinc_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=106, mediana_log10=1.778, ref_log10=0.619, d=1.159 |
| E3 | referencia_degenerada | 596 | laboratorio_norm=SGS, variable=mercurio_disuelto, matriz=Agua Continental, unidad_original=ug/L, n_exactos=78, ref_n=78, ref_distintos=1 |
| E3 | referencia_degenerada | 3517 | laboratorio_norm=SGS, variable=mercurio_disuelto, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=391, ref_n=391, ref_distintos=2 |
| E3 | referencia_degenerada | 568 | laboratorio_norm=SGS, variable=mercurio_total, matriz=Agua Continental, unidad_original=ug/L, n_exactos=118, ref_n=118, ref_distintos=1 |
| E3 | referencia_degenerada | 3009 | laboratorio_norm=SGS, variable=mercurio_total, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=723, ref_n=723, ref_distintos=2 |
| E3 | unidad_grupo_heredada | 36 | laboratorio_norm=ANAM, variable=cadmio_disuelto, matriz=Agua Continental, unidad_original=ug/L, n_exactos=0, familia=metales, factor=1000.0 |
| E3 | unidad_grupo_heredada | 253 | laboratorio_norm=ANAM, variable=cadmio_disuelto, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=2, familia=metales, factor=1000.0 |
| E3 | unidad_grupo_heredada | 4 | laboratorio_norm=ANAM, variable=cromo_disuelto, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=2, familia=metales, factor=1000.0 |
| E3 | unidad_grupo_heredada | 33 | laboratorio_norm=ANAM, variable=mercurio_disuelto, matriz=Agua Continental, unidad_original=ug/L, n_exactos=1, familia=metales, factor=1000.0 |
| E3 | unidad_grupo_heredada | 253 | laboratorio_norm=ANAM, variable=mercurio_disuelto, matriz=Agua de Mar, unidad_original=ug/L, n_exactos=1, familia=metales, factor=1000.0 |
| E3 | unidad_grupo_heredada | 36 | laboratorio_norm=ANAM, variable=plomo_disuelto, matriz=Agua Continental, unidad_original=ug/L, n_exactos=1, familia=metales, factor=1000.0 |
| E4 | duplicados_exactos | 1950 | id_fila=16105, id_estacion=090-A-Co, fecha=1997-04-10 00:00:00, profundidad=0.0, matriz=Agua de Mar, variable=plomo_total, operador==, valor=2.0, ld=nan / id_fila=16106, id_estacion=090-A-Co, fecha=1997-04-10 00:00:00, profundidad=0.0, matriz=Agua de Mar, variable=nitrogeno_kjeldahl, operador==, valor=1.13, ld=nan / id_fila=16107, id_estacion=090-A-Co, fecha=1997-04-10 00:00:00, profundidad=0.0, matriz=Agua de Mar, variable=coliformes_fecales, operador==, valor=1.0, ld=nan |
| E4 | conflicto_exacto_vs_censurado | 51 | id_fila=24897, id_estacion=080-A-Rv, fecha=2002-08-12 00:00:00, profundidad=0.0, matriz=Agua Continental, variable=fosfato_p, operador=<, valor=nan, ld=0.2 / id_fila=24898, id_estacion=080-A-Rv, fecha=2002-08-12 00:00:00, profundidad=0.0, matriz=Agua Continental, variable=fosfato_p, operador==, valor=0.2, ld=nan / id_fila=35361, id_estacion=080-A-Bf, fecha=2006-01-15 00:00:00, profundidad=0.0, matriz=Agua de Mar, variable=cobre_total, operador=<, valor=nan, ld=10.0 |
| E4 | conflicto_censurados | 44 | id_fila=25005, id_estacion=010-A-Lv, fecha=2002-08-13 00:00:00, profundidad=0.0, matriz=Agua de Mar, variable=fosfato_p, operador=<, valor=nan, ld=10.0 / id_fila=25020, id_estacion=010-A-Lv, fecha=2002-08-13 00:00:00, profundidad=0.0, matriz=Agua de Mar, variable=fosfato_p, operador=<, valor=nan, ld=0.2 / id_fila=35363, id_estacion=080-A-Bf, fecha=2006-01-15 00:00:00, profundidad=0.0, matriz=Agua de Mar, variable=fosforo_total, operador=<, valor=nan, ld=0.2 |
| E4 | replicas_mediana | 153 | id_fila=34886, id_estacion=060-A-Ll, fecha=2005-10-24 00:00:00, profundidad=0.0, matriz=Agua Continental, variable=cadmio_total, operador==, valor=0.11, ld=nan / id_fila=34887, id_estacion=060-A-Ll, fecha=2005-10-24 00:00:00, profundidad=0.0, matriz=Agua Continental, variable=cadmio_total, operador==, valor=0.12, ld=nan / id_fila=34888, id_estacion=060-A-Ll, fecha=2005-10-24 00:00:00, profundidad=0.0, matriz=Agua Continental, variable=n_amonio, operador==, valor=0.132005, ld=nan |
| E4 | conflicto_der | 0 |  |
| E4 | formas_equivalentes_fusionadas | 2133 | id_fila=4, id_estacion=100-A-Rv, fecha=1993-10-01 00:00:00, profundidad=0.0, matriz=Agua Continental, variable=n_nitrato, operador==, valor=0.17, ld=nan / id_fila=576, id_estacion=100-A-Rv, fecha=1993-10-01 00:00:00, profundidad=0.0, matriz=Agua Continental, variable=n_nitrato, operador==, valor=0.169425, ld=nan / id_fila=6, id_estacion=100-A-Rv, fecha=1993-10-01 00:00:00, profundidad=0.0, matriz=Agua Continental, variable=n_amonio, operador==, valor=0.023295, ld=nan |
| E5 | escala_corregida | 11 | id_fila=18129, id_estacion=050-A-To, fecha=1998-10-20 00:00:00, matriz=Agua de Mar, variable=mercurio_total, laboratorio_norm=Ambiotec, valor=62.0, ld=nan / id_fila=45098, id_estacion=050-A-Lr, fecha=2007-10-19 00:00:00, matriz=Agua Continental, variable=dbo5, laboratorio_norm=SGS, valor=2158.0, ld=nan / id_fila=45099, id_estacion=050-A-Lr, fecha=2007-10-19 00:00:00, matriz=Agua Continental, variable=dbo5, laboratorio_norm=SGS, valor=2242.0, ld=nan |
| E5 | escala_invalida | 7 | id_fila=46276, id_estacion=040-A-Sv, fecha=2007-10-24 00:00:00, matriz=Agua de Mar, variable=nitrogeno_kjeldahl, laboratorio_norm=SGS, valor=14074.0, ld=nan / id_fila=47692, id_estacion=040-A-Pi, fecha=2007-11-05 00:00:00, matriz=Agua de Mar, variable=fosfato_p, laboratorio_norm=SGS, valor=11462.0, ld=nan / id_fila=47937, id_estacion=030-A-Pi, fecha=2007-11-05 00:00:00, matriz=Agua de Mar, variable=fosfato_p, laboratorio_norm=SGS, valor=12921.0, ld=nan |
| E5 | escala_sin_mediana | 289 | id_fila=15337, id_estacion=040-A-Bf, fecha=1997-02-02 00:00:00, matriz=Agua de Mar, variable=nitrito, laboratorio_norm=Ambiotec, valor=0.02, ld=nan / id_fila=15340, id_estacion=030-A-Bf, fecha=1997-02-02 00:00:00, matriz=Agua de Mar, variable=nitrito, laboratorio_norm=Ambiotec, valor=0.03, ld=nan / id_fila=15351, id_estacion=080-A-Bf, fecha=1997-02-02 00:00:00, matriz=Agua de Mar, variable=nitrito, laboratorio_norm=Ambiotec, valor=0.02, ld=nan |
| E5 | reclasificado_ld | 5141 | id_fila=41182, id_estacion=060-A-Ll, fecha=2007-04-18 00:00:00, matriz=Agua Continental, variable=aceites_grasas, laboratorio_norm=SGS, valor=5.0, ld=5.0 / id_fila=41183, id_estacion=060-A-Ll, fecha=2007-04-18 00:00:00, matriz=Agua Continental, variable=aceites_grasas, laboratorio_norm=SGS, valor=5.0, ld=5.0 / id_fila=41236, id_estacion=100-A-Ll, fecha=2007-04-18 00:00:00, matriz=Agua Continental, variable=aceites_grasas, laboratorio_norm=SGS, valor=5.0, ld=5.0 |
| E5 | imposible | 33 | id_fila=39246, id_estacion=120-A-Sa, fecha=2007-03-27 00:00:00, matriz=Agua de Mar, variable=solidos_disueltos, laboratorio_norm=SGS, valor=55302.0, ld=nan / id_fila=39478, id_estacion=100-A-Cc, fecha=2007-04-03 00:00:00, matriz=Agua de Mar, variable=solidos_disueltos, laboratorio_norm=SGS, valor=51236.0, ld=nan / id_fila=40677, id_estacion=040-A-Rn, fecha=2007-04-16 00:00:00, matriz=Agua de Mar, variable=solidos_disueltos, laboratorio_norm=SGS, valor=49388.0, ld=nan |
| E5 | cero_relleno | 214 | id_fila=52971, id_estacion=030-A-Pc, fecha=2008-01-02 00:00:00, matriz=Agua de Mar, variable=cobre_disuelto, laboratorio_norm=SGS, valor=0.0, ld=nan / id_fila=60767, id_estacion=020-A-Rv, fecha=2008-07-02 00:00:00, matriz=Agua Continental, variable=aceites_grasas, laboratorio_norm=SGS, valor=0.0, ld=nan / id_fila=61660, id_estacion=090-A-Qu, fecha=2009-01-01 00:00:00, matriz=Agua de Mar, variable=hierro_total, laboratorio_norm=SGS, valor=0.0, ld=nan |
| E5 | redundante | 198 | id_fila=15700, id_estacion=020-A-Sr, fecha=1997-04-01 00:00:00, matriz=Agua de Mar, variable=fosfato_p, laboratorio_norm=Ambiotec, valor=0.12, ld=nan / id_fila=15701, id_estacion=020-A-Sr, fecha=1997-04-01 00:00:00, matriz=Agua de Mar, variable=fosforo_total, laboratorio_norm=Ambiotec, valor=0.12, ld=nan / id_fila=16032, id_estacion=150-A-Ca, fecha=1997-04-08 00:00:00, matriz=Agua de Mar, variable=fosfato_p, laboratorio_norm=Ambiotec, valor=0.24, ld=nan |
| E6 | ld_no_informativo | 8517 | id_fila=24378, id_estacion=090-A-Co, fecha=2002-07-10 00:00:00, matriz=Agua de Mar, variable=cromo_total, laboratorio_norm=SGS, valor=nan, ld=50.0 / id_fila=24379, id_estacion=090-A-Co, fecha=2002-07-10 00:00:00, matriz=Agua de Mar, variable=plomo_total, laboratorio_norm=SGS, valor=nan, ld=50.0 / id_fila=24384, id_estacion=090-A-Co, fecha=2002-07-10 00:00:00, matriz=Agua de Mar, variable=fosfato_p, laboratorio_norm=SGS, valor=nan, ld=0.2 |
| E6 | ld_sin_referencia | 42719 | id_fila=24377, id_estacion=090-A-Co, fecha=2002-07-10 00:00:00, matriz=Agua de Mar, variable=haps_total, laboratorio_norm=SGS, valor=nan, ld=10.0 / id_fila=24381, id_estacion=090-A-Co, fecha=2002-07-10 00:00:00, matriz=Agua de Mar, variable=mercurio_total, laboratorio_norm=SGS, valor=nan, ld=1.0 / id_fila=24391, id_estacion=050-A-Ca, fecha=2002-08-05 00:00:00, matriz=Agua de Mar, variable=haps_total, laboratorio_norm=SGS, valor=nan, ld=10.0 |
