"""RQ1: ¿la contaminación fecal de cada estación es crónica o depende de la lluvia? (spec-rq1)."""
import re
import warnings

import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import expit
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
from statsmodels.stats.proportion import proportion_confint

from poal.analisis.v3.lluvia import UMBRAL_LLUVIA_MM, VENTANAS

Z95 = stats.norm.ppf(0.975)
P_CRONICA = 0.05
ANCHO_MAX_LOR = np.log(100)
LABORATORIO_REFERENCIA = "SGS"
CORTES_DOSIS = (UMBRAL_LLUVIA_MM, 10.0)
CATEGORIAS_DOSIS = ("0", "1-10", ">10")
_NOMBRE_EFECTO = re.compile(r"^C\(id_estacion\)\[(?P<est>.*)\](?P<ll>:llovio)?$")


def _preparar(t: pd.DataFrame, ventana: int = 3) -> tuple[pd.DataFrame, int]:
    """Filas con `exc` y `pr{ventana}` conocidos, y cuántas se descartaron por falta de lluvia."""
    columna = f"pr{ventana}"
    con_exc = t[t["exc"].notna()]
    sin_lluvia = int(con_exc[columna].isna().sum())
    d = con_exc[con_exc[columna].notna()].copy()
    d["exc"] = d["exc"].astype(bool)
    return d, sin_lluvia


def _wilson(k: int, n: int) -> tuple[float, float, float]:
    if n == 0:
        return np.nan, np.nan, np.nan
    lo, hi = proportion_confint(k, n, alpha=0.05, method="wilson")
    return k / n, float(lo), float(hi)


def _fila(grupo: str, k: int, n: int, clave: str = "grupo") -> dict:
    tasa, lo, hi = _wilson(k, n)
    return {clave: grupo, "n": n, "k": k, "tasa": tasa, "ic_lo": lo, "ic_hi": hi}


def _fisher(expuesto: np.ndarray, exc: np.ndarray) -> tuple[float, float, float, float]:
    """OR condicional (expuesto vs no) con IC exacto y p de la prueba exacta de Fisher."""
    tabla = np.array([[np.sum(expuesto & exc), np.sum(expuesto & ~exc)],
                      [np.sum(~expuesto & exc), np.sum(~expuesto & ~exc)]])
    p = stats.fisher_exact(tabla).pvalue
    razon = stats.contingency.odds_ratio(tabla, kind="conditional")
    ic = razon.confidence_interval(0.95)
    return float(razon.statistic), float(ic.low), float(ic.high), float(p)


def resumen_global(t: pd.DataFrame, umbral_lluvia: float = UMBRAL_LLUVIA_MM) -> pd.DataFrame:
    """Tasa de excedencia en seco (`pr3` < umbral) y con lluvia, con IC de Wilson.

    La fila `frac_exc_en_seco` tiene `n` = excedencias y `k` = excedencias en seco. `or` y `p`
    (lluvia frente a seco, OR condicional y prueba exacta de Fisher) se repiten en las tres filas.
    `attrs["n_sin_lluvia"]` cuenta las fechas descartadas por no tener `pr3` y
    `attrs["n_exc_indeterminada"]` las descartadas por tener `exc` desconocido.
    """
    d, sin_lluvia = _preparar(t)
    exc = d["exc"].to_numpy()
    llovio = (d["pr3"] >= umbral_lluvia).to_numpy()
    filas = [_fila("seco", int(np.sum(exc & ~llovio)), int(np.sum(~llovio))),
             _fila("lluvia", int(np.sum(exc & llovio)), int(np.sum(llovio))),
             _fila("frac_exc_en_seco", int(np.sum(exc & ~llovio)), int(np.sum(exc)))]
    razon, _, _, p = _fisher(llovio, exc)
    salida = pd.DataFrame(filas).assign(**{"or": razon, "p": p})
    salida.attrs["n_sin_lluvia"] = sin_lluvia
    salida.attrs["n_exc_indeterminada"] = int(t["exc"].isna().sum())
    return salida


def _cochran_armitage(k: np.ndarray, n: np.ndarray,
                      puntajes: np.ndarray) -> tuple[float, float]:
    """(z, p bilateral) de la prueba de tendencia de Cochran-Armitage."""
    p_media = k.sum() / n.sum()
    estadistico = np.sum(puntajes * (k - n * p_media))
    varianza = p_media * (1 - p_media) * (np.sum(n * puntajes ** 2)
                                          - np.sum(n * puntajes) ** 2 / n.sum())
    if varianza <= 0:
        return np.nan, np.nan
    z = estadistico / np.sqrt(varianza)
    return float(z), float(2 * stats.norm.sf(abs(z)))


