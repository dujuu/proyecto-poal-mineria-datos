import numpy as np
import pandas as pd
import pytest

from poal.analisis.datos import (asignar_periodo, cargar_larga, cargar_muestras,
                                 filtrar_ventana, variables_en)
from poal.rutas import LARGA, MUESTRAS

nan = np.nan


def test_cargar_muestras_tipos(tmp_path, hacer_muestras):
    hacer_muestras(cobre_total=[(1.2, nan, "ninguna")]).to_csv(tmp_path / "m.csv", index=False)
    m = cargar_muestras(tmp_path / "m.csv")
    assert m["cobre_total__valor"].dtype == float and m.fecha.dtype.kind == "M"
    assert m.zona_sacrificio.dtype == bool and m.anio.iloc[0] == 2010
    assert m["cobre_total__ld"].dtype == float
    assert m["cobre_total__cens"].dtype == "category"
    assert m["cobre_total__ldni"].dtype == "boolean"
    assert m.ventana_principal.dtype == bool and m.es_superficie_0m.dtype == bool


def test_cargar_muestras_conserva_nan_sin_medir(tmp_path, hacer_muestras):
    hacer_muestras(a=[(1.0, nan, "ninguna")], b=[(2.0, nan, "izq"), (nan, nan, nan)]) \
        .to_csv(tmp_path / "m.csv", index=False)
    m = cargar_muestras(tmp_path / "m.csv")
    assert m["b__cens"].isna().tolist() == [False, True]
    assert set(m["b__cens"].cat.categories) == {"ninguna", "izq", "der"}


def test_cargar_larga_columnas(tmp_path):
    pd.DataFrame({"a": [1], "b": [2]}).to_csv(tmp_path / "l.csv", index=False)
    assert list(cargar_larga(tmp_path / "l.csv", columnas=["b"]).columns) == ["b"]


def test_variables_en_exige_las_tres_columnas(hacer_muestras):
    m = hacer_muestras(cobre_total=[(1.0, nan, "ninguna")]).assign(zinc_total__valor=1.0)
    assert variables_en(m) == ["cobre_total"]


@pytest.mark.parametrize("anio,sgs,ventana,esperado", [
    (2004, True, "entrenamiento_rq3", False), (2006, True, "entrenamiento_rq3", True),
    (2020, False, "post2017", True), (1995, False, "principal", False)])
def test_filtrar_ventana(hacer_muestras, anio, sgs, ventana, esperado):
    m = hacer_muestras(
        {"fecha": [pd.Timestamp(anio, 6, 15)], "laboratorio_norm": ["SGS" if sgs else "ANAM"],
         "ventana_principal": [sgs]}, cobre_total=[(1.0, nan, "ninguna")])
    assert len(filtrar_ventana(m, ventana)) == (1 if esperado else 0)


def test_ventana_desconocida_falla(hacer_muestras):
    with pytest.raises(ValueError, match="xyz"):
        filtrar_ventana(hacer_muestras(), "xyz")


def test_asignar_periodo():
    assert asignar_periodo(pd.Series([1995, 2002, 2013, 2017, 2018, 2021])).tolist() == \
        ["P0a", "P1", "P3", "P4", None, "P5"]


@pytest.mark.lento
def test_datos_reales():
    m = cargar_muestras()
    assert len(m) == 5521
    vs = variables_en(m)
    assert "coliformes_fecales" in vs and "cobre_disuelto" in vs
    assert len(filtrar_ventana(m, "principal")) == 3362
    assert len(cargar_larga(columnas=None)) > 0
