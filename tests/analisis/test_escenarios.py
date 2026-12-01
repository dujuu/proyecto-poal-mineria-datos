import numpy as np
import pandas as pd
import pytest

from poal.analisis.escenarios import (aplicar_escenario, fraccion_censura, ld_comun, recensurar,
                                      valor_escenario, variables_binarias)

nan = np.nan
CASOS = [(0.5, nan, "ninguna"), (nan, 2.0, "izq"), (1600.0, nan, "der")]


@pytest.mark.parametrize("esc,esperado", [
    ("ld", [0.5, 2.0, 1600]), ("ld2", [0.5, 1.0, 1600]), ("ldraiz2", [0.5, 2 / np.sqrt(2), 1600]),
    ("na", [0.5, nan, 1600])])
def test_escenarios_deterministas(hacer_muestras, esc, esperado):
    m = hacer_muestras(coliformes_fecales=CASOS)
    r = aplicar_escenario(m, esc, ["coliformes_fecales"], binarias=[])
    np.testing.assert_allclose(r.coliformes_fecales, esperado)


def test_binario_solo_en_variables_muy_censuradas(hacer_muestras):
    m = hacer_muestras(mercurio_disuelto=[(nan, .1, "izq")] * 9 + [(0.3, nan, "ninguna")],
                       cobre_total=[(1.0, nan, "ninguna")] * 9 + [(nan, 2.0, "izq")])
    frac = fraccion_censura(m, ["mercurio_disuelto", "cobre_total"])
    b = variables_binarias(frac)
    assert b == ["mercurio_disuelto"]
    r = aplicar_escenario(m, "binario", ["mercurio_disuelto", "cobre_total"], b)
    assert set(r.mercurio_disuelto) == {0.0, 1.0} and r.cobre_total.iloc[-1] == 1.0


def test_binarias_es_parametro_no_se_recalcula(hacer_muestras):
    m = hacer_muestras(cobre_total=[(nan, 2.0, "izq")] * 10)
    r = aplicar_escenario(m, "binario", ["cobre_total"], binarias=[])
    assert (r.cobre_total == 1.0).all()


def test_fraccion_censura_cuenta_solo_medidas_y_ldni(hacer_muestras):
    m = hacer_muestras(cobre_total=[(1.0, nan, "ninguna"), (nan, 2.0, "izq"),
                                    (nan, 2.0, "izq"), (5.0, nan, "der")], contexto=None)
    m = m.iloc[:4].copy()
    m.loc[m.index[3], "cobre_total__cens"] = nan
    m.loc[m.index[2], "cobre_total__ldni"] = True
    f = fraccion_censura(m, ["cobre_total"]).iloc[0]
    assert (f.n, f.n_izq, f.n_der, f.n_ld_no_informativo) == (3, 2, 0, 1)
    assert f.pct_izq == pytest.approx(2 / 3)


@pytest.mark.parametrize("esc", ["ld", "ld2", "binario"])
def test_ld_no_informativo_es_nan_en_todos(hacer_muestras, esc):
    m = hacer_muestras(cobre_total=[(nan, 9.0, "izq"), (nan, 2.0, "izq"), (1.0, nan, "ninguna")])
    m.loc[0, "cobre_total__ldni"] = True
    r = aplicar_escenario(m, esc, ["cobre_total"], binarias=["cobre_total"])
    assert np.isnan(r.cobre_total.iloc[0]) and not np.isnan(r.cobre_total.iloc[1])


def test_escenario_desconocido_falla(hacer_muestras):
    m = hacer_muestras(cobre_total=CASOS)
    with pytest.raises(ValueError, match="marciano"):
        aplicar_escenario(m, "marciano", ["cobre_total"], binarias=[])


def test_no_modifica_entrada(hacer_muestras):
    m = hacer_muestras(cobre_total=CASOS)
    copia = m.copy()
    aplicar_escenario(m, "ld2", ["cobre_total"], binarias=[])
    assert m.equals(copia)


def test_recensura():
    valor = pd.Series([3.0, 20.0, nan, nan, 1600.0, nan])
    ld = pd.Series([nan, nan, 5.0, 50.0, nan, nan])
    cens = pd.Series(["ninguna", "ninguna", "izq", "izq", "der", "ninguna"])
    r = recensurar(valor, ld, cens, ld_comun=10.0)
    np.testing.assert_allclose(r, [5.0, 20.0, 5.0, nan, 1600.0, nan])


def test_aplicar_escenario_recensura_usa_p95_de_los_ld_censurados(hacer_muestras):
    filas = [(nan, float(ld), "izq") for ld in range(1, 21)] + [(3.0, nan, "ninguna"),
                                                                 (50.0, nan, "ninguna")]
    m = hacer_muestras(cobre_total=filas)
    p95 = np.percentile(np.arange(1, 21), 95)
    r = aplicar_escenario(m, "recensura", ["cobre_total"], binarias=[])
    esperado = [p95 / 2] * 19 + [nan, p95 / 2, 50.0]
    np.testing.assert_allclose(r.cobre_total, esperado)


def test_valor_escenario_por_serie_respeta_ld_no_informativo():
    r = valor_escenario(pd.Series([nan, 4.0]), pd.Series([2.0, nan]),
                        pd.Series(["izq", "ninguna"]), "ld",
                        ldni=pd.Series([True, False]))
    assert np.isnan(r.iloc[0]) and r.iloc[1] == 4.0


def test_ld_comun_excluye_ld_no_informativo(hacer_muestras):
    ld = pd.Series([1.0] * 19 + [50.0])
    cens = pd.Series(["izq"] * 20)
    ldni = pd.Series([False] * 19 + [True])
    assert ld_comun(ld, cens) > 1.0
    assert ld_comun(ld, cens, ldni=ldni) == 1.0
    m = hacer_muestras(cobre_total=[(nan, l, "izq") for l in ld] + [(3.0, nan, "ninguna")])
    m.loc[19, "cobre_total__ldni"] = True
    r = aplicar_escenario(m, "recensura", ["cobre_total"], binarias=[])
    np.testing.assert_allclose(r.cobre_total, [0.5] * 19 + [nan, 3.0])