def dosis_respuesta(t: pd.DataFrame) -> pd.DataFrame:
    """Tasa de excedencia por categoría de `pr3`: "0" (< 1 mm), "1-10" (1 a 10 mm) y ">10".

    "0" usa el mismo corte que `llovio` (pr3 < 1 mm). `p_tendencia` (Cochran-Armitage con
    puntajes 0, 1, 2) y su `z` se repiten en las tres filas.
    """
    d, sin_lluvia = _preparar(t)
    pr3 = d["pr3"].to_numpy()
    categoria = np.select([pr3 < CORTES_DOSIS[0], pr3 <= CORTES_DOSIS[1]], [0, 1], 2)
    exc = d["exc"].to_numpy()
    k = np.array([np.sum(exc & (categoria == i)) for i in range(3)])
    n = np.array([np.sum(categoria == i) for i in range(3)])
    z, p = _cochran_armitage(k, n, np.arange(3.0))
    filas = [_fila(c, int(k[i]), int(n[i]), clave="categoria")
             for i, c in enumerate(CATEGORIAS_DOSIS)]
    salida = pd.DataFrame(filas).assign(z_tendencia=z, p_tendencia=p)
    salida.attrs["n_sin_lluvia"] = sin_lluvia
    return salida


def mejor_ventana(t: pd.DataFrame, umbral_lluvia: float = UMBRAL_LLUVIA_MM,
                  ventanas: tuple[int, ...] = VENTANAS) -> pd.DataFrame:
    """OR condicional de excedencia con `pr{w}` >= umbral, por ventana, con IC exacto y Fisher.

    Todas las ventanas se comparan sobre las mismas filas (las que tienen todas las `pr{w}`).
    `mejor` marca la ventana de mayor OR entre las que tienen p < 0,05; si ninguna, ninguna.
    `attrs["n"]` son las filas usadas y `attrs["n_descartadas"]` las que tenían `exc` pero
    les faltaba alguna `pr{w}`.
    """
    con_exc = t[t["exc"].notna()]
    d = con_exc.dropna(subset=[f"pr{w}" for w in ventanas])
    exc = d["exc"].astype(bool).to_numpy()
    filas = []
    for w in ventanas:
        razon, lo, hi, p = _fisher((d[f"pr{w}"] >= umbral_lluvia).to_numpy(), exc)
        filas.append({"ventana": w, "or": razon, "ic_lo": lo, "ic_hi": hi, "p": p})
    salida = pd.DataFrame(filas)
    significativa = salida["p"] < 0.05
    salida["mejor"] = False
    if significativa.any():
        salida.loc[salida["or"].where(significativa).idxmax(), "mejor"] = True
    salida.attrs["n"] = len(d)
    salida.attrs["n_descartadas"] = len(con_exc) - len(d)
    return salida


def _referencia(laboratorios: pd.Series) -> str:
    if (laboratorios == LABORATORIO_REFERENCIA).any():
        return LABORATORIO_REFERENCIA
    return laboratorios.value_counts().idxmax()


def _efectos_por_estacion(modelo, resultado) -> pd.DataFrame:
    """Media y sd posteriores de intercepto (`u`) y pendiente (`b`) por estación, por nombre."""
    registros = {}
    for nombre, media, sd in zip(modelo.vc_names, resultado.vc_mean, resultado.vc_sd):
        coincide = _NOMBRE_EFECTO.match(nombre)
        if coincide is None:
            raise ValueError(f"Efecto aleatorio inesperado: {nombre!r}")
        sufijo = "b" if coincide["ll"] else "u"
        fila = registros.setdefault(coincide["est"], {})
        fila[f"{sufijo}_media"], fila[f"{sufijo}_sd"] = media, sd
    efectos = pd.DataFrame.from_dict(registros, orient="index")
    if efectos.isna().any().any():
        raise ValueError("Hay estaciones sin intercepto o sin pendiente aleatoria")
    return efectos


