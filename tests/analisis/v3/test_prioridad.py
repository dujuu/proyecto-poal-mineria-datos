import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import binom

from poal.analisis.v3.prioridad import (
    COLUMNAS_CONTEO,
    contraste_modelo,
    conteo_estaciones,
    descomponer_lluvia,
    tabla_prioridad,
)

SEMILLA = 20261123


def _estacion(nombre, exc, pr3, laboratorio="SGS", desde="2005-01-01", cuerpo="BAHIA"):
    exc = np.asarray(exc, dtype=bool)
    n = len(exc)
    fechas = pd.date_range(desde, periods=n, freq="45D")
    return pd.DataFrame({
        "id_estacion": nombre, "cuerpo_agua": cuerpo, "fecha": fechas, "anio": fechas.year,
        "laboratorio_norm": laboratorio, "macrozona": "centro", "latitud": -33.0,
        "longitud": -71.6, "exc": pd.array(exc, dtype="boolean"),
        "pr3": np.asarray(pr3, dtype=float),
    })


def test_conteo_wilson_y_regla_cronica():
    t = pd.concat([
        _estacion("A", [True] * 8 + [False] * 12 + [True, False], [0.0] * 20 + [5.0] * 2),
        _estacion("B", [True] * 9, [0.0] * 9),
        _estacion("C", [True] + [False] * 29, [0.0] * 30),
        _estacion("D", [True, False, False], [0.0, np.nan, 3.0]),
    ], ignore_index=True)
    r = conteo_estaciones(t)
    assert list(r.columns) == COLUMNAS_CONTEO
    r = r.set_index("id_estacion")
    assert r.loc["A", ["n_seco", "k_seco", "n_lluvia", "k_lluvia"]].tolist() == [20, 8, 2, 1]
    assert r.loc["A", "tasa_seco"] == pytest.approx(0.4)
    assert r.loc["A", "ic_lo"] > 0.05 and r.loc["A", "cronica"]
    assert not r.loc["B", "cronica"] and r.loc["B", "ic_lo"] > 0.05
    assert not r.loc["C", "cronica"]
    assert r.loc["D", ["n_seco", "n_lluvia"]].tolist() == [1, 1]
    assert (r["ic_lo"].dropna().diff().dropna() <= 0).all()
    assert r.attrs["n_sin_lluvia"] == 1


def test_conteo_persistencia_usa_todas_las_fechas():
    exc = [True, False, False, True]
    t = _estacion("A", exc, [0.0, 0.0, 0.0, np.nan])
    t["anio"] = [2001, 2001, 2003, 2007]
    r = conteo_estaciones(t).set_index("id_estacion")
    assert r.loc["A", "anios"] == 3
    assert r.loc["A", "anios_con_exc"] == 2
    assert r.loc["A", "ultimo_anio"] == 2007


def _simpson(rng) -> pd.DataFrame:
    partes = []
    for i in range(20):
        mala = i < 10
        p = 0.30 if mala else 0.02
        frac_lluvia = 0.8 if mala else 0.2
        n = 80
        pr3 = np.where(rng.random(n) < frac_lluvia, 5.0, 0.0)
        partes.append(_estacion(f"E{i:02d}", rng.random(n) < p, pr3))
    return pd.concat(partes, ignore_index=True)


def test_descomponer_simpson():
    r = descomponer_lluvia(_simpson(np.random.default_rng(SEMILLA))).set_index("modelo")
    assert list(r.index) == ["crudo", "+laboratorio", "crudo_misma_muestra", "+estacion",
                             "+laboratorio+estacion", "mantel_haenszel"]
    assert {"or", "ic_lo", "ic_hi", "p"} <= set(r.columns)
    assert r.loc["crudo", "or"] > 1.5 and r.loc["crudo", "ic_lo"] > 1
    for modelo in ("+estacion", "mantel_haenszel"):
        assert r.loc[modelo, "ic_lo"] < 1 < r.loc[modelo, "ic_hi"]
    assert (r["ic_lo"] <= r["or"]).all() and (r["or"] <= r["ic_hi"]).all()


def test_descomponer_crudo_en_la_misma_muestra_que_el_ajuste_por_estacion():
    rng = np.random.default_rng(SEMILLA)
    sin_exc = [_estacion(f"S{i}", [False] * 40, np.where(rng.random(40) < 0.7, 5.0, 0.0))
               for i in range(6)]
    t = pd.concat([_simpson(rng), *sin_exc], ignore_index=True)
    r = descomponer_lluvia(t).set_index("modelo")
    misma = r.loc["crudo_misma_muestra"]
    assert misma["n"] == r.loc["+estacion", "n"] < r.loc["crudo", "n"]
    varia = t.groupby("id_estacion")["exc"].transform("nunique") > 1
    assert misma["n_estaciones"] == r.loc["+estacion", "n_estaciones"]
    assert misma["n_estaciones"] == t.loc[varia, "id_estacion"].nunique()
    d = t[varia].assign(
        exc=lambda x: x["exc"].astype(float), llovio=lambda x: (x["pr3"] >= 1).astype(float))
    ajuste = smf.glm("exc ~ llovio", d, family=sm.families.Binomial()).fit()
    assert misma["or"] == pytest.approx(np.exp(ajuste.params["llovio"]))
    assert misma["or"] != pytest.approx(r.loc["crudo", "or"])


