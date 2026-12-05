import re

import numpy as np
import pandas as pd
import pytest

from poal.analisis.config import SEMILLA
from poal.analisis.v4.p3_tendencias import (DEPENDE, EMPEORA, ESCENARIOS_P3, MEJORA, NO_EVAL,
                                            SIN, baja_en_evaluables, clasificar, evaluar_series, mann_kendall,
                                            regresion_log, tendencia_ld, tendencias_series,
                                            theil_sen)
from poal.analisis.v4.p3_textos import texto_hallazgo, texto_relevancia

ANIOS = np.arange(2002, 2018)


# --------------------------------------------------------------------------- estadística


def test_theil_sen_y_mann_kendall_recuperan_tendencia_conocida():
    rng = np.random.default_rng(SEMILLA)
    y = 20 - 0.5 * (ANIOS - 2002) + rng.normal(0, 0.3, len(ANIOS))
    pend, bajo, alto = theil_sen(ANIOS, y)
    assert pend == pytest.approx(-0.5, abs=0.1)
    assert bajo <= pend <= alto and alto < 0
    tau, p = mann_kendall(ANIOS, y)
    assert tau < -0.8 and p < 0.001


def test_mann_kendall_sin_tendencia_y_constante():
    rng = np.random.default_rng(SEMILLA)
    tau, p = mann_kendall(ANIOS, rng.normal(5, 1, len(ANIOS)))
    assert p > 0.05
    assert mann_kendall(ANIOS, np.full(len(ANIOS), 3.0)) == (0.0, 1.0)


def test_regresion_log_recupera_tasa():
    y = 100 * np.exp(-0.1 * (ANIOS - 2002))
    pend, r2, p = regresion_log(ANIOS, y)
    assert pend == pytest.approx(-0.1) and r2 == pytest.approx(1.0)
    assert np.isnan(regresion_log(ANIOS, np.r_[0.0, y[1:]])[0])


def test_tendencias_series_signo_y_evaluable():
    rng = np.random.default_rng(SEMILLA)
    filas = []
    for a in ANIOS:
        filas.append(("E1", "v", a, 30 - a + 2000 + rng.normal(0, 0.2)))  # baja
        filas.append(("E2", "v", a, 5 + rng.normal(0, 1)))               # plana
    for a in ANIOS[:5]:
        filas.append(("E3", "v", a, 10 - a + 2000))                      # < 8 años
    anual = pd.DataFrame(filas, columns=["id_estacion", "variable", "anio", "valor"])
    t = tendencias_series(anual).set_index("id_estacion")
    assert t.loc["E1", "signo"] == -1 and t.loc["E1", "q_mk"] < 0.05
    assert t.loc["E2", "signo"] == 0
    assert not t.loc["E3", "evaluable"] and np.isnan(t.loc["E3", "signo"])


# --------------------------------------------------------------------------- categorías


def _tend(signos: dict[str, list]) -> pd.DataFrame:
    filas = []
    for est, ss in signos.items():
        for esc, sg in zip(ESCENARIOS_P3, ss):
            filas.append(dict(id_estacion=est, variable="v", escenario=esc, signo=sg))
    return pd.DataFrame(filas)


def test_clasificar_categorias():
    n = np.nan
    c = clasificar(_tend({"A": [-1] * 5, "B": [1] * 5, "C": [0] * 5, "D": [-1, -1, 0, -1, -1],
                          "E": [-1, -1, -1, n, -1], "F": [0, 0, 0, n, 0],
                          "G": [-1, 1, n, n, n]})).set_index("id_estacion")
    assert c.loc["A", "categoria"] == MEJORA
    assert c.loc["B", "categoria"] == EMPEORA
    assert c.loc["C", "categoria"] == SIN
    assert c.loc["D", "categoria"] == DEPENDE
    assert c.loc["E", "categoria"] == NO_EVAL and c.loc["E", "sentido_evaluables"] == "baja"
    assert c.loc["F", "categoria"] == NO_EVAL
    assert c.loc["G", "categoria"] == DEPENDE  # discrepan aunque no sean los 5
    assert c.loc["E", "n_evaluables"] == 4


# --------------------------------------------------------------------------- series sintéticas


