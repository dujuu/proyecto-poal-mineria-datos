# RQ2 — Criterio de relevancia

> Tarea 10 (2026-11-30): multiverso con los Rulings R14 (LD común sin filas ldni) y R15
> (control de RQ1 rotulado como invariante, ranking indeterminado por empates y diagnóstico
> `oficial_sin_ldni`), más dos rondas de revisión del texto.
> **Tarea 11:** revisado con la corrida final `uv run python -m poal.analisis.v3` (77 s; ver
> `meta.json`), que escribe `rq2/resumen.parquet`, `rq2/ejemplos.parquet` y
> `rq2/atributos.json`. Los porcentajes, los tamaños de unión, las mejoras por escenario y la
> lista de variables coinciden con esos archivos. Las cifras de los censurados sin "<", de los
> LD por año y de las series evaluadas no están en los parquet: vienen de la Tarea 10, con los
> mismos archivos de entrada (sha256 en `meta.json`).
> **Revisión final (2026-12-01):** la tabla de ejemplos y el punto 2 cubren todo el exceso de
> `ld2` y de `oficial` sobre `recensura` (HAPs, amonio y Cd, Cr y Pb total incluidos), y se
> precisa qué pasa con los censurados de LD alto en la referencia. Cifras de
> `rq2/ejemplos.parquet`; las de Pb y Cr censurados, de la ventana de `mediciones_limpias.csv`.
> - **Ventana:** agua de mar, SGS, 2002–2017, sin filas excluidas. Las correlaciones usan el
>   panel 2007–2011.
> - **Referencia:** `recensura`, con un LD común igual al p95 de los LD censurados de cada
>   variable, calculado sin las filas `ld_no_informativo` (ldni).
> - **Variables:** 17, según la regla de `variables_censuradas`: ≥ 5 % censurado, ≥ 500
>   mediciones, ≥ 8 años y sin censura por la derecha. Son aceites y grasas, Cd (disuelto y
>   total), Cu (disuelto y total), Cr total, fosfato, fósforo total, HAPs, Hg (disuelto y
>   total), amonio, NTK, Pb (disuelto y total), sólidos suspendidos y Zn total.
> - **`valor_criterio`:** se convirtió completo (0 valores no numéricos). 8.741 filas se
>   llevaron a la unidad de la larga.

**% de conclusiones que cambian respecto de `recensura`.** La fórmula es
100 · |R Δ O| / |R ∪ O|; entre paréntesis va el tamaño de la unión.

| Análisis | oficial | ld | ld2 | ldraiz2 | na | binario |
|---|---|---|---|---|---|---|
| Tendencias (estación, variable, signo) | 66,7 (678) | 59,5 (538) | 54,9 (499) | 56,8 (519) | 100 (228) | 32,3 (328) |
| Correlaciones \|ρ\| ≥ 0,3 | 61,3 (62) | 31,0 (29) | 25,0 (28) | 27,6 (29) | 75,7 (37) | 57,5 (40) |
| Ranking top 10 de Cu y Pb total* | 26,1 (23) | 0 (20) | 0 (20) | 0 (20) | 40,0 (25) | 75,0 (32) |
| RQ1 `exc` | 0 (153)** | 0 (153)** | 0 (153)** | 0 (153)** | 0 (153)** | 0 (153)** |

\* Zn total queda **indeterminado** con `recensura`: su LD común (5 µg/L) está sobre el 59 % de
los exactos y el corte del top 10 empata hasta llegar a 46 bahías (más de 2 × 10). Por eso sale
de la comparación en todos los escenarios (columna `nota` del `resumen`).
\*\* **Invariante por construcción, no evaluado.** RQ1 clasifica contra el umbral con `valor`,
`ld` y `censura`, sin valores imputados. El 0 se fija en el código: no es un control que se
haya puesto a prueba.

**De dónde sale cada porcentaje:**
- **Tendencias.** Cuántas tendencias significativas hay en cada escenario y cuántas comparte con
  la referencia:

  | Escenario | Significativas | En común con `recensura` |
  |---|---|---|
  | `recensura` | 226 | — |
  | `ld2` | 498 | 225 |
  | `oficial` | 678 | 226 |
  | `binario` | 324 | 222 |
  | `na` | 2 | 0 |

  Casi todo lo que concluye `recensura` también lo concluyen los demás. El porcentaje alto
  viene de lo que agregan los otros escenarios. El 100 % de `na` es un artefacto: con `na` solo
  se evalúan 445 series (1.194 con `ld2` y 1.614 con `oficial`) y quedan 2 tendencias.
