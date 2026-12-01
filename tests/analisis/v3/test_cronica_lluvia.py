import numpy as np
import pandas as pd
import pytest

from poal.analisis.v3.cronica_lluvia import (
    dosis_respuesta,
    mejor_ventana,
    modelo_mixto,
    resumen_global,
)

SEMILLA = 20261123


def _tabla(exc, pr3, estacion="E1", laboratorio="SGS", pr1=None, pr7=None) -> pd.DataFrame:
    exc = np.asarray(exc, dtype=bool)
    pr3 = np.asarray(pr3, dtype=float)
    n = len(exc)
    return pd.DataFrame({
        "id_estacion": np.broadcast_to(np.asarray(estacion, dtype=object), (n,)),
        "cuerpo_agua": "BAHIA",
        "fecha": pd.date_range("2005-01-01", periods=n),
        "laboratorio_norm": np.broadcast_to(np.asarray(laboratorio, dtype=object), (n,)),
        "exc": pd.array(exc, dtype="boolean"),
        "pr1": pr3 if pr1 is None else np.asarray(pr1, dtype=float),
        "pr3": pr3,
        "pr7": pr3 if pr7 is None else np.asarray(pr7, dtype=float),
    })


def _bernoulli(rng, p, n) -> np.ndarray:
    return rng.random(n) < p


def test_frac_en_seco():
    exc = [True] * 10 + [False] * 90
    pr3 = [0.0] * 7 + [5.0] * 3 + [0.0] * 50 + [5.0] * 40
    r = resumen_global(_tabla(exc, pr3)).set_index("grupo")
    assert r.loc["frac_exc_en_seco", "tasa"] == pytest.approx(0.7)
    assert r.loc["frac_exc_en_seco", ["n", "k"]].tolist() == [10, 7]
    assert r.loc["seco", ["n", "k"]].tolist() == [57, 7]
    assert r.loc["lluvia", ["n", "k"]].tolist() == [43, 3]
    assert {"or", "p", "ic_lo", "ic_hi"} <= set(r.columns)
    assert (r["ic_lo"] <= r["tasa"]).all() and (r["tasa"] <= r["ic_hi"]).all()


def test_resumen_descarta_filas_sin_lluvia():
    t = _tabla([True, False, True, False], [0.0, 0.0, np.nan, 3.0])
    r = resumen_global(t).set_index("grupo")
    assert r.loc["seco", "n"] + r.loc["lluvia", "n"] == 3
    assert r.attrs["n_sin_lluvia"] == 1


def test_dosis_respuesta_creciente_detecta_tendencia():
    rng = np.random.default_rng(SEMILLA)
    n = 400
    exc = np.concatenate([_bernoulli(rng, p, n) for p in (0.02, 0.05, 0.15)])
    pr3 = np.repeat([0.0, 5.0, 25.0], n)
    r = dosis_respuesta(_tabla(exc, pr3))
    assert r["categoria"].tolist() == ["0", "1-10", ">10"]
    assert r["n"].tolist() == [n, n, n]
    assert r["p_tendencia"].iloc[0] < 0.01


def test_dosis_respuesta_plana_no_detecta_tendencia():
    rng = np.random.default_rng(SEMILLA)
    exc = _bernoulli(rng, 0.05, 1200)
    pr3 = np.repeat([0.0, 5.0, 25.0], 400)
    assert dosis_respuesta(_tabla(exc, pr3))["p_tendencia"].iloc[0] > 0.01


def test_mejor_ventana_elige_la_que_asocia():
    rng = np.random.default_rng(SEMILLA)
    n = 600
    pr1 = np.where(rng.random(n) < 0.5, 5.0, 0.0)
    exc = _bernoulli(rng, np.where(pr1 >= 1, 0.3, 0.02), n)
    ruido = np.where(rng.random(n) < 0.5, 5.0, 0.0)
    r = mejor_ventana(_tabla(exc, ruido, pr1=pr1, pr7=ruido)).set_index("ventana")
    assert list(r.index) == [1, 3, 7]
    assert r.loc[1, "or"] > 5 and r.loc[1, "p"] < 1e-6
    assert r.loc[1, "ic_lo"] < r.loc[1, "or"] < r.loc[1, "ic_hi"]
    assert r.loc[1, "mejor"] and not r.loc[3, "mejor"] and not r.loc[7, "mejor"]


