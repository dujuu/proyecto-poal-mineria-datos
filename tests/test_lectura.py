import pytest

from poal.lectura import leer_original, verificar_hash
from poal.rutas import CRUDO


@pytest.mark.lento
def test_leer_original_forma_y_tipos():
    df = leer_original(CRUDO)
    assert df.shape == (163066, 20)          # 19 originales + id_fila
    assert df.columns[0] == "region"          # sin BOM pegado
    assert (df.drop(columns="id_fila").dtypes == object).all()
    assert df.id_fila.iloc[0] == 1 and df.id_fila.is_unique


def test_verificar_hash_falla(tmp_path):
    f = tmp_path / "x.csv"
    f.write_text("a")
    with pytest.raises(ValueError, match="hash"):
        verificar_hash(f, "0" * 64)


def test_verificar_hash_ok(tmp_path):
    f = tmp_path / "x.csv"
    f.write_text("a")
    esperado = "ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb"
    assert verificar_hash(f, esperado) == esperado


def test_leer_original_conserva_vacios_y_texto(tmp_path):
    f = tmp_path / "m.csv"
    f.write_bytes("﻿a;b\nNA;\n1,5;x\n".encode("utf-8"))
    df = leer_original(f)
    assert list(df.columns) == ["a", "b", "id_fila"]
    assert df.a.tolist() == ["NA", "1,5"]      # "NA" no se convierte en NaN
    assert df.b.tolist() == ["", "x"]      # vacío queda como "", no NaN
    assert df.id_fila.tolist() == [1, 2]


def test_conftest_df_crudo_mini(df_crudo_mini):
    df = df_crudo_mini(parametro=["Cobre Total", "Plomo Total"])
    assert len(df) == 2 and df.shape[1] == 19
    assert df.cod_estacion.unique().tolist() == ["010-A-Ar"]
