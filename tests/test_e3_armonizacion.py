import numpy as np
import pandas as pd
import pytest

from conftest import R, parsear
from poal.e2_enriquecimiento import enriquecer
from poal.e3_armonizacion import armonizar
from poal.registro import Registro


def _pipe(df, cat, reg=None):
    return armonizar(enriquecer(parsear(df), cat, R()), cat, reg if reg is not None else R())


def _n(reg, regla):
    log = reg.a_dataframe()
    return int(log.loc[(log.etapa == "E3") & (log.regla == regla), "n_filas"].sum())


def _valores(n, centro):
    return [f"{v:.6g}" for v in np.linspace(0.8 * centro, 1.2 * centro, n)]


# --- unidad + forma ---------------------------------------------------------

def test_nitrato_ppm_a_n_mg_l(hacer_filas, cat):
    df = armonizar(enriquecer(parsear(hacer_filas(parametro="Nitrato", valor_lab="4.427",
         valor_criterio="4.427", unidad="ppm")), cat, R()), cat, R())
    assert df.variable.iloc[0] == "n_nitrato" and df.valor.iloc[0] == pytest.approx(1.0, rel=1e-3)
    assert df.unidad_canonica.iloc[0] == "mg/L"
    assert df.unidad_original.iloc[0] == "ppm"
    assert df.valor_original_parseado.iloc[0] == pytest.approx(4.427)


def test_metal_mg_l_a_ug_l(hacer_filas, cat):
    df = _pipe(hacer_filas(parametro="Cobre Disuelto", valor_lab=["0.005", "<0.001"],
                           valor_criterio=["0.005", "0.0005"], unidad="mg/L"), cat)
    assert df.unidad_canonica.tolist() == ["ug/L", "ug/L"]
    assert df.valor.iloc[0] == pytest.approx(5.0)
    assert df.ld.iloc[1] == pytest.approx(1.0) and np.isnan(df.valor.iloc[1])


def test_par_de_unidades_desconocido_falla(hacer_filas, cat):
    with pytest.raises(ValueError, match="NMP/100 ml"):
        _pipe(hacer_filas(parametro="Cobre Disuelto", unidad="NMP/100 ml"), cat)


def test_no_muta_entrada(hacer_filas, cat):
    entrada = enriquecer(parsear(hacer_filas(parametro="Nitrato", unidad="ppm")), cat, R())
    copia = entrada.copy()
    armonizar(entrada, cat, R())
    pd.testing.assert_frame_equal(entrada, copia)


# --- corrección de unidad por grupo -----------------------------------------

def _sgs_y_anam(hacer_filas, parametro, unidad, sgs_centro, anam_centro, n=30, parametro_sgs=None):
    sgs = hacer_filas(parametro=parametro_sgs or parametro, unidad=unidad,
                      valor_lab=_valores(n, sgs_centro), valor_criterio="0")
    anam = hacer_filas(parametro=parametro, unidad=unidad, laboratorio="ANAM", fecha="2020-10-15",
                       valor_lab=_valores(n, anam_centro), valor_criterio="0")
    return pd.concat([sgs, anam], ignore_index=True)


def test_unidad_grupo_anam_corregida(hacer_filas, cat):
    # 30 filas SGS cobre_disuelto ~1 ug/L y 30 filas ANAM etiquetadas ug/L con ~0.001
    crudo = _sgs_y_anam(hacer_filas, "Cobre Disuelto", "ug/L", 1.0, 0.001)
    crudo = pd.concat([crudo, hacer_filas(parametro="Cobre Disuelto", laboratorio="ANAM",
                                          fecha="2020-10-15", valor_lab="<0.0002",
                                          valor_criterio="0")], ignore_index=True)
    reg = Registro()
    df = _pipe(crudo, cat, reg)
    anam = df[df.laboratorio_norm == "ANAM"]
    assert anam.valor.median() == pytest.approx(1.0, rel=0.5); assert anam.unidad_corregida.all()
    assert anam.ld.dropna().iloc[0] == pytest.approx(0.2)  # LD también ×1000
    assert not df[df.laboratorio_norm == "SGS"].unidad_corregida.any()
    assert _n(reg, "unidad_grupo_x1000") == 31


def test_unidad_grupo_div1000_amonio(hacer_filas, cat):
    # SGS N-amonio ~0.05 mg/L; ANAM Amonio (NH4) etiquetado mg/L pero en ug/L (~64 → ~50 como N)
    crudo = _sgs_y_anam(hacer_filas, "Amonio", "mg/L", 0.05, 64.4, parametro_sgs="Nitrógeno Amonio")
    reg = Registro()
    df = _pipe(crudo, cat, reg)
    anam = df[df.laboratorio_norm == "ANAM"]
    assert anam.unidad_corregida.all()
    assert anam.valor.median() == pytest.approx(0.05, rel=0.1)
    assert _n(reg, "unidad_grupo_div1000") == 30


