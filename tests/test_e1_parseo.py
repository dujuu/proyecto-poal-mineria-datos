import numpy as np
import pandas as pd
import pytest

from poal.e1_parseo import parsear_valores
from poal.registro import Registro

nan = np.nan


@pytest.mark.parametrize("lab,crit,op,valor,ld,cens", [
    ("<0.05", "0.025", "<", nan, 0.05, "izq"),
    (">1600", "800", ">", 1600.0, nan, "der"),
    ("<4e-005", "0.0", "<", nan, 4e-5, "izq"),
    ("0.82", "0.82", "=", 0.82, nan, "ninguna"),
])
def test_parseo_operadores(df_crudo_mini, lab, crit, op, valor, ld, cens):
    df = parsear_valores(df_crudo_mini(valor_lab=lab, valor_criterio=crit), Registro())
    assert df.operador.iloc[0] == op
    assert df.censura.iloc[0] == cens
    assert (np.isnan(df.valor.iloc[0]) and np.isnan(valor)) or df.valor.iloc[0] == pytest.approx(valor)
    assert (np.isnan(df.ld.iloc[0]) and np.isnan(ld)) or df.ld.iloc[0] == pytest.approx(ld)
    assert not df.decimal_corregido.iloc[0]


def test_decimal_perdido_se_corrige_con_criterio(df_crudo_mini):
    df = parsear_valores(df_crudo_mini(parametro="Amonio", valor_lab="1846",
                                       valor_criterio="1.846", unidad="mg/L"), Registro())
    assert df.valor.iloc[0] == pytest.approx(1.846) and df.decimal_corregido.iloc[0]


def test_mayor_que_en_no_coliforme_queda_censura_der(df_crudo_mini):
    df = parsear_valores(df_crudo_mini(parametro="Cobre Total", valor_lab=">500"), Registro())
    assert df.censura.iloc[0] == "der" and df.valor.iloc[0] == 500


def test_registra_reglas_incluso_con_cero_y_no_muta(df_crudo_mini):
    entrada = df_crudo_mini(valor_lab=["1846", "<0.1", ">1600", "2"],
                            valor_criterio=["1.846", "0.05", "800", "2"])
    copia = entrada.copy()
    reg = Registro()
    df = parsear_valores(entrada, reg)
    pd.testing.assert_frame_equal(entrada, copia)
    r = reg.a_dataframe().set_index("regla")
    assert (r.etapa == "E1").all()
    assert r.loc["censura_izq", "n_filas"] == 1
    assert r.loc["censura_der", "n_filas"] == 1
    assert r.loc["decimal_corregido", "n_filas"] == 1
    assert df.decimal_corregido.sum() == 1
    reg2 = Registro()
    parsear_valores(df_crudo_mini(), reg2)
    assert set(reg2.a_dataframe().regla) == {"censura_izq", "censura_der", "decimal_corregido"}


def test_valor_no_parseable_falla(df_crudo_mini):
    with pytest.raises(ValueError, match="abc"):
        parsear_valores(df_crudo_mini(valor_lab="abc"), Registro())
