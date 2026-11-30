import numpy as np
import pandas as pd
import pytest

from poal.analisis.v3.lluvia import asignar_lluvia, cargar_cr2, sesgo_muestreo
from poal.rutas import CR2

nan = np.nan
KM_POR_GRADO = 111.19493
LAT, LON = -18.47, -70.32


def _lat_a_km(km: float) -> float:
    return LAT + km / KM_POR_GRADO


def _serie(inicio: str, valores: list[float]) -> pd.Series:
    return pd.Series(valores, index=pd.date_range(inicio, periods=len(valores)), dtype="float32")


def _tabla(filas: list[dict]) -> pd.DataFrame:
    base = dict(id_estacion="E1", macrozona="norte", latitud=LAT, longitud=LON, exc=False)
    t = pd.DataFrame([{**base, **f} for f in filas])
    t["fecha"] = pd.to_datetime(t["fecha"])
    return t


def test_suma_solo_dias_previos(hacer_cr2):
    pr, est = hacer_cr2(
        [dict(codigo="P1", latitud=_lat_a_km(2), longitud=LON)],
        {"P1": _serie("2009-12-20", [0.0] * 15 + [10.0] + [0.0] * 9)},
    )
    tabla = _tabla([dict(fecha="2010-01-04"), dict(fecha="2010-01-05"), dict(fecha="2010-01-08")])
    r = asignar_lluvia(tabla, pr, est)
    assert (r.loc[0, "pr1"], r.loc[0, "pr3"], r.loc[0, "pr7"]) == (0, 0, 0)
    assert (r.loc[1, "pr1"], r.loc[1, "pr3"], r.loc[1, "pr7"]) == (10, 10, 10)
    assert (r.loc[2, "pr1"], r.loc[2, "pr3"], r.loc[2, "pr7"]) == (0, 0, 10)


def test_agrega_columnas_sin_alterar_la_tabla(hacer_cr2):
    pr, est = hacer_cr2(
        [dict(codigo="P1", latitud=_lat_a_km(5), longitud=LON)],
        {"P1": _serie("2010-01-01", [1.0] * 10)},
    )
    tabla = _tabla([dict(fecha="2010-01-09")])
    antes = tabla.copy()
    r = asignar_lluvia(tabla, pr, est)
    pd.testing.assert_frame_equal(tabla, antes)
    assert list(r.columns) == list(antes.columns) + ["pluviometro", "dist_km", "pr1", "pr3", "pr7"]
    assert r.loc[0, "pluviometro"] == "P1"
    assert r.loc[0, "dist_km"] == pytest.approx(5, abs=0.05)
    assert r.loc[0, "pr7"] == 7


def test_salta_pluviometro_sin_dato(hacer_cr2):
    dias = [1.0] * 10
    cerca = list(dias)
    cerca[5] = nan
    pr, est = hacer_cr2(
        [dict(codigo="CERCA", latitud=_lat_a_km(3), longitud=LON),
         dict(codigo="LEJOS", latitud=_lat_a_km(12), longitud=LON)],
        {"CERCA": _serie("2010-01-01", cerca), "LEJOS": _serie("2010-01-01", dias)},
    )
    r = asignar_lluvia(_tabla([dict(fecha="2010-01-09")]), pr, est)
    assert r.loc[0, "pluviometro"] == "LEJOS"
    assert r.loc[0, "dist_km"] == pytest.approx(12, abs=0.05)
    assert r.loc[0, "pr7"] == 7


def test_exige_todas_las_ventanas(hacer_cr2):
    cerca = [1.0] * 10
    cerca[1] = nan
    pr, est = hacer_cr2(
        [dict(codigo="CERCA", latitud=_lat_a_km(3), longitud=LON),
         dict(codigo="LEJOS", latitud=_lat_a_km(12), longitud=LON)],
        {"CERCA": _serie("2010-01-01", cerca), "LEJOS": _serie("2010-01-01", [2.0] * 10)},
    )
    r = asignar_lluvia(_tabla([dict(fecha="2010-01-09")]), pr, est)
    assert (r.loc[0, "pluviometro"], r.loc[0, "pr1"], r.loc[0, "pr3"], r.loc[0, "pr7"]) == ("LEJOS", 2, 6, 14)


