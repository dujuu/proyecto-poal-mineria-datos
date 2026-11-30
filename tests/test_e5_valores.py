import numpy as np
import pandas as pd
import pytest

from conftest import R, parsear
from poal.e2_enriquecimiento import enriquecer
from poal.e3_armonizacion import armonizar
from poal.e4_duplicados import resolver_duplicados
from poal.e5_valores import (
    REGLAS,
    anular_ceros,
    anular_imposibles,
    aplicar_reglas_valores,
    corregir_escala,
    marcar_redundantes,
    marcar_unidad_incierta,
    reclasificar_exacto_igual_ld,
)


def _fechas(n):
    return [str(d.date()) for d in pd.date_range("2010-01-01", periods=n, freq="D")]


def _e4(df, cat):
    """Corre E1→E4 sobre filas del fixture."""
    df = df.assign(id_fila=range(1, len(df) + 1))
    return resolver_duplicados(armonizar(enriquecer(parsear(df), cat, R()), cat, R()), R())


def _n(reg, regla):
    log = reg.a_dataframe()
    return int(log.loc[(log.etapa == "E5") & (log.regla == regla), "n_filas"].sum())


def _serie(hacer_filas, cat, valores, **kw):
    """Filas con fechas distintas (sin conflictos E4) y valor_criterio = valor_lab."""
    v = [str(x) for x in valores]
    crit = [x.lstrip("<>") for x in v]
    return _e4(hacer_filas(valor_lab=v, valor_criterio=crit, fecha=_fechas(len(v)), **kw), cat)


NITRATO = dict(parametro="Nitrógeno Nitrato", unidad="mg/L")


# --- escala -------------------------------------------------------------------

def test_escala_x1000_se_corrige(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [0.5] * 29 + [600.0], **NITRATO)
    reg = R()
    out = corregir_escala(df, cat, reg)
    fila = out[out.id_fila == 30].iloc[0]
    assert fila.valor == pytest.approx(0.6) and fila.escala == "corregida"
    assert (out[out.id_fila != 30].escala == "ok").all()
    assert _n(reg, "escala_corregida") == 1 and _n(reg, "escala_invalida") == 0


def test_escala_imposible_queda_nan(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [0.5] * 29 + [9e9], **NITRATO)
    reg = R()
    out = corregir_escala(df, cat, reg)
    fila = out[out.id_fila == 30].iloc[0]
    assert np.isnan(fila.valor) and fila.escala == "invalida"
    assert _n(reg, "escala_invalida") == 1


def test_coliformes_no_aplican_escala(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [4] * 29 + [50000],
                parametro="Coliformes Fecales", unidad="NMP/100 ml")
    out = corregir_escala(df, cat, R())
    assert out[out.id_fila == 30].valor.iloc[0] == 50000
    assert (out.escala == "ok").all()


def test_escala_grupo_chico_sin_mediana(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [0.5] * 8 + [600.0], **NITRATO)
    reg = R()
    out = corregir_escala(df, cat, reg)
    assert out[out.id_fila == 9].valor.iloc[0] == 600.0 and (out.escala == "ok").all()
    assert _n(reg, "escala_sin_mediana") == 9


def test_escala_ignora_excluidas(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [0.5] * 29 + [600.0], **NITRATO)
    df.loc[df.id_fila == 30, "excluida"] = True
    out = corregir_escala(df, cat, R())
    fila = out[out.id_fila == 30].iloc[0]
    assert fila.valor == 600.0 and fila.escala == "ok"


def test_escala_no_muta_entrada(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [0.5] * 29 + [600.0], **NITRATO)
    copia = df.copy()
    corregir_escala(df, cat, R())
    pd.testing.assert_frame_equal(df, copia)


# --- exacto = LD modal ----------------------------------------------------------

HG = dict(parametro="Mercurio Disuelto", unidad="ug/L")


