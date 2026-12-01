"""RQ1: prioridad de estaciones con contaminación fecal crónica, por conteo (spec-revision §2)."""
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import binom
from statsmodels.stats.contingency_tables import StratifiedTable
from statsmodels.stats.proportion import proportion_confint

from poal.analisis.v3.lluvia import UMBRAL_LLUVIA_MM

MIN_SECO = 10
UMBRAL_CRONICA = 0.05
MARGEN_LIMITE = 0.01
CORTE_RECIENTE = 2012
INTERVENCION = "Fiscalizar descargas y revisar colector/emisario"
VOLVER_SIN_EXC = f"Volver a medir antes de fiscalizar (sin excedencias desde {CORTE_RECIENTE})"
VOLVER_SIN_DATOS = f"Volver a medir antes de fiscalizar (sin datos desde {CORTE_RECIENTE})"
LIMITE = "Límite: confirmar con nuevas mediciones antes de fiscalizar"
RESPONSABLE = "SISS / sanitaria"
RECOMENDACION_POAL = "Reincorporar coliformes fecales al POAL en esta estación"
COLUMNAS_CONTEO = [
    "id_estacion", "cuerpo_agua", "macrozona", "latitud", "longitud", "n_seco", "k_seco",
    "tasa_seco", "ic_lo", "ic_hi", "n_lluvia", "k_lluvia", "tasa_lluvia", "anios",
    "anios_con_exc", "ultimo_anio", "n_recientes", "k_recientes", "cronica",
]
MODELOS = {
    "crudo": ("exc ~ llovio", "todas"),
    "+laboratorio": ("exc ~ llovio + C(laboratorio_norm)", "todas"),
    "crudo_misma_muestra": ("exc ~ llovio", "varia_exc"),
    "+estacion": ("exc ~ llovio + C(id_estacion)", "varia_exc"),
    "+laboratorio+estacion": ("exc ~ llovio + C(laboratorio_norm) + C(id_estacion)",
                              "varia_exc"),
}


def _con_exc(t: pd.DataFrame, umbral_lluvia: float) -> pd.DataFrame:
    d = t[t["exc"].notna()].copy()
    d["exc"] = d["exc"].astype(bool)
    d["llovio"] = (d["pr3"] >= umbral_lluvia).where(d["pr3"].notna())
    return d