def test_grupo_chico_no_se_corrige(hacer_filas, cat):
    crudo = _sgs_y_anam(hacer_filas, "Cobre Disuelto", "ug/L", 1.0, 0.001)
    crudo = crudo.iloc[:39]  # 30 SGS + 9 ANAM
    df = _pipe(crudo, cat)
    assert not df.unidad_corregida.any()


def test_diferencia_intermedia_no_se_corrige(hacer_filas, cat):
    crudo = _sgs_y_anam(hacer_filas, "Cobre Disuelto", "ug/L", 1.0, 0.03)  # d ≈ -1.5
    df = _pipe(crudo, cat)
    assert not df.unidad_corregida.any()


def test_unidad_grupo_sin_referencia_no_falla(hacer_filas, cat):   # Review Focus 5
    # solo filas ANAM de una variable sin datos SGS → valores intactos y registro "sin_referencia"
    crudo = hacer_filas(parametro="Cobre Disuelto", unidad="ug/L", laboratorio="ANAM",
                        fecha="2020-10-15", valor_lab=_valores(15, 0.001), valor_criterio="0")
    reg = Registro()
    df = _pipe(crudo, cat, reg)
    assert np.allclose(df.valor, df.valor_original_parseado)
    assert not df.unidad_corregida.any()
    assert _n(reg, "sin_referencia") == 15


def test_microbiologica_no_se_corrige_por_grupo(hacer_filas, cat):
    crudo = _sgs_y_anam(hacer_filas, "Coliformes Fecales", "NMP/100 ml", 1000.0, 1.0)
    reg = Registro()
    df = _pipe(crudo, cat, reg)
    assert not df.unidad_corregida.any()
    assert np.allclose(df.valor, df.valor_original_parseado)
    assert _n(reg, "unidad_grupo_x1000") == 0 and _n(reg, "sin_referencia") == 0


# --- matriz -----------------------------------------------------------------

def test_agua_de_mar_en_mg_kg_con_letra_S_pasa_a_sedimento(hacer_filas, cat):
    reg = Registro()
    df = _pipe(hacer_filas(cod_estacion="010-S-Ad", parametro="Cobre Total",
                           unidad="mg/kg", valor_lab="12", valor_criterio="12"), cat, reg)
    f = df.iloc[0]
    assert f.matriz == "Sedimento Marino" and f.matriz_original == "Agua de Mar"
    assert f.unidad_canonica == "mg/kg" and f.valor == pytest.approx(12.0)
    assert not f.excluida and f.motivo_exclusion == ""
    assert _n(reg, "matriz_reasignada") == 1


def test_agua_continental_en_porcentaje_con_letra_S_pasa_a_sedimento_continental(hacer_filas, cat):
    df = _pipe(hacer_filas(cod_estacion="010-S-Ln", matriz="Agua Continental", parametro="Fango",
                           unidad="%", valor_lab="40", valor_criterio="40"), cat)
    assert df.matriz.iloc[0] == "Sedimento Continental" and df.unidad_canonica.iloc[0] == "%"


def test_agua_de_mar_en_mg_kg_con_letra_A_se_excluye(hacer_filas, cat):
    reg = Registro()
    crudo = hacer_filas(parametro=["Cobre Total", "Cobre Total"], unidad=["mg/kg", "ug/L"],
                        valor_lab=["12", "1.5"], valor_criterio=["12", "1.5"])
    df = _pipe(crudo, cat, reg)
    assert len(df) == 2  # E3 no elimina filas
    assert df.excluida.tolist() == [True, False]
    assert df.motivo_exclusion.tolist() == ["matriz_unidad_incompatible", ""]
    assert df.matriz.iloc[0] == "Agua de Mar"
    assert df.valor.iloc[0] == pytest.approx(12.0)  # intacto
    assert _n(reg, "matriz_excluida") == 1


def test_sedimento_ppm_es_mg_kg(hacer_filas, cat):
    df = _pipe(hacer_filas(cod_estacion="010-S-Ad", matriz="Sedimento Marino", parametro="Nitrógeno Total",
                           unidad="ppm", valor_lab="350", valor_criterio="350"), cat)
    assert df.unidad_canonica.iloc[0] == "mg/kg" and df.valor.iloc[0] == pytest.approx(350.0)


# --- rulings: referencia degenerada, clorofila, herencia, fuera de ventana ---

def _log(reg, regla):
    log = reg.a_dataframe()
    return log[(log.etapa == "E3") & (log.regla == regla) & (log.n_filas > 0)]


