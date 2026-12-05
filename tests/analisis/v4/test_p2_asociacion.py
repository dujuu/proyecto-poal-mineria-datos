import numpy as np
import pandas as pd

from poal.analisis.v4.p2_asociacion import (CONSECUENTE, _bh, analizar, estabilidad,
                                            filtrar_reglas, grilla_umbrales,
                                            lluvia_por_estrato, pvalores_permutacion,
                                            reglas_apriori)


def _items(n=1000, semilla=0):
    rng = np.random.default_rng(semilla)
    lluvia = rng.random(n) < 0.3
    centro = rng.random(n) < 0.4
    p = 0.02 + 0.25 * (lluvia & centro)
    df = pd.DataFrame({"lluvia=fuerte": lluvia, "lluvia=seco": ~lluvia,
                       "macrozona=centro": centro, "macrozona=sur": ~centro,
                       CONSECUENTE: rng.random(n) < p})
    anio = pd.Series(rng.integers(2002, 2018, n), index=df.index)
    return df, anio


def test_consecuente_solo_excede_si():
    df, anio = _items()
    r = analizar(df, anio, n_perm=50)
    for ant in r["candidatas"]["antecedente"]:
        assert CONSECUENTE not in ant
    assert all(len(a) >= 1 for a in reglas_apriori(df)["antecedente"])


def test_metricas_y_filtros():
    df, _ = _items()
    r = reglas_apriori(df)
    base = df[CONSECUENTE].mean()
    assert np.allclose(r["lift"], r["confianza"] / base)
    f = filtrar_reglas(r)
    assert (f["lift"] >= 1.5 - 1e-9).all() and (f["confianza"] >= 2 * base - 1e-9).all()
    g = grilla_umbrales(df)
    assert len(g) == 9


def test_encuentra_regla_real_y_descarta_ruido():
    df, anio = _items(3000)
    r = analizar(df, anio, n_perm=200)
    sob = {tuple(a) for a in r["sobrevivientes"]["antecedente"]}
    assert ("lluvia=fuerte", "macrozona=centro") in sob
    ruido = df.copy()
    ruido[CONSECUENTE] = np.random.default_rng(3).random(len(df)) < 0.04
    assert len(analizar(ruido, anio, n_perm=200)["sobrevivientes"]) == 0


def test_permutacion_reproducible():
    df, _ = _items()
    c = filtrar_reglas(reglas_apriori(df))
    a = pvalores_permutacion(df, c, n_perm=100, semilla=7)
    b = pvalores_permutacion(df, c, n_perm=100, semilla=7)
    assert (a["p_perm"].to_numpy() == b["p_perm"].to_numpy()).all()
    assert (a["p_perm"] >= 1 / 101).all() and (a["p_perm"] <= 1).all()


def test_bh_monotono():
    q = _bh(np.array([0.01, 0.04, 0.03, 0.5]))
    assert np.allclose(q, [0.04, 0.0533333, 0.0533333, 0.5])


def test_estabilidad_y_estratos():
    df, anio = _items(4000)
    c = filtrar_reglas(reglas_apriori(df))
    e = estabilidad(df, anio, c)
    assert len(e) == len(c) and {"aparece_a", "aparece_b", "estable"} <= set(e.columns)
    t = lluvia_por_estrato(df)
    assert t.iloc[0]["estrato"] == "todos"
    assert t["riesgo_fuerte_pct"].iloc[0] > t["riesgo_no_fuerte_pct"].iloc[0]


def test_hallazgo_sin_jerga_y_3_a_5_frases():
    import re

    import pytest

    from poal.analisis.v4.p2_asociacion import DIRECTORIO
    ruta = DIRECTORIO / "hallazgo.md"
    if not ruta.exists():
        pytest.skip("hallazgo.md aún no generado")
    cuerpo = [x for x in ruta.read_text(encoding="utf-8").split("\n\n")[1:2]][0]
    frases = [x for x in re.split(r"(?<=[.])\s+", cuerpo.strip()) if x]
    assert 3 <= len(frases) <= 5
    for nombre in ("hallazgo.md", "relevancia.md"):
        txt = (DIRECTORIO / nombre).read_text(encoding="utf-8")
        assert "{" not in txt and "}" not in txt
    for palabra in ("lift", "AUC", "macrozona"):
        assert palabra.lower() not in cuerpo.lower()


def test_heterogeneidad_columnas():
    from poal.analisis.v4.p2_asociacion import heterogeneidad
    df, _ = _items(3000)
    df["estacion_anio=a"] = np.arange(len(df)) % 2 == 0
    df["estacion_anio=b"] = ~df["estacion_anio=a"]
    h = heterogeneidad(df)
    assert list(h.columns) == ["factor", "gl", "chi2", "p_interaccion"]
