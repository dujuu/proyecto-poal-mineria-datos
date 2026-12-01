import numpy as np
import pandas as pd
import pytest

from analisis.v3.conftest import construir_larga
from poal.analisis.v3.multiverso import (
    ESCENARIOS_V3,
    REFERENCIA_V3,
    aplicar_escenario_larga,
    correlaciones,
    ejecutar_multiverso,
    pct_cambia,
    ranking_bahias,
    ranking_indeterminadas,
    tendencias,
    valor_oficial,
    variables_censuradas,
)

nan = np.nan
SEMILLA = 20261123


def _crudo(filas: list[tuple[str, str]]) -> pd.DataFrame:
    """CSV crudo mínimo: (valor_lab, valor_criterio) por fila, con id_fila desde 1."""
    df = pd.DataFrame(filas, columns=["valor_lab", "valor_criterio"])
    df["id_fila"] = range(1, len(df) + 1)
    return df


def _deriva_ld(estaciones=("E1", "E2")) -> pd.DataFrame:
    """Valores reales constantes bajo el LD; el LD de SGS baja de 20 a 5 entre 2002 y 2017."""
    filas = []
    for est in estaciones:
        for i, anio in enumerate(range(2002, 2018)):
            ld = 20.0 - i
            for mes in (3, 9):
                filas.append(dict(id_estacion=est, fecha=f"{anio}-{mes:02d}-10",
                                  variable="aceites_grasas", valor=nan, ld=ld, censura="izq"))
    return construir_larga(filas)


def test_escenarios_v3_y_referencia():
    assert ESCENARIOS_V3 == ("oficial", "ld", "ld2", "ldraiz2", "na", "binario", "recensura")
    assert REFERENCIA_V3 == "recensura"


def test_tendencia_por_deriva_de_ld_desaparece_con_recensura():
    larga = _deriva_ld()
    t_ld2 = tendencias(aplicar_escenario_larga(larga, "ld2"), ["aceites_grasas"])
    t_rec = tendencias(aplicar_escenario_larga(larga, "recensura"), ["aceites_grasas"])
    assert list(t_ld2.columns) == ["variable", "id_estacion", "tau", "p", "q", "signo"]
    assert (t_ld2["q"] < 0.05).all() and (t_ld2["signo"] == -1).all()
    assert (t_rec["signo"] == 0).all() and not (t_rec["q"] < 0.05).any()


def test_tendencia_exige_8_anios_y_binario_usa_fraccion_detectada():
    filas = []
    for i, anio in enumerate(range(2002, 2012)):
        for j in range(4):
            detectado = j < i * 4 // 10
            filas.append(dict(id_estacion="E1", fecha=f"{anio}-0{j + 1}-10",
                              variable="plomo_total", valor=2.0 if detectado else nan,
                              ld=nan if detectado else 1.0,
                              censura="ninguna" if detectado else "izq"))
    for anio in range(2002, 2009):
        filas.append(dict(id_estacion="E2", fecha=f"{anio}-05-10", variable="plomo_total",
                          valor=float(anio), censura="ninguna"))
    t = tendencias(aplicar_escenario_larga(construir_larga(filas), "binario"), ["plomo_total"])
    assert t["id_estacion"].tolist() == ["E1"]
    assert t["signo"].iloc[0] == 1


def test_correlacion_espuria_con_censura_compartida():
    rng = np.random.default_rng(SEMILLA)
    filas = []
    for k in range(600):
        fecha = pd.Timestamp("2007-01-01") + pd.Timedelta(days=3 * k)
        censurado = rng.random() < 0.6
        ld = 1.0 if k % 2 else 10.0
        for v in ("a", "b"):
            filas.append(dict(id_estacion=f"E{k % 5}", fecha=fecha, variable=v,
                              valor=nan if censurado else rng.uniform(20, 30),
                              ld=ld if censurado else nan,
                              censura="izq" if censurado else "ninguna"))
    larga = construir_larga(filas)
    c_ld2 = correlaciones(aplicar_escenario_larga(larga, "ld2"), ["a", "b"])
    c_na = correlaciones(aplicar_escenario_larga(larga, "na"), ["a", "b"])
    assert list(c_ld2.columns) == ["a", "b", "rho", "n"]
    assert abs(c_ld2["rho"].iloc[0]) > 0.5
    assert abs(c_na["rho"].iloc[0]) < 0.2 and c_na["n"].iloc[0] < c_ld2["n"].iloc[0]


def test_correlaciones_solo_panel_2007_2011():
    filas = [dict(fecha=f"{a}-0{m}-10", variable=v, valor=float(a + m + (v == "b")))
             for a in (2005, 2008, 2009, 2010) for m in range(1, 9) for v in ("a", "b")]
    c = correlaciones(aplicar_escenario_larga(construir_larga(filas), "ld"), ["a", "b"])
    assert c["n"].iloc[0] == 24


