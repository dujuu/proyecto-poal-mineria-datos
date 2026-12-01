# RQ2 — Criterio de relevancia

> Tarea 10 (2026-11-30), con la ronda R14 aplicada. Los números salen de una corrida de
> `ejecutar_multiverso` con los datos reales, solo lectura (9,9 s; no se escribió parquet). La
> Tarea 11 revisa este archivo con la corrida final.
>
> - **Ventana:** agua de mar, SGS, 2002–2017, sin filas excluidas. Las correlaciones usan el
>   panel 2007–2011.
> - **Referencia:** `recensura`. Su LD común es el p95 de los LD censurados de cada variable,
>   **sin las filas `ld_no_informativo`** (Ruling R14).
> - **Variables:** entran 17 por la regla de `variables_censuradas` (≥ 5 % censurado, ≥ 500
>   mediciones, ≥ 8 años y sin censura por la derecha): aceites y grasas, Cd (disuelto y total),
>   Cu (disuelto y total), Cr total, fosfato, fósforo total, HAPs, Hg (disuelto y total), amonio,
>   NTK, Pb (disuelto y total), sólidos suspendidos y Zn total.
> - **`valor_criterio`:** se convirtió completo (0 valores no numéricos) y 8.741 filas se
>   llevaron a la unidad de la larga (sobre todo amonio, fosfato y nitrato).

**% de conclusiones que cambian respecto de `recensura`.** La fórmula es
100 · |R Δ O| / |R ∪ O|; entre paréntesis va el tamaño de la unión.

| Análisis | oficial | ld | ld2 | ldraiz2 | na | binario |
|---|---|---|---|---|---|---|
| Tendencias (estación, variable, signo) | 66,7 (678) | 59,5 (538) | 54,9 (499) | 56,8 (519) | 100 (228) | 32,3 (328) |
| Correlaciones \|ρ\| ≥ 0,3 | 61,3 (62) | 31,0 (29) | 25,0 (28) | 27,6 (29) | 75,7 (37) | 57,5 (40) |
| Ranking top 10 de Cu, Zn y Pb total | 58,0 (69) | 54,5 (66) | 54,5 (66) | 54,5 (66) | 64,8 (71) | 76,9 (78) |
| RQ1 `exc` (control negativo) | 0 (153) | 0 (153) | 0 (153) | 0 (153) | 0 (153) | 0 (153) |

**De dónde sale cada porcentaje** (desglose de la misma corrida):

- **Tendencias significativas por escenario:**

  | Escenario | Tendencias significativas | En común con `recensura` |
  |---|---|---|
  | `recensura` | 226 | — |
  | `ld2` | 498 | 225 |
  | `ld` | 530 | 218 |
  | `ldraiz2` | 517 | 224 |
  | `oficial` | 678 | 226 |
  | `binario` | 324 | 222 |
  | `na` | 2 | 0 |

  Casi todo lo que `recensura` concluye también lo concluyen los demás. El % alto sale de lo
  que **los otros escenarios agregan**: 273 tendencias de más con `ld2` y 452 con `oficial`. No
  es un efecto de conjuntos chicos. El 100 % de `na` sí es un artefacto de la pérdida de datos:
  con `na` solo se pueden evaluar 445 series (1.194 con `ld2` o `recensura` y 1.614 con
  `oficial`, que no anula los LD no informativos) y quedan 2
  tendencias significativas.
- **Correlaciones (pares con \|ρ\| ≥ 0,3):**

  | Escenario | Pares | En común con `recensura` |
  |---|---|---|
  | `recensura` | 24 | — |
  | `ld2` | 25 | 21 |
  | `oficial` | 62 | 24 |
  | `na` | 22 | 9 |
  | `binario` | 33 | 17 |

  `oficial` agrega 38 pares. `ld2` y `recensura` coinciden casi del todo.
