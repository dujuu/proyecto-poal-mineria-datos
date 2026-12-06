import numpy as np
import pandas as pd
import pytest

from poal.analisis.v4.p1_clasificacion import REFERENCIA, particion
from poal.analisis.v4.p3_vigilancia import (
    FALTANTE, evaluar, predictores, recorte, texto_hallazgo, texto_relevancia, unir,
    variables_vigentes)

REJILLA_CHICA = {"max_depth": (2, 3), "min_samples_leaf": (5, 10)}


def _larga(filas):
    base = dict(matriz="Agua de Mar", excluida=False, fecha_aproximada=False, ld=0.01,
                censura="ninguna", latitud=-33.0, longitud=-71.6)
    d = pd.DataFrame([{**base, **f} for f in filas])
    d["fecha"] = pd.to_datetime(d["fecha"])
    d["anio"] = d["fecha"].dt.year
    return d


def test_variables_vigentes_exige_deteccion_y_estaciones():
    filas = []
    for i in range(40):
        filas.append(dict(id_estacion=f"E{i}", fecha="2020-01-01", variable="n_nitrato", valor=1.0))
        filas.append(dict(id_estacion=f"E{i}", fecha="2020-01-01", variable="cadmio_disuelto",
                          valor=np.nan, censura="izq"))
    for i in range(5):  # muy detectada pero en pocas estaciones
        filas.append(dict(id_estacion=f"E{i}", fecha="2020-01-01", variable="nitrogeno_total", valor=2.0))
    filas.append(dict(id_estacion="E0", fecha="2015-01-01", variable="coliformes_fecales", valor=5.0))
    t = variables_vigentes(_larga(filas)).set_index("variable")
    assert t.loc["n_nitrato", "usable"]
    assert not t.loc["cadmio_disuelto", "usable"]       # nunca detectado
    assert not t.loc["nitrogeno_total", "usable"]       # pocas estaciones
    assert "coliformes_fecales" not in t.index          # no medido desde 2019


def test_predictores_ld_mitad_y_maximo_entre_profundidades():
    filas = [dict(id_estacion="A", fecha="2005-03-01", variable="n_amonio", valor=0.2),
             dict(id_estacion="A", fecha="2005-03-01", variable="n_amonio", valor=0.5),
             dict(id_estacion="B", fecha="2005-03-01", variable="n_amonio", valor=np.nan,
                  censura="izq", ld=0.04),
             dict(id_estacion="C", fecha="2005-03-01", variable="n_amonio", valor=9.0,
                  fecha_aproximada=True)]
    p = predictores(_larga(filas), ["n_amonio", "n_nitrato"])
    assert p.loc[("A", pd.Timestamp("2005-03-01")), "n_amonio"] == pytest.approx(0.5)
    assert p.loc[("B", pd.Timestamp("2005-03-01")), "n_amonio"] == pytest.approx(0.02)
    assert ("C", pd.Timestamp("2005-03-01")) not in p.index  # fecha aproximada fuera
    p1 = pd.DataFrame({"id_estacion": ["A", "Z"], "fecha": pd.to_datetime(["2005-03-01"] * 2)},
                      index=[7, 8])
    u = unir(p1, p)
    assert list(u.index) == [7, 8]
    assert u.loc[8, "n_amonio"] == FALTANTE and u.loc[7, "n_nitrato"] == FALTANTE


def _datos(semilla=0, n_est=30):
    """Excedencias dependen de la estación (historial) y NO de las variables (ruido)."""
    rng = np.random.default_rng(semilla)
    filas = []
    for i in range(n_est):
        tasa = 0.4 if i < 4 else 0.03
        for a in range(2002, 2018):
            for j in range(2):
                filas.append(dict(id_estacion=f"E{i:02d}", fecha=pd.Timestamp(a, 3 + 6 * j, 1),
                                  anio=a, grupo_validacion=f"G{i % 10}",
                                  ventana_principal=True, excede=int(rng.random() < tasa),
                                  n_amonio=float(rng.exponential(0.1)),
                                  n_nitrato=float(rng.exponential(0.3))))
    return pd.DataFrame(filas)


