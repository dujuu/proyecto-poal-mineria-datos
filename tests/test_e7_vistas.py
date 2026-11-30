import numpy as np
import pandas as pd
import pytest

from conftest import R, parsear
from poal.e2_enriquecimiento import enriquecer
from poal.e3_armonizacion import armonizar
from poal.e4_duplicados import resolver_duplicados
from poal.e5_valores import aplicar_reglas_valores
from poal.e6_censura import marcar_ld_no_informativo
from poal.e7_vistas import COLUMNAS_LARGA, vista_larga, vista_muestras


def _e6(df, cat):
    df = df.assign(id_fila=range(1, len(df) + 1))
    d = armonizar(enriquecer(parsear(df), cat, R()), cat, R())
    d = resolver_duplicados(d, R())
    return marcar_ld_no_informativo(aplicar_reglas_valores(d, cat, R()), R())


def test_columnas_larga_incluyen_trazabilidad(hacer_filas, cat):
    d = _e6(hacer_filas(), cat)
    for c in ["id_fila", "cod_estacion", "parametro", "unidad", "valor_lab", "cod_informe",
              "valor", "ld", "censura", "variable", "excluida", "ld_no_informativo", "unidad_incierta"]:
        assert c in COLUMNAS_LARGA
    assert list(vista_larga(d).columns) == COLUMNAS_LARGA


def test_larga_excluye_filas_excluidas_y_no_muta(hacer_filas, cat):
    d = _e6(hacer_filas(unidad=["ug/L", "mg/kg"], cod_informe=["a", "b"]), cat)
    assert d["excluida"].sum() == 1
    antes = d.copy()
    larga = vista_larga(d)
    assert len(larga) == 1 and not larga["excluida"].any()
    pd.testing.assert_frame_equal(d, antes)


def test_ancha_una_fila_por_muestra_y_columnas_triple(hacer_filas, cat):
    d = _e6(hacer_filas(parametro=["Cobre Total", "Cadmio Total"], valor_lab=["1.2", "<0.5"],
                        valor_criterio=["1.2", "0.5"]), cat)
    a = vista_muestras(d)
    assert len(a) == 1
    r = a.iloc[0]
    assert r.id_muestra == f"{r.id_estacion}|2010-10-15"
    assert r["cobre_total__valor"] == pytest.approx(1.2) and r["cobre_total__cens"] == "ninguna"
    assert r["cadmio_total__cens"] == "izq" and r["cadmio_total__ld"] == pytest.approx(0.5)
    assert np.isnan(r["cadmio_total__valor"])
    assert isinstance(r.latitud, float) and r.profundidad_muestra == 0 and r.es_superficie_0m
    assert list(a.index) == [0]
    for c in ["cuerpo_agua", "grupo_validacion", "tipo_sitio", "zona_sacrificio", "macrozona",
              "longitud", "fecha", "campana", "temporada", "laboratorio_norm", "ventana_principal"]:
        assert c in a.columns


def test_variable_no_medida_es_nan(hacer_filas, cat):
    d = _e6(hacer_filas(parametro=["Cobre Total", "Cadmio Total"],
                        fecha=["2010-10-15", "2011-10-15"]), cat)
    a = vista_muestras(d).sort_values("fecha")
    assert np.isnan(a["cadmio_total__valor"].iloc[0]) and pd.isna(a["cadmio_total__cens"].iloc[0])
    assert pd.isna(a["cobre_total__cens"].iloc[1])


def test_capa_mas_somera(hacer_filas, cat):
    d = _e6(hacer_filas(profundidad=["0.0", "10.0", "5.0"],
                        fecha=["2010-10-15", "2010-10-15", "2011-10-15"],
                        cod_informe=["a", "b", "c"]), cat)
    a = vista_muestras(d).sort_values("fecha")
    assert len(a) == 2
    assert a.profundidad_muestra.tolist() == [0.0, 5.0]
    assert a.es_superficie_0m.tolist() == [True, False]


def test_profundidad_vacia_unica_cuenta(hacer_filas, cat):
    a = vista_muestras(_e6(hacer_filas(profundidad=""), cat))
    assert len(a) == 1 and np.isnan(a.profundidad_muestra.iloc[0]) and not a.es_superficie_0m.iloc[0]