def test_exacto_igual_ld_modal_se_reclasifica(hacer_filas, cat):
    df = _serie(hacer_filas, cat, ["<1.0"] * 10 + [1.0] * 9 + [0.0007], **HG)
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    re = out[out.id_fila.between(11, 19)]
    assert (re.censura == "izq").all() and (re.operador == "<").all()
    assert (re.ld == 1.0).all() and re.valor.isna().all() and re.reclasificado_ld.all()
    queda = out[out.id_fila == 20].iloc[0]
    assert queda.censura == "ninguna" and queda.valor == pytest.approx(0.0007)
    assert not queda.reclasificado_ld
    assert _n(reg, "reclasificado_ld") == 9


def test_exacto_igual_ld_bajo_20pct_no_se_toca(hacer_filas, cat):
    df = _serie(hacer_filas, cat, ["<1.0"] * 10 + [1.0] + [0.3] * 9, **HG)
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    assert not out.reclasificado_ld.any()
    assert out[out.id_fila == 11].censura.iloc[0] == "ninguna"
    assert _n(reg, "reclasificado_ld") == 0


def test_reclasificacion_por_laboratorio(hacer_filas, cat):
    # el LD modal de SGS no aplica a los exactos de otro laboratorio
    lab = ["SGS"] * 10 + ["ANAM"] * 10
    df = _serie(hacer_filas, cat, ["<1.0"] * 10 + [1.0] * 10, laboratorio=lab, **HG)
    out = reclasificar_exacto_igual_ld(df, R())
    assert not out.reclasificado_ld.any()


# --- exacto = LD concentrado en un año -----------------------------------------------

PLOMO = dict(parametro="Plomo Total", unidad="ug/L")


def _por_anio(hacer_filas, cat, filas, **kw):
    """Filas (anio, valor_lab) con una fecha diaria distinta por fila dentro de cada año."""
    fechas, vistos = [], {}
    for anio, _ in filas:
        k = vistos.get(anio, 0)
        vistos[anio] = k + 1
        fechas.append(str((pd.Timestamp(f"{anio}-01-01") + pd.Timedelta(days=k)).date()))
    v = [str(x) for _, x in filas]
    crit = [x.lstrip("<>") for x in v]
    return _e4(hacer_filas(valor_lab=v, valor_criterio=crit, fecha=fechas, **kw), cat)