def test_sin_pluviometro_en_radio_es_nan(hacer_cr2):
    pr, est = hacer_cr2(
        [dict(codigo="P1", latitud=_lat_a_km(31), longitud=LON)],
        {"P1": _serie("2010-01-01", [0.0] * 10)},
    )
    r = asignar_lluvia(_tabla([dict(fecha="2010-01-09")]), pr, est, radio_km=30)
    assert r[["pluviometro", "dist_km", "pr1", "pr3", "pr7"]].isna().all(axis=None)
    r = asignar_lluvia(_tabla([dict(fecha="2010-01-09")]), pr, est, radio_km=35)
    assert r.loc[0, "pluviometro"] == "P1"


def test_fecha_sin_serie_es_nan(hacer_cr2):
    pr, est = hacer_cr2(
        [dict(codigo="P1", latitud=_lat_a_km(1), longitud=LON)],
        {"P1": _serie("2010-01-01", [0.0] * 10)},
    )
    tabla = _tabla([dict(fecha="2010-01-03"), dict(fecha="2010-01-10"),
                    dict(fecha="2012-05-05"), dict(fecha="2010-01-08")])
    r = asignar_lluvia(tabla, pr, est)
    assert r["pluviometro"].isna().tolist() == [True, False, True, False]
    assert r["pr7"].isna().tolist() == [True, False, True, False]


def test_ventanas_configurables(hacer_cr2):
    pr, est = hacer_cr2(
        [dict(codigo="P1", latitud=_lat_a_km(1), longitud=LON)],
        {"P1": _serie("2010-01-01", [1.0] * 10)},
    )
    r = asignar_lluvia(_tabla([dict(fecha="2010-01-09")]), pr, est, ventanas=(2, 5))
    assert (r.loc[0, "pr2"], r.loc[0, "pr5"]) == (2, 5)
    assert "pr7" not in r.columns


def test_mantiene_el_indice_y_elige_por_fila(hacer_cr2):
    pr, est = hacer_cr2(
        [dict(codigo="N", latitud=_lat_a_km(4), longitud=LON),
         dict(codigo="S", latitud=-33.0, longitud=-71.6)],
        {"N": _serie("2010-01-01", [0.0] * 10), "S": _serie("2010-01-01", [3.0] * 10)},
    )
    tabla = _tabla([dict(fecha="2010-01-09"),
                    dict(fecha="2010-01-09", latitud=-33.02, longitud=-71.6)])
    tabla.index = [7, 3]
    r = asignar_lluvia(tabla, pr, est)
    assert r.index.tolist() == [7, 3]
    assert r["pluviometro"].tolist() == ["N", "S"]
    assert r["pr7"].tolist() == [0, 21]


def test_sesgo_muestreo_contra_climatologia(hacer_cr2):
    valores = [0.0] * 50
    valores[3 + 10] = 5.0
    valores[20 + 10] = 5.0
    pr, est = hacer_cr2(
        [dict(codigo="P1", latitud=_lat_a_km(1), longitud=LON)],
        {"P1": _serie("2009-12-22", valores)},
    )
    tabla = _tabla([
        dict(fecha="2010-01-05"), dict(fecha="2010-01-10"),
        dict(fecha="2010-01-15", macrozona="sur"),
        dict(fecha="2010-01-30", macrozona="centro", latitud=-40.0, longitud=-73.0),
    ])
    r = sesgo_muestreo(asignar_lluvia(tabla, pr, est), pr)
    assert list(r.columns) == ["macrozona", "frac_muestras_con_lluvia",
                               "frac_dias_con_lluvia_climatologia"]
    r = r.set_index("macrozona")
    assert r.loc["norte", "frac_muestras_con_lluvia"] == 0.5
    assert r.loc["sur", "frac_muestras_con_lluvia"] == 0.0
    assert np.isnan(r.loc["centro", "frac_muestras_con_lluvia"])
    acum3 = pr["P1"].rolling(3, min_periods=3).sum().shift(1).dropna()
    esperado = (acum3 >= 1)[acum3.index.month == 1].mean()
    assert r.loc["norte", "frac_dias_con_lluvia_climatologia"] == pytest.approx(esperado)


def test_sesgo_muestreo_climatologia_usa_los_meses_de_la_muestra(hacer_cr2):
    dias = pd.date_range("2010-01-01", "2010-03-31")
    valores = np.where(dias.month == 2, 5.0, 0.0)
    pr, est = hacer_cr2(
        [dict(codigo="P1", latitud=_lat_a_km(1), longitud=LON)],
        {"P1": pd.Series(valores, index=dias)},
    )
    tabla = _tabla([dict(fecha="2010-02-15"), dict(fecha="2010-03-20")])
    r = sesgo_muestreo(asignar_lluvia(tabla, pr, est), pr).set_index("macrozona")
    assert r.loc["norte", "frac_muestras_con_lluvia"] == 0.5
    febrero = 27 / 28
    marzo = 3 / 31
    assert r.loc["norte", "frac_dias_con_lluvia_climatologia"] == pytest.approx((febrero + marzo) / 2)


