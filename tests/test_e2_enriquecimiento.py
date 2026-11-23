import pandas as pd
import pytest

from conftest import parsear
from poal.catalogos import ClaveDesconocida
from poal.e2_enriquecimiento import enriquecer
from poal.registro import Registro


def test_campana_enero_semestre2_es_anio_anterior(hacer_filas, cat):
    df = enriquecer(parsear(hacer_filas(fecha="2011-01-10", semestre="2")), cat, Registro())
    assert df.campana.iloc[0] == "2010-S2" and df.temporada.iloc[0] == "verano"
    assert df.anio.iloc[0] == 2011 and df.mes.iloc[0] == 1 and df.anio_campana.iloc[0] == 2010


def test_campana_normal_y_temporada_resto(hacer_filas, cat):
    df = enriquecer(parsear(hacer_filas(fecha="2010-06-20", semestre="1")), cat, Registro())
    assert df.campana.iloc[0] == "2010-S1" and df.temporada.iloc[0] == "resto"


@pytest.mark.parametrize("mes,temporada", [(12, "verano"), (3, "verano"), (4, "resto"), (11, "resto")])
def test_temporada_dic_mar(hacer_filas, cat, mes, temporada):
    df = enriquecer(parsear(hacer_filas(fecha=f"2010-{mes:02d}-15")), cat, Registro())
    assert df.temporada.iloc[0] == temporada


def test_fecha_aproximada_y_ventana(hacer_filas, cat):
    df = enriquecer(parsear(hacer_filas(laboratorio="Fundacion Chile", fecha="1994-04-01")), cat, Registro())
    assert df.fecha_aproximada.iloc[0] and not df.ventana_principal.iloc[0]
    assert df.laboratorio_norm.iloc[0] == "Fundación Chile"


def test_fecha_aproximada_2009_01_01_y_sgs_ventana(hacer_filas, cat):
    df = enriquecer(parsear(hacer_filas(fecha=["2009-01-01", "2009-01-02"])), cat, Registro())
    assert df.fecha_aproximada.tolist() == [True, False]
    assert df.ventana_principal.all()


def test_union_catalogos_y_chanaral(hacer_filas, cat):
    df = enriquecer(parsear(hacer_filas(cuerpo_agua="CHANARAL", parametro="Nitrato")), cat, Registro())
    f = df.iloc[0]
    assert f.cuerpo_agua == "CHAÑARAL"
    assert f.id_estacion == "010-A-Ar" and f.macrozona == "norte" and f.tipo_sitio == "desembocadura"
    assert f.variable == "n_nitrato" and f.familia == "nutrientes"
    assert f.era_lab == "sgs_2002_2017"
    assert isinstance(df.fecha.iloc[0], pd.Timestamp)


def test_falla_con_clave_desconocida(hacer_filas, cat):
    with pytest.raises(ClaveDesconocida):
        enriquecer(parsear(hacer_filas(parametro="Inexistente")), cat, Registro())


def test_no_muta_entrada_y_conserva_filas(hacer_filas, cat):
    entrada = parsear(hacer_filas(fecha=["2010-01-01", "2011-02-02", "2012-03-03"]))
    copia = entrada.copy()
    out = enriquecer(entrada, cat, Registro())
    pd.testing.assert_frame_equal(entrada, copia)
    assert len(out) == 3 and out.index.equals(entrada.index)


def test_registra_reglas_e2(hacer_filas, cat):
    reg = Registro()
    enriquecer(parsear(hacer_filas(cuerpo_agua="CHANARAL", fecha="2011-01-10", semestre="2")), cat, reg)
    log = reg.a_dataframe()
    assert set(log.etapa) == {"E2"}
    n = log.set_index("regla").n_filas
    assert n["cuerpo_agua_normalizado"] == 1 and n["campana_anio_anterior"] == 1


@pytest.mark.parametrize("fecha,semestre,atipico", [
    ("2010-04-10", "1", False), ("2010-08-10", "1", True), ("2010-12-10", "1", True),
    ("2010-10-10", "2", False), ("2011-01-10", "2", False), ("2010-04-10", "2", True)])
def test_mes_atipico_informativo(hacer_filas, cat, fecha, semestre, atipico):
    reg = Registro()
    df = enriquecer(parsear(hacer_filas(fecha=fecha, semestre=semestre)), cat, reg)
    assert bool(df.mes_atipico.iloc[0]) is atipico
    n = reg.a_dataframe().set_index("regla").n_filas
    assert n["campana_mes_atipico"] == int(atipico)
    assert df.fecha.iloc[0] == pd.Timestamp(fecha)  # no cambia valores
