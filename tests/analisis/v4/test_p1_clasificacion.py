import numpy as np
import pandas as pd
import pytest

from poal.analisis.v4.p1_clasificacion import (
    ATRIBUTOS, M_SUAVIZADO, atributos, bootstrap_diferencia, curva_captura, elegir_arbol,
    evaluar, historial_suavizado, matriz_confusion_top, particion, prioridad,
    riesgo_por_estacion, texto_hallazgo)

REJILLA_CHICA = {"max_depth": (2, 3), "min_samples_leaf": (5, 10)}


def _p1_sintetica(semilla=0, n_est=30, anios=range(2002, 2018), por_anio=2):
    """Vista P1 sintética: tasa de excedencia propia por estación."""
    rng = np.random.default_rng(semilla)
    filas = []
    macro = ["norte", "centro", "sur"]
    tipos = ["abierto", "emisario", "portuario"]
    for i in range(n_est):
        tasa = 0.4 if i < 4 else 0.03
        for a in anios:
            for j in range(por_anio):
                mes = int(rng.integers(1, 13))
                filas.append(dict(
                    id_estacion=f"E{i:02d}", fecha=pd.Timestamp(a, mes, 1 + j), anio=a, mes=mes,
                    estacion_anio=["verano", "otono", "invierno", "primavera"][mes % 4],
                    macrozona=macro[i % 3], tipo_sitio=tipos[i % 3],
                    grupo_validacion=f"G{i % 10}", laboratorio_norm="SGS" if a >= 2002 else "OTRO",
                    lluvia_3d_mm=np.nan if i % 7 == 0 else float(rng.exponential(3)),
                    dist_pluviometro_km=5.0, excede=int(rng.random() < tasa),
                    ventana_principal=a >= 2002))
    return pd.DataFrame(filas)


def _tr_te():
    tr = pd.DataFrame({"id_estacion": ["A", "A", "A", "B", "B"], "excede": [1, 0, 0, 0, 0]},
                      index=[10, 11, 12, 13, 14])
    te = pd.DataFrame({"id_estacion": ["A", "B", "C"], "excede": [1, 1, 1]}, index=[20, 21, 22])
    return tr, te


def test_historial_formula_loo_y_prueba():
    tr, te = _tr_te()
    h_tr, h_te = historial_suavizado(tr, te)
    m = M_SUAVIZADO
    # fila 10 (A, excede): sin ella A tiene 0/2 y la base 0/4
    assert h_tr[10] == pytest.approx((0 + m * 0 / 4) / (2 + m))
    # fila 11 (A, no excede): sin ella A tiene 1/2 y la base 1/4
    assert h_tr[11] == pytest.approx((1 + m * 1 / 4) / (2 + m))
    base = 1 / 5
    assert h_te[20] == pytest.approx((1 + m * base) / (3 + m))
    assert h_te[21] == pytest.approx((0 + m * base) / (2 + m))
    assert h_te[22] == pytest.approx(base)  # estación nueva: tasa base


def test_historial_sin_fuga():
    """La propia etiqueta no entra en el historial de su fila; las etiquetas de prueba no
    entran en ningún historial; la prueba usa solo el historial del entrenamiento."""
    tr, te = _tr_te()
    h_tr, h_te = historial_suavizado(tr, te)
    # cambiar las etiquetas de la prueba no cambia nada
    te2 = te.assign(excede=[0, 0, 0])
    h_tr2, h_te2 = historial_suavizado(tr, te2)
    pd.testing.assert_series_equal(h_tr, h_tr2)
    pd.testing.assert_series_equal(h_te, h_te2)
    # agregar más filas de prueba de A con excedencias no cambia el historial de A
    te3 = pd.concat([te, pd.DataFrame({"id_estacion": ["A"] * 5, "excede": [1] * 5},
                                      index=range(30, 35))])
    _, h_te3 = historial_suavizado(tr, te3)
    assert (h_te3.loc[30:34] == h_te[20]).all()
    # leave-one-out: el historial de cada fila de entrenamiento no depende de su etiqueta
    for i in tr.index:
        tr_alt = tr.copy()
        tr_alt.loc[i, "excede"] = 1 - tr_alt.loc[i, "excede"]
        h_alt, _ = historial_suavizado(tr_alt, te)
        assert h_alt[i] == pytest.approx(h_tr[i])


def test_historial_en_particion_real_no_usa_periodo_de_prueba():
    p1 = _p1_sintetica()
    tr, te = particion(p1, (2002, 2009), (2010, 2017))
    assert tr["anio"].max() <= 2009 and te["anio"].min() >= 2010
    h1 = historial_suavizado(tr, te)
    p1b = p1.copy()
    p1b.loc[p1b["anio"] >= 2010, "excede"] = 1  # alterar todo el futuro
    tr_b, te_b = particion(p1b, (2002, 2009), (2010, 2017))
    h2 = historial_suavizado(tr_b, te_b)
    pd.testing.assert_series_equal(h1[0], h2[0])
    pd.testing.assert_series_equal(h1[1], h2[1])


def test_particion():
    p1 = _p1_sintetica(anios=range(1995, 2018))
    tr, te = particion(p1, (1993, 2001), (2002, 2017), train_solo_ventana=False)
    assert tr["anio"].between(1993, 2001).all() and te["ventana_principal"].all()
    tr2, _ = particion(p1, (1993, 2001), (2002, 2017))
    assert len(tr2) == 0  # antes de 2002 no hay ventana principal
    with pytest.raises(ValueError):
        particion(p1, (2002, 2010), (2010, 2017))