@pytest.mark.parametrize("valores_sgs", [["10"] * 30, ["10", "20"] * 15, _valores(9, 10.0)])
def test_referencia_degenerada_no_corrige(hacer_filas, cat, valores_sgs):
    # SGS constante (=LD), con 2 valores distintos, o con < 10 exactos: referencia inválida
    sgs = hacer_filas(parametro="Cobre Disuelto", valor_lab=valores_sgs, valor_criterio="0")
    anam = hacer_filas(parametro="Cobre Disuelto", laboratorio="ANAM", fecha="2020-10-15",
                       valor_lab=_valores(30, 0.01), valor_criterio="0")
    reg = Registro()
    df = _pipe(pd.concat([sgs, anam], ignore_index=True), cat, reg)
    assert not df.unidad_corregida.any()
    assert np.allclose(df.valor, df.valor_original_parseado)
    assert _n(reg, "unidad_grupo_x1000") == 0
    assert _n(reg, "referencia_degenerada") >= 30
    assert "ANAM" in " ".join(_log(reg, "referencia_degenerada").ejemplos)


def test_clorofila_no_aplica_regla_escala_ni_correccion(hacer_filas, cat):
    p = cat.parametros.set_index("parametro")
    assert not p.loc["Clorofila a", "aplicar_regla_escala"]
    assert "no usar en análisis" in p.loc["Clorofila a", "nota"]
    crudo = _sgs_y_anam(hacer_filas, "Clorofila a", "ug/L", 1000.0, 1.0)
    reg = Registro()
    df = _pipe(crudo, cat, reg)
    assert not df.unidad_corregida.any()
    assert _n(reg, "unidad_grupo_x1000") == 0


def _anam_metales(hacer_filas, chico_n, chico_param="Cadmio Disuelto", corregidos=("Cobre Disuelto", "Plomo Disuelto")):
    partes = []
    for p in list(corregidos) + [chico_param]:
        partes.append(hacer_filas(parametro=p, valor_lab=_valores(30, 1.0), valor_criterio="0"))
    for p in corregidos:
        partes.append(hacer_filas(parametro=p, laboratorio="ANAM", fecha="2020-10-15",
                                  valor_lab=_valores(30, 0.001), valor_criterio="0"))
    partes.append(hacer_filas(parametro=chico_param, laboratorio="ANAM", fecha="2020-10-15",
                              valor_lab=_valores(chico_n, 0.001) + ["<0.0002"], valor_criterio="0"))
    return pd.concat(partes, ignore_index=True)


def test_grupo_chico_hereda_factor(hacer_filas, cat):
    reg = Registro()
    df = _pipe(_anam_metales(hacer_filas, chico_n=3), cat, reg)
    cad = df[(df.laboratorio_norm == "ANAM") & (df.variable == "cadmio_disuelto")]
    assert len(cad) == 4
    assert cad.unidad_corregida.all() and cad.unidad_corregida_heredada.all()
    assert cad.valor.median() == pytest.approx(1.0, rel=0.5)
    assert cad.ld.dropna().iloc[0] == pytest.approx(0.2)
    directos = df[(df.laboratorio_norm == "ANAM") & (df.variable != "cadmio_disuelto")]
    assert directos.unidad_corregida.all() and not directos.unidad_corregida_heredada.any()
    assert _n(reg, "unidad_grupo_heredada") == 4


def test_no_hereda_con_un_solo_grupo_corregido(hacer_filas, cat):
    df = _pipe(_anam_metales(hacer_filas, chico_n=3, corregidos=("Cobre Disuelto",)), cat)
    cad = df[(df.laboratorio_norm == "ANAM") & (df.variable == "cadmio_disuelto")]
    assert not cad.unidad_corregida.any() and not cad.unidad_corregida_heredada.any()


def test_no_hereda_otra_familia(hacer_filas, cat):
    # Nitrógeno Amonio (nutrientes, mg/L canónica) no hereda de metales ANAM ug/L
    df = _pipe(_anam_metales(hacer_filas, chico_n=3, chico_param="Nitrógeno Amonio"), cat)
    amo = df[(df.laboratorio_norm == "ANAM") & (df.variable == "n_amonio")]
    assert not amo.unidad_corregida.any()


def test_fuera_de_ventana_se_registra(hacer_filas, cat):
    crudo = _sgs_y_anam(hacer_filas, "Cobre Disuelto", "ug/L", 1.0, 0.0085)  # d ≈ -2.07
    reg = Registro()
    df = _pipe(crudo, cat, reg)
    assert not df.unidad_corregida.any()
    fila = _log(reg, "fuera_de_ventana")
    assert int(fila.n_filas.sum()) == 30
    ej = fila.ejemplos.iloc[0]
    assert "laboratorio_norm=ANAM" in ej and "variable=cobre_disuelto" in ej and "d=-2.0" in ej


def test_fosfato_po4_se_convierte_a_p(hacer_filas, cat):
    df = armonizar(enriquecer(parsear(hacer_filas(parametro="Fosfato", valor_lab="1.0",
         valor_criterio="1.0", unidad="mg/L")), cat, R()), cat, R())
    assert df.variable.iloc[0] == "fosfato_p" and df.valor.iloc[0] == pytest.approx(0.3261, rel=1e-3)
