import json

import numpy as np
import pandas as pd
import pytest

from analisis.v3.conftest import construir_cr2, construir_larga
from poal.analisis.v3.robustez import (
    CONCLUSIONES,
    VARIANTES,
    evaluar_robustez,
    tabla_variante,
)

SEMILLA = 20261123
LAT, LON = -33.0, -71.6
LAT_LEJOS = LAT + 0.18
NOMBRES = ["base", "radio_10km", "lluvia_5mm", "umbral_500", "umbral_2000", "solo_sgs",
           "superficie", "sin_conflictos"]


def _valor(rng, excede: bool) -> float:
    if excede:
        return 1500.0 if rng.random() < 0.4 else 5000.0
    return 700.0 if rng.random() < 0.15 else 100.0


def _filas_estacion(rng, nombre, p_seco, p_lluvia, pr3, lat=LAT, laboratorio="SGS"):
    fechas = pd.date_range("2005-01-05", periods=len(pr3), freq="10D")
    filas = []
    for fecha, ll in zip(fechas, pr3 >= 1):
        excede = rng.random() < (p_lluvia if ll else p_seco)
        filas.append(dict(id_estacion=nombre, cuerpo_agua="BAHIA", fecha=fecha, latitud=lat,
                          longitud=LON, laboratorio_norm=laboratorio,
                          valor=_valor(rng, excede)))
    return filas


def _escenario(construir_cr2):
    """Vista larga y CR2 sintéticos: 2 crónicas, 4 ligadas a lluvia, 2 crónicas lejos del
    pluviómetro, 9 limpias (3 medidas por otro laboratorio), con valores entre 500 y 2000,
    profundidades y conflictos de duplicados para que cada variante tenga algo que cambiar."""
    rng = np.random.default_rng(SEMILLA)
    dias = pd.date_range("2004-12-01", "2006-12-31")
    lluvia = pd.Series(rng.choice([0.0, 2.0, 8.0], p=[0.85, 0.07, 0.08], size=len(dias)),
                       index=dias)
    pr, est = construir_cr2([{"codigo": "P1", "latitud": LAT, "longitud": LON}],
                            {"P1": lluvia})
    pr3 = lluvia.rolling(3).sum().shift(1).reindex(pd.date_range("2005-01-05", periods=40,
                                                                 freq="10D")).to_numpy()
    filas = []
    for nombre, p_seco, p_lluvia in [("C1", 0.35, 0.35), ("C2", 0.30, 0.30),
                                     ("L1", 0.03, 0.50), ("L2", 0.03, 0.50),
                                     ("L3", 0.03, 0.50), ("L4", 0.03, 0.50)]:
        filas += _filas_estacion(rng, nombre, p_seco, p_lluvia, pr3)
    for nombre in ("LEJOS1", "LEJOS2"):
        filas += _filas_estacion(rng, nombre, 0.35, 0.35, pr3, lat=LAT_LEJOS)
    for i in range(9):
        lab = "AAA" if i < 3 else "SGS"
        filas += _filas_estacion(rng, f"R{i}", 0.03, 0.03, pr3, laboratorio=lab)
    for f in filas[5:200:23]:
        filas.append({**f, "profundidad_m": 5.0, "valor": 4000.0})
        f["valor"] = 100.0
    for f in filas[7:200:31]:
        f["ids_fusionados"] = "11,12"
    return filas, pr, est


@pytest.fixture(scope="module")
def corrida():
    filas, pr, est = _escenario(construir_cr2)
    larga = construir_larga(filas)
    return larga, pr, est, evaluar_robustez(larga, pr, est, SEMILLA)


def _positivos(larga, pr, est, variante) -> int:
    return int(tabla_variante(larga, pr, est, variante)["exc"].sum())


def test_variantes_traen_los_parametros_del_brief():
    assert list(VARIANTES) == NOMBRES
    base = VARIANTES["base"]
    assert base["excedencias"] == dict(umbral=1000, capa="max", solo_fecha_exacta=True,
                                       excluir_conflictos=False)
    assert base["lluvia"] == {"radio_km": 30}
    assert base["umbral_lluvia"] == 1.0 and base["laboratorio"] is None
    assert VARIANTES["radio_10km"]["lluvia"] == {"radio_km": 10}
    assert VARIANTES["lluvia_5mm"]["umbral_lluvia"] == 5.0
    assert VARIANTES["umbral_500"]["excedencias"]["umbral"] == 500
    assert VARIANTES["umbral_2000"]["excedencias"]["umbral"] == 2000
    assert VARIANTES["solo_sgs"]["laboratorio"] == "SGS"
    assert VARIANTES["superficie"]["excedencias"]["capa"] == "superficie"
    assert VARIANTES["sin_conflictos"]["excedencias"]["excluir_conflictos"] is True


def test_salida_completa(corrida):
    r = corrida[3]
    assert list(r.columns) == ["variante", "conclusion", "valor", "igual_a_base"]
    assert len(r) == 8 * 5
    assert list(r["variante"].unique()) == NOMBRES
    assert all(c == list(CONCLUSIONES) for c in r.groupby("variante")["conclusion"].apply(list))
    assert r.loc[r["variante"] == "base", "igual_a_base"].all()
    base = r[r["variante"] == "base"].set_index("conclusion")["valor"]
    assert isinstance(base["or_lluvia_crudo"], bool)
    assert isinstance(base["or_lluvia_mantel_haenszel"], bool)
    assert isinstance(base["n_cronicas_conteo"], int)
    assert isinstance(base["top5_cronicas"], str)
    assert isinstance(base["jaccard_conteo_modelo"], bool)
    assert {"C1", "C2"} <= set(base["top5_cronicas"].split(","))