def _estaciones_sinteticas(rng, extra=None) -> pd.DataFrame:
    probs = {"C": (0.3, 0.3), "L": (0.01, 0.4)}
    partes = []
    for i in range(30):
        nombre = ["C", "L"][i] if i < 2 else f"R{i:02d}"
        p_seco, p_lluvia = probs.get(nombre, (0.01, 0.01))
        pr3 = np.repeat([0.0, 5.0], 30)
        exc = _bernoulli(rng, np.where(pr3 >= 1, p_lluvia, p_seco), 60)
        partes.append(_tabla(exc, pr3, estacion=nombre))
    if extra is not None:
        partes.append(extra)
    return pd.concat(partes, ignore_index=True)


def test_mixto_separa_cronica_de_lluvia():
    rng = np.random.default_rng(SEMILLA)
    r = modelo_mixto(_estaciones_sinteticas(rng), SEMILLA).set_index("id_estacion")
    assert len(r) == 30
    assert r.loc["C", "cronica"] and not r.loc["C", "por_lluvia"]
    assert not r.loc["L", "cronica"] and r.loc["L", "por_lluvia"]
    assert r.loc["C", ["n", "n_lluvia"]].tolist() == [60, 30]
    assert (r["p_seco_lo"] <= r["p_seco"]).all() and (r["p_seco"] <= r["p_seco_hi"]).all()
    assert (r["lor_lo"] <= r["log_or_lluvia"]).all()
    assert (r["log_or_lluvia"] <= r["lor_hi"]).all()


def test_mixto_es_determinista_con_la_misma_semilla():
    """`fit_vb` sortea sus valores iniciales: sin un `rng` fijo, dos ajustes difieren en ~1e-7."""
    t = _estaciones_sinteticas(np.random.default_rng(SEMILLA))
    a = modelo_mixto(t, SEMILLA)
    b = modelo_mixto(t, SEMILLA)
    pd.testing.assert_frame_equal(a, b, check_exact=True)
    assert a.attrs["fe"] == b.attrs["fe"]
    assert a.attrs["sd_aleatorios"] == b.attrs["sd_aleatorios"]


def test_estacion_toda_seca_no_estimable():
    rng = np.random.default_rng(SEMILLA)
    seca = _tabla(_bernoulli(rng, 0.05, 40), np.zeros(40), estacion="SECA")
    r = modelo_mixto(_estaciones_sinteticas(rng, extra=seca), SEMILLA).set_index("id_estacion")
    assert r.loc["SECA", "n_lluvia"] == 0
    assert not r.loc["SECA", "estimable"]
    assert not r.loc["SECA", "por_lluvia"]
    assert np.isfinite(r.loc["SECA", "p_seco"])


def test_mixto_usa_sgs_como_referencia():
    rng = np.random.default_rng(SEMILLA)
    t = _estaciones_sinteticas(rng)
    otro = t["id_estacion"].isin(["R10", "R11", "R12"])
    t.loc[otro, "laboratorio_norm"] = "AAA"
    r = modelo_mixto(t, SEMILLA)
    assert r.attrs["laboratorio_referencia"] == "SGS"


def test_cronica_requiere_fechas_en_seco():
    rng = np.random.default_rng(SEMILLA)
    lluviosa = _tabla([True] * 40, np.full(40, 5.0), estacion="LLUVIOSA")
    r = modelo_mixto(_estaciones_sinteticas(rng, extra=lluviosa), SEMILLA).set_index("id_estacion")
    assert r.loc["LLUVIOSA", "n"] == r.loc["LLUVIOSA", "n_lluvia"] == 40
    assert not r.loc["LLUVIOSA", "cronica"]


def test_resumen_cuenta_exc_indeterminada():
    t = _tabla([True, False, True], [0.0, 0.0, 5.0])
    t["exc"] = pd.array([True, None, True], dtype="boolean")
    r = resumen_global(t)
    assert r.attrs["n_exc_indeterminada"] == 1
    assert r.attrs["n_sin_lluvia"] == 0


def test_mejor_ventana_cuenta_descartadas():
    t = _tabla([True, False, True, False], [0.0, 2.0, 0.0, 3.0],
               pr7=[0.0, np.nan, 1.0, 4.0])
    r = mejor_ventana(t)
    assert r.attrs["n"] == 3
    assert r.attrs["n_descartadas"] == 1
