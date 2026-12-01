import hashlib
import json
import shutil

import numpy as np
import pandas as pd
import pytest

from analisis.v3.conftest import construir_cr2, construir_larga
from analisis.v3.test_robustez import _escenario
from poal.analisis import resultados
from poal.analisis.resultados import ESQUEMAS_V3, JSON_V3, validar_v3
from poal.analisis.v3 import ejecutar as modulo

SEMILLA = 20261123
nan = np.nan


def _larga_fixture() -> pd.DataFrame:
    """Coliformes con lluvia (escenario de robustez) y aceites con LD que baja (RQ2)."""
    filas, _, _ = _escenario(construir_cr2)
    for est in ("E1", "E2", "E3"):
        for i, anio in enumerate(range(2002, 2018)):
            for mes in (3, 9):
                filas.append(dict(id_estacion=est, cuerpo_agua=f"B{est}",
                                  fecha=f"{anio}-{mes:02d}-10", variable="aceites_grasas",
                                  valor=nan, ld=20.0 - i, censura="izq"))
    filas.append(dict(id_estacion="E1", fecha="2010-03-11", matriz="Sedimento",
                      variable="aceites_grasas", valor=nan, ld=5.0, censura="izq"))
    filas.append(dict(id_estacion="E1", fecha="2010-03-12", variable="aceites_grasas",
                      valor=3.0, excluida=True))
    larga = construir_larga(filas)
    larga["ld_no_informativo"] = False
    return larga


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("v3")
    larga = _larga_fixture()
    _, pr, est = _escenario(construir_cr2)
    crudo = pd.DataFrame({"id_fila": larga["id_fila"], "valor_lab": "<1",
                          "valor_criterio": "0.5"})
    ruta_larga, ruta_cr2, ruta_crudo = (raiz / n for n in ("larga.csv", "cr2.txt", "crudo.csv"))
    for ruta, texto in ((ruta_larga, "larga"), (ruta_cr2, "cr2"), (ruta_crudo, "crudo")):
        ruta.write_text(texto, encoding="utf-8")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(modulo, "cargar_larga_rq2", lambda: larga.copy())
        mp.setattr(modulo, "cargar_cr2", lambda: (pr, est))
        mp.setattr(modulo, "cargar_crudo", lambda: crudo)
        mp.setattr(modulo, "ENTRADAS", {"mediciones_limpias.csv": ruta_larga,
                                        "cr2_prDaily_2018_ghcn.txt": ruta_cr2,
                                        "calidad-de-aguas.csv": ruta_crudo})
        mp.setattr(modulo, "MIN_N_RQ2", 10)
        salida = raiz / "resultados"
        modulo.ejecutar(rapido=True, salida=salida)
    return salida, larga, {"larga": ruta_larga, "cr2": ruta_cr2}


def test_ejecutar_rapido_sobre_fixture(corrida):
    salida, _, _ = corrida
    for clave in [*ESQUEMAS_V3, *JSON_V3]:
        assert (salida / clave).exists(), clave
    validar_v3(salida)
    for clave, columnas in ESQUEMAS_V3.items():
        assert list(pd.read_parquet(salida / clave).columns) == columnas, clave