- **Ranking:** en Cu y Pb total, el top 10 de `recensura` es idéntico al de `ld`, `ld2` y
  `ldraiz2`. En Zn total, el LD común (5 µg/L) queda sobre el 59 % de los exactos: 38 bahías
  empatan en la mediana en el corte y **el top 10 de `recensura` crece a 46 bahías**. El 54,5 % de
  cambio sale entero de ese empate: (46 − 10) / 66.
  Es un artefacto de los empates, no un cambio de ranking. Con `oficial`, el top 10 comparte 9
  bahías con `recensura` en Cu y 8 en Pb; con `binario`, solo 4 y 4.
- **LD comunes resultantes:** Cu total 1, Zn total 5, Pb total 0,05 y Cr total 0,05 µg/L. En
  Pb y Cr total ningún exacto queda bajo el LD común. Lo que hace `recensura` es dejar en NaN
  el 12 % y el 9 % de las filas, que son los censurados con LD 5 a 50.
- **Control negativo:** se cumple. RQ1 clasifica contra el umbral con `valor`, `ld` y
  `censura`, sin valores imputados, así que sus 153 excedencias no cambian.

**Ejemplos concretos** (tabla `ejemplos`):
- **Aceites y grasas mejora en 57 estaciones con `oficial` y en 0 con todos los demás
  escenarios.**
  - En el CSV del MMA, el 19 % de los censurados de aceites de SGS (casi todos de 2002–2007)
    viene sin "<": `valor_lab` = "10" y `valor_criterio` = 10, que es el LD.
  - Los de 2008–2011 vienen como "<5", con `valor_criterio` 2,5 (LD/2).
  - El archivo oficial mezcla LD y LD/2, y esa mezcla fabrica la mejora.
  - Pasa lo mismo con Hg total (34 mejoras, solo con `oficial`; el 23,6 % de sus censurados
    viene sin "<") y con fósforo total (35; 28,2 %).
  - En toda la ventana, 4.940 de 61.592 censurados (8 %) vienen sin "<".
- **Hg disuelto mejora en 113 estaciones con `ld`, `ld2`, `ldraiz2` y `oficial`, y en 0 con
  `recensura` y `na`.** Es la deriva del LD (1 → 0,5 → 0,1 → 0,0005 µg/L) en una variable con
  el 99,97 % de censura. Coincide con las 80 a 113 "mejoras" de la exploración previa. Pasa lo
  mismo con los HAPs (77 mejoras contra 0) y con el fosfato (57 con `ld`, 0 con `recensura`).
  Las tendencias del amonio bajan de 109 (`ld2`) a 45 (`recensura`).
- **Lo que no separa ningún tratamiento del <LD:** Cd, Cr y Pb total mejoran en 43, 72 y 66
  estaciones con `recensura`, y en cifras parecidas con `ld2`. En Pb total, el dato pasa de
  exactos con una mediana de alrededor de 0,5–1 µg/L (2005–2008) a un 98–100 % "<0,05" en
  2010–2011, con el mismo laboratorio. Esto parece un **cambio de método** más que una mejora
  real, y el multiverso no lo puede distinguir. En los años con LD 50 (2002–2003), los
  censurados quedan en NaN y solo sobreviven los exactos altos, lo que también empuja hacia una
  "mejora".
- **Correlación espuria que `recensura` no quita:** Cd total ~ Pb total tiene ρ = 0,87 con
  `ld2`, `oficial` y `recensura`, y 0,05 con solo detectados (`na`). Cr total ~ Pb total baja
  de 0,92 a 0,46. Con un LD común de 0,05, los dos metales quedan censurados juntos en el mismo
  valor. La re-censura corrige la deriva del LD, pero no la censura compartida.

1. **Qué decisión habilita y quién la toma.**
   - El **MMA**, como publicador del dato abierto, decide si `valor_criterio` se sigue
     publicando así o si la censura y el LD se publican en columnas propias, y si corrige el
     8 % de censurados sin "<".
   - **DIRECTEMAR**, que opera el POAL, decide si exige a los laboratorios un LD y un método
     fijos por variable.
   - Quien informa el estado del mar con el POAL (el MMA en sus reportes, una **Seremi** o un
     consultor) decide qué tendencias y correlaciones puede afirmar.
