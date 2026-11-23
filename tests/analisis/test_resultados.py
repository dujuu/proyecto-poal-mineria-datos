import hashlib

import numpy as np
import pandas as pd
import pytest

from poal.analisis.config import ConfigAnalisis
from poal.analisis.resultados import (
    escribir_manifiesto, guardar_json, guardar_tabla, leer_json, leer_tabla,
    validar_esquema)


def test_guardar_y_leer_tabla_ida_y_vuelta(tmp_path):
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    r = guardar_tabla(df, tmp_path / "rq1" / "ld2" / "t.parquet")
    pd.testing.assert_frame_equal(leer_tabla(r), df)


def test_guardar_json_convierte_numpy(tmp_path):
    r = guardar_json({"ari": np.float64(0.5), "k": np.int64(3), "ñ": "sí"}, tmp_path / "x.json")
    assert leer_json(r) == {"ari": 0.5, "k": 3, "ñ": "sí"}
    assert "sí" in r.read_text(encoding="utf-8")


def test_validar_esquema_nombra_faltantes():
    with pytest.raises(ValueError, match="silhouette"):
        validar_esquema(pd.DataFrame({"algoritmo": [], "k": []}), "rq1/{esc}/seleccion_k.parquet")


def test_validar_esquema_acepta_completo():
    cols = {c: [] for c in __import__("poal.analisis.resultados", fromlist=["x"]).ESQUEMAS["rq4/supervivencia.parquet"]}
    validar_esquema(pd.DataFrame(cols), "rq4/supervivencia.parquet")


def test_manifiesto_tiene_semilla_versiones_y_hash(tmp_path):
    f = tmp_path / "e.csv"; f.write_text("a\n1\n")
    m = escribir_manifiesto(tmp_path, ConfigAnalisis(), [f])
    assert m["semilla"] == 20261123 and "scikit-learn" in m["versiones"]
    assert m["entradas"]["e.csv"] == hashlib.sha256(b"a\n1\n").hexdigest()
    assert (tmp_path / "manifiesto.json").exists()


def test_config_rapida_reduce_costos():
    c = ConfigAnalisis.rapida()
    assert c.b_bootstrap == 10 and c.repeticiones_cv == 2 and c.soporte_min == 0.05


def test_panel_sintetico_forma(panel_sintetico):
    assert len(panel_sintetico) == 720 and panel_sintetico.id_muestra.is_unique
    assert panel_sintetico.groupby("grupo_validacion").zona_sacrificio.first().sum() == 4


def test_hacer_muestras_convenciones(hacer_muestras):
    df = hacer_muestras(cobre_disuelto=[(1.0, np.nan, "ninguna"), (0.5, 1.0, "izq")])
    assert len(df) == 2 and df.id_muestra.is_unique
    assert {"cobre_disuelto__valor", "cobre_disuelto__ld", "cobre_disuelto__cens",
            "cobre_disuelto__ldni", "coord_dudosa", "id_sitio", "fecha_aproximada",
            "cuerpo_agua"} <= set(df.columns)
    assert not df.cobre_disuelto__ldni.any()