def test_igual_a_base_compara_con_la_variante_base(corrida):
    r = corrida[3]
    base = r[r["variante"] == "base"].set_index("conclusion")["valor"]
    esperado = [v == base[c] for c, v in zip(r["conclusion"], r["valor"])]
    assert r["igual_a_base"].tolist() == esperado
    assert not r["igual_a_base"].all()


def test_top5_es_texto_ordenado_de_las_primeras_cronicas(corrida):
    r = corrida[3]
    top5 = r[r["conclusion"] == "top5_cronicas"].set_index("variante")["valor"]
    for texto in top5:
        ids = texto.split(",") if texto else []
        assert ids == sorted(ids) and len(ids) <= 5
    n = r[r["conclusion"] == "n_cronicas_conteo"].set_index("variante")["valor"]
    assert n["base"] == 4 and n["radio_10km"] == 2
    assert top5["base"] == "C1,C2,LEJOS1,LEJOS2" and top5["radio_10km"] == "C1,C2"
    assert n["umbral_500"] > 5 and len(top5["umbral_500"].split(",")) == 5


def test_umbral_500_no_reduce_positivos(corrida):
    larga, pr, est, _ = corrida
    p500, p1000, p2000 = (_positivos(larga, pr, est, v)
                          for v in ("umbral_500", "base", "umbral_2000"))
    assert p500 >= p1000 >= p2000
    assert p500 > p1000 > p2000


def test_tabla_de_cada_variante_aplica_su_cambio(corrida):
    larga, pr, est, _ = corrida
    base = tabla_variante(larga, pr, est, "base")
    solo_sgs = tabla_variante(larga, pr, est, "solo_sgs")
    assert (solo_sgs["laboratorio_norm"] == "SGS").all() and len(solo_sgs) < len(base)
    assert len(tabla_variante(larga, pr, est, "sin_conflictos")) < len(base)
    assert _positivos(larga, pr, est, "superficie") < _positivos(larga, pr, est, "base")
    assert base.loc[base["id_estacion"].str.startswith("LEJOS"), "pr3"].notna().all()
    r10 = tabla_variante(larga, pr, est, "radio_10km")
    lejos = r10["id_estacion"].str.startswith("LEJOS")
    assert r10.loc[lejos, "pr3"].isna().all() and r10.loc[~lejos, "pr3"].notna().all()


def test_detalle_respalda_los_booleanos_y_las_variantes_lo_mueven(corrida):
    r = corrida[3]
    detalle = pd.DataFrame.from_dict(r.attrs["detalle"], orient="index")
    json.dumps(r.attrs)
    assert list(detalle.index) == NOMBRES
    valor = r.set_index(["variante", "conclusion"])["valor"]
    for v, d in detalle.iterrows():
        assert valor[v, "or_lluvia_crudo"] == bool(d["or_crudo"] > 1 and d["p_crudo"] < 0.05)
        assert valor[v, "or_lluvia_mantel_haenszel"] == bool(
            d["or_mantel_haenszel"] > 1 and d["p_mantel_haenszel"] < 0.05)
        assert valor[v, "jaccard_conteo_modelo"] == bool(d["jaccard"] >= 0.5)
    assert detalle.loc["lluvia_5mm", "or_crudo"] != detalle.loc["base", "or_crudo"]
    assert detalle.loc["radio_10km", "or_crudo"] != detalle.loc["base", "or_crudo"]
    assert detalle.loc["umbral_500", "n_exc"] > detalle.loc["base", "n_exc"]
    assert detalle.loc["umbral_2000", "n_exc"] < detalle.loc["base", "n_exc"]
    assert not valor["umbral_500", "or_lluvia_crudo"] and valor["base", "or_lluvia_crudo"]


def test_calculo_imposible_da_none_y_no_se_cae():
    filas, pr, est = _escenario(construir_cr2)
    for f in filas:
        f["laboratorio_norm"] = "AAA"
    r = evaluar_robustez(construir_larga(filas), pr, est, SEMILLA)
    sgs = r[r["variante"] == "solo_sgs"]
    assert len(sgs) == 5
    assert all(v is None for v in sgs["valor"])
    assert not sgs["igual_a_base"].any()
    assert r.loc[r["variante"] == "base", "valor"].notna().all()
    assert r.attrs["detalle"]["solo_sgs"]["n_fechas"] == 0


def test_variante_sin_excedencias_deja_los_modelos_en_none():
    filas, pr, est = _escenario(construir_cr2)
    for f in filas:
        f["valor"] = min(f["valor"], 1500.0)
    r = evaluar_robustez(construir_larga(filas), pr, est, SEMILLA)
    u2000 = r[r["variante"] == "umbral_2000"].set_index("conclusion")
    assert r.attrs["detalle"]["umbral_2000"]["n_exc"] == 0
    sin_modelo = ["or_lluvia_crudo", "or_lluvia_mantel_haenszel", "jaccard_conteo_modelo"]
    assert all(v is None for v in u2000.loc[sin_modelo, "valor"])
    assert u2000.loc["n_cronicas_conteo", "valor"] == 0
    assert u2000.loc["top5_cronicas", "valor"] == ""
    assert not u2000.loc[["or_lluvia_crudo", "jaccard_conteo_modelo"], "igual_a_base"].any()
    assert r.loc[r["variante"] == "base", "valor"].notna().all()