2. **Qué haría distinto si sale A y qué si sale B.**
   - Si las conclusiones no cambiaran entre escenarios (A), se podría usar `valor_criterio` tal
     cual. Cambian (B) en dos puntos concretos:
     - Con el archivo oficial se reportarían mejoras de aceites y grasas (57 estaciones), Hg
       total (34) y fósforo total (35) que ningún otro tratamiento produce. La decisión que
       corresponde es que el MMA corrija o documente el archivo, y que quien informa no afirme
       esas tendencias.
     - Con LD/2 se reportarían 113 mejoras de Hg disuelto, 77 de HAPs y 57 de fosfato que
       desaparecen con un LD común. No se afirman, y DIRECTEMAR fija el LD.
   - Las 226 tendencias que `recensura` sí sostiene (amonio, y Cd, Cr y Pb total) **tampoco se
     pueden afirmar como mejoras sin revisar el cambio de método de 2009–2010**. El multiverso
     no las valida: solo dice que no dependen del tratamiento del <LD.
   - Ranking de bahías por Cu y Pb total: la lista no depende del tratamiento (igual con
     `ld2` y `recensura`), así que quien priorice bahías por esos metales puede usarla. En Zn
     total, con un LD común, 38 bahías empatan en el corte, así que el top 10 de Zn no se sostiene.
   - Correlaciones entre metales muy censurados (Cd, Cr, Pb): no se interpretan como fuentes
     comunes, porque con solo detectados caen a 0,05–0,46.
3. **¿Se podía responder sin el algoritmo?** En parte, sí.
   - El defecto del archivo oficial se ve contando: hay 4.940 censurados sin "<" con el LD
     completo. Eso muestra que el archivo está mal, pero no qué conclusiones cambian.
   - El multiverso aporta cuáles se mueven: 57, 34 y 35 tendencias fabricadas por el archivo
     oficial, y 113, 77 y 57 por la deriva del LD. También muestra que el ranking de Cu y Pb no
     se mueve.
   - Se usan Mann-Kendall y Spearman porque son las herramientas estándar de quien analiza el
     POAL. El objetivo es mostrar qué les pasa a esas herramientas, no proponer otras.
4. **¿Ya se sabía?**
   - En general, sí: que sustituir los no detectados por LD/2 fabrica tendencias y
     correlaciones está documentado (Helsel 2006 y 2012, ya citados en
     `docs/spec-analisis.md`).
   - En este dataset, la exploración previa ya había encontrado las correlaciones de hasta 0,98
     y las 80 a 113 mejoras (`../exploracion_v2/research/03_descubrimiento_patrones.md`).
   - **Lo nuevo:**
     - `valor_criterio` del MMA no es un LD/2 consistente, porque el 8 % de los censurados
       viene con el LD completo. Eso agrega tendencias falsas propias del archivo.
     - Con un LD común, el ranking de Cu y Pb total no cambia, pero el de Zn total queda
       indeterminado.
     - Las correlaciones Cd–Cr–Pb sobreviven a la re-censura, pero no al análisis con solo
       detectados.
5. **Variables que faltaron y cómo podrían cambiar la conclusión.**
   - **El método analítico de cada informe de laboratorio.** Separaría el cambio de método del
     cambio de LD. Si en 2009–2010 cambió el método de Cd, Cr y Pb, sus "mejoras" serían
     artefactos y no habría ninguna tendencia de metales defendible.
   - **Las fichas de los censurados sin "<"**, para confirmar si son "< LD" o exactos
     redondeados. Si fueran exactos, parte de las mejoras que solo aparecen con `oficial`
     serían reales.
   - **Otros laboratorios y años** (ANAM, Fundación Chile y el período posterior a 2017): la
     ventana es solo SGS 2002–2017, para no mezclar el cambio de laboratorio con la censura.
