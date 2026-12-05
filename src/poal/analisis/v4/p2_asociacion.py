"""P2: ¿empeora cuando llueve? (reglas de asociación sobre `vista_p2`).

Apriori (mlxtend) sobre transacciones booleanas; solo se conservan reglas cuyo consecuente es
`excede=si`. Principal: SGS 2002-2017 (`ventana_principal`); sensibilidad: 1993-2017 completo.

Umbrales (justificación):
- soporte >= 0,5 %: el consecuente es raro (~4 %); con menos de 0,5 % de las transacciones
  (unas 15 filas) una regla se apoya en muy pocos episodios. La grilla explora 0,25/0,5/1 %.
- confianza >= 2 x tasa base: la regla debe al menos duplicar la probabilidad de excedencia.
- lift >= 1,5. OJO: como lift = confianza / tasa base, "confianza >= 2 x base" equivale a
  lift >= 2 y hace redundante el umbral 1,5; se reporta la grilla con y sin la condición de
  confianza para que se vea el efecto.
- Largo máximo de la regla: 3 ítems en el antecedente (más legibles y con soporte suficiente).

Filtro anti-azar: 1000 permutaciones de `excede=si` entre filas (conserva su cantidad); se
recalcula el lift de cada regla candidata; p = (1 + #perm con lift >= observado) / (1 + 1000);
corrección de Benjamini-Hochberg sobre las reglas candidatas del análisis principal.
Se quedan las reglas con q < 0,05.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori

from poal.analisis.config import SEMILLA
from poal.rutas import RESULTADOS

CONSECUENTE = "excede=si"
SOPORTE_MIN = 0.005
LIFT_MIN = 1.5
FACTOR_CONFIANZA = 2.0
MAX_ANTECEDENTE = 3
SOPORTES_GRILLA = (0.0025, 0.005, 0.01)
LIFTS_GRILLA = (1.25, 1.5, 2.0)
N_PERMUTACIONES = 1000
ALFA = 0.05
PERIODO_A, PERIODO_B = (2002, 2009), (2010, 2017)
DIRECTORIO = RESULTADOS / "v4" / "p2"
RUTA_DESCOMPOSICION = RESULTADOS / "v3" / "rq1" / "descomposicion.parquet"


def tasa_base(items: pd.DataFrame) -> float:
    return float(items[CONSECUENTE].mean())


def reglas_apriori(items: pd.DataFrame, soporte_min: float = SOPORTE_MIN) -> pd.DataFrame:
    """Todas las reglas `antecedente -> excede=si` con soporte >= `soporte_min` (sin filtrar
    por confianza ni lift). Columnas: antecedente (tupla ordenada), n_antecedente, n_regla,
    soporte, confianza, lift, p_excede_si_antecedente, p_excede_si_no_antecedente, tasa_base."""
    n = len(items)
    columnas = ["antecedente", "n_antecedente", "n_regla", "soporte", "confianza", "lift",
                "p_excede_ant", "p_excede_no_ant", "tasa_base"]
    if n == 0 or CONSECUENTE not in items or not items[CONSECUENTE].any():
        return pd.DataFrame(columns=columnas)
    base = tasa_base(items)
    y = items[CONSECUENTE].to_numpy()
    k_tot = int(y.sum())
    fi = apriori(items, min_support=soporte_min, use_colnames=True, max_len=MAX_ANTECEDENTE + 1)
    filas = []
    for conj, sop in zip(fi["itemsets"], fi["support"]):
        if CONSECUENTE not in conj or len(conj) < 2:
            continue
        ant = tuple(sorted(conj - {CONSECUENTE}))
        m = items[list(ant)].all(axis=1).to_numpy()
        n_ant = int(m.sum())
        n_reg = int((m & y).sum())
        conf = n_reg / n_ant
        fuera = n - n_ant
        filas.append(dict(antecedente=ant, n_antecedente=n_ant, n_regla=n_reg, soporte=sop,
                          confianza=conf, lift=conf / base, p_excede_ant=conf,
                          p_excede_no_ant=(k_tot - n_reg) / fuera if fuera else np.nan,
                          tasa_base=base))
    return pd.DataFrame(filas, columns=columnas)


def filtrar_reglas(reglas: pd.DataFrame, soporte_min: float = SOPORTE_MIN,
                   lift_min: float = LIFT_MIN, factor_confianza: float | None = FACTOR_CONFIANZA
                   ) -> pd.DataFrame:
    """Aplica soporte, lift y (si `factor_confianza` no es None) confianza >= factor x base."""
    if reglas.empty:
        return reglas
    m = (reglas["soporte"] >= soporte_min - 1e-12) & (reglas["lift"] >= lift_min - 1e-12)
    if factor_confianza is not None:
        m &= reglas["confianza"] >= factor_confianza * reglas["tasa_base"] - 1e-12
    return reglas[m].reset_index(drop=True)


def grilla_umbrales(items: pd.DataFrame) -> pd.DataFrame:
    """Número de reglas por soporte x lift, con y sin la condición de confianza >= 2 x base."""
    todas = reglas_apriori(items, min(SOPORTES_GRILLA))
    filas = []
    for s in SOPORTES_GRILLA:
        for lf in LIFTS_GRILLA:
            filas.append(dict(
                soporte_min=s, lift_min=lf,
                n_reglas_sin_condicion_confianza=len(filtrar_reglas(todas, s, lf, None)),
                n_reglas_con_confianza_2x_base=len(filtrar_reglas(todas, s, lf, FACTOR_CONFIANZA))))
    return pd.DataFrame(filas)


def _bh(p: np.ndarray) -> np.ndarray:
    """Valores q de Benjamini-Hochberg."""
    p = np.asarray(p, float)
    m = len(p)
    if m == 0:
        return p
    orden = np.argsort(p)
    q = p[orden] * m / np.arange(1, m + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(m)
    out[orden] = np.minimum(q, 1.0)
    return out


def pvalores_permutacion(items: pd.DataFrame, reglas: pd.DataFrame,
                         n_perm: int = N_PERMUTACIONES, semilla: int = SEMILLA) -> pd.DataFrame:
    """Agrega `p_perm` y `q_bh` a `reglas`. Se permuta `excede=si` entre filas; el lift de la
    regla es monótono en el número de excedencias dentro del antecedente (n_antecedente y la
    tasa base no cambian), así que se compara ese conteo."""
    r = reglas.copy()
    if r.empty:
        r["p_perm"], r["q_bh"] = pd.Series(dtype=float), pd.Series(dtype=float)
        return r
    y = items[CONSECUENTE].to_numpy()
    A = np.column_stack([items[list(a)].all(axis=1).to_numpy() for a in r["antecedente"]])
    A = A.astype(np.float32)
    obs = r["n_regla"].to_numpy()
    rng = np.random.default_rng(semilla)
    mayor = np.zeros(len(r), dtype=int)
    for _ in range(n_perm):
        c = rng.permutation(y).astype(np.float32) @ A
        mayor += (np.rint(c) >= obs)
    r["p_perm"] = (1 + mayor) / (1 + n_perm)
    r["q_bh"] = _bh(r["p_perm"].to_numpy())
    return r


def estabilidad(items: pd.DataFrame, anio: pd.Series, reglas: pd.DataFrame) -> pd.DataFrame:
    """Para cada regla, sus métricas en 2002-09 y 2010-17 por separado y si 'aparece'
    (soporte >= 0,5 %, lift >= 1,5 y confianza >= 2 x base de ese período)."""
    filas = []
    for a in reglas["antecedente"]:
        fila = dict(antecedente=a)
        for nombre, (lo, hi) in (("a", PERIODO_A), ("b", PERIODO_B)):
            sub = items[anio.reindex(items.index).between(lo, hi)]
            ant = sub[list(a)].all(axis=1)
            n_ant = int(ant.sum())
            n_reg = int((ant & sub[CONSECUENTE]).sum())
            base = tasa_base(sub) if len(sub) else np.nan
            conf = n_reg / n_ant if n_ant else np.nan
            fila[f"n_antecedente_{nombre}"] = n_ant
            fila[f"n_regla_{nombre}"] = n_reg
            fila[f"confianza_{nombre}"] = conf
            fila[f"lift_{nombre}"] = conf / base if n_ant else np.nan
            fila[f"aparece_{nombre}"] = bool(
                n_ant and n_reg / len(sub) >= SOPORTE_MIN and conf / base >= LIFT_MIN
                and conf >= FACTOR_CONFIANZA * base)
        fila["estable"] = fila["aparece_a"] and fila["aparece_b"]
        filas.append(fila)
    return pd.DataFrame(filas, columns=["antecedente", "n_antecedente_a", "n_regla_a",
                                        "confianza_a", "lift_a", "aparece_a", "n_antecedente_b",
                                        "n_regla_b", "confianza_b", "lift_b", "aparece_b",
                                        "estable"])


def lluvia_por_estrato(items: pd.DataFrame, min_n: int = 30) -> pd.DataFrame:
    """Riesgo absoluto de excedencia con lluvia fuerte (> 10 mm en 3 días) vs. sin lluvia
    fuerte (seco o leve), en el total y dentro de cada macrozona, tipo de sitio y estación
    del año. Exploratorio: p de Fisher bilateral con q de Benjamini-Hochberg entre estratos.
    Solo se informan estratos con >= `min_n` filas con lluvia fuerte y >= `min_n` sin ella."""
    from scipy.stats import fisher_exact
    y = items[CONSECUENTE]
    fuerte = items["lluvia=fuerte"]
    estratos = [("total", "todos", pd.Series(True, index=items.index))]
    for c in items.columns:
        if c.split("=")[0] in ("macrozona", "tipo_sitio", "estacion_anio"):
            estratos.append((c.split("=")[0], c.split("=", 1)[1], items[c]))
    filas = []
    for tipo, nombre, m in estratos:
        a, b = m & fuerte, m & ~fuerte
        if a.sum() < min_n or b.sum() < min_n:
            continue
        ka, kb = int(y[a].sum()), int(y[b].sum())
        _, p = fisher_exact([[ka, int(a.sum()) - ka], [kb, int(b.sum()) - kb]])
        filas.append(dict(tipo=tipo, estrato=nombre, n_fuerte=int(a.sum()), k_fuerte=ka,
                          riesgo_fuerte_pct=100 * ka / a.sum(), n_no_fuerte=int(b.sum()),
                          k_no_fuerte=kb, riesgo_no_fuerte_pct=100 * kb / b.sum(),
                          diferencia_pp=100 * (ka / a.sum() - kb / b.sum()), p_fisher=p))
    t = pd.DataFrame(filas)
    if len(t):
        t["q_bh"] = _bh(t["p_fisher"].to_numpy())
    return t


def heterogeneidad(items: pd.DataFrame) -> pd.DataFrame:
    """Prueba de razón de verosimilitud de la interacción lluvia fuerte x factor (regresión
    logística): ¿el efecto de la lluvia difiere entre niveles de macrozona, tipo de sitio o
    estación? Se excluyen los niveles sin excedencias con lluvia fuerte o sin ellas (separación perfecta)."""
    import warnings

    import statsmodels.api as sm
    from scipy.stats import chi2
    y = items[CONSECUENTE].astype(float)
    f = items["lluvia=fuerte"].astype(float)
    filas = []
    for fac in ("estacion_anio", "macrozona", "tipo_sitio"):
        cols = [c for c in items.columns if c.startswith(fac + "=")]
        cols = [c for c in cols if (items[c] & items[CONSECUENTE] & items["lluvia=fuerte"]).any()
                and (items[c] & items[CONSECUENTE] & ~items["lluvia=fuerte"]).any()]
        D = items[cols].astype(float)
        mask = items[cols].any(axis=1)
        X0 = sm.add_constant(pd.concat([f, D.iloc[:, 1:]], axis=1))[mask]
        X1 = pd.concat([X0, D.iloc[:, 1:].mul(f, axis=0).add_suffix(":lluvia")[mask]], axis=1)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                l0 = sm.Logit(y[mask], X0).fit(disp=0, maxiter=200).llf
                l1 = sm.Logit(y[mask], X1).fit(disp=0, maxiter=200).llf
            gl = X1.shape[1] - X0.shape[1]
            est, pv = 2 * (l1 - l0), chi2.sf(2 * (l1 - l0), gl)
        except Exception:  # separación u otra falla numérica
            gl, est, pv = np.nan, np.nan, np.nan
        filas.append(dict(factor=fac, gl=gl, chi2=est, p_interaccion=pv))
    return pd.DataFrame(filas)


def analizar(items: pd.DataFrame, anio: pd.Series, n_perm: int = N_PERMUTACIONES,
             semilla: int = SEMILLA) -> dict:
    """Pipeline completo sobre un conjunto de transacciones: candidatas, permutación, BH,
    sobrevivientes (q < 0,05) y su estabilidad."""
    cand = filtrar_reglas(reglas_apriori(items))
    cand = pvalores_permutacion(items, cand, n_perm, semilla)
    cand["sobrevive"] = cand["q_bh"] < ALFA if len(cand) else pd.Series(dtype=bool)
    sob = cand[cand["sobrevive"]].reset_index(drop=True) if len(cand) else cand
    est = estabilidad(items, anio, sob) if len(sob) else estabilidad(items, anio, cand.iloc[0:0])
    return dict(candidatas=cand, sobrevivientes=sob, estabilidad=est,
                grilla=grilla_umbrales(items), estratos=lluvia_por_estrato(items),
                estratos_todos=lluvia_por_estrato(items, min_n=1),
                heterogeneidad=heterogeneidad(items), n_filas=len(items), tasa_base=tasa_base(items))


def _txt(a) -> str:
    return " y ".join(a)


def _aplanar(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    if "antecedente" in d:
        d["antecedente"] = d["antecedente"].map(lambda a: " & ".join(a))
    return d


def ejecutar_p2(directorio: Path = DIRECTORIO, n_perm: int = N_PERMUTACIONES) -> dict:
    from poal.analisis.v3.lluvia import cargar_cr2
    from poal.analisis.v4.vistas import cargar_larga_v4, vista_p1, vista_p2
    larga = cargar_larga_v4()
    pr, estaciones = cargar_cr2()
    p1 = vista_p1(larga, pr, estaciones)
    p1c = p1[p1["lluvia_3d_mm"].notna()]
    principal = vista_p2(p1c[p1c["ventana_principal"]])
    sens = vista_p2(p1c)
    res = {"principal": analizar(principal, p1["anio"], n_perm),
           "sensibilidad": analizar(sens, p1["anio"], n_perm)}
    descomp = pd.read_parquet(RUTA_DESCOMPOSICION)
    directorio.mkdir(parents=True, exist_ok=True)
    for k, r in res.items():
        _aplanar(r["candidatas"]).to_parquet(directorio / f"reglas_candidatas_{k}.parquet",
                                             index=False)
        _aplanar(r["sobrevivientes"]).to_parquet(directorio / f"reglas_{k}.parquet", index=False)
        _aplanar(r["estabilidad"]).to_parquet(directorio / f"estabilidad_{k}.parquet",
                                              index=False)
        r["grilla"].to_parquet(directorio / f"grilla_umbrales_{k}.parquet", index=False)
        r["estratos_todos"].to_parquet(directorio / f"lluvia_por_estrato_todos_{k}.parquet",
                                       index=False)
        r["heterogeneidad"].to_parquet(directorio / f"heterogeneidad_{k}.parquet", index=False)
        r["estratos"].to_parquet(directorio / f"lluvia_por_estrato_{k}.parquet", index=False)
    descomp.to_parquet(directorio / "confirmacion_v3.parquet", index=False)
    res["descomposicion"] = descomp
    from poal.analisis.v4.p2_textos import texto_hallazgo, texto_relevancia
    (directorio / "hallazgo.md").write_text(texto_hallazgo(res), encoding="utf-8")
    (directorio / "relevancia.md").write_text(texto_relevancia(res), encoding="utf-8")
    return res
