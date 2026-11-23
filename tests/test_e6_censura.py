import numpy as np
import pandas as pd
import pytest

from conftest import R
from poal.e6_censura import METODOS_CENSURA, aplicar_censura, marcar_ld_no_informativo

nan = np.nan


@pytest.mark.parametrize("metodo,esperado", [
    ("ld", [0.5, 2.0]), ("ld2", [0.5, 1.0]), ("ldraiz2", [0.5, 2 / np.sqrt(2)]),
    ("binario", [1.0, 0.0]), ("na", [0.5, nan])])
def test_aplicar_censura(metodo, esperado):
    r = aplicar_censura(pd.Series([0.5, nan]), pd.Series([nan, 2.0]),
                        pd.Series(["ninguna", "izq"]), metodo)
    np.testing.assert_allclose(r, esperado)


@pytest.mark.parametrize("metodo", METODOS_CENSURA)
def test_anulados_son_nan_en_todo_metodo(metodo):
    r = aplicar_censura(pd.Series([nan]), pd.Series([nan]), pd.Series(["ninguna"]), metodo)
    assert r.isna().all()


def test_censura_der_devuelve_valor_y_binario_uno():
    args = (pd.Series([1600.0]), pd.Series([nan]), pd.Series(["der"]))
    assert aplicar_censura(*args, "ld")[0] == 1600.0
    assert aplicar_censura(*args, "binario")[0] == 1.0


def test_conserva_indice_y_no_muta():
    idx = [10, 20]
    v, l, c = (pd.Series([0.5, nan], index=idx), pd.Series([nan, 2.0], index=idx),
               pd.Series(["ninguna", "izq"], index=idx))
    r = aplicar_censura(v, l, c, "ld2")
    assert list(r.index) == idx and r.dtype == float
    assert v.isna().tolist() == [False, True]


def test_metodo_desconocido_falla():
    with pytest.raises(ValueError, match="ldraiz2"):
        aplicar_censura(pd.Series([1.0]), pd.Series([nan]), pd.Series(["ninguna"]), "otro")


def _df(exactos, censurados, lab="SGS", excl_exactos=()):
    filas = [dict(valor=v, ld=nan, censura="ninguna", excluida=False) for v in exactos]
    filas += [dict(valor=nan, ld=v, censura="izq", excluida=False) for v in censurados]
    df = pd.DataFrame(filas)
    df["excluida"] = df["excluida"].astype(bool)
    df["id_fila"], df["id_estacion"], df["fecha"] = range(len(df)), "E1", "2010-01-01"
    df["variable"], df["matriz"], df["laboratorio_norm"] = "cobre_total", "agua_mar", lab
    return df


def _n(reg, regla):
    log = reg.a_dataframe()
    return int(log.loc[(log.etapa == "E6") & (log.regla == regla), "n_filas"].sum())


def test_ld_alto_no_informativo():
    df = _df([1.0, 1.2, 1.4, 1.6, 2.0, 1.4], [10.0, 0.05])
    reg = R()
    out = marcar_ld_no_informativo(df, reg)
    assert out["ld_no_informativo"].tolist() == [False] * 6 + [True, False]
    assert _n(reg, "ld_no_informativo") == 1
    assert _n(reg, "ld_sin_referencia") == 0


def test_comparacion_estricta_con_p75():
    df = _df([1, 2, 3, 4, 5], [4.0, 4.0001])  # P75 = 4
    out = marcar_ld_no_informativo(df, R())
    assert out["ld_no_informativo"].tolist()[-2:] == [False, True]


def test_grupo_con_menos_de_5_exactos_sin_referencia():
    df = _df([1.0, 1.2, 1.4, 1.6], [10.0])
    reg = R()
    out = marcar_ld_no_informativo(df, reg)
    assert not out["ld_no_informativo"].any()
    assert _n(reg, "ld_sin_referencia") == 1


def test_p75_por_laboratorio_y_excluidas_no_cuentan():
    a = _df([1.0] * 5, [10.0], lab="SGS")
    b = _df([100.0] * 5, [10.0], lab="OTRO")
    df = pd.concat([a, b], ignore_index=True)
    out = marcar_ld_no_informativo(df, R())
    assert out.loc[5, "ld_no_informativo"] and not out.loc[11, "ld_no_informativo"]
    # excluidas fuera del P75: 5 exactos altos excluidos no suben la referencia
    c = _df([1.0] * 5 + [500.0] * 5, [10.0])
    c.loc[5:9, "excluida"] = True
    assert marcar_ld_no_informativo(c, R()).loc[10, "ld_no_informativo"]


def test_no_muta_entrada():
    df = _df([1.0] * 5, [10.0])
    antes = df.copy()
    marcar_ld_no_informativo(df, R())
    pd.testing.assert_frame_equal(df, antes)


def test_binario_nan_donde_censura_nan():
    r = aplicar_censura(pd.Series([0.5, nan, nan]), pd.Series([nan, 2.0, nan]),
                        pd.Series(["ninguna", "izq", nan]), "binario")
    assert r[:2].tolist() == [1.0, 0.0] and np.isnan(r[2])


@pytest.mark.parametrize("metodo", METODOS_CENSURA)
def test_todo_metodo_nan_donde_censura_nan(metodo):
    r = aplicar_censura(pd.Series([nan]), pd.Series([nan]), pd.Series([nan]), metodo)
    assert r.isna().all()


def test_excluida_no_es_ld_no_informativo():
    df = _df([1.0] * 5, [10.0, 10.0])
    df.loc[6, "excluida"] = True
    out = marcar_ld_no_informativo(df, R())
    assert out["ld_no_informativo"].tolist()[-2:] == [True, False]