def modelo_mixto(t: pd.DataFrame, semilla: int, umbral_lluvia: float = UMBRAL_LLUVIA_MM,
                 ) -> pd.DataFrame:
    """Logística bayesiana mixta `exc ~ llovio + laboratorio`, intercepto y pendiente por estación.

    Se ajusta con `fit_vb` (Bayes variacional de campo medio). `fit_vb` sortea los valores
    iniciales de las desviaciones posteriores; sin un generador fijo, dos ajustes iguales difieren
    en torno a 1e-7. Por eso se le pasa `np.random.default_rng(semilla)` y el resultado es
    idéntico bit a bit con la misma `semilla`. El laboratorio de referencia es SGS
    (`attrs["laboratorio_referencia"]`); si no hay SGS, el más frecuente. Por eso `p_seco` es la
    probabilidad en seco **con SGS** para toda estación, también para las que solo midió otro
    laboratorio (el efecto del laboratorio se descuenta).

    - `p_seco` = logística(intercepto + u_estación). Su IC es media ± 1,96·sd en la escala
      logit con sd = sqrt(sd_intercepto² + sd_u²); el posterior variacional es de campo medio,
      así que la independencia es la del propio ajuste (se omite la covarianza real).
    - `log_or_lluvia` = coef. de `llovio` + b_estación, con el mismo tratamiento del IC.
    - `cronica = p_seco_lo > 0,05` y la estación tiene fechas en seco (sin ellas `p_seco` se
      deduce de las fechas con lluvia, no se observa); `por_lluvia = lor_lo > 0`;
      `estimable = (lor_hi - lor_lo) < log(100)` y además la estación tiene fechas en seco y
      con lluvia (sin uno de los dos la pendiente es solo el prior, no un dato).
      `por_lluvia` exige `estimable`.

    `attrs`: `n_sin_lluvia`, `laboratorio_referencia`, `fe` (dict con media y sd de cada
    efecto fijo), `sd_aleatorios` (desviación estándar de cada componente aleatorio, exp de la
    media posterior de su log) y `advertencias` (avisos del ajuste).
    """
    d, sin_lluvia = _preparar(t)
    d["exc"] = d["exc"].astype(float)
    d["llovio"] = (d["pr3"] >= umbral_lluvia).astype(float)
    d["id_estacion"] = d["id_estacion"].astype(str)
    referencia = _referencia(d["laboratorio_norm"])
    formula = (f"exc ~ llovio + C(laboratorio_norm, Treatment(reference={referencia!r}))")
    modelo = BinomialBayesMixedGLM.from_formula(
        formula, {"est": "0 + C(id_estacion)", "est_ll": "0 + C(id_estacion):llovio"}, d)
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always")
        resultado = modelo.fit_vb(rng=np.random.default_rng(semilla))

    fijos = pd.DataFrame({"media": resultado.fe_mean, "sd": resultado.fe_sd},
                         index=modelo.exog_names)
    efectos = _efectos_por_estacion(modelo, resultado)
    conteo = d.groupby("id_estacion").agg(
        cuerpo_agua=("cuerpo_agua", "first"),
        n=("exc", "size"), k=("exc", "sum"), n_lluvia=("llovio", "sum"))
    salida = conteo.join(efectos, how="left")
    if salida[["u_media", "b_media"]].isna().any().any():
        raise ValueError("Hay estaciones de los datos sin efecto aleatorio en el ajuste")

    logit = fijos.loc["Intercept", "media"] + salida["u_media"]
    sd_logit = np.sqrt(fijos.loc["Intercept", "sd"] ** 2 + salida["u_sd"] ** 2)
    lor = fijos.loc["llovio", "media"] + salida["b_media"]
    sd_lor = np.sqrt(fijos.loc["llovio", "sd"] ** 2 + salida["b_sd"] ** 2)
    salida["k"] = salida["k"].astype(int)
    salida["n_lluvia"] = salida["n_lluvia"].astype(int)
    salida["p_seco"] = expit(logit)
    salida["p_seco_lo"] = expit(logit - Z95 * sd_logit)
    salida["p_seco_hi"] = expit(logit + Z95 * sd_logit)
    salida["log_or_lluvia"] = lor
    salida["lor_lo"] = lor - Z95 * sd_lor
    salida["lor_hi"] = lor + Z95 * sd_lor
    salida["cronica"] = (salida["p_seco_lo"] > P_CRONICA) & (salida["n"] > salida["n_lluvia"])
    con_ambos = (salida["n_lluvia"] > 0) & (salida["n_lluvia"] < salida["n"])
    salida["estimable"] = ((salida["lor_hi"] - salida["lor_lo"]) < ANCHO_MAX_LOR) & con_ambos
    salida["por_lluvia"] = (salida["lor_lo"] > 0) & salida["estimable"]

    salida = salida.rename_axis("id_estacion").reset_index()
    salida = salida[["id_estacion", "cuerpo_agua", "n", "k", "n_lluvia", "p_seco", "p_seco_lo",
                     "p_seco_hi", "log_or_lluvia", "lor_lo", "lor_hi", "cronica", "por_lluvia",
                     "estimable"]]
    salida.attrs.update(
        n_sin_lluvia=sin_lluvia, laboratorio_referencia=referencia,
        fe=fijos.to_dict(orient="index"),
        sd_aleatorios=dict(zip(modelo.vcp_names, np.exp(resultado.vcp_mean))),
        advertencias=[str(a.message) for a in avisos])
    return salida