def _filas_2005_2010(n_exactos, n_censurados, ld):
    """Años 2005–2010 con exactos de parte decimal .03 (nunca iguales a un `ld` entero) y `<ld`."""
    filas = []
    for i, anio in enumerate(range(2005, 2011)):
        filas += [(anio, round(1.03 + 0.1 * k + i, 2)) for k in range(n_exactos // 6)]
        filas += [(anio, f"<{ld}")] * (n_censurados // 6 + (i < n_censurados % 6))
    return filas


def test_reclasifica_ld_concentrado_en_un_anio(hacer_filas, cat):
    filas = ([(2002, 50)] * 10 + [(2002, v) for v in (7.3, 8.1, 9.4, 6.2, 5.5)]
             + _filas_2005_2010(300, 50, 50))
    df = _por_anio(hacer_filas, cat, filas, **PLOMO)
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    re = out[out.id_fila.between(1, 10)]
    assert (re.censura == "izq").all() and (re.operador == "<").all()
    assert (re.ld == 50).all() and re.valor.isna().all() and re.reclasificado_ld.all()
    resto = out[out.id_fila.between(11, 15)]
    assert (resto.censura == "ninguna").all() and resto.valor.notna().all()
    assert out.reclasificado_ld.sum() == 10
    assert _n(reg, "reclasificado_ld_anio") == 10 and _n(reg, "reclasificado_ld") == 0


def test_ld_por_anio_bajo_20pct_del_anio_no_se_toca(hacer_filas, cat):
    # 3 de 20 exactos de 2002 (15 %): no alcanza el 20 % del año
    filas = ([(2002, 50)] * 3 + [(2002, 1.0 + 0.1 * k) for k in range(17)]
             + _filas_2005_2010(300, 50, 50))
    df = _por_anio(hacer_filas, cat, filas, **PLOMO)
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    assert not out.reclasificado_ld.any()
    assert _n(reg, "reclasificado_ld_anio") == 0


def test_ld_por_anio_exige_un_ld_censurado_del_grupo(hacer_filas, cat):
    # el grupo solo tiene censurados `<10`: los exactos de 50 no corresponden a ningún LD
    filas = ([(2002, 50)] * 10 + [(2002, 7.3)] * 5 + _filas_2005_2010(300, 50, 10))
    df = _por_anio(hacer_filas, cat, filas, **PLOMO)
    out = reclasificar_exacto_igual_ld(df, R())
    assert not out.reclasificado_ld.any()


def test_ld_por_anio_no_cruza_laboratorios(hacer_filas, cat):
    # los LD censurados son de SGS; los exactos de 50 concentrados en 2002 son de otro laboratorio
    filas = [(2002, 50)] * 10 + [(2002, 7.3)] * 5 + _filas_2005_2010(300, 50, 50)
    lab = ["ANAM"] * 15 + ["SGS"] * (len(filas) - 15)
    df = _por_anio(hacer_filas, cat, filas, laboratorio=lab, **PLOMO)
    out = reclasificar_exacto_igual_ld(df, R())
    assert not out.reclasificado_ld.any()


def test_fila_de_la_primera_pasada_no_se_vuelve_a_contar_por_anio(hacer_filas, cat):
    # 50 es ≥ 20 % de los exactos del grupo entero: la reclasifica la primera pasada y la
    # segunda ya no la cuenta
    filas = ([(2002, 50)] * 10 + [(2002, 7.3)] * 5 + [(2003, 50)] * 10 + [(2003, 8.4)] * 5
             + [(2004, v) for v in (6.1, 6.2, 6.3, 6.4, 6.5)] + [(2004, "<50")] * 5)
    df = _por_anio(hacer_filas, cat, filas, **PLOMO)
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    assert out.reclasificado_ld.sum() == 20
    assert _n(reg, "reclasificado_ld") == 20 and _n(reg, "reclasificado_ld_anio") == 0


def test_por_anio_no_reclasifica_sin_pico(hacer_filas, cat):
    # enteros 1/2/3 parejos (45/44/39): el 1 supera el 20 % del año pero no destaca sobre el 2
    filas = ([(2017, 1)] * 45 + [(2017, 2)] * 44 + [(2017, 3)] * 39
             + _filas_2005_2010(300, 50, 1))
    df = _por_anio(hacer_filas, cat, filas, parametro="Cobre Disuelto", unidad="ug/L")
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    assert not out.reclasificado_ld.any()
    assert (out[out.id_fila.between(1, 128)].censura == "ninguna").all()
    assert _n(reg, "reclasificado_ld_anio") == 0 and _n(reg, "reclasificado_ld") == 0


def test_por_anio_reclasifica_con_pico_justo_de_2x(hacer_filas, cat):
    # 20 exactos de 1 frente a 10 del valor más frecuente: 20 ≥ 2 × 10 alcanza
    filas = ([(2017, 1)] * 20 + [(2017, 2)] * 10 + [(2017, 3)] * 5
             + _filas_2005_2010(300, 50, 1))
    df = _por_anio(hacer_filas, cat, filas, parametro="Cobre Disuelto", unidad="ug/L")
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    assert out[out.id_fila.between(1, 20)].reclasificado_ld.all()
    assert not out[out.id_fila.between(21, 35)].reclasificado_ld.any()
    assert _n(reg, "reclasificado_ld_anio") == 20


def test_por_anio_otro_ld_del_grupo_no_compite_en_el_pico(hacer_filas, cat):
    # 50 (×10) y 10 (×9) son LD del grupo: ninguno cuenta como el "otro valor" del otro
    filas = ([(2002, 50)] * 10 + [(2002, 10)] * 9 + [(2002, 7.3)] * 2
             + _filas_2005_2010(300, 50, 50) + [(2006, "<10")] * 5)
    df = _por_anio(hacer_filas, cat, filas, **PLOMO)
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    assert out[out.id_fila.between(1, 19)].reclasificado_ld.all()
    assert not out[out.id_fila.between(20, 21)].reclasificado_ld.any()
    assert _n(reg, "reclasificado_ld_anio") == 19


def test_microbiologica_no_se_reclasifica_por_anio(hacer_filas, cat):
    filas = ([(2002, 2)] * 10 + [(2002, 4.5)] * 5 + _filas_2005_2010(300, 50, 2))
    df = _por_anio(hacer_filas, cat, filas, parametro="Coliformes Fecales", unidad="NMP/100 ml")
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    dos = out[out.id_fila.between(1, 10)]
    assert (dos.censura == "ninguna").all() and (dos.valor == 2.0).all()
    assert not out.reclasificado_ld.any()
    assert _n(reg, "reclasificado_ld_anio") == 0 and _n(reg, "reclasificado_ld") == 0


# --- imposibles y ceros -------------------------------------------------------------

def test_oxigeno_33_es_imposible(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [7.0, 33.0], parametro="Oxigeno Disuelto", unidad="mg/L")
    reg = R()
    out = anular_imposibles(df, cat, reg)
    fila = out[out.id_fila == 2].iloc[0]
    assert np.isnan(fila.valor) and fila.imposible
    assert out[out.id_fila == 1].valor.iloc[0] == 7.0
    assert _n(reg, "imposible") == 1


def test_negativo_es_imposible(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [-0.2], **NITRATO)
    out = anular_imposibles(df, cat, R())
    assert np.isnan(out.valor.iloc[0]) and out.imposible.iloc[0]


def test_cero_en_hierro_es_relleno_y_en_granulometria_no(hacer_filas, cat):
    fe = _serie(hacer_filas, cat, [0, 5], parametro="Hierro Total", unidad="ug/L")
    gr = _serie(hacer_filas, cat, [0], parametro="Fango", unidad="%",
                matriz="Sedimento Marino", cod_estacion="020-S-Cd")
    reg = R()
    out = anular_ceros(pd.concat([fe, gr], ignore_index=True), reg)
    assert np.isnan(out.valor.iloc[0]) and out.cero_relleno.iloc[0]
    assert out.valor.iloc[1] == 5 and not out.cero_relleno.iloc[1]
    assert out.valor.iloc[2] == 0 and not out.cero_relleno.iloc[2]
    assert _n(reg, "cero_relleno") == 1


# --- redundancia (Review Focus 4) ------------------------------------------------

def test_fosfato_identico_a_fosforo_total_marca_redundante(hacer_filas, cat):
    # "P - Fosfato" (factor 1): "Fosfato" ahora se convierte PO4 -> P y ya no coincide con el P total
    df = _e4(hacer_filas(parametro=["P - Fosfato", "Fósforo Total", "P - Fosfato", "Fósforo Total"],
                         valor_lab=["0.05", "0.05", "0.05", "0.07"],
                         valor_criterio=["0.05", "0.05", "0.05", "0.07"],
                         fecha=["2010-01-01", "2010-01-01", "2010-01-02", "2010-01-02"],
                         unidad="mg/L"), cat)
    reg = R()
    out = marcar_redundantes(df, reg)
    assert len(out) == 4  # ambas filas se conservan
    mismo_dia = out[out.fecha == "2010-01-01"]
    assert mismo_dia.redundante.all() and (mismo_dia.valor == 0.05).all()
    assert not out[out.fecha == "2010-01-02"].redundante.any()
    assert _n(reg, "redundante") == 2


# --- unidad incierta (ANAM frente a SGS) -------------------------------------------------

CADMIO = dict(parametro="Cadmio Disuelto", unidad="ug/L")
COBRE = dict(parametro="Cobre Disuelto", unidad="ug/L")
ESTACIONES = ["001-A-An", "001-A-Sr", "005-A-Chn", "005-A-Pg", "010-A-Ar"]


def _sgs_y_anam(hacer_filas, cat, sgs, anam, n_est=4, **kw):
    """Por estación, mediciones exactas de SGS (2010) y de ANAM (2020), con fechas distintas."""
    filas = []
    for est in ESTACIONES[:n_est]:
        filas += [(est, "SGS", f"2010-01-{k + 1:02d}", v) for k, v in enumerate(sgs)]
        filas += [(est, "ANAM", f"2020-01-{k + 1:02d}", v) for k, v in enumerate(anam)]
    v = [str(x) for *_, x in filas]
    return _e4(hacer_filas(cod_estacion=[f[0] for f in filas], laboratorio=[f[1] for f in filas],
                           fecha=[f[2] for f in filas], valor_lab=v, valor_criterio=v, **kw), cat)


def test_marca_grupo_anam_40x_sobre_sgs(hacer_filas, cat):
    df = _sgs_y_anam(hacer_filas, cat, [0.09, 0.11], [3.6, 4.4], **CADMIO)
    reg = R()
    out = marcar_unidad_incierta(df, reg)
    anam = out.laboratorio_norm == "ANAM"
    assert anam.sum() == 8 and out.loc[anam, "unidad_incierta"].all()
    assert not out.loc[~anam, "unidad_incierta"].any()
    assert out.unidad_incierta.dtype == bool
    assert _n(reg, "unidad_incierta") == 8


def test_no_marca_si_razon_menor_a_factor(hacer_filas, cat):
    df = _sgs_y_anam(hacer_filas, cat, [0.09, 0.11], [0.27, 0.33], **CADMIO)
    reg = R()
    out = marcar_unidad_incierta(df, reg)
    assert not out.unidad_incierta.any()
    assert _n(reg, "unidad_incierta") == 0


def test_no_marca_con_pocas_estaciones_comunes(hacer_filas, cat):
    df = _sgs_y_anam(hacer_filas, cat, [0.09, 0.11], [3.6, 4.4], n_est=2, **CADMIO)
    out = marcar_unidad_incierta(df, R())
    assert not out.unidad_incierta.any()


def test_razon_igual_al_factor_marca(hacer_filas, cat):
    df = _sgs_y_anam(hacer_filas, cat, [0.1], [1.0], n_est=3, **CADMIO)
    out = marcar_unidad_incierta(df, R())
    assert out.loc[out.laboratorio_norm == "ANAM", "unidad_incierta"].all()


def test_anam_muy_bajo_frente_a_sgs_tambien_marca(hacer_filas, cat):
    df = _sgs_y_anam(hacer_filas, cat, [4.0, 4.4], [0.09, 0.11], **CADMIO)
    out = marcar_unidad_incierta(df, R())
    assert out.loc[out.laboratorio_norm == "ANAM", "unidad_incierta"].all()
    assert not out.loc[out.laboratorio_norm == "SGS", "unidad_incierta"].any()


def test_estaciones_sin_ambos_laboratorios_no_cuentan(hacer_filas, cat):
    # ANAM mide en 4 estaciones pero solo 2 tienen también SGS
    df = _sgs_y_anam(hacer_filas, cat, [0.09, 0.11], [3.6, 4.4], **CADMIO)
    sin_ref = df.id_estacion.isin(ESTACIONES[2:]) & (df.laboratorio_norm == "SGS")
    out = marcar_unidad_incierta(df[~sin_ref], R())
    assert not out.unidad_incierta.any()


def test_unidad_incierta_por_variable_y_matriz(hacer_filas, cat):
    cd = _sgs_y_anam(hacer_filas, cat, [0.09, 0.11], [3.6, 4.4], **CADMIO)
    cu = _sgs_y_anam(hacer_filas, cat, [0.9, 1.1], [0.9, 1.1], **COBRE)
    sed = _sgs_y_anam(hacer_filas, cat, [0.9, 1.1], [0.9, 1.1], **CADMIO).assign(
        matriz="Sedimento Marino")
    out = marcar_unidad_incierta(pd.concat([cd, cu, sed], ignore_index=True), R())
    marcadas = out[out.unidad_incierta]
    assert len(marcadas) == 8 and set(marcadas.laboratorio_norm) == {"ANAM"}
    assert set(marcadas.variable) == {"cadmio_disuelto"} and set(marcadas.matriz) == {"Agua de Mar"}
    anam = out.laboratorio_norm == "ANAM"
    assert anam.sum() == 24 and not out.loc[anam & (out.variable == "cobre_disuelto"), "unidad_incierta"].any()
    assert not out.loc[anam & (out.matriz == "Sedimento Marino"), "unidad_incierta"].any()


def test_unidad_incierta_marca_censuradas_pero_no_excluidas(hacer_filas, cat):
    df = _sgs_y_anam(hacer_filas, cat, [0.09, 0.11], [3.6, 4.4], **CADMIO)
    cens = (df.laboratorio_norm == "ANAM") & (df.id_estacion == ESTACIONES[0]) & (df.fecha.dt.day == 1)
    df.loc[cens, ["censura", "ld", "valor"]] = ["izq", 4.0, np.nan]
    excl = (df.laboratorio_norm == "ANAM") & (df.id_estacion == ESTACIONES[1]) & (df.fecha.dt.day == 2)
    df.loc[excl, "excluida"] = True
    out = marcar_unidad_incierta(df, R())
    assert out.loc[cens, "unidad_incierta"].all()
    assert not out.loc[excl, "unidad_incierta"].any()
    anam_activas = (out.laboratorio_norm == "ANAM") & ~out.excluida
    assert out.loc[anam_activas, "unidad_incierta"].all()


def test_excluidas_no_entran_a_las_medianas(hacer_filas, cat):
    df = _sgs_y_anam(hacer_filas, cat, [0.09, 0.11], [3.6, 4.4], **CADMIO)
    df.loc[df.id_estacion.isin(ESTACIONES[2:]) & (df.laboratorio_norm == "SGS"), "excluida"] = True
    out = marcar_unidad_incierta(df, R())
    assert not out.unidad_incierta.any()


def test_unidad_incierta_no_cambia_valores_ni_muta_entrada(hacer_filas, cat):
    df = _sgs_y_anam(hacer_filas, cat, [0.09, 0.11], [3.6, 4.4], **CADMIO)
    copia = df.copy()
    out = marcar_unidad_incierta(df, R())
    pd.testing.assert_frame_equal(df, copia)
    pd.testing.assert_frame_equal(out.drop(columns="unidad_incierta"), df)


def test_unidad_incierta_parametros_lab_ref_factor_y_minimo(hacer_filas, cat):
    df = _sgs_y_anam(hacer_filas, cat, [0.09, 0.11], [0.27, 0.33], **CADMIO)
    assert not marcar_unidad_incierta(df, R()).unidad_incierta.any()
    out = marcar_unidad_incierta(df, R(), factor=2.0)
    assert out.loc[out.laboratorio_norm == "ANAM", "unidad_incierta"].all()
    assert not marcar_unidad_incierta(df, R(), factor=2.0, min_estaciones=5).unidad_incierta.any()
    inv = marcar_unidad_incierta(df, R(), lab="SGS", ref="ANAM", factor=2.0)
    assert inv.loc[inv.laboratorio_norm == "SGS", "unidad_incierta"].all()


def test_unidad_incierta_sin_laboratorio_de_referencia(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [1.2, 3.4], laboratorio="ANAM", **CADMIO)
    reg = R()
    out = marcar_unidad_incierta(df, reg)
    assert not out.unidad_incierta.any() and _n(reg, "unidad_incierta") == 0


# --- cadena completa -----------------------------------------------------------------

def test_aplicar_reglas_registra_todas_las_reglas(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [1.2, 3.4])
    reg = R()
    out = aplicar_reglas_valores(df, cat, reg)
    log = reg.a_dataframe()
    assert set(REGLAS) <= set(log[log.etapa == "E5"].regla)
    for col in ["escala", "reclasificado_ld", "imposible", "cero_relleno", "redundante",
                "unidad_incierta"]:
        assert col in out.columns
    assert out.unidad_incierta.dtype == bool and not out.unidad_incierta.any()
    assert len(out) == len(df)


def test_imposible_ignora_excluidas(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [33.0], parametro="Oxigeno Disuelto", unidad="mg/L")
    df["excluida"] = True
    out = anular_imposibles(df, cat, R())
    assert out.valor.iloc[0] == 33.0 and not out.imposible.iloc[0]


def test_exacto_igual_a_cualquier_ld_censurado_se_reclasifica(hacer_filas, cat):
    # aceites: LD 5 (modal) y LD 10; exactos 5 (3/10) y 10 (2/10) superan el 20 % cada uno
    v = ["<5"] * 6 + ["<10"] * 2 + ["5"] * 3 + ["10"] * 2 + ["7"] * 5
    df = _serie(hacer_filas, cat, v, parametro="Aceites y Grasas", unidad="mg/L")
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    cinco, diez = out[out.id_fila.between(9, 11)], out[out.id_fila.between(12, 13)]
    assert cinco.reclasificado_ld.all() and (cinco.ld == 5).all() and (cinco.censura == "izq").all()
    assert diez.reclasificado_ld.all() and (diez.ld == 10).all() and diez.valor.isna().all()
    assert not out[out.id_fila >= 14].reclasificado_ld.any()
    assert _n(reg, "reclasificado_ld") == 5


def test_ld_no_modal_bajo_20pct_no_se_toca(hacer_filas, cat):
    # exactos 10 = 1/10 (< 20 %) aunque 10 sea un LD censurado; 5 = 3/10 sí
    v = ["<5"] * 6 + ["<10"] * 2 + ["5"] * 3 + ["10"] + ["7"] * 6
    df = _serie(hacer_filas, cat, v, parametro="Aceites y Grasas", unidad="mg/L")
    out = reclasificar_exacto_igual_ld(df, R())
    assert out[out.id_fila.between(9, 11)].reclasificado_ld.all()
    assert not out[out.id_fila == 12].reclasificado_ld.iloc[0]


def test_haps_total_no_aplica_escala(hacer_filas, cat):
    df = _serie(hacer_filas, cat, [0.0001] * 29 + [0.5],
                parametro="Hidrocarburo aromático policíclico (HAPs)", unidad="ug/L")
    out = corregir_escala(df, cat, R())
    assert out[out.id_fila == 30].valor.iloc[0] == 0.5 and (out.escala == "ok").all()


def test_coliformes_exacto_igual_ld_no_se_reclasifica(hacer_filas, cat):
    v = ["<2"] * 5 + ["2"] * 5 + ["4.5"] * 5
    df = _serie(hacer_filas, cat, v, parametro="Coliformes Fecales", unidad="NMP/100 ml")
    reg = R()
    out = reclasificar_exacto_igual_ld(df, reg)
    dos = out[out.id_fila.between(6, 10)]
    assert (dos.censura == "ninguna").all() and (dos.valor == 2.0).all()
    assert not out.reclasificado_ld.any() and _n(reg, "reclasificado_ld") == 0
