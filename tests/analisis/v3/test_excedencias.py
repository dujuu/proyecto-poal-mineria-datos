import numpy as np
import pandas as pd
import pytest

from poal.analisis.v3.excedencias import (COLUMNAS_LARGA_V3, cargar_larga_v3,
                                          tabla_excedencias)
from poal.rutas import LARGA

nan = np.nan
COLUMNAS_TABLA = ["id_estacion", "cuerpo_agua", "fecha", "anio", "mes", "laboratorio_norm",
                  "macrozona", "tipo_sitio", "latitud", "longitud", "exc", "log_cf",
                  "n_profundidades"]


def test_exc_reglas_de_censura(hacer_larga):
    larga = hacer_larga([
        dict(id_estacion="A", valor=1200.0),
        dict(id_estacion="B", censura="der", valor=1600.0),
        dict(id_estacion="C", censura="izq", valor=nan, ld=1.8),
        dict(id_estacion="D", censura="izq", valor=nan, ld=2000.0),
    ])
    t = tabla_excedencias(larga)
    assert t.set_index("id_estacion")["exc"].to_dict() == {"A": True, "B": True, "C": False}


def test_exc_es_estricto_en_el_umbral(hacer_larga):
    larga = hacer_larga([dict(id_estacion="A", valor=1000.0), dict(id_estacion="B", valor=1001.0)])
    assert tabla_excedencias(larga).set_index("id_estacion")["exc"].to_dict() == {"A": False, "B": True}


def test_der_bajo_el_umbral_es_indeterminado(hacer_larga):
    larga = hacer_larga([dict(censura="der", valor=1600.0)])
    assert len(tabla_excedencias(larga, umbral=1000)) == 1
    assert len(tabla_excedencias(larga, umbral=2000)) == 0


def test_max_entre_profundidades(hacer_larga):
    larga = hacer_larga([dict(profundidad_m=0.0, valor=10.0), dict(profundidad_m=5.0, valor=5000.0)])
    t_max = tabla_excedencias(larga, capa="max")
    t_sup = tabla_excedencias(larga, capa="superficie")
    assert t_max["exc"].tolist() == [True] and t_max["n_profundidades"].tolist() == [2]
    assert t_sup["exc"].tolist() == [False] and t_sup["n_profundidades"].tolist() == [1]


def test_capa_desconocida_falla(hacer_larga):
    with pytest.raises(ValueError, match="xyz"):
        tabla_excedencias(hacer_larga([dict()]), capa="xyz")


def test_profundidad_indeterminada_sin_positivo_no_aparece(hacer_larga):
    sin_positivo = hacer_larga([dict(profundidad_m=0.0, valor=10.0),
                                dict(profundidad_m=5.0, censura="izq", valor=nan, ld=2000.0)])
    con_positivo = hacer_larga([dict(profundidad_m=0.0, valor=3000.0),
                                dict(profundidad_m=5.0, censura="izq", valor=nan, ld=2000.0)])
    assert len(tabla_excedencias(sin_positivo)) == 0
    assert tabla_excedencias(con_positivo)["exc"].tolist() == [True]


def test_solo_fecha_exacta(hacer_larga):
    larga = hacer_larga([dict(id_estacion="A", fecha_aproximada=True, valor=5000.0),
                         dict(id_estacion="B", valor=5000.0)])
    assert tabla_excedencias(larga)["id_estacion"].tolist() == ["B"]
    assert tabla_excedencias(larga, solo_fecha_exacta=False)["id_estacion"].tolist() == ["A", "B"]


def test_umbral_alternativo(hacer_larga):
    larga = hacer_larga([dict(valor=700.0)])
    assert tabla_excedencias(larga)["exc"].tolist() == [False]
    assert tabla_excedencias(larga, umbral=500)["exc"].tolist() == [True]


def test_excluir_conflictos(hacer_larga):
    larga = hacer_larga([dict(id_estacion="A", ids_fusionados="12,13"),
                         dict(id_estacion="B", ids_fusionados=""),
                         dict(id_estacion="C", ids_fusionados=nan)])
    assert tabla_excedencias(larga)["id_estacion"].tolist() == ["A", "B", "C"]
    assert tabla_excedencias(larga, excluir_conflictos=True)["id_estacion"].tolist() == ["B", "C"]


def test_solo_agua_de_mar_con_coliformes_sin_excluidas(hacer_larga):
    larga = hacer_larga([
        dict(id_estacion="A"),
        dict(id_estacion="B", matriz="Agua Continental"),
        dict(id_estacion="C", variable="cobre_total"),
        dict(id_estacion="D", excluida=True),
    ])
    assert tabla_excedencias(larga)["id_estacion"].tolist() == ["A"]


def test_una_fila_por_estacion_fecha_con_contexto_y_log(hacer_larga):
    larga = hacer_larga([
        dict(fecha="2010-10-15", profundidad_m=0.0, valor=100.0),
        dict(fecha="2010-10-15", profundidad_m=5.0, valor=1000.0),
        dict(fecha="2011-04-20", censura="izq", valor=nan, ld=1.8),
    ])
    t = tabla_excedencias(larga)
    assert list(t.columns) == COLUMNAS_TABLA
    assert t["exc"].dtype == "boolean"
    assert t["fecha"].tolist() == [pd.Timestamp("2010-10-15"), pd.Timestamp("2011-04-20")]
    assert t["anio"].tolist() == [2010, 2011] and t["mes"].tolist() == [10, 4]
    assert t["n_profundidades"].tolist() == [2, 1]
    assert t["log_cf"].tolist() == pytest.approx([3.0, np.log10(1.8)])
    assert t.loc[0, ["cuerpo_agua", "laboratorio_norm", "macrozona", "tipo_sitio"]].tolist() == \
        ["ARICA", "SGS", "norte", "emisario"]


def test_larga_vacia_devuelve_tabla_vacia(hacer_larga):
    t = tabla_excedencias(hacer_larga([dict(matriz="Biotas")]))
    assert len(t) == 0 and list(t.columns) == COLUMNAS_TABLA


def test_cargar_larga_v3_lee_solo_lo_necesario(tmp_path, hacer_larga):
    larga = hacer_larga([dict(id_estacion="A", valor=5000.0, ids_fusionados="7"),
                         dict(id_estacion="B", valor=5000.0, fecha_aproximada=True),
                         dict(id_estacion="C", valor=5000.0)])
    larga.to_csv(tmp_path / "l.csv", index=False)
    leida = cargar_larga_v3(tmp_path / "l.csv")
    assert list(leida.columns) == COLUMNAS_LARGA_V3 and "temporada" not in leida
    assert leida["fecha"].dtype.kind == "M" and leida["fecha_aproximada"].dtype == bool
    t = tabla_excedencias(leida, solo_fecha_exacta=True, excluir_conflictos=True)
    assert t["id_estacion"].tolist() == ["C"]


@pytest.mark.lento
def test_datos_reales_v3():
    t = tabla_excedencias(cargar_larga_v3())
    assert list(t.columns) == COLUMNAS_TABLA
    assert not t.duplicated(["id_estacion", "fecha"]).any()
    assert len(t) > 3000 and 100 < int(t["exc"].sum()) < 400
    assert len(tabla_excedencias(cargar_larga_v3(), solo_fecha_exacta=False)) > len(t)