def _vista(semilla: int = SEMILLA) -> tuple[pd.DataFrame, pd.Series]:
    """Tres series: 'real' (baja de verdad, todo detectado), 'artefacto' (todo censurado
    salvo un dato, con LD que cae de 50 a 0,05) y 'metodo' (cae 2002-04 y luego plana)."""
    rng = np.random.default_rng(semilla)
    filas = []
    lds = np.geomspace(50, 0.05, len(ANIOS))
    # 2005-2017 plana: ruido fijo sin tendencia (13 años)
    ruido_post = np.r_[0, 0, 0, 0.5, -0.3, 0.2, -0.6, 0.4, 0.1, -0.2, 0.3, -0.5, 0.0, 0.2, -0.4,
                       0.1]
    for i, a in enumerate(ANIOS):
        for k in range(3):
            fecha = pd.Timestamp(int(a), 2 + 3 * k, 15)
            filas.append(("real", "zinc_total", fecha, a, 40 - 2 * i + rng.normal(0, 0.5),
                          np.nan, "ninguna"))
            det = i == 7 and k == 0
            filas.append(("artefacto", "plomo_total", fecha, a, 30.0 if det else np.nan,
                          np.nan if det else lds[i], "ninguna" if det else "izq"))
            base = {0: 20, 1: 15, 2: 10}.get(i, 3 + ruido_post[i])
            filas.append(("metodo", "cobre_total", fecha, a, base + 0.01 * k,
                          np.nan, "ninguna"))
    v = pd.DataFrame(filas, columns=["id_estacion", "variable", "fecha", "anio", "valor", "ld",
                                     "censura"])
    v["cuerpo_agua"] = "Bahía " + v["id_estacion"]
    v["laboratorio_norm"] = "SGS"
    v["id_fila"] = np.arange(len(v))
    v["ld_no_informativo"] = False
    oficial = v["valor"].where(v["censura"] != "izq", v["ld"] / 2)
    return v, oficial


ATR = pd.DataFrame({"macrozona": ["norte", "sur", "centro"], "tipo_sitio": "abierto"},
                   index=pd.Index(["real", "artefacto", "metodo"], name="id_estacion"))


@pytest.fixture(scope="module")
def res():
    v, of = _vista()
    return evaluar_series(v, of, atributos=ATR)


def test_ld_que_baja_en_serie_censurada_es_artefacto_y_no_mejora_creible(res):
    s = res["series"].set_index("id_estacion")
    assert s.loc["artefacto", "mejora_oficial"]           # el archivo oficial "mejora"
    assert s.loc["artefacto", "posible_artefacto_ld"]
    assert s.loc["artefacto", "pct_censura"] > 0.5
    assert not s.loc["artefacto", "mejora_creible"]
    assert not s.loc["artefacto", "mejora_creible_relajada"]


def test_tendencia_ld_regla():
    v, _ = _vista()
    t = tendencia_ld(v).set_index("id_estacion")
    assert t.loc["artefacto", "pendiente_ld"] < 0 and t.loc["artefacto", "ld_cae"]
    assert not t.loc["real", "ld_cae"]  # sin censurados: sin LD


def test_mejora_real_es_creible(res):
    s = res["series"].set_index("id_estacion")
    assert s.loc["real", "categoria"] == MEJORA
    assert s.loc["real", "sigue_bajando_post"]
    assert s.loc["real", "mejora_creible"]


def test_caida_solo_antes_de_2005_es_posible_cambio_metodo(res):
    s = res["series"].set_index("id_estacion")
    assert s.loc["metodo", "categoria"] == MEJORA
    assert s.loc["metodo", "posible_cambio_metodo"]
    assert not s.loc["metodo", "mejora_creible"]


def test_resumenes_cuadran(res):
    s = res["series"]
    r = res["resumen_categorias"].iloc[0]
    assert r["n_series"] == len(s) == 3
    assert r["mejora_creible"] == 1
    assert res["resumen_variable"]["n_series"].sum() == 3
    assert res["resumen_macrozona"]["n_series"].sum() == 3
    raz = res["mejoras_oficial_razones"].set_index("razon")["n"]
    assert raz["mejoras en el archivo oficial"] == int(s["mejora_oficial"].sum())
    assert res["mejoras_oficial"]["n"].sum() == int(s["mejora_oficial"].sum())


def test_reproducible():
    v, of = _vista()
    a = evaluar_series(v, of, atributos=ATR)
    b = evaluar_series(v.copy(), of.copy(), atributos=ATR)
    for k in a:
        pd.testing.assert_frame_equal(a[k], b[k])


def test_periodo_post_recalcula_ld_comun():
    """recensura en 2005-2017 usa el LD común del subconjunto, no el de 2002-2017."""
    v, of = _vista()
    from poal.analisis.v4.p3_tendencias import tendencias_escenarios
    t = tendencias_escenarios(v, of, (2005, 2017), escenarios=("recensura",))
    assert set(t["periodo"]) == {"2005-2017"}
    assert len(t) == 3


