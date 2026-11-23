import pandas as pd

from poal.registro import Registro


def test_registro_acumula_y_exporta():
    r = Registro()
    r.agregar("E4", "duplicados_exactos", 1950)
    r.agregar("E5", "ceros_relleno", 0)
    t = r.a_dataframe()
    assert list(t.columns) == ["etapa", "regla", "n_filas", "ejemplos"]
    assert t.n_filas.tolist() == [1950, 0]
    assert "| E4 | duplicados_exactos | 1950 |" in r.a_markdown()


def test_registro_ejemplos_hasta_3_filas():
    r = Registro()
    ej = pd.DataFrame({"id_fila": [1, 2, 3, 4], "x": list("abcd")})
    r.agregar("E1", "regla", 4, ej)
    texto = r.a_dataframe().ejemplos.iloc[0]
    assert "id_fila=3" in texto and "id_fila=4" not in texto
    assert r.a_markdown().startswith("| etapa | regla | n_filas | ejemplos |")


def test_registro_vacio():
    r = Registro()
    assert list(r.a_dataframe().columns) == ["etapa", "regla", "n_filas", "ejemplos"]
    assert r.a_markdown().startswith("| etapa | regla | n_filas | ejemplos |")