def test_profundidad_vacia_con_otras_profundidades_se_excluye(hacer_filas, cat):
    d = _e6(hacer_filas(profundidad=["", "3.0"], parametro=["Cobre Total", "Cadmio Total"]), cat)
    a = vista_muestras(d)
    assert len(a) == 1 and a.profundidad_muestra.iloc[0] == 3.0
    assert "cobre_total__cens" not in a.columns and a["cadmio_total__cens"].iloc[0] == "ninguna"


def test_sedimento_no_entra_en_ancha(hacer_filas, cat):
    d = _e6(hacer_filas(matriz="Sedimento Marino", unidad="mg/kg"), cat)
    assert len(vista_muestras(d)) == 0
    assert len(vista_larga(d)) == 1


def test_excluidas_no_entran_en_ancha(hacer_filas, cat):
    d = _e6(hacer_filas(unidad="mg/kg"), cat)  # agua con unidad de sedimento: excluida
    assert d["excluida"].all()
    assert len(vista_muestras(d)) == 0


def test_duplicado_muestra_variable_falla(hacer_filas, cat):
    d = _e6(hacer_filas(parametro=["Cobre Total", "Cadmio Total"]), cat)
    d.loc[d.index[1], "variable"] = d.loc[d.index[0], "variable"]
    with pytest.raises(ValueError, match="cobre_total"):
        vista_muestras(d)


@pytest.mark.parametrize("col,valores", [("latitud", ["-18.4", "-18.5"]),
                                         ("laboratorio", ["SGS", "Fundación Chile"])])
def test_contexto_inconsistente_falla(hacer_filas, cat, col, valores):
    d = _e6(hacer_filas(parametro=["Cobre Total", "Cadmio Total"], **{col: valores}), cat)
    with pytest.raises(ValueError, match="contexto no constante"):
        vista_muestras(d)


def test_fecha_nula_falla(hacer_filas, cat):
    d = _e6(hacer_filas(), cat)
    d["fecha"] = pd.NaT
    with pytest.raises(ValueError, match="nulos"):
        vista_muestras(d)


def test_capa_excluida_0m_pasa_a_5m(hacer_filas, cat):
    d = _e6(hacer_filas(profundidad=["0.0", "5.0"], unidad=["mg/kg", "ug/L"],
                        cod_informe=["a", "b"]), cat)
    a = vista_muestras(d)
    assert len(a) == 1 and a.profundidad_muestra.iloc[0] == 5.0 and not a.es_superficie_0m.iloc[0]


def test_larga_incluye_profundidad_coords_comuna(hacer_filas, cat):
    larga = vista_larga(_e6(hacer_filas(profundidad="5.5"), cat))
    r = larga.iloc[0]
    assert r.profundidad_m == pytest.approx(5.5) and r.profundidad == "5.5"
    assert isinstance(r.latitud, float) and isinstance(r.longitud, float) and r.comuna == "Arica"
    assert larga["profundidad_m"].dtype == float


def test_ancha_banderas_y_contexto(hacer_filas, cat):
    d = _e6(hacer_filas(parametro=["Cobre Total", "Cadmio Total"], valor_lab=["1.2", "<0.5"],
                        valor_criterio=["1.2", "0.5"]), cat)
    d.loc[d.variable == "cobre_total", "redundante"] = True
    a = vista_muestras(d).iloc[0]
    assert a["cobre_total__red"] is True and a["cadmio_total__red"] is False
    assert a["cobre_total__ldni"] is False and a["cadmio_total__recl"] is False
    b = vista_muestras(_e6(hacer_filas(parametro=["Cobre Total", "Cadmio Total"],
                                       fecha=["2010-10-15", "2011-10-15"]), cat))
    b = b.sort_values("fecha")
    assert pd.isna(b["cadmio_total__ldni"].iloc[0]) and pd.isna(b["cobre_total__red"].iloc[1])
    for c in ["coord_dudosa", "id_sitio", "fecha_aproximada"]:
        assert c in b.columns
