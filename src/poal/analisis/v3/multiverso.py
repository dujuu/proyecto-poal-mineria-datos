"""RQ2: multiverso del tratamiento del <LD sobre la vista larga (spec-analisis-v3 §3).

Ventana común: agua de mar, laboratorio SGS, 2002–2017, sin filas `excluida`. Las
correlaciones usan el panel 2007–2011 de esa ventana. Se compara cada escenario de
`ESCENARIOS_V3` contra `recensura` (el único que no depende de que el LD cambie).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import false_discovery_control, kendalltau, spearmanr

from poal.analisis.config import SEMILLA
from poal.analisis.datos import cargar_larga
from poal.analisis.escenarios import valor_escenario
from poal.analisis.v3.excedencias import COLUMNAS_LARGA_V3, tabla_excedencias
from poal.lectura import leer_original
from poal.rutas import CRUDO, LARGA

ESCENARIOS_V3 = ("oficial", "ld", "ld2", "ldraiz2", "na", "binario", "recensura")
REFERENCIA_V3 = "recensura"
ANALISIS = ("tendencias", "correlaciones", "ranking")
MATRIZ = "Agua de Mar"
LABORATORIO = "SGS"
VENTANA = (2002, 2017)
PANEL = (2007, 2011)
ALFA_FDR = 0.05
MIN_ANIOS = 8
RHO_MIN = 0.3
MIN_PARES = 20
TOP = 10
MIN_PCT_CENSURA = 0.05
MIN_N_VARIABLE = 500
RANKING = ("cobre_total", "zinc_total", "plomo_total")
NOTA_RQ1 = "invariante por construcción (no evaluado)"
DIAGNOSTICO_OFICIAL = "oficial_sin_ldni"
COLUMNAS_LARGA_RQ2 = [*COLUMNAS_LARGA_V3, "id_fila", "ld_no_informativo"]


def cargar_larga_rq2(ruta: Path = LARGA) -> pd.DataFrame:
    larga = cargar_larga(ruta, columnas=COLUMNAS_LARGA_RQ2)[COLUMNAS_LARGA_RQ2]
    larga["fecha"] = pd.to_datetime(larga["fecha"])
    return larga


def ventana(larga: pd.DataFrame) -> pd.DataFrame:
    """Agua de mar, SGS, 2002–2017, sin filas excluidas."""
    m = ((larga["matriz"] == MATRIZ) & (larga["laboratorio_norm"] == LABORATORIO)
         & larga["anio"].between(*VENTANA) & ~larga["excluida"].astype(bool))
    return larga.loc[m]


def _a_float(texto: pd.Series) -> pd.Series:
    limpio = texto.astype(str).str.strip().str.lstrip("<>").str.replace(",", ".", regex=False)
    return pd.to_numeric(limpio, errors="coerce")


def valor_oficial(larga: pd.DataFrame, crudo: pd.DataFrame | None = None) -> pd.Series:
    """`valor_criterio` del CSV del MMA, unido por `id_fila` y llevado a la unidad de la larga.

    `id_fila` es el número de fila del CSV original (`leer_original`) y el pipeline lo
    conserva: cada fila de la larga es una fila del crudo (E4 deja la de menor `id_fila` de
    cada grupo fusionado y anota las absorbidas en `ids_fusionados`), así que la unión es
    1 a 1. En las filas fusionadas se usa el `valor_criterio` de la fila que sobrevive.
    Como el pipeline corrige unidades y formas (p. ej. mg/L a µg/L), se multiplica por
    `factor = magnitud / valor_lab`, con magnitud = `ld` si la fila es 'izq' y `valor` si no
    (1 si no se puede calcular). Así un exacto vale lo mismo que en la larga (en las réplicas
    fusionadas, la mediana) y un censurado vale el LD/2 redondeado del MMA en la unidad de la
    larga. Las filas que el pipeline anuló (exacto sin `valor`) quedan en NaN.
    `attrs`: `no_convertidos` (valor_criterio no numérico) y `con_factor_unidad`.
    """
    crudo = leer_original(CRUDO) if crudo is None else crudo
    if not crudo["id_fila"].is_unique or not larga["id_fila"].is_unique:
        raise ValueError("id_fila no es único: la unión con el crudo no sería 1 a 1")
    c = crudo.set_index("id_fila")
    faltan = ~larga["id_fila"].isin(c.index)
    if faltan.any():
        raise ValueError(f"id_fila sin fila en el crudo: {larga.loc[faltan, 'id_fila'].tolist()[:10]}")
    ids = larga["id_fila"].to_numpy()
    vc = _a_float(c.loc[ids, "valor_criterio"]).to_numpy()
    vl = _a_float(c.loc[ids, "valor_lab"]).to_numpy()
    izq = (larga["censura"] == "izq").to_numpy()
    magnitud = np.where(izq, larga["ld"].to_numpy(float), larga["valor"].to_numpy(float))
    with np.errstate(divide="ignore", invalid="ignore"):
        factor = magnitud / vl
    factor = np.where(np.isfinite(factor) & (factor > 0), factor, 1.0)
    factor = np.where(np.isclose(factor, 1.0), 1.0, factor)
    anulada = ((larga["censura"] == "ninguna") & larga["valor"].isna()).to_numpy()
    out = pd.Series(np.where(anulada, np.nan, vc * factor), index=larga.index, dtype=float)
    out.attrs = {"no_convertidos": int(np.isnan(vc).sum()),
                 "con_factor_unidad": int((factor != 1.0).sum())}
    return out


def aplicar_escenario_larga(larga: pd.DataFrame, escenario: str,
                            oficial: pd.Series | None = None,
                            crudo: pd.DataFrame | None = None) -> pd.DataFrame:
    """Copia de la larga con `valor_esc` (valor del escenario) y `escenario`.

    Usa `escenarios.valor_escenario` por variable: `binario` es detectado (1) / no (0) en
    todas las variables y `recensura` usa el p95 de los LD censurados de cada variable en
    la larga recibida, sin las filas `ld_no_informativo` (Ruling R14). `oficial` toma `valor_oficial` (o la Series `oficial` dada) y no aplica
    `ld_no_informativo`, porque representa al usuario del dato abierto.
    """
    if escenario not in ESCENARIOS_V3:
        raise ValueError(f"escenario desconocido: {escenario!r}; válidos: {list(ESCENARIOS_V3)}")
    out = larga.copy()
    if escenario == "oficial":
        out["valor_esc"] = valor_oficial(larga, crudo) if oficial is None else oficial
    else:
        out["valor_esc"] = np.nan
        ldni = out["ld_no_informativo"] if "ld_no_informativo" in out else None
        for _, g in out.groupby("variable", sort=False):
            out.loc[g.index, "valor_esc"] = valor_escenario(
                g["valor"], g["ld"], g["censura"], escenario, binaria=True,
                ldni=None if ldni is None else ldni.loc[g.index]).to_numpy()
    out["escenario"] = escenario
    return out


def _agregador(larga_esc: pd.DataFrame) -> str:
    """Mediana, salvo en binario, donde se resume con la fracción detectada (media)."""
    return "mean" if (larga_esc["escenario"] == "binario").all() else "median"


def variables_censuradas(larga: pd.DataFrame, min_pct: float = MIN_PCT_CENSURA,
                         min_n: int = MIN_N_VARIABLE, min_anios: int = MIN_ANIOS) -> list[str]:
    """Regla: fracción 'izq' >= min_pct, >= min_n mediciones, >= min_anios años distintos y
    ninguna censura 'der' (esa cota no la trata ningún escenario del <LD). Orden alfabético."""
    g = larga.groupby("variable")
    t = pd.DataFrame({"pct": g["censura"].agg(lambda c: (c == "izq").mean()),
                      "der": g["censura"].agg(lambda c: (c == "der").any()),
                      "n": g.size(), "anios": g["anio"].nunique()})
    ok = (t["pct"] >= min_pct) & (t["n"] >= min_n) & (t["anios"] >= min_anios) & ~t["der"]
    return sorted(t.index[ok])


def tendencias(larga_esc: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    """Mann-Kendall (tau de Kendall contra el año) sobre la mediana anual por estación.

    Entran las estaciones con >= 8 años con dato. BH-FDR por variable. `signo` = -1 (mejora,
    tau < 0 y q < 0,05), +1 (empeora) o 0. Una serie constante da p NaN y signo 0.
    """
    d = larga_esc[larga_esc["variable"].isin(variables) & larga_esc["valor_esc"].notna()]
    anual = (d.groupby(["variable", "id_estacion", "anio"])["valor_esc"]
             .agg(_agregador(larga_esc)).reset_index())
    filas = []
    for (var, est), g in anual.groupby(["variable", "id_estacion"], sort=True):
        if len(g) < MIN_ANIOS:
            continue
        tau, p = np.nan, np.nan
        if g["valor_esc"].nunique() > 1:
            tau, p = kendalltau(g["anio"], g["valor_esc"])
        filas.append(dict(variable=var, id_estacion=est, tau=tau, p=p))
    t = pd.DataFrame(filas, columns=["variable", "id_estacion", "tau", "p"])
    t["q"] = np.nan
    for _, g in t.groupby("variable"):
        validos = g["p"].notna()
        if validos.any():
            t.loc[g.index[validos], "q"] = false_discovery_control(g.loc[validos, "p"])
    sig = t["q"] < ALFA_FDR
    t["signo"] = np.where(sig, np.sign(t["tau"]), 0).astype(int)
    return t[["variable", "id_estacion", "tau", "p", "q", "signo"]]


def correlaciones(larga_esc: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    """Spearman por pares en el panel 2007–2011 (pivot id_estacion + fecha, mediana entre
    profundidades). Pares con < 20 observaciones completas o constantes: rho NaN."""
    d = larga_esc[larga_esc["anio"].between(*PANEL) & larga_esc["variable"].isin(variables)]
    ancha = d.pivot_table(index=["id_estacion", "fecha"], columns="variable",
                          values="valor_esc", aggfunc="median")
    vs = [v for v in sorted(variables) if v in ancha.columns]
    filas = []
    for i, a in enumerate(vs):
        for b in vs[i + 1:]:
            par = ancha[[a, b]].dropna()
            rho = np.nan
            if len(par) >= MIN_PARES and par[a].nunique() > 1 and par[b].nunique() > 1:
                rho = spearmanr(par[a], par[b]).statistic
            filas.append(dict(a=a, b=b, rho=rho, n=len(par)))
    return pd.DataFrame(filas, columns=["a", "b", "rho", "n"])


def ranking_bahias(larga_esc: pd.DataFrame, variables: list[str], top: int = TOP) -> dict[str, list[str]]:
    """Top de bahías (`cuerpo_agua`) por mediana (fracción detectada en binario), de mayor a
    menor. Las bahías empatadas con la del puesto `top` también entran."""
    out = {}
    for v in variables:
        d = larga_esc[(larga_esc["variable"] == v) & larga_esc["valor_esc"].notna()]
        if d.empty:
            continue
        m = d.groupby("cuerpo_agua")["valor_esc"].agg(_agregador(larga_esc))
        m = m.reset_index().sort_values(["valor_esc", "cuerpo_agua"], ascending=[False, True])
        corte = m["valor_esc"].iloc[min(top, len(m)) - 1]
        out[v] = m.loc[m["valor_esc"] >= corte, "cuerpo_agua"].tolist()
    return out


def ranking_indeterminadas(ranking: dict[str, list[str]], top: int = TOP) -> list[str]:
    """Variables cuyo top tiene más de 2·top bahías por empates en el corte: indeterminadas."""
    return sorted(v for v, bahias in ranking.items() if len(bahias) > 2 * top)


def _conclusiones(obj, tipo: str) -> set:
    if tipo == "tendencias":
        s = obj[obj["signo"] != 0]
        return set(zip(s["variable"], s["id_estacion"], s["signo"]))
    if tipo == "correlaciones":
        s = obj[obj["rho"].abs() >= RHO_MIN]
        return set(zip(s["a"], s["b"], np.sign(s["rho"])))
    if tipo == "ranking":
        return {(v, b) for v, bahias in obj.items() for b in bahias}
    raise ValueError(f"tipo desconocido: {tipo!r}; válidos: {list(ANALISIS)}")


def pct_cambia(ref, otro, tipo: str) -> float:
    """% de conclusiones que cambian entre la referencia y otro escenario.

    Conclusión: (variable, estación, signo) significativa en tendencias; (a, b, signo) con
    |rho| >= 0,3 en correlaciones; (variable, bahía) en el top del ranking. Con R y O los
    conjuntos de ambos escenarios: pct = 100 · |R Δ O| / |R ∪ O| (= 100 · (1 − Jaccard)),
    0 si la unión es vacía. Un cambio de signo cuenta como dos conclusiones distintas.
    En ranking, una variable indeterminada (`ranking_indeterminadas`) en cualquiera de los
    dos escenarios sale de ambos lados.
    """
    if tipo == "ranking":
        fuera = set(ranking_indeterminadas(ref)) | set(ranking_indeterminadas(otro))
        ref = {v: b for v, b in ref.items() if v not in fuera}
        otro = {v: b for v, b in otro.items() if v not in fuera}
    r, o = _conclusiones(ref, tipo), _conclusiones(otro, tipo)
    union = r | o
    return 100.0 * len(r ^ o) / len(union) if union else 0.0


def _n_union(ref, otro, tipo: str) -> int:
    if tipo == "ranking":
        fuera = set(ranking_indeterminadas(ref)) | set(ranking_indeterminadas(otro))
        ref = {v: b for v, b in ref.items() if v not in fuera}
        otro = {v: b for v, b in otro.items() if v not in fuera}
    return len(_conclusiones(ref, tipo) | _conclusiones(otro, tipo))


def _nota(ref, otro, tipo: str, esc: str) -> str:
    if tipo != "ranking":
        return ""
    partes = [f"{v} indeterminada en {e}" for e, rk in ((REFERENCIA_V3, ref), (esc, otro))
              for v in ranking_indeterminadas(rk)]
    return "; ".join(partes)


def ejecutar_multiverso(larga: pd.DataFrame, semilla: int = SEMILLA,
                        crudo: pd.DataFrame | None = None,
                        min_n: int = MIN_N_VARIABLE) -> dict[str, pd.DataFrame]:
    """Corre los tres análisis en cada escenario y los compara con `recensura`.

    Todo es determinista; `semilla` queda por contrato. `resumen` tiene una fila por
    (análisis, escenario distinto de la referencia) más `rq1_exc`: el conjunto de
    fechas-estación con `exc` de `tabla_excedencias` sobre `larga` completa. RQ1 clasifica
    con `valor`, `ld` y `censura` contra el umbral y no usa valores imputados, así que es
    el mismo en todos los escenarios: `pct_cambia` = 0 por construcción, sin evaluarlo, y
    `n_conclusiones` = nº de excedencias; la columna `nota` lo dice. En ranking, `nota`
    registra las variables indeterminadas por empates. `ejemplos` cuenta, por escenario y
    variable, las estaciones con mejora y empeora significativa; agrega el diagnóstico
    `oficial_sin_ldni` (oficial con las filas `ld_no_informativo` en NaN), que no es un
    escenario del multiverso: separa el efecto del archivo del efecto del LD no informativo.
    """
    base = ventana(larga)
    variables = variables_censuradas(base, min_n=min_n)
    presentes = set(base["variable"])
    ranking_vars = [v for v in RANKING if v in presentes]
    oficial = valor_oficial(base, crudo)
    res = {}
    for esc in ESCENARIOS_V3:
        le = aplicar_escenario_larga(base, esc, oficial=oficial)
        res[esc] = {"tendencias": tendencias(le, variables),
                    "correlaciones": correlaciones(le, variables),
                    "ranking": ranking_bahias(le, ranking_vars)}
    ldni = base["ld_no_informativo"].fillna(False).astype(bool) \
        if "ld_no_informativo" in base else pd.Series(False, index=base.index)
    diag = aplicar_escenario_larga(base, "oficial", oficial=oficial.mask(ldni))
    tend_diag = tendencias(diag, variables)
    ref = res[REFERENCIA_V3]
    n_exc = int(tabla_excedencias(larga)["exc"].sum())
    filas = []
    for esc in ESCENARIOS_V3:
        if esc == REFERENCIA_V3:
            continue
        for an in ANALISIS:
            filas.append(dict(analisis=an, escenario=esc,
                              pct_cambia=pct_cambia(ref[an], res[esc][an], an),
                              n_conclusiones=_n_union(ref[an], res[esc][an], an),
                              nota=_nota(ref[an], res[esc][an], an, esc)))
        filas.append(dict(analisis="rq1_exc", escenario=esc, pct_cambia=0.0,
                          n_conclusiones=n_exc, nota=NOTA_RQ1))
    ejemplos = []
    tends = {e: res[e]["tendencias"] for e in ESCENARIOS_V3} | {DIAGNOSTICO_OFICIAL: tend_diag}
    for esc, t in tends.items():
        for v in variables:
            s = t.loc[t["variable"] == v, "signo"]
            ejemplos.append(dict(analisis="tendencias", escenario=esc, variable=v,
                                 n_mejora=int((s == -1).sum()), n_empeora=int((s == 1).sum())))
    resumen = pd.DataFrame(filas, columns=["analisis", "escenario", "pct_cambia",
                                           "n_conclusiones", "nota"])
    resumen.attrs = {"variables": variables, "ranking": ranking_vars,
                     "ranking_indeterminadas": {e: ranking_indeterminadas(res[e]["ranking"])
                                                for e in ESCENARIOS_V3},
                     "oficial": dict(oficial.attrs)}
    return {"resumen": resumen,
            "ejemplos": pd.DataFrame(ejemplos, columns=["analisis", "escenario", "variable",
                                                        "n_mejora", "n_empeora"])}