- **Correlaciones.** `ld2` comparte con `recensura` 21 de sus 25 pares con \|ρ\| ≥ 0,3, y
  `recensura` tiene 24. El cambio es del 25 %: coinciden en la mayoría, no en todo. `oficial`
  agrega 38 pares a los 24 de la referencia.
- **Ranking (Cu y Pb).** `ld`, `ld2` y `ldraiz2` dan el mismo top 10 que `recensura`. `oficial`
  comparte 9 de 10 bahías en Cu y 8 en Pb. `binario` comparte 4 y 4.

**Ejemplos y su causa.** Para separar dos efectos se calculó el diagnóstico `oficial_sin_ldni`:
`oficial` con las filas ldni en NaN. Está en `ejemplos` y no es un escenario del multiverso.

| Variable | Mejoras con `oficial` | Con `oficial_sin_ldni` | Con `ld2` | Con `recensura` | Causa |
|---|---|---|---|---|---|
| Aceites y grasas | 57 | 0 | 0 | 0 | deriva del LD en filas ldni |
| Fósforo total | 35 | 0 | 0 | 0 | deriva del LD en filas ldni |
| Hg total | 34 | 34 | 0 | 0 | probable defecto del archivo |
| Hg disuelto | 113 | 113 | 113 | 0 | deriva del LD |
| Fosfato | 14 | 14 | 19 | 0 | deriva del LD |
| HAPs | 77 | 77 | 77 | 0 | sin causa atribuida |
| Amonio | 108 | 108 | 108 | 45 | exceso de 63 sin causa atribuida |
| Cd total | 80 | 43 | 43 | 43 | exceso de 37 con `oficial`: filas ldni |
| Cr total | 80 | 72 | 72 | 72 | exceso de 8 con `oficial`: filas ldni |
| Pb total | 80 | 66 | 66 | 66 | exceso de 14 con `oficial`: filas ldni |
| **Total (17 variables)** | **678** | **527** | **498** | **226** | |

`ld2` agrega 272 mejoras sobre `recensura` (498 − 226): 132 tienen causa documentada (Hg
disuelto 113 y fosfato 19) y 140 no (HAPs 77 y el exceso de amonio, 108 − 45 = 63). `oficial`
agrega 452 (678 − 226): las mismas de `ld2` en Hg disuelto (113), HAPs (77) y amonio (+63),
14 de fosfato (19 con `ld2`), más aceites y grasas (57), fósforo total (35) y Hg total (34), y
un exceso en Cd, Cr y Pb total (37, 8 y 14) que desaparece al quitar las filas ldni
(`oficial_sin_ldni` da 43, 72 y 66, igual que `recensura`). El exceso de amonio, en cambio, no
desaparece sin ldni (108).

- **Aceites y grasas y fósforo total: deriva del LD que el usuario del archivo oficial no
  puede ver.**
  - Aceites: entre 2002 y 2007, 828 de los 1.046 censurados tienen LD 10 y el pipeline los
    marca ldni. Entre 2008 y 2017 el LD es 5 y no hay ninguna fila ldni.
  - Fósforo total: entre 2002 y 2007, 1.030 de 1.199 son ldni con LD 0,2. Después el LD baja a
    0,02, una deriva de 10 veces.
  - El usuario ingenuo usa esas filas y ve una mejora. Sin ellas, la mejora desaparece (0 en
    las dos variables).
  - **El archivo también tiene el defecto, pero no es lo que causa la mejora.** El 19,0 % de
    los censurados de aceites y el 28,2 % de los de fósforo total vienen sin "<", y parte de las
    filas ldni trae el LD completo (316 de 828 en aceites y 496 de 1.030 en fósforo total). Aun
    así, con un LD/2 consistente que conserva las filas ldni, las mejoras siguen (59 y 78
    estaciones). La causa es la deriva del LD en las filas ldni, no la mezcla de LD y LD/2.
  - Ese LD/2 que conserva las filas ldni es un cálculo aparte de la Tarea 10, no el escenario
    `ld2` del multiverso: `ld2` (como todos los escenarios salvo `oficial`) anula las filas
    ldni, y por eso da 0 mejoras en las dos variables, frente a 59 y 78 si se conservan.