# --------------------------------------------------------------------------- textos

JERGA = [r"theil", r"\bsen\b", r"mann", r"kendall", r"\bLD\b", r"benjamini", r"\bfdr\b",
         r"p-?valor", r"\bq\b", r"censur", r"escenario", r"regresi", r"signific", r"mediana",
         r"pendiente", r"\bIC\b"]


def _frases(texto: str) -> list[str]:
    parrafo = texto.split("\n\n")[1]
    return [f for f in re.split(r"(?<=[.!?])\s+", parrafo.strip()) if f]


def _revisar_hallazgo(texto: str):
    parrafo = texto.split("\n\n")[1]
    assert 3 <= len(_frases(texto)) <= 5
    assert "{" not in texto and "}" not in texto
    for j in JERGA:
        assert not re.search(j, parrafo, flags=re.IGNORECASE), j


def test_hallazgo_con_mejora_creible(res):
    h = texto_hallazgo(res)
    _revisar_hallazgo(h)
    assert "zinc" in h  # la mejora creíble sintética
    assert "{" not in texto_relevancia(res) and "}" not in texto_relevancia(res)


def test_hallazgo_sin_mejoras_creibles():
    v, of = _vista()
    v = v[v["id_estacion"] != "real"]
    r = evaluar_series(v, of.loc[v.index], atributos=ATR)
    h = texto_hallazgo(r)
    _revisar_hallazgo(h)
    assert "no se puede afirmar" in h
    for sec in ("(a)", "(b)", "(c)", "(d)", "(e)"):
        assert sec in texto_relevancia(r)


# --------------------------------------------------------------------------- reglas de la revisión


def _vista_recensura() -> tuple[pd.DataFrame, pd.Series]:
    """'baja': 1 de 3 muestras censurada con LD que cae de 2 a 0,5 (caída significativa), y
    detectados muy por encima del LD que bajan de 100 a 25: baja también con el LD común."""
    filas = []
    lds = np.linspace(2, 0.5, len(ANIOS))
    for i, a in enumerate(ANIOS):
        for k in range(3):
            fecha = pd.Timestamp(int(a), 2 + 3 * k, 15)
            cens = k == 0
            filas.append(("baja", "n_amonio", fecha, a, np.nan if cens else 100 - 5 * i + k,
                          lds[i] if cens else np.nan, "izq" if cens else "ninguna"))
    v = pd.DataFrame(filas, columns=["id_estacion", "variable", "fecha", "anio", "valor", "ld",
                                     "censura"])
    v["cuerpo_agua"] = "Bahía"
    v["laboratorio_norm"] = "SGS"
    v["id_fila"] = np.arange(len(v))
    v["ld_no_informativo"] = False
    return v, v["valor"].where(v["censura"] != "izq", v["ld"] / 2)


def test_ld_que_cae_no_es_artefacto_si_baja_con_ld_comun():
    v, of = _vista_recensura()
    r = evaluar_series(v, of)
    s = r["series"].set_index("id_estacion").loc["baja"]
    assert s["ld_cae"] and s["baja_recensura"]
    assert not s["posible_artefacto_ld"] and s["artefacto_quitado_por_recensura"]
    assert s["mejora_creible"]  # todo detectado bajando y sigue en 2005-2017


def test_artefacto_se_mantiene_si_no_baja_con_ld_comun(res):
    s = res["series"].set_index("id_estacion").loc["artefacto"]
    assert s["ld_cae"] and not s["baja_recensura"] and s["posible_artefacto_ld"]


def test_relajado_exige_tres_evaluables():
    n = np.nan
    t = _tend({"A": [-1, n, n, n, n], "B": [-1, -1, -1, n, n], "C": [-1, -1, n, n, n],
               "D": [-1, -1, 0, n, -1]})
    c = clasificar(t).set_index("id_estacion")
    b = baja_en_evaluables(c)
    assert not b["A"]  # solo oficial: no cuenta
    assert b["B"] and not b["C"] and not b["D"]
    v, of = _vista()
    r = evaluar_series(v, of, atributos=ATR)
    s = r["series"]
    sens = r["sensibilidad_sin_na"].set_index("variable")
    assert sens.loc["total", "n_baja_en_evaluables"] == int(s["baja_en_evaluables"].sum())
    assert (s.loc[s["baja_en_evaluables"], "n_evaluables"] >= 3).all()