def test_valor_oficial_une_por_id_fila():
    crudo = _crudo([("<0.1", "0.05"), ("0,30", "0,30"), ("ND", "ND"), ("<0.1", "0.05")])
    larga = construir_larga([
        dict(id_fila=4, valor=nan, ld=100.0, censura="izq", variable="cobre_total"),
        dict(id_fila=2, valor=0.3, censura="ninguna", variable="cobre_total"),
        dict(id_fila=1, valor=nan, ld=0.1, censura="izq", variable="cobre_total"),
        dict(id_fila=3, valor=nan, censura="ninguna", variable="cobre_total"),
    ])
    larga.index = [10, 11, 12, 13]
    r = valor_oficial(larga, crudo)
    assert r.index.tolist() == [10, 11, 12, 13]
    np.testing.assert_allclose(r, [50.0, 0.3, 0.05, nan])
    assert r.attrs["no_convertidos"] == 1 and r.attrs["con_factor_unidad"] == 1


def test_valor_oficial_falla_si_falta_id_fila_en_el_crudo():
    larga = construir_larga([dict(id_fila=9)])
    with pytest.raises(ValueError, match="id_fila"):
        valor_oficial(larga, _crudo([("1", "1")]))


def test_aplicar_escenario_larga_oficial_y_binario():
    crudo = _crudo([("<2", "1.0"), ("5", "5")])
    larga = construir_larga([dict(id_fila=1, valor=nan, ld=2.0, censura="izq"),
                             dict(id_fila=2, valor=5.0, censura="ninguna")])
    of = aplicar_escenario_larga(larga, "oficial", crudo=crudo)
    np.testing.assert_allclose(of["valor_esc"], [1.0, 5.0])
    assert (of["escenario"] == "oficial").all()
    np.testing.assert_allclose(aplicar_escenario_larga(larga, "binario")["valor_esc"], [0, 1])
    with pytest.raises(ValueError, match="marciano"):
        aplicar_escenario_larga(larga, "marciano")


def test_ranking_bahias_incluye_empates_en_el_corte():
    filas = []
    for i, (bahia, v) in enumerate([("A", 9.0), ("B", 7.0), ("C", 7.0), ("D", 1.0)]):
        filas += [dict(id_estacion=f"E{i}", cuerpo_agua=bahia, variable="cobre_total", valor=v,
                       fecha=f"2010-0{m}-01") for m in range(1, 4)]
    r = ranking_bahias(aplicar_escenario_larga(construir_larga(filas), "ld"), ["cobre_total"],
                       top=2)
    assert r == {"cobre_total": ["A", "B", "C"]}


def test_pct_cambia_usa_la_union_como_denominador():
    t1 = pd.DataFrame(dict(variable=["v"] * 3, id_estacion=["E1", "E2", "E3"],
                           tau=0.0, p=0.0, q=0.0, signo=[-1, 1, 0]))
    t2 = t1.assign(signo=[-1, -1, 0])
    assert pct_cambia(t1, t2, "tendencias") == pytest.approx(100 * 2 / 3)
    c1 = pd.DataFrame(dict(a=["x", "x"], b=["y", "z"], rho=[0.5, 0.1], n=50))
    c2 = pd.DataFrame(dict(a=["x", "x"], b=["y", "z"], rho=[0.6, 0.4], n=50))
    assert pct_cambia(c1, c2, "correlaciones") == pytest.approx(50.0)
    assert pct_cambia({"v": ["A", "B"]}, {"v": ["B", "C"]}, "ranking") == pytest.approx(
        100 * 2 / 3)
    assert pct_cambia(t1.assign(signo=0), t1.assign(signo=0), "tendencias") == 0.0
    with pytest.raises(ValueError, match="marciano"):
        pct_cambia(t1, t2, "marciano")


def test_variables_censuradas_regla_explicita():
    filas = []
    for i, anio in enumerate(range(2002, 2012)):
        for k in range(60):
            cens = k < 6
            filas.append(dict(fecha=f"{anio}-01-10", variable="censurada",
                              valor=nan if cens else 1.0, ld=1.0 if cens else nan,
                              censura="izq" if cens else "ninguna"))
            filas.append(dict(fecha=f"{anio}-01-10", variable="limpia", valor=1.0))
            filas.append(dict(fecha=f"{anio}-01-10", variable="coliformes_fecales",
                              valor=1600.0 if cens else nan, ld=nan if cens else 2.0,
                              censura="der" if cens else "izq"))
    larga = construir_larga(filas)
    assert variables_censuradas(larga, min_n=500) == ["censurada"]
    assert variables_censuradas(larga, min_n=601) == []