def _wilson(k: pd.Series, n: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    vacia = n.to_numpy() == 0
    lo, hi = proportion_confint(k.to_numpy(), np.where(vacia, 1, n.to_numpy()), alpha=0.05,
                                method="wilson")
    return np.where(vacia, np.nan, lo), np.where(vacia, np.nan, hi)


def conteo_estaciones(t: pd.DataFrame, min_seco: int = MIN_SECO,
                      umbral_cronica: float = UMBRAL_CRONICA,
                      umbral_lluvia: float = UMBRAL_LLUVIA_MM) -> pd.DataFrame:
    """Excedencias por estación en seco (`pr3` < umbral) y con lluvia, con IC de Wilson en seco.

    `cronica = (n_seco >= min_seco) & (ic_lo > umbral_cronica)`; orden por `ic_lo` descendente.
    Las fechas sin `pr3` no cuentan en seco ni con lluvia, pero sí en la persistencia:
    `anios`, `anios_con_exc` y `ultimo_anio` (último año **con excedencia**, NaN si no hubo)
    usan todas las fechas de la estación con `exc` conocido, igual que `n_recientes` y
    `k_recientes` (fechas y excedencias con `anio` >= CORTE_RECIENTE, en seco o no).
    `attrs["n_sin_lluvia"]` cuenta las fechas sin `pr3`.
    """
    d = _con_exc(t, umbral_lluvia)
    seco = d["llovio"].eq(False)
    lluvia = d["llovio"].eq(True)
    d = d.assign(_seco=seco, _k_seco=seco & d["exc"], _lluvia=lluvia,
                 _k_lluvia=lluvia & d["exc"], _anio_exc=d["anio"].where(d["exc"]),
                 _reciente=d["anio"] >= CORTE_RECIENTE,
                 _k_reciente=(d["anio"] >= CORTE_RECIENTE) & d["exc"])
    g = d.groupby("id_estacion")
    salida = g.agg(cuerpo_agua=("cuerpo_agua", "first"), macrozona=("macrozona", "first"),
                   latitud=("latitud", "first"), longitud=("longitud", "first"),
                   n_seco=("_seco", "sum"), k_seco=("_k_seco", "sum"),
                   n_lluvia=("_lluvia", "sum"), k_lluvia=("_k_lluvia", "sum"),
                   anios=("anio", "nunique"), anios_con_exc=("_anio_exc", "nunique"),
                   ultimo_anio=("_anio_exc", "max"), n_recientes=("_reciente", "sum"),
                   k_recientes=("_k_reciente", "sum"))
    for c in ("n_seco", "k_seco", "n_lluvia", "k_lluvia", "n_recientes", "k_recientes"):
        salida[c] = salida[c].astype(int)
    salida["tasa_seco"] = salida["k_seco"] / salida["n_seco"].replace(0, np.nan)
    salida["ic_lo"], salida["ic_hi"] = _wilson(salida["k_seco"], salida["n_seco"])
    salida["tasa_lluvia"] = salida["k_lluvia"] / salida["n_lluvia"].replace(0, np.nan)
    salida["cronica"] = (salida["n_seco"] >= min_seco) & (salida["ic_lo"] > umbral_cronica)
    salida = (salida.reset_index()[COLUMNAS_CONTEO]
              .sort_values(["ic_lo", "id_estacion"], ascending=[False, True],
                           na_position="last", kind="stable")
              .reset_index(drop=True))
    salida.attrs["n_sin_lluvia"] = int(d["llovio"].isna().sum())
    return salida


def _glm(formula: str, d: pd.DataFrame) -> tuple[dict, list[str]]:
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always")
        ajuste = smf.glm(formula, d, family=sm.families.Binomial()).fit()
    lo, hi = ajuste.conf_int().loc["llovio"]
    fila = {"or": np.exp(ajuste.params["llovio"]), "ic_lo": np.exp(lo), "ic_hi": np.exp(hi),
            "p": ajuste.pvalues["llovio"]}
    return fila, [f"{formula}: {a.message}" for a in avisos]


def _mantel_haenszel(d: pd.DataFrame) -> dict:
    tablas = []
    for _, e in d.groupby("id_estacion"):
        ll, exc = e["llovio"].to_numpy(bool), e["exc"].to_numpy(bool)
        tablas.append([[np.sum(ll & exc), np.sum(ll & ~exc)],
                       [np.sum(~ll & exc), np.sum(~ll & ~exc)]])
    estrat = StratifiedTable(np.array(tablas, dtype=float).transpose(1, 2, 0))
    lo, hi = estrat.oddsratio_pooled_confint()
    return {"or": estrat.oddsratio_pooled, "ic_lo": lo, "ic_hi": hi,
            "p": estrat.test_null_odds().pvalue}


def descomponer_lluvia(t: pd.DataFrame,
                       umbral_lluvia: float = UMBRAL_LLUVIA_MM) -> pd.DataFrame:
    """OR de excedencia con lluvia (`pr3` >= umbral) crudo y ajustado, para ver la composición.

    GLM logístico con efectos fijos: `crudo`, `+laboratorio`, `+estacion` y
    `+laboratorio+estacion` (IC y p de Wald), más Mantel-Haenszel estratificado por estación
    (p de la prueba CMH). Sin las filas sin `pr3`. Los modelos con estación usan solo las
    estaciones con fechas con y sin excedencia: las demás no informan del efecto dentro de la
    estación y harían diverger su efecto fijo. `crudo_misma_muestra` es el crudo sobre esas
    mismas filas, para separar cuánto del cambio viene de restringir la muestra y cuánto de
    ajustar por estación. Mantel-Haenszel usa las estaciones con fechas en seco y con lluvia.
    `n` y `n_estaciones` dicen cuántas filas y estaciones entraron en cada estimación.
    `attrs["advertencias"]` guarda los avisos de los ajustes.
    """
    d = _con_exc(t, umbral_lluvia)
    d = d[d["llovio"].notna()].copy()
    d["llovio"] = d["llovio"].astype(float)
    d["exc"] = d["exc"].astype(float)
    d["id_estacion"] = d["id_estacion"].astype(str)
    por_est = d.groupby("id_estacion")
    muestras = {"todas": d, "varia_exc": d[por_est["exc"].transform("nunique") > 1]}
    ambas = d[por_est["llovio"].transform("nunique") > 1]

    filas, advertencias = [], []
    for modelo, (formula, muestra) in MODELOS.items():
        datos = muestras[muestra]
        fila, avisos = _glm(formula, datos)
        advertencias += avisos
        filas.append({"modelo": modelo, **fila, "n": len(datos),
                      "n_estaciones": datos["id_estacion"].nunique()})
    filas.append({"modelo": "mantel_haenszel", **_mantel_haenszel(ambas), "n": len(ambas),
                  "n_estaciones": ambas["id_estacion"].nunique()})
    salida = pd.DataFrame(filas)
    salida.attrs["advertencias"] = advertencias
    return salida


def contraste_modelo(conteo: pd.DataFrame, mixto: pd.DataFrame) -> dict:
    """Jaccard entre las crónicas por conteo y por el modelo mixto (1 si ambas listas vacías)."""
    a = set(conteo.loc[conteo["cronica"].astype(bool), "id_estacion"])
    b = set(mixto.loc[mixto["cronica"].astype(bool), "id_estacion"])
    union = a | b
    return {"jaccard": len(a & b) / len(union) if union else 1.0,
            "solo_conteo": sorted(a - b), "solo_modelo": sorted(b - a),
            "n_conteo": len(a), "n_modelo": len(b)}


def _minimo_cronico(n: int, umbral_cronica: float) -> int | None:
    k = np.arange(n + 1)
    lo, _ = proportion_confint(k, n, alpha=0.05, method="wilson")
    sobre = k[lo > umbral_cronica]
    return int(sobre.min()) if len(sobre) else None


def multiplicidad(conteo: pd.DataFrame, min_seco: int = MIN_SECO,
                  umbral_cronica: float = UMBRAL_CRONICA) -> dict:
    """Cuántas crónicas saldrían por azar si todas las estaciones tuvieran la tasa base.

    `tasa_base` = excedencias en seco / fechas en seco de todas las estaciones. Para cada
    estación evaluable (`n_seco` >= min_seco) se suma P(Binomial(n_seco, tasa_base) da un
    `ic_lo` > umbral_cronica): `cronicas_falsas_esperadas`.
    """
    tasa_base = float(conteo["k_seco"].sum() / conteo["n_seco"].sum())
    evaluables = conteo.loc[conteo["n_seco"] >= min_seco, "n_seco"].astype(int)
    esperadas = 0.0
    for n in evaluables:
        k = _minimo_cronico(n, umbral_cronica)
        if k is not None:
            esperadas += float(binom.sf(k - 1, n, tasa_base))
    return {"n_evaluables": int(len(evaluables)), "tasa_base": tasa_base,
            "cronicas_falsas_esperadas": esperadas, "margen_limite": MARGEN_LIMITE}


def tabla_prioridad(conteo: pd.DataFrame, min_seco: int = MIN_SECO,
                    umbral_cronica: float = UMBRAL_CRONICA) -> pd.DataFrame:
    """Solo las estaciones crónicas, en el orden del conteo, con la acción y su responsable.

    Si el `ic_lo` de la crónica queda a menos de MARGEN_LIMITE sobre el umbral, la acción es
    confirmar con nuevas mediciones antes de fiscalizar (está en el límite). Si no, se
    fiscaliza solo si hubo excedencias desde CORTE_RECIENTE; si no las hubo, o si no hay
    fechas desde ese año, la acción es volver a medir antes de fiscalizar.
    `p_tasa_base` = P(Binomial(n_seco, tasa_base) >= k_seco), sin corregir por multiplicidad.
    `attrs["multiplicidad"]` trae lo que calcula `multiplicidad`.
    """
    mult = multiplicidad(conteo, min_seco, umbral_cronica)
    cronicas = conteo[conteo["cronica"].astype(bool)].reset_index(drop=True)
    intervencion = np.select(
        [cronicas["ic_lo"] - umbral_cronica < MARGEN_LIMITE, cronicas["k_recientes"] > 0,
         cronicas["n_recientes"] > 0],
        [LIMITE, INTERVENCION, VOLVER_SIN_EXC], VOLVER_SIN_DATOS)
    p_base = binom.sf(cronicas["k_seco"] - 1, cronicas["n_seco"], mult["tasa_base"])
    salida = cronicas.assign(p_tasa_base=p_base.astype(float), intervencion=intervencion,
                             responsable=RESPONSABLE, recomendacion_poal=RECOMENDACION_POAL)
    salida.attrs = {"multiplicidad": mult}
    return salida
