# RQ2 — Criterio de relevancia

> Tarea 10 (2026-11-30). Números de una corrida de `ejecutar_multiverso` con los datos reales,
> solo lectura (9,5 s; no se escribió parquet). La Tarea 11 revisa este archivo con la corrida
> final. Ventana: agua de mar, SGS, 2002–2017, sin filas excluidas; correlaciones en el panel
> 2007–2011. Referencia: `recensura` (p95 de los LD censurados de cada variable). Entran 17
> variables por la regla de `variables_censuradas` (≥ 5 % censurado, ≥ 500 mediciones, ≥ 8 años,
> sin censura por la derecha): aceites y grasas, Cd (dis. y total), Cu (dis. y total), Cr total,
> fosfato, fósforo total, HAPs, Hg (dis. y total), amonio, NTK, Pb (dis. y total), sólidos
> suspendidos y Zn total. `valor_criterio` se convirtió completo (0 valores no numéricos);
> 8.741 filas se llevaron a la unidad de la larga (amonio, fosfato y nitrato, sobre todo).

**% de conclusiones que cambian respecto de `recensura`** (100 · |R Δ O| / |R ∪ O|; entre
paréntesis, el tamaño de la unión):

| Análisis | oficial | ld | ld2 | ldraiz2 | na | binario |
|---|---|---|---|---|---|---|
| Tendencias (estación, variable, signo) | 93,4 (678) | 91,5 (530) | 91,0 (498) | 91,3 (517) | 100 (47) | 86,5 (325) |
| Correlaciones \|ρ\| ≥ 0,3 | 98,4 (62) | 96,0 (25) | 96,0 (25) | 96,2 (26) | 95,5 (22) | 100 (34) |
| Ranking top 10 de Cu, Zn y Pb total | 76,6 (137) | 78,1 (137) | 78,1 (137) | 78,1 (137) | 78,1 (137) | 78,1 (137) |
| RQ1 `exc` (control negativo) | 0 (153) | 0 (153) | 0 (153) | 0 (153) | 0 (153) | 0 (153) |

**Cómo leer la tabla.** Los porcentajes altos no prueban por sí solos que el resto sea falso:
con el p95, `recensura` es muy agresiva. En Cu, Zn y Pb total el LD común es 10, 10 y 50 µg/L,
y queda sobre el 98 %, 85 % y 100 % de los exactos. Así, la mediana de las 45 bahías empata en
LD común/2 y el "top 10" de `recensura` son las 45 bahías: **con un LD común, el ranking de
bahías por Cu, Zn y Pb no se puede sostener**. Lo mismo pasa en las correlaciones: con
`recensura`, solo 1 par tiene |ρ| ≥ 0,3. El control negativo se cumple (RQ1 clasifica contra
el umbral con `valor`, `ld` y `censura`, sin valores imputados): sus 153 excedencias no cambian.

Ejemplos concretos (tabla `ejemplos`):
- **Aceites y grasas "mejora" en 57 estaciones con `oficial` y en 0 con `ld`, `ld2`, `ldraiz2`
  o `recensura`.** En el CSV del MMA, el 19 % de los censurados de aceites de SGS (casi todos de
  2002–2007) viene sin "<" (`valor_lab` = "10", `valor_criterio` = 10 = el LD), y los de
  2008–2011 vienen como "<5" con `valor_criterio` 2,5 (LD/2). El archivo oficial mezcla LD y
  LD/2, y esa mezcla fabrica la mejora. Pasa lo mismo con Hg total (34 mejoras solo con
  `oficial`; 23,6 % de sus censurados sin "<") y fósforo total (35; 28,2 %). En toda la
  ventana, 4.940 de 61.592 censurados (8 %) vienen sin "<".
- **Hg disuelto "mejora" en 113 estaciones con `ld`, `ld2`, `ldraiz2` y `oficial`, y en 0 con
  `recensura` y `na`.** Es la deriva del LD (1 → 0,5 → 0,1 → 0,0005 µg/L) con el 99,97 %
  censurado. Coincide con las 80–113 "mejoras" de la exploración previa. Algo parecido pasa
  con los HAPs (77) y con Cd, Cr y Pb total (36 a 80 según el escenario).
- **Cd total ~ Pb total: ρ = 0,87 con `ld2` y `oficial`, y 0,05 con los detectados (`na`).**
  Cr total ~ Pb total va de 0,92 a 0,46. `oficial` da 62 pares con |ρ| ≥ 0,3, `ld2` da 25 y
  `recensura` da 1.