def test_ejecutar_multiverso_resumen_e_invariante_por_construccion():
    larga = _deriva_ld(estaciones=("E1", "E2", "E3"))
    cf = [dict(id_estacion="E1", fecha=f"2010-0{m}-10", valor=v)
          for m, v in zip(range(1, 5), [2000.0, 10.0, 5000.0, 20.0])]
    larga = pd.concat([larga, construir_larga(cf).assign(id_fila=range(1000, 1004))],
                      ignore_index=True)
    crudo = _crudo([("<1", "0.5")] * 1004)
    r = ejecutar_multiverso(larga, SEMILLA, crudo=crudo, min_n=10)
    res = r["resumen"]
    assert list(res.columns) == ["analisis", "escenario", "pct_cambia", "n_conclusiones", "nota"]
    assert set(res["escenario"]) == set(ESCENARIOS_V3) - {"recensura"}
    assert set(res["analisis"]) == {"tendencias", "correlaciones", "ranking", "rq1_exc"}
    exc = res[res["analisis"] == "rq1_exc"]
    assert (exc["pct_cambia"] == 0).all() and (exc["n_conclusiones"] == 2).all()
    assert (exc["nota"] == "invariante por construcción (no evaluado)").all()
    tend = res[res["analisis"] == "tendencias"].set_index("escenario")["pct_cambia"]
    assert tend["ld2"] == 100.0 and tend["oficial"] == 100.0 and tend["na"] == 0.0
    ej = r["ejemplos"]
    assert list(ej.columns) == ["analisis", "escenario", "variable", "n_mejora", "n_empeora"]
    fila = ej[(ej["escenario"] == "ld2") & (ej["variable"] == "aceites_grasas")].iloc[0]
    assert (fila["n_mejora"], fila["n_empeora"]) == (3, 0)
    assert "oficial_sin_ldni" in set(ej["escenario"])


def test_recensura_larga_excluye_ld_no_informativo_del_ld_comun():
    filas = [dict(valor=nan, ld=1.0, censura="izq", variable="cobre_total")] * 19
    filas += [dict(valor=nan, ld=50.0, censura="izq", variable="cobre_total"),
              dict(valor=3.0, censura="ninguna", variable="cobre_total")]
    larga = construir_larga(filas).assign(ld_no_informativo=[False] * 19 + [True, False])
    r = aplicar_escenario_larga(larga, "recensura")
    np.testing.assert_allclose(r["valor_esc"], [0.5] * 19 + [nan, 3.0])


def test_pct_cambia_ranking_excluye_variables_indeterminadas_por_empates():
    muchas = [f"B{i:02d}" for i in range(25)]
    ref = {"zinc_total": muchas, "cobre_total": ["A", "B"]}
    otro = {"zinc_total": muchas[:10], "cobre_total": ["B", "C"]}
    assert ranking_indeterminadas(ref) == ["zinc_total"]
    assert ranking_indeterminadas({"zinc_total": muchas[:20]}) == []
    assert pct_cambia(ref, otro, "ranking") == pytest.approx(100 * 2 / 3)


def test_oficial_sin_ldni_separa_el_efecto_del_ld_no_informativo():
    """Aceites: LD 20 (ldni) hasta 2009 y LD 5 después; sin ldni quedan 8 años constantes.
    Hg total: LD 1 siempre, pero el crudo trae el LD completo hasta 2009 y LD/2 después."""
    filas, crudo = [], []
    for est in ("E1", "E2", "E3"):
        for anio in range(2002, 2018):
            for mes in (3, 9):
                antes = anio < 2010
                ld = 20.0 if antes else 5.0
                filas.append(dict(id_estacion=est, fecha=f"{anio}-{mes:02d}-10",
                                  variable="aceites_grasas", valor=nan, ld=ld, censura="izq",
                                  ld_no_informativo=antes))
                crudo.append((f"<{ld:g}", str(ld / 2)))
                filas.append(dict(id_estacion=est, fecha=f"{anio}-{mes:02d}-10",
                                  variable="mercurio_total", valor=nan, ld=1.0, censura="izq",
                                  ld_no_informativo=False))
                crudo.append(("1", "1.0") if antes else ("<1", "0.5"))
    r = ejecutar_multiverso(construir_larga(filas), SEMILLA, crudo=_crudo(crudo), min_n=10)
    ej = r["ejemplos"].set_index(["escenario", "variable"])["n_mejora"]
    assert ej[("oficial", "aceites_grasas")] == 3 and ej[("oficial_sin_ldni", "aceites_grasas")] == 0
    assert ej[("oficial", "mercurio_total")] == 3 and ej[("oficial_sin_ldni", "mercurio_total")] == 3
    assert ej[("ld2", "mercurio_total")] == 0


def test_ranking_indeterminado_queda_en_nota_y_attrs():
    filas = [dict(id_estacion=f"E{i}", cuerpo_agua=f"B{i:02d}", variable="cobre_total",
                  fecha=f"2010-0{m}-10", valor=nan, ld=1.0, censura="izq")
             for i in range(25) for m in (1, 2)]
    filas += [dict(id_estacion="E0", cuerpo_agua="B00", variable="cobre_total",
                   fecha="2010-05-10", valor=3.0, censura="ninguna")]
    r = ejecutar_multiverso(construir_larga(filas), SEMILLA,
                            crudo=_crudo([("<1", "0.5")] * len(filas)), min_n=10)
    res = r["resumen"]
    nota = res[(res["analisis"] == "ranking") & (res["escenario"] == "ld")]["nota"].iloc[0]
    assert nota == "cobre_total indeterminada en recensura; cobre_total indeterminada en ld"
    assert res.attrs["ranking_indeterminadas"]["recensura"] == ["cobre_total"]
    assert res.attrs["ranking_indeterminadas"]["binario"] == ["cobre_total"]