- **Hg total: probable defecto del archivo oficial.** El LD es 1 µg/L en todos los años y no hay
  ninguna fila ldni. Aun así hay 34 mejoras solo con `oficial`, y siguen siendo 34 sin ldni.
  - El 23,6 % de los censurados de Hg total viene sin "<", con `valor_criterio` = 1
    (probablemente el LD completo). El resto viene como "<1" con 0,5.
  - La proporción de censurados sin "<" cambia con los años: 29–44 % en 2002–2006, 99 % en
    2007 y ≈ 0 % en 2008–2012. Si esas filas son "< LD", el archivo mezcla LD y LD/2 y eso
    fabrica la mejora. Podrían ser exactos redondeados, aunque un exacto igual al LD en el 99 %
    de los censurados de 2007 es poco plausible.
- **Hg disuelto: deriva del LD.** Hay 113 mejoras con `ld`, `ld2`, `ldraiz2` y `oficial`, y 0
  con `recensura` y `na`.
  - El LD mediano de los censurados pasa de 1 µg/L (2006–2011) a 0,5 (2013) y a 0,0005
    (2014–2017).
  - El 99,97 % de las mediciones está censurado.
  - Coincide con las 80 a 113 "mejoras" de la exploración previa.
- **Cd, Cr y Pb total: probable cambio de método.** Mejoran en 43, 72 y 66 estaciones con
  `recensura`, y en cifras parecidas con `ld2`.
  - En Pb total, entre 2005 y 2008 los valores son exactos con una mediana de alrededor de
    0,5–1 µg/L. En 2010–2011, entre el 98 y el 100 % viene como "<0,05", con el mismo
    laboratorio.
  - Parece un cambio de método, y ningún tratamiento del <LD puede separarlo.
  - Con LD común 0,05, `recensura` deja en NaN los censurados con un LD mayor que el común:
    el 11,9 % de las filas de Pb total (357 de 3.000) y el 8,5 % de las de Cr total (253 de
    2.972), casi todos con LD 5 a 50 y concentrados en los primeros años (Pb, 2002–2006; Cr,
    2002–2004, salvo una fila de 2014). Casi todos son también filas ldni (353 y 253), que
    `ld2` también anula; por eso `ld2` da las mismas mejoras que `recensura` en Cd, Cr y Pb.
  - Esa censura es informativa: quita los valores bajos de los años tempranos, sube la mediana
    de esos años y puede empujar hacia "mejora" también en la referencia. Parte de las 43, 72 y 66
    mejoras de `recensura` puede venir de ahí.
- **Correlación espuria que `recensura` no quita.** Cd total ~ Pb total da ρ = 0,87 con `ld2`,
  `oficial` y `recensura`, y 0,05 con solo detectados (`na`). Cr total ~ Pb total baja de 0,92
  a 0,46.
  - Con LD común 0,05, ambos metales quedan censurados juntos en el mismo valor.
  - La re-censura corrige la deriva del LD, pero no la censura compartida.

1. **Qué decisión habilita y quién la toma.**
   - El **MMA**, como publicador, decide cómo publica `valor_criterio`. El archivo trae
     censurados sin "<" en muchas variables: en la ventana SGS 2002–2017 son 4.940 de 61.592
     (8,0 %), y en toda la larga, 7,6 %. Pero el defecto **que fabrica una mejora** aparece solo
     en Hg total (34 estaciones); en aceites y grasas y fósforo total la mejora la causa la
     deriva del LD en las filas ldni, no el archivo.
   - **DIRECTEMAR**, que opera el POAL, decide si exige un LD y un método fijos por variable.
     La deriva del LD explica las mejoras de Hg disuelto, aceites y grasas, fósforo total y
     fosfato.
   - Quien informa el estado del mar con el POAL (el MMA, una **Seremi** o un consultor) decide
     qué tendencias y correlaciones puede afirmar.