def test_descomponer_con_laboratorio_constante_no_falla():
    r = descomponer_lluvia(_simpson(np.random.default_rng(SEMILLA))).set_index("modelo")
    assert r.loc["+laboratorio", "or"] == pytest.approx(r.loc["crudo", "or"])


def test_contraste_jaccard():
    conteo = pd.DataFrame({"id_estacion": list("ABCD"), "cronica": [True, True, True, False]})
    mixto = pd.DataFrame({"id_estacion": list("ABDE"), "cronica": [True, False, True, True]})
    c = contraste_modelo(conteo, mixto)
    assert c["jaccard"] == pytest.approx(1 / 5)
    assert c["solo_conteo"] == ["B", "C"]
    assert c["solo_modelo"] == ["D", "E"]
    assert (c["n_conteo"], c["n_modelo"]) == (3, 3)


def test_tabla_prioridad_solo_cronicas():
    t = pd.concat([
        _estacion("A", [True] * 8 + [False] * 12, [0.0] * 20),
        _estacion("C", [True] + [False] * 29, [0.0] * 30),
    ], ignore_index=True)
    p = tabla_prioridad(conteo_estaciones(t))
    assert p["id_estacion"].tolist() == ["A"]
    assert p["responsable"].iloc[0] == "SISS / sanitaria"
    assert p["recomendacion_poal"].iloc[0] == (
        "Reincorporar coliformes fecales al POAL en esta estación")


def _con_anios(nombre, exc, anios):
    t = _estacion(nombre, exc, [0.0] * len(exc))
    t["anio"] = anios
    return t


def test_conteo_cuenta_recientes():
    exc = [True] * 8 + [False] * 12
    t = _con_anios("A", exc, [2005] * 16 + [2012, 2013, 2014, 2015])
    t.loc[18, "exc"] = True
    t.loc[19, "pr3"] = np.nan
    r = conteo_estaciones(t).set_index("id_estacion")
    assert r.loc["A", ["n_recientes", "k_recientes"]].tolist() == [4, 1]


def test_prioridad_fiscalizar_si_hay_excedencias_recientes():
    exc = [True] * 8 + [False] * 12
    exc[-1] = True
    p = tabla_prioridad(conteo_estaciones(_con_anios("A", exc, [2005] * 18 + [2013, 2014])))
    assert p["intervencion"].tolist() == ["Fiscalizar descargas y revisar colector/emisario"]
    assert p["responsable"].iloc[0] == "SISS / sanitaria"


def test_prioridad_volver_a_medir_sin_excedencias_recientes():
    exc = [True] * 8 + [False] * 12
    p = tabla_prioridad(conteo_estaciones(_con_anios("A", exc, [2005] * 18 + [2013, 2014])))
    assert p["intervencion"].tolist() == [
        "Volver a medir antes de fiscalizar (sin excedencias desde 2012)"]


def test_prioridad_en_el_limite_si_ic_lo_queda_a_menos_de_0_01_del_umbral():
    exc = [False] * 9 + [True, True]
    p = tabla_prioridad(conteo_estaciones(_con_anios("A", exc, [2005] * 9 + [2013, 2014])))
    assert p["ic_lo"].iloc[0] == pytest.approx(0.0514, abs=1e-4)
    assert p["intervencion"].tolist() == [
        "Límite: confirmar con nuevas mediciones antes de fiscalizar"]
    assert p["responsable"].iloc[0] == "SISS / sanitaria"


def test_prioridad_multiplicidad_contra_la_tasa_base():
    t = pd.concat([_con_anios("A", [False] * 9 + [True, True], [2005] * 9 + [2013, 2014]),
                   _con_anios("B", [False] * 5, [2005] * 5)], ignore_index=True)
    p = tabla_prioridad(conteo_estaciones(t))
    base = 2 / 16
    assert p["p_tasa_base"].iloc[0] == pytest.approx(binom.sf(1, 11, base))
    m = p.attrs["multiplicidad"]
    assert m["n_evaluables"] == 1
    assert m["tasa_base"] == pytest.approx(base)
    assert m["cronicas_falsas_esperadas"] == pytest.approx(binom.sf(1, 11, base))
    assert m["margen_limite"] == pytest.approx(0.01)


def test_prioridad_volver_a_medir_sin_datos_recientes():
    exc = [True] * 8 + [False] * 12
    p = tabla_prioridad(conteo_estaciones(_con_anios("A", exc, [2005] * 20)))
    assert p["intervencion"].tolist() == [
        "Volver a medir antes de fiscalizar (sin datos desde 2012)"]
    assert p["recomendacion_poal"].iloc[0] == (
        "Reincorporar coliformes fecales al POAL en esta estación")