def test_atributos_faltante():
    d = pd.DataFrame({"macrozona": ["a", "b"], "tipo_sitio": ["x", "y"],
                      "estacion_anio": ["verano", "otono"], "lluvia_3d_mm": [np.nan, 4.0]})
    x = atributos(d, pd.Series([0.1, 0.2]))
    assert list(x.columns) == ATRIBUTOS
    assert x["lluvia_faltante"].tolist() == [1, 0] and x["lluvia_3d_mm"].tolist() == [0.0, 4.0]


def test_captura_y_confusion_con_empates():
    te = pd.DataFrame({"id_estacion": ["A", "A", "B", "C", "D", "E"],
                       "excede": [1, 1, 0, 1, 0, 0]})
    prob = np.array([0.9, 0.9, 0.5, 0.5, 0.1, 0.1])  # B y C empatan
    r = riesgo_por_estacion(te, prob)
    assert r["id_estacion"].tolist()[:1] == ["A"] and r["rango"].tolist() == [1, 2, 3, 4, 5]
    c = curva_captura(te, prob, ks=(1, 2, 3, 5)).set_index("k")
    assert c.loc[1, "excedencias_capturadas"] == 2 and not c.loc[1, "empate_en_corte"]
    assert c.loc[2, "excedencias_capturadas"] == pytest.approx(2.5)  # mitad de C esperado
    assert c.loc[2, "empate_en_corte"]
    assert c.loc[3, "excedencias_capturadas"] == 3
    assert c.loc[5, "pct_capturado"] == 100 and c.loc[1, "pct_azar"] == pytest.approx(20)
    mc = matriz_confusion_top(te, prob, top=1)
    assert (mc["vp"], mc["fp"], mc["fn"], mc["vn"]) == (2, 0, 1, 3)


def test_bootstrap_identicos_y_reproducible():
    p1 = _p1_sintetica()
    _, te = particion(p1, (2002, 2009), (2010, 2017))
    rng = np.random.default_rng(1)
    a = rng.random(len(te))
    probs = {"regla_simple": a, "copia": a.copy(), "otro": rng.random(len(te))}
    r1 = bootstrap_diferencia(te, probs, b=50, semilla=7)
    r2 = bootstrap_diferencia(te, probs, b=50, semilla=7)
    pd.testing.assert_frame_equal(r1, r2)
    c = r1.set_index("modelo").loc["copia"]
    assert c["dif_pr_auc"] == 0 and c["ic95_inf"] == 0 and c["ic95_sup"] == 0
    assert not c["supera_a_regla"]


def test_elegir_arbol_en_rejilla():
    p1 = _p1_sintetica()
    tr, te = particion(p1, (2002, 2009), (2010, 2017))
    h, _ = historial_suavizado(tr, te)
    hip, cv = elegir_arbol(atributos(tr, h), tr["excede"], tr["grupo_validacion"], REJILLA_CHICA)
    assert hip["max_depth"] in (2, 3) and hip["min_samples_leaf"] in (5, 10)
    assert cv["elegido"].sum() == 1 and len(cv) == 4


def test_evaluar_reproducible_y_textos():
    p1 = _p1_sintetica()
    tr, te = particion(p1, (2002, 2009), (2010, 2017))
    r1 = evaluar(tr, te, "x", b=30, rejilla=REJILLA_CHICA, n_rep_perm=2)
    r2 = evaluar(tr, te, "x", b=30, rejilla=REJILLA_CHICA, n_rep_perm=2)
    for k in ("metricas", "captura", "confusion", "errores", "importancia"):
        pd.testing.assert_frame_equal(r1[k], r2[k])
    m = r1["metricas"]
    assert set(m["modelo"]) == {"regla_simple", "arbol", "logistica", "bosque"}
    assert m["pr_auc"].between(0, 1).all()
    assert (r1["errores"]["experimento"] == "x").all()
    prior = prioridad(p1, pd.Series({f"E{i:02d}": f"Comuna{i}" for i in range(30)}))
    r1["metricas"]["supera_a_regla"] = False
    txt = texto_hallazgo(r1, prior)
    assert "El historial de cada playa basta para decidir dónde mirar" in txt
    assert "AUC" not in txt and "lift" not in txt.lower()
    assert "no medidos en 2002-2009" in txt and "volver a medirlos primero" in txt


def test_prioridad():
    p1 = pd.DataFrame({
        "id_estacion": ["A"] * 4 + ["B"] * 2 + ["C"],
        "anio": [2003, 2005, 2010, 2015, 2004, 2016, 2000],
        "excede": [1, 0, 1, 0, 0, 0, 1], "macrozona": "norte", "tipo_sitio": "abierto",
        "ventana_principal": [True] * 6 + [False]})
    t = prioridad(p1, pd.Series({"A": "Arica", "B": "Iquique"}), top=1)
    base = 2 / 6
    assert t["id_estacion"].tolist() == ["A", "B"]  # C fuera de la ventana
    a = t.iloc[0]
    assert a["riesgo_estimado"] == pytest.approx((2 + M_SUAVIZADO * base) / (4 + M_SUAVIZADO))
    assert a["ultimo_anio_excedencia"] == 2010 and a["comuna"] == "Arica" and a["prioritaria"]
    assert pd.isna(t.iloc[1]["ultimo_anio_excedencia"]) and not t.iloc[1]["prioritaria"]
    assert t["ultimo_anio_medicion"].tolist() == [2015, 2016]
    assert not t["volver_a_medir_primero"].any()
    p1.loc[p1["id_estacion"] == "B", "anio"] = [2004, 2008]
    t2 = prioridad(p1, pd.Series({"A": "Arica", "B": "Iquique"}), top=1)
    b = t2.set_index("id_estacion")
    assert b.loc["B", "volver_a_medir_primero"] and not b.loc["A", "volver_a_medir_primero"]
    assert len(t2) == 2  # no se descarta
