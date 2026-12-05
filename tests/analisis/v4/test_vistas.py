import numpy as np
import pandas as pd

from poal.analisis.v3.excedencias import tabla_excedencias
from poal.analisis.v4.metacaracteristicas import escribir_metacaracteristicas, metacaracteristicas
from poal.analisis.v4.vistas import vista_p1, vista_p2, vista_p3
from ..v3.conftest import construir_cr2, construir_larga


def _datos():
    filas = [
        dict(fecha="2010-01-10", valor=5000.0),                       # verano, excede, lluvia 20
        dict(fecha="2010-04-10", valor=10.0),                         # otono, no, lluvia 0
        dict(fecha="2010-07-10", valor=10.0),                         # invierno, no, lluvia 5
        dict(fecha="2010-10-10", valor=2000.0, id_estacion="X", latitud=-30.0, longitud=-60.0),
        dict(fecha="2000-10-10", valor=10.0, laboratorio_norm="OTRO"),
        dict(fecha="1990-10-10", valor=10.0),
    ]
    larga = construir_larga(filas)
    larga["ld_no_informativo"] = False
    larga["unidad_incierta"] = False
    dias = pd.date_range("1989-12-01", "2017-12-31")
    s = pd.Series(0.0, index=dias)
    for f, mm in [("2010-01-09", 20.0), ("2010-07-09", 5.0), ("2000-10-09", 0.0)]:
        s[pd.Timestamp(f)] = mm
    pr, est = construir_cr2([dict(codigo="P1", latitud=-18.47, longitud=-70.32)], {"P1": s})
    return larga, pr, est


def test_p1_conteos_y_excedencias():
    larga, pr, est = _datos()
    p = vista_p1(larga, pr, est)
    assert p["anio"].between(1993, 2017).all() and len(p) == 5
    t = tabla_excedencias(larga)
    assert p["excede"].sum() == t[t["anio"].between(1993, 2017)]["exc"].sum() == 2
    assert p["ventana_principal"].sum() == 4  # 2000 es OTRO
    assert p["lluvia_3d_mm"].isna().sum() == 1  # estación X lejos
    ve = p[p["fecha"] == "2010-01-10"].iloc[0]
    assert ve["estacion_anio"] == "verano" and ve["lluvia_3d_mm"] == 20.0


def test_p2_sin_id_ni_fecha_y_items():
    larga, pr, est = _datos()
    p1 = vista_p1(larga, pr, est)
    p2 = vista_p2(p1)
    assert len(p2) == 4
    assert not {"id_estacion", "fecha", "anio", "mes"} & set(p2.columns)
    assert (p2.dtypes == bool).all()
    assert {"lluvia=seco", "lluvia=leve", "lluvia=fuerte", "excede=si"} <= set(p2.columns)
    assert p2["lluvia=fuerte"].sum() == 1 and p2["lluvia=leve"].sum() == 1
    assert p2["lluvia=seco"].sum() == 2
    assert p2["excede=si"].sum() == 1
    assert p1.loc[p2.index, "anio"].notna().all()


def test_p3_filtros():
    filas = []
    for a in range(2002, 2012):
        filas.append(dict(fecha=f"{a}-05-05", variable="cobre_total", valor=1.0))
    for a in range(2002, 2010):  # serie solo censurada
        filas.append(dict(fecha=f"{a}-05-05", variable="zinc_total", valor=1.0, censura="izq", ld=2.0))
    for a in range(2002, 2006):  # corta
        filas.append(dict(fecha=f"{a}-05-05", variable="plomo_total", valor=1.0))
    filas.append(dict(fecha="2012-05-05", variable="cobre_total", valor=1.0, unidad_incierta=True))
    filas.append(dict(fecha="2012-06-05", variable="cobre_total", valor=1.0, fecha_aproximada=True))
    larga = construir_larga(filas)
    larga["ld_no_informativo"] = False
    larga["unidad_incierta"] = larga["unidad_incierta"].eq(True)
    p3 = vista_p3(larga)
    assert set(p3["variable"]) == {"cobre_total"} and len(p3) == 10
    assert "ld_no_informativo" in p3 and "id_fila" in p3


def test_metacaracteristicas(tmp_path):
    df = pd.DataFrame({"a": [1.0, 2, 3, 100, np.nan], "b": [2.0, 4, 6, 200, 1],
                       "ll": [np.nan, np.nan, 1, 2, 3], "y": [0, 0, 0, 1, 0]})
    m = metacaracteristicas(df, clase="y", estructurales=("ll",), vista="t").iloc[0]
    assert m["n_instancias"] == 5 and m["n_atributos"] == 3 and m["n_clases"] == 2
    assert m["prop_clase_minoritaria"] == 0.2
    assert np.isclose(m["pct_nulos_estructurales"], 40.0)
    assert np.isclose(m["pct_nulos_faltantes"], 100 * 1 / 10)
    assert m["correlacion_maxima"] > 0.99
    assert np.isclose(m["pct_atributos_con_outliers"], 100 * 2 / 3)
    escribir_metacaracteristicas(metacaracteristicas(df, vista="t"), tmp_path)
    assert (tmp_path / "metacaracteristicas.parquet").exists()
    assert (tmp_path / "metacaracteristicas.md").read_text().startswith("# ")


def test_reproducible():
    larga, pr, est = _datos()
    pd.testing.assert_frame_equal(vista_p1(larga, pr, est), vista_p1(larga, pr, est))


def test_p2_bordes_de_lluvia():
    p1 = pd.DataFrame({"lluvia_3d_mm": [0.9, 1.0, 10.0, 10.1], "estacion_anio": "verano",
                       "macrozona": "norte", "tipo_sitio": "playa_caleta", "excede": 0})
    p2 = vista_p2(p1)
    esperado = ["seco", "leve", "leve", "fuerte"]
    for i, e in enumerate(esperado):
        assert p2.loc[i, f"lluvia={e}"] and p2.loc[i, [c for c in p2 if c.startswith("lluvia=")]].sum() == 1
