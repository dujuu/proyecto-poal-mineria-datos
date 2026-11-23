import numpy as np
import pandas as pd
import pytest

from conftest import R, parsear
from poal.e2_enriquecimiento import enriquecer
from poal.e3_armonizacion import armonizar
from poal.e4_duplicados import resolver_duplicados


def _e3(df, cat):
    df = df.assign(id_fila=range(1, len(df) + 1))
    return armonizar(enriquecer(parsear(df), cat, R()), cat, R())


def _e4(df, cat, reg=None):
    reg = reg if reg is not None else R()
    return resolver_duplicados(_e3(df, cat), reg), reg


def _n(reg, regla):
    log = reg.a_dataframe()
    return int(log.loc[(log.etapa == "E4") & (log.regla == regla), "n_filas"].sum())


def test_exactos_duplicados_se_eliminan(hacer_filas, cat):
    df, reg = _e4(hacer_filas(valor_lab=["1.2", "1.2"], valor_criterio=["1.2", "1.2"]), cat)
    assert len(df) == 1 and df.replicas.iloc[0] == 1 and df.id_fila.iloc[0] == 1
    assert df.ids_fusionados.iloc[0] == "2"
    assert _n(reg, "duplicados_exactos") == 1


def test_exacto_gana_a_censurado(hacer_filas, cat):
    df, reg = _e4(hacer_filas(valor_lab=["0.89", "<10"], valor_criterio=["0.89", "10"],
                              parametro="Coliformes Fecales", unidad="NMP/100 ml",
                              cod_informe=["a", "b"]), cat)
    assert len(df) == 1 and df.censura.iloc[0] == "ninguna" and df.valor.iloc[0] == pytest.approx(0.89)
    assert _n(reg, "conflicto_exacto_vs_censurado") == 1
    assert df.ids_fusionados.iloc[0] == "2"


def test_censurados_gana_menor_ld(hacer_filas, cat):
    df, reg = _e4(hacer_filas(valor_lab=["<10", "<0.05"], valor_criterio=["10", "0.05"],
                              cod_informe=["a", "b"]), cat)
    assert len(df) == 1 and df.ld.iloc[0] == pytest.approx(0.05)
    assert _n(reg, "conflicto_censurados") == 1


def test_exactos_distintos_mediana_y_replicas(hacer_filas, cat):
    df, reg = _e4(hacer_filas(valor_lab=["0.05", "0.06"], valor_criterio=["0.05", "0.06"],
                              cod_informe=["a", "b"]), cat)
    assert len(df) == 1 and df.valor.iloc[0] == pytest.approx(0.055) and df.replicas.iloc[0] == 2
    assert _n(reg, "replicas_mediana") == 1
    assert df.ids_fusionados.iloc[0] == "2"


def test_excluidas_pasan_sin_tocar(hacer_filas, cat):
    d3 = _e3(hacer_filas(valor_lab=["0.05", "0.06"], valor_criterio=["0.05", "0.06"],
                         cod_informe=["a", "b"]), cat)
    d3["excluida"] = [True, False]
    d3["motivo_exclusion"] = ["x", ""]
    reg = R()
    df = resolver_duplicados(d3, reg)
    assert len(df) == 2 and df.replicas.tolist() == [1, 1]
    assert _n(reg, "replicas_mediana") == 0


def test_der_se_conserva_sobre_exacto(hacer_filas, cat):
    df, reg = _e4(hacer_filas(valor_lab=[">1600", "900", "800"], valor_criterio=["1600", "900", "800"],
                              parametro="Coliformes Fecales", unidad="NMP/100 ml",
                              cod_informe=["a", "b", "c"]), cat)
    assert len(df) == 1 and df.censura.iloc[0] == "der" and df.replicas.iloc[0] == 1
    assert _n(reg, "conflicto_der") == 2
    assert df.ids_fusionados.iloc[0] == "2,3"


def test_entradas_no_mutadas_y_cero_registrado(hacer_filas, cat):
    d3 = _e3(hacer_filas(), cat)
    copia = d3.copy()
    reg = R()
    df = resolver_duplicados(d3, reg)
    pd.testing.assert_frame_equal(d3, copia)
    assert df.replicas.dtype.kind == "i" and df.ids_fusionados.iloc[0] == ""
    log = reg.a_dataframe()
    assert set(log.regla) == {"duplicados_exactos", "conflicto_exacto_vs_censurado",
                              "conflicto_censurados", "replicas_mediana", "conflicto_der",
                              "formas_equivalentes_fusionadas"}
    assert log.n_filas.sum() == 0


def test_claves_distintas_no_se_fusionan(hacer_filas, cat):
    df, _ = _e4(hacer_filas(profundidad=["0.0", "5.0"], cod_informe=["a", "b"]), cat)
    assert len(df) == 2


def test_formas_equivalentes_no_son_replicas(hacer_filas, cat):
    df, reg = _e4(hacer_filas(parametro=["Nitrato", "Nitrógeno Nitrato", "Nitrato"],
                              valor_lab=["4.427", "1.0", "4.5"], valor_criterio=["4.427", "1.0", "4.5"],
                              unidad="mg/L", cod_informe=["a", "b", "c"]), cat)
    assert len(df) == 1 and df.fusion_formas.iloc[0] and df.replicas.iloc[0] == 3
    assert _n(reg, "formas_equivalentes_fusionadas") == 1 and _n(reg, "replicas_mediana") == 1


def test_replicas_mismo_parametro_sin_fusion_formas(hacer_filas, cat):
    df, reg = _e4(hacer_filas(valor_lab=["0.05", "0.06"], valor_criterio=["0.05", "0.06"],
                              cod_informe=["a", "b"]), cat)
    assert not df.fusion_formas.iloc[0]
    assert _n(reg, "formas_equivalentes_fusionadas") == 0


def test_dos_der_gana_la_mayor_cota(hacer_filas, cat):
    df, reg = _e4(hacer_filas(valor_lab=[">900", ">1600"], valor_criterio=["900", "1600"],
                              parametro="Coliformes Fecales", unidad="NMP/100 ml",
                              cod_informe=["a", "b"]), cat)
    assert len(df) == 1 and df.censura.iloc[0] == "der" and df.valor.iloc[0] == 1600
    assert _n(reg, "conflicto_der") == 1