2. **Qué haría distinto si sale A y qué si sale B.**
   - Si las conclusiones no cambiaran (A), `valor_criterio` se podría usar tal cual. Cambian
     (B), con dos causas documentadas (abajo). Con `ld2`, la deriva del LD explica 132 de las
     272 mejoras que agrega sobre `recensura` (Hg disuelto 113 + fosfato 19); el probable
     defecto del archivo (Hg total) da 0 con `ld2`. HAPs (77) y el exceso de amonio (+63) quedan sin
     causa atribuida. El exceso de Cd, Cr y Pb total con `oficial` (+37, +8 y +14) desaparece
     al quitar las filas de LD no informativo.
   - **Deriva del LD.** Explica 113 mejoras de Hg disuelto, 57 de aceites y grasas y 35 de
     fósforo total (estas dos, en las filas con LD no informativo), además de 19 de fosfato con
     `ld2`. Quien informa no las afirma. DIRECTEMAR fija el LD por variable. El MMA podría
     publicar una marca de LD no informativo.
   - **Probable defecto del archivo.** Las 34 mejoras de Hg total salen, probablemente, de
     mezclar LD y LD/2 en `valor_criterio`: los censurados sin "<" pasan del 29–44 % al 99 % y
     después a ≈ 0 %, y podrían ser exactos redondeados. En este caso sí corresponde que el MMA
     revise el archivo y documente qué significa un censurado sin "<".
   - Las 226 tendencias que `recensura` sostiene (amonio, y Cd, Cr y Pb total) tampoco se
     afirman sin revisar el cambio de método de 2009–2010. El multiverso solo dice que no
     dependen del tratamiento del <LD.
   - **Ranking por Cu y Pb.** El top 10 es igual con `ld`, `ld2`, `ldraiz2` y `recensura`, y
     cambia un poco con `oficial` (9 y 8 de 10) y bastante con `binario` (4 y 4). Quien
     priorice por esos metales puede usar el ranking por concentración, sabiendo que el archivo
     oficial mueve 1 o 2 bahías.
   - **Ranking por Zn.** Con un LD común no se puede definir el top 10 de Zn total.
   - **Correlaciones entre Cd, Cr y Pb.** No se interpretan como fuentes comunes: con solo
     detectados caen a entre 0,05 y 0,46.
3. **¿Se podía responder sin el algoritmo?** En parte, sí.
   - Contando se ve que hay censurados sin "<" y que el LD cambia con los años. Pero eso no dice
     qué conclusiones se mueven ni por qué causa.
   - El multiverso, con el diagnóstico sin ldni, atribuye cada tendencia falsa a su causa. Por
     ejemplo, en Hg total es probablemente el archivo, y en aceites y grasas es la deriva del
     LD. En el ranking de Cu y Pb, el top 10 no cambia con `ld`, `ld2` ni `ldraiz2`, y cambia
     el 26 % con `oficial`, el 40 % con `na` y el 75 % con `binario`: el resultado depende del
     tratamiento.
   - Se usan Mann-Kendall y Spearman porque son las herramientas estándar de quien analiza el
     POAL.
4. **¿Ya se sabía?**
   - Que sustituir los no detectados por LD/2 fabrica tendencias y correlaciones está
     documentado (Helsel 2006 y 2012, citados en `docs/spec-analisis.md`).
   - En este dataset, la exploración previa ya había visto las correlaciones de hasta 0,98 y las
     80 a 113 mejoras (`../exploracion_v2/research/03_descubrimiento_patrones.md`).
   - **Lo nuevo:**
     - `valor_criterio` mezcla LD y LD/2: el 8 % de los censurados de la ventana SGS
       2002–2017 (7,6 % en toda la larga) viene sin "<" y, probablemente, con el LD completo.
       En Hg total, esto probablemente fabrica 34 mejoras.
     - El usuario del archivo oficial ve como mejora la deriva del LD en las filas que el
       pipeline marca como LD no informativo: 57 estaciones en aceites y grasas y 35 en fósforo
       total.
     - Con un LD común, el top 10 de Zn total queda indeterminado.
     - Las correlaciones entre Cd, Cr y Pb sobreviven a la re-censura, pero no al análisis con
       solo detectados.
5. **Variables que faltaron y cómo podrían cambiar la conclusión.**
   - **El método analítico de cada informe.** Si en 2009–2010 cambió el método de Cd, Cr y Pb,
     sus mejoras serían artefactos y no quedaría ninguna tendencia de metales defendible.
   - **Las fichas de los censurados sin "<".** Permitirían confirmar si son "< LD"
     (probablemente el LD completo) o exactos redondeados. Si fueran exactos, parte de las 34
     mejoras de Hg total serían reales.
   - **Otros laboratorios y años** (ANAM, Fundación Chile y el período posterior a 2017): la
     ventana es solo SGS 2002–2017.