def test_validar_v3_detecta_archivo_columna_y_clave_faltantes(corrida, tmp_path):
    salida, _, _ = corrida
    copia = tmp_path / "v3"
    shutil.copytree(salida, copia)
    (copia / "rq1" / "dosis.parquet").unlink()
    conteo = pd.read_parquet(copia / "rq1" / "conteo.parquet").drop(columns="k_recientes")
    conteo.to_parquet(copia / "rq1" / "conteo.parquet", index=False)
    meta = json.loads((copia / "meta.json").read_text(encoding="utf-8"))
    del meta["semilla"]
    (copia / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(ValueError) as error:
        validar_v3(copia)
    texto = str(error.value)
    assert "rq1/dosis.parquet" in texto and "k_recientes" in texto and "semilla" in texto


def test_robustez_valor_como_texto_y_valor_num(corrida):
    salida, _, _ = corrida
    rob = pd.read_parquet(salida / "robustez.parquet")
    assert rob["valor"].map(type).eq(str).all()
    n = rob[rob["conclusion"] == "n_cronicas_conteo"]
    assert (n["valor"].astype(int) == n["valor_num"]).all()
    b = rob[rob["conclusion"] == "or_lluvia_crudo"]
    assert set(b["valor"]) <= {"True", "False", ""}
    esperado = b["valor"].map({"True": 1.0, "False": 0.0, "": nan})
    np.testing.assert_array_equal(b["valor_num"].to_numpy(), esperado.to_numpy())
    top = rob[rob["conclusion"] == "top5_cronicas"]
    assert top["valor_num"].isna().all()
    detalle = json.loads((salida / "robustez_detalle.json").read_text(encoding="utf-8"))
    assert set(detalle) == set(rob["variante"]) and "or_mantel_haenszel" in detalle["base"]


def test_texto_robustez_none_es_vacio():
    serie = pd.Series([True, False, 3, "A,B", None], dtype=object)
    texto, num = modulo.valor_robustez(serie)
    assert texto.tolist() == ["True", "False", "3", "A,B", ""]
    np.testing.assert_array_equal(num.to_numpy(), [1.0, 0.0, 3.0, nan, nan])


def test_meta_trae_semilla_versiones_hashes_y_duracion(corrida):
    salida, _, rutas = corrida
    meta = json.loads((salida / "meta.json").read_text(encoding="utf-8"))
    assert meta["semilla"] == SEMILLA and meta["rapido"] is True
    assert set(meta["versiones"]) >= {"python", "pandas", "numpy", "scipy", "statsmodels"}
    sha = hashlib.sha256(rutas["larga"].read_bytes()).hexdigest()
    assert meta["entradas"]["mediciones_limpias.csv"] == sha
    assert meta["entradas"]["cr2_prDaily_2018_ghcn.txt"] == hashlib.sha256(
        rutas["cr2"].read_bytes()).hexdigest()
    assert meta["duracion_s"] >= 0 and meta["fecha"]


def test_atributos_de_rq1_y_rq2_quedan_en_json(corrida):
    salida, _, _ = corrida
    a1 = json.loads((salida / "rq1" / "atributos.json").read_text(encoding="utf-8"))
    glob = pd.read_parquet(salida / "rq1" / "global.parquet")
    assert a1["global"]["or"] == pytest.approx(glob["or"].iloc[0])
    assert {"n_sin_lluvia", "n_exc_indeterminada"} <= set(a1["global"])
    assert {"n", "n_descartadas"} <= set(a1["ventanas"])
    assert "p_tendencia" in a1["dosis"]
    assert a1["estaciones_modelo"]["laboratorio_referencia"] == "SGS"
    assert "advertencias" in a1["descomposicion"]
    a2 = json.loads((salida / "rq2" / "atributos.json").read_text(encoding="utf-8"))
    assert a2["variables"] == ["aceites_grasas"]
    assert set(a2["ranking_indeterminadas"]) == {"oficial", "ld", "ld2", "ldraiz2", "na",
                                                 "binario", "recensura"}


def test_contraste_y_prioridad_coinciden_con_el_conteo(corrida):
    salida, _, _ = corrida
    conteo = pd.read_parquet(salida / "rq1" / "conteo.parquet")
    prioridad = pd.read_parquet(salida / "rq1" / "prioridad.parquet")
    contraste = json.loads((salida / "rq1" / "contraste.json").read_text(encoding="utf-8"))
    cronicas = conteo.loc[conteo["cronica"], "id_estacion"].tolist()
    assert prioridad["id_estacion"].tolist() == cronicas
    assert contraste["n_conteo"] == int(conteo["cronica"].sum())


def test_calidad_censura_por_laboratorio_y_anio():
    larga = construir_larga([
        dict(fecha="2005-01-10", variable="cobre_total", censura="izq", valor=nan, ld=1.0),
        dict(fecha="2005-02-10", variable="cobre_total", valor=3.0),
        dict(fecha="2005-03-10", variable="coliformes_fecales", censura="der", valor=2400.0),
        dict(fecha="2005-04-10", variable="cobre_total", censura="izq", valor=nan, ld=1.0,
             matriz="Sedimento"),
        dict(fecha="2005-05-10", variable="cobre_total", censura="izq", valor=nan, ld=1.0,
             excluida=True),
        dict(fecha="2006-01-10", variable="cobre_total", valor=3.0, laboratorio_norm="ANAM"),
    ])
    c = modulo.calidad_censura(larga)
    assert list(c.columns) == ESQUEMAS_V3["eda/calidad.parquet"]
    fila = c[(c["laboratorio_norm"] == "SGS") & (c["anio"] == 2005)].iloc[0]
    assert (fila["n"], fila["n_censurado"]) == (3, 2)
    assert fila["pct_censurado"] == pytest.approx(200 / 3)
    anam = c[c["laboratorio_norm"] == "ANAM"].iloc[0]
    assert (anam["n"], anam["n_censurado"], anam["pct_censurado"]) == (1, 0, 0.0)


def test_cobertura_lluvia_por_macrozona():
    t = pd.DataFrame({"macrozona": ["norte", "norte", "norte", "sur"],
                      "pr3": [0.0, nan, 2.0, 5.0], "dist_km": [4.0, nan, 8.0, 1.0]})
    c = modulo.cobertura_lluvia(t)
    assert list(c.columns) == ESQUEMAS_V3["eda/lluvia_cobertura.parquet"]
    norte = c.set_index("macrozona").loc["norte"]
    assert (norte["n"], norte["n_con_pluviometro"]) == (3, 2)
    assert norte["pct_con_pluviometro"] == pytest.approx(200 / 3)
    assert norte["mediana_dist_km"] == 6.0


def test_esquemas_v3_no_pisan_los_de_v2():
    assert "eda/calidad.parquet" in resultados.ESQUEMAS
    assert ESQUEMAS_V3["eda/calidad.parquet"] != resultados.ESQUEMAS["eda/calidad.parquet"]