def test_evaluar_variables_ruido_no_superan_al_historial():
    d = _datos()
    tr, te = particion(d, (2002, 2009), (2010, 2017))
    res = evaluar(tr, te, ["n_amonio", "n_nitrato"], b=30, rejilla=REJILLA_CHICA)
    met = res["metricas"].set_index("modelo")
    assert set(met.index) == {REFERENCIA, "arbol_vigentes", "arbol_vigentes_historial"}
    assert met.loc[REFERENCIA, "roc_auc"] > met.loc["arbol_vigentes", "roc_auc"]
    assert not met.loc["arbol_vigentes", "supera_a_regla"]
    assert "n_amonio" in res["textos_arbol"]["arbol_vigentes"] or \
        "class" in res["textos_arbol"]["arbol_vigentes"]
    # determinista
    res2 = evaluar(tr, te, ["n_amonio", "n_nitrato"], b=30, rejilla=REJILLA_CHICA)
    pd.testing.assert_frame_equal(res["metricas"], res2["metricas"])


def test_recorte_cuenta_eliminadas_cronicas_y_distancia():
    p1 = pd.DataFrame({
        "id_estacion": ["A"] * 4 + ["B"] * 4 + ["C"] * 4,
        "anio": [2005, 2006, 2007, 2008] * 3, "ventana_principal": True,
        "macrozona": "centro", "tipo_sitio": "abierto",
        "excede": [1, 1, 1, 0] + [0, 0, 0, 1] + [0, 0, 0, 0]})
    filas = [dict(id_estacion="A", fecha="2010-01-01", variable="n_nitrato", valor=1.0,
                  latitud=-33.0, longitud=-71.6),
             dict(id_estacion="B", fecha="2020-01-01", variable="n_nitrato", valor=1.0,
                  latitud=-33.0, longitud=-71.3),
             dict(id_estacion="C", fecha="2021-01-01", variable="n_nitrato", valor=1.0,
                  latitud=-40.0, longitud=-73.0),
             dict(id_estacion="N", fecha="2021-01-01", variable="n_nitrato", valor=1.0,
                  latitud=-20.0, longitud=-70.0)]
    est, res = recorte(_larga(filas), p1, pd.Series({"A": "Valparaíso"}), min_exc=3)
    e = est.set_index("id_estacion")
    assert not e.loc["A", "sigue"] and e.loc["B", "sigue"] and e.loc["C", "sigue"]
    assert e.loc["A", "cronica"] and not e.loc["B", "cronica"]
    assert e.loc["A", "dist_vigente_km"] == pytest.approx(28.0, abs=1.0)  # 0,3° de longitud
    assert e.loc["B", "dist_vigente_km"] == 0.0
    r = res.set_index("grupo")
    assert r.loc["eliminada", "estaciones"] == 1 and r.loc["eliminada", "cronicas"] == 1
    assert r.loc["sigue", "excedencias"] == 1 and r.loc["total", "estaciones"] == 3
    assert r.loc["total", "estaciones_nuevas_desde_2019"] == 1   # N
    assert r.loc["total", "filas_coliformes_desde_2019"] == 0
    assert r.loc["eliminada", "pct_excedencia"] == pytest.approx(75.0)


def test_textos_citan_cifras_de_las_tablas():
    d = _datos()
    tr, te = particion(d, (2002, 2009), (2010, 2017))
    res = evaluar(tr, te, ["n_amonio", "n_nitrato"], b=30, rejilla=REJILLA_CHICA)
    est = pd.DataFrame({"id_estacion": ["X"], "comuna": ["Valparaíso"], "sigue": [False],
                        "pct_excedencia": [40.0], "dist_vigente_km": [30.2]})
    resumen = pd.DataFrame({"grupo": ["sigue", "eliminada", "total"], "estaciones": [5, 3, 8],
                            "pct_excedencia": [1.5, 3.6, 2.4], "cronicas": [1, 2, 3],
                            "filas_coliformes_desde_2019": 0, "estaciones_nuevas_desde_2019": 4})
    h = texto_hallazgo(res, est, resumen, ["n_amonio", "n_nitrato"])
    assert "amonio y nitrato" in h and "3 de 8" in h and "3,6 %" in h and "Valparaíso" in h
    vig = pd.DataFrame({"variable": ["n_amonio", "n_nitrato", "cadmio_disuelto"],
                        "usable": [True, True, False], "usada": [True, True, False]})
    r = texto_relevancia(res, resumen, vig)
    assert "(a) Decisión" in r and "n_amonio, n_nitrato" in r
