import pytest

from poal.pipeline import ejecutar


@pytest.mark.lento
def test_pipeline_completo_datos_reales(tmp_path):
    r = ejecutar(salida=tmp_path)
    L, A = r["larga"], r["ancha"]
    reglas = r["registro"].set_index("regla")
    assert reglas.loc["duplicados_exactos", "n_filas"] == 1950
    assert reglas.loc["decimal_corregido", "n_filas"] == 349
    assert not ((L.matriz == "Agua de Mar") & L.unidad_canonica.isin(["mg/kg", "%"])).any()
    sgs_hg = L[(L.variable == "mercurio_disuelto") & (L.laboratorio_norm == "SGS") & (L.censura == "ninguna")]
    assert not (sgs_hg.valor == 1.0).any()
    od = L[L.variable == "oxigeno_disuelto"].valor.dropna()
    assert od.max() <= 20
    assert 5000 <= len(A) <= 5600 and A.id_muestra.is_unique
    assert 3300 <= A.es_superficie_0m.sum() <= 3600
    assert L.id_estacion.str.match(r"^\d{3}-[ABS]-\w+$").all()
    for nombre in ["mediciones_limpias.csv", "muestras.csv", "registro_preprocesamiento.csv", "registro_preprocesamiento.md"]:
        assert (tmp_path / nombre).exists()
    assert not (tmp_path / "docs").exists()