def _escribir_cr2(directorio, codigos, alturas, columnas_por_dia):
    meta = {
        "institucion": ["DGA"] * len(codigos),
        "fuente": ["dga_web"] * len(codigos),
        "nombre": [f"Est {c}" for c in codigos],
        "altura": alturas,
        "latitud": [-18.0 - i for i in range(len(codigos))],
        "longitud": [-70.0 - i for i in range(len(codigos))],
        "codigo_cuenca": [10] * len(codigos),
        "nombre_cuenca": ["X"] * len(codigos),
        "codigo_sub_cuenca": [100] * len(codigos),
        "nombre_sub_cuenca": ["Y"] * len(codigos),
        "inicio_observaciones": ["2000-01-01"] * len(codigos),
        "fin_observaciones": ["2018-03-09"] * len(codigos),
        "cantidad_observaciones": [100] * len(codigos),
        "inicio_automatica": ["-"] * len(codigos),
    }
    lineas = ["codigo_estacion," + ",".join(codigos)]
    lineas += [f"{k}," + ",".join(str(x) for x in v) for k, v in meta.items()]
    for dia, vals in columnas_por_dia:
        lineas.append(dia + "," + ",".join(str(v) for v in vals))
    (directorio / "cr2_prDaily_2018_ghcn.txt").write_text("\n".join(lineas) + "\n")


def test_cargar_cr2_formato(tmp_path):
    _escribir_cr2(
        tmp_path, ["01000005", "01200002", "09999999"], [10, 450, 3000],
        [("1992-11-30", [1.0, 1.0, 1.0]), ("1992-12-01", [-9999, 2.5, 7.0]),
         ("1992-12-02", [0.0, -9999, 7.0]), ("2017-12-31", [4.0, 5.0, 7.0]),
         ("2018-01-01", [9.0, 9.0, 9.0])],
    )
    pr, est = cargar_cr2(tmp_path)
    assert pr.columns.tolist() == ["1000005", "1200002"]
    assert (pr.dtypes == np.float32).all()
    assert pr.index.name == "fecha"
    assert pr.index.tolist() == [pd.Timestamp(d) for d in ("1992-12-01", "1992-12-02", "2017-12-31")]
    assert np.isnan(pr.loc["1992-12-01", "1000005"]) and np.isnan(pr.loc["1992-12-02", "1200002"])
    assert pr.loc["1992-12-01", "1200002"] == 2.5
    assert (pr != -9999).all(axis=None)
    assert list(est.columns) == ["codigo", "nombre", "altura", "latitud", "longitud"]
    assert est["codigo"].tolist() == ["1000005", "1200002"]
    assert est["altura"].tolist() == [10, 450]
    assert est.loc[0, "latitud"] == -18.0 and est.loc[1, "longitud"] == -71.0
    assert est.loc[1, "nombre"] == "Est 01200002"


def test_cargar_cr2_filtros(tmp_path):
    _escribir_cr2(
        tmp_path, ["00000010", "00000020"], [100, 600],
        [("2000-01-01", [1.0, 2.0]), ("2000-01-02", [3.0, 4.0]), ("2000-01-03", [5.0, 6.0])],
    )
    pr, est = cargar_cr2(tmp_path, desde="2000-01-02", hasta="2000-01-02", altura_max=700)
    assert pr.columns.tolist() == ["10", "20"]
    assert pr.index.tolist() == [pd.Timestamp("2000-01-02")]
    assert pr.iloc[0].tolist() == [3.0, 4.0]
    assert est["codigo"].tolist() == ["10", "20"]


@pytest.mark.skipif(not (CR2 / "cr2_prDaily_2018_ghcn.txt").exists(), reason="sin datos CR2")
def test_cargar_cr2_real():
    pr, est = cargar_cr2()
    assert pr.index.min() == pd.Timestamp("1992-12-01") and pr.index.max() == pd.Timestamp("2017-12-31")
    assert pr.columns.tolist() == est["codigo"].tolist()
    assert (est["altura"] <= 500).all() and len(est) > 500
    assert pr.dtypes.eq(np.float32).all()
    assert pr.min().min() >= 0
