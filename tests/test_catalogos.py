import pytest

from poal.catalogos import (
    ClaveDesconocida, cargar_catalogos, cargar_conversiones, unidad_canonica, validar_cobertura,
)


def test_parametros_cubre_77_y_factores():
    p = cargar_catalogos().parametros.set_index("parametro")
    # `variable` NO es única: formas químicamente equivalentes comparten variable
    # (Nitrato y Nitrógeno Nitrato -> n_nitrato); la clave única es `parametro`.
    assert len(p) == 77 and p.index.is_unique
    assert p.loc["Nitrato", "factor_forma"] == pytest.approx(0.2259, abs=1e-4)
    assert p.loc["Amonio", "factor_forma"] == pytest.approx(0.7765, abs=1e-4)
    assert p.loc["Nitrato", "variable"] == p.loc["Nitrógeno Nitrato", "variable"] == "n_nitrato"
    assert p.loc["Amonio", "variable"] == p.loc["Nitrógeno Amonio", "variable"] == "n_amonio"
    assert p.loc["Fosfato", "variable"] == p.loc["P - Fosfato", "variable"] == "fosfato_p"
    assert not p.loc["Coliformes Fecales", "aplicar_regla_escala"]
    assert p.loc["Oxigeno Disuelto", "max_fisico"] == 20
    assert p.loc["Solidos Disueltos", "max_fisico"] == 45000
    assert (p.loc[p.familia == "granulometria", "max_fisico"] == 100).all()


def test_estaciones_unifica_loa_y_marca_sacrificio():
    e = cargar_catalogos().estaciones.set_index("cod_estacion")
    assert len(e) == 398
    assert e.loc[["010-A-La", "A10-A-Lo"], "id_estacion"].eq("010-A-Lo").all()
    assert e.loc["020-S- Cd", "id_estacion"] == "020-S-Cd"
    assert e.loc[["060-A-Me", "080-A-Me"], "coord_dudosa"].all()
    assert e.tipo_sitio.notna().all()
    assert e.loc["005-A-Sr", "id_sitio"] == e.loc["005-S-Sr", "id_sitio"]


def test_validar_cobertura_falla_con_parametro_desconocido(df_crudo_mini):
    df = df_crudo_mini(parametro="Uranio Total")
    with pytest.raises(ClaveDesconocida, match="Uranio Total"):
        validar_cobertura(df, cargar_catalogos())


def test_validar_cobertura_ok(df_crudo_mini):
    validar_cobertura(df_crudo_mini(), cargar_catalogos())


@pytest.mark.lento
def test_catalogos_cubren_el_crudo_completo():
    from poal.lectura import leer_original
    from poal.rutas import CRUDO

    validar_cobertura(leer_original(CRUDO), cargar_catalogos())


def test_id_sitio_no_fusiona_estaciones_distintas_de_la_misma_letra():
    # Excepción documentada: ninguna (001-A-An y 028-A-An quedan en sitios separados).
    e = cargar_catalogos().estaciones.drop_duplicates("id_estacion")
    por_sitio = e.groupby(["id_sitio", "letra"]).id_estacion.nunique()
    assert (por_sitio == 1).all(), por_sitio[por_sitio > 1]
    e = e.set_index("id_estacion")
    assert e.loc["010-A-Cd", "id_sitio"] == e.loc["010-S-Cd", "id_sitio"]
    assert e.loc["010-A-Cd", "id_sitio"] != e.loc["020-A-Cd", "id_sitio"]
    assert e.loc["040-A-Cs", "id_sitio"] != e.loc["080-A-Cs", "id_sitio"]
    assert e.loc["060-A-Me", "id_sitio"] != e.loc["080-A-Me", "id_sitio"]


def test_conversion_ug_kg_a_mg_kg_es_dato():
    assert cargar_conversiones()[("ug/Kg", "mg/kg")] == pytest.approx(0.001)


@pytest.mark.lento
def test_toda_combinacion_parametro_matriz_tiene_unidad_canonica():
    from poal.lectura import leer_original
    from poal.rutas import CRUDO

    p = cargar_catalogos().parametros
    combos = leer_original(CRUDO)[["parametro", "matriz"]].drop_duplicates()
    faltan = [(a, b) for a, b in combos.itertuples(index=False) if unidad_canonica(p, a, b) is None]
    assert not faltan, faltan


def test_fosfato_es_po4_convertido_a_p():
    p = cargar_catalogos().parametros.set_index("parametro")
    assert p.loc["Fosfato", "factor_forma"] == pytest.approx(0.3261, abs=1e-4)
    assert p.loc["Fosfato", "expresado_como"] == "PO4"
    assert p.loc["P - Fosfato", "factor_forma"] == 1.0