- **Lo que resiste:** el amonio mejora en 45 estaciones con `recensura` (109 con `ld2`; su LD
  común, 0,04 mg/L, queda bajo el 82 % de los exactos). Es la única tendencia que sobrevive a un
  LD común. El top 10 de `oficial` y el de `ld2` comparten 9 de 10 bahías en Cu, 10 en Zn y 8
  en Pb.

1. **Qué decisión habilita y quién la toma.** El **MMA**, como publicador del dato abierto,
   decide si `valor_criterio` se sigue publicando así o si publica la censura y el LD en
   columnas propias, y corrige los censurados sin "<" (el 8 %). **DIRECTEMAR**, que opera el
   POAL, decide si exige un LD fijo por variable a los laboratorios, porque la deriva del LD
   produce las tendencias falsas. Quien informa el estado del mar con el POAL (el MMA en sus
   reportes, una **Seremi** o un consultor) decide qué tendencias y rankings puede afirmar.
2. **Qué haría distinto si sale A y qué si sale B.**
   - Si las conclusiones no cambiaran entre escenarios (A), se podría usar `valor_criterio`
     tal cual. Pero cambian (B): un usuario que use el archivo oficial reportaría "mejoras" de
     aceites y grasas (57 estaciones), Hg total (34) y fósforo total (35) que no aparecen con
     ningún otro tratamiento. Además, reportaría 113 mejoras de Hg disuelto que se deben a la
     deriva del LD. Con B, el MMA corrige o documenta el archivo y quien informa no afirma esas
     tendencias.
   - Con B, DIRECTEMAR fija el LD por variable. Mientras no se fije, las tendencias de metales
     y nutrientes se informan solo contra un LD común, y hoy eso deja una sola tendencia
     defendible (amonio, 45 estaciones).
   - Para el ranking de bahías por Cu, Zn y Pb total, no se puede hablar de "las 10 bahías más
     contaminadas" con un LD común: la decisión de priorizar bahías por metales en agua no tiene
     respaldo con estos datos. Si alguien prioriza igual, `oficial` y `ld2` le darían casi la
     misma lista (9, 10 y 8 de 10 en común).
3. **¿Se podía responder sin el algoritmo?** En parte, sí. El defecto del archivo oficial se
   ve contando: hay censurados sin "<" cuyo `valor_criterio` es el LD (4.940 filas). Eso dice
   que el archivo está mal, pero no qué conclusiones cambian. El multiverso aporta qué
   conclusiones se mueven y cuánto: 57, 34 y 35 tendencias falsas, 62 pares de correlaciones
   contra 1, y un ranking que se vuelve indeterminado. Mann-Kendall y Spearman son las
   herramientas estándar de quien analiza el POAL. Por eso se usan: el objetivo es mostrar qué
   les pasa a esas herramientas, no proponer otras.
4. **¿Ya se sabía?** En general, sí: que sustituir los no detectados por LD/2 fabrica
   tendencias y correlaciones está documentado (Helsel 2006 y 2012, ya citados en
   `docs/spec-analisis.md`). En este dataset, la exploración previa ya había visto las
   correlaciones de hasta 0,98 y las 80–113 mejoras
   (`../exploracion_v2/research/03_descubrimiento_patrones.md`). **Lo nuevo es lo del archivo
   oficial del MMA:** `valor_criterio` no es un LD/2 consistente, porque el 8 % de los
   censurados viene sin "<" y con el LD completo, y eso agrega tendencias falsas propias del
   archivo (aceites, Hg total, fósforo total). También es nuevo que, con un LD común, el ranking
   de bahías por Cu, Zn y Pb total queda indeterminado.
5. **Variables que faltaron y cómo podrían cambiar la conclusión.**
   - **El LD y el método reales de cada informe de laboratorio.** Con ellos se podría separar
     el cambio de método del cambio de LD, y un LD común menos extremo que el p95 (que en Pb y
     Cr total es 50 µg/L, arrastrado por los censurados con LD alto) dejaría más señal en `recensura`.
   - **Las fichas de los censurados sin "<"**, para confirmar si son "< LD" o exactos
     redondeados. Si fueran exactos, parte de las "mejoras" con `oficial` serían reales.
   - **Otros laboratorios y años** (ANAM y Fundación Chile, después de 2017): la ventana es
     solo SGS 2002–2017, para no mezclar el cambio de laboratorio con la censura.
