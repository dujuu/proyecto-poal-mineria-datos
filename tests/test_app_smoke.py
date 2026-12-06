"""Prueba de humo de la app v4: cada una de las 7 páginas corre sin excepciones y abre con su
hallazgo. La app solo lee `resultados/v4/` (resultados reales commiteados)."""
import json
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
APP = RAIZ / "app"
REALES = RAIZ / "resultados" / "v4"
PAGINAS = {
    "Inicio.py": None,
    "pages/1_Datos_y_calidad.py": None,
    "pages/2_P1_Donde_cuidarse.py": "p1",
    "pages/3_P2_Lluvia.py": "p2",
    "pages/4_P3_Vigilancia.py": "vigilancia",
    "pages/5_Calidad_Mejoro_el_mar.py": "p3",
    "pages/6_Conclusiones.py": None,
}


@pytest.fixture(autouse=True)
def _entorno(monkeypatch):
    monkeypatch.syspath_prepend(str(APP))
    if not (REALES / "meta.json").exists():
        pytest.skip("no están los resultados reales en resultados/v4")
    monkeypatch.setenv("POAL_RESULTADOS", str(REALES))


def _correr(pagina: str) -> AppTest:
    return AppTest.from_file(str(APP / pagina), default_timeout=180).run()


def _texto(at: AppTest) -> str:
    elementos = [*at.markdown, *at.caption, *at.title, *at.header, *at.subheader, *at.info,
                 *at.warning, *at.error, *at.success]
    return "\n".join(str(e.value) for e in elementos)


@pytest.mark.parametrize("pagina", list(PAGINAS))
def test_pagina_carga_sin_excepciones(pagina):
    at = _correr(pagina)
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    assert at.title and at.title[0].value


@pytest.mark.parametrize("pagina,carpeta", [(p, c) for p, c in PAGINAS.items() if c])
def test_pagina_abre_con_su_hallazgo(pagina, carpeta):
    at = _correr(pagina)
    hallazgo = (REALES / carpeta / "hallazgo.md").read_text(encoding="utf-8")
    primera_frase = hallazgo.split("\n", 2)[2].strip()[:60]
    assert primera_frase in _texto(at)
    # el hallazgo va antes de cualquier gráfico: el primer subheader es «Lo que encontramos»
    assert at.subheader[0].value == "Lo que encontramos"


def test_conclusiones_muestra_el_archivo():
    at = _correr("pages/6_Conclusiones.py")
    assert "Conclusiones del análisis v4" in _texto(at)


@pytest.mark.parametrize("pagina", [p for p in PAGINAS if p != "pages/1_Datos_y_calidad.py"])
def test_sin_resultados_avisa_como_generarlos(tmp_path, monkeypatch, pagina):
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    at = _correr(pagina)
    assert not at.exception, [e.value for e in at.exception]
    assert at.error and "poal.analisis.v4" in at.error[0].value


def test_datos_sin_resultados_avisa_como_generarlos(tmp_path, monkeypatch):
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    at = _correr("pages/1_Datos_y_calidad.py")
    assert not at.exception and at.error and "poal.analisis.v4" in at.error[0].value


def test_datos_sin_data_processed_no_falla_y_avisa(monkeypatch):
    import lectura
    monkeypatch.setattr(lectura, "hay_datos_procesados", lambda: False)
    at = _correr("pages/1_Datos_y_calidad.py")
    assert not at.exception, [e.value for e in at.exception]
    assert "No están los datos procesados" in _texto(at)
    assert not at.multiselect


@pytest.mark.parametrize("pagina,frase", [
    ("pages/2_P1_Donde_cuidarse.py", "el historial basta"),
    ("pages/3_P2_Lluvia.py", "exploratorias"),
    ("pages/5_Calidad_Mejoro_el_mar.py", "No se puede afirmar que mejoró")])
def test_cautelas_visibles(pagina, frase):
    assert frase in _texto(_correr(pagina))


def test_cifras_de_los_avisos_salen_de_las_tablas():
    p2 = _texto(_correr("pages/3_P2_Lluvia.py"))
    tabla = pd.read_parquet(REALES / "p2" / "lluvia_por_estrato_todos_principal.parquet")
    centro = tabla[(tabla["tipo"] == "macrozona") & (tabla["estrato"] == "centro")].iloc[0]
    assert f"solo {centro['n_fuerte']} muestras" in p2
    p3 = _texto(_correr("pages/5_Calidad_Mejoro_el_mar.py"))
    total = pd.read_parquet(REALES / "p3" / "sensibilidad_sin_na.parquet").set_index("variable").loc["total"]
    assert f"{total['n_baja_en_evaluables']} series con baja" in p3


def test_lectura_lee_parquet_json_y_texto_de_la_carpeta_indicada(tmp_path, monkeypatch):
    import lectura
    (tmp_path / "p1").mkdir()
    pd.DataFrame({"a": [1, 2]}).to_parquet(tmp_path / "p1" / "tabla.parquet")
    (tmp_path / "p1" / "datos.json").write_text(json.dumps({"x": 3}), encoding="utf-8")
    (tmp_path / "p1" / "nota.md").write_text("# Nota", encoding="utf-8")
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    assert lectura.leer("p1/tabla")["a"].tolist() == [1, 2]
    assert lectura.leer_json("p1/datos") == {"x": 3}
    assert lectura.leer_texto("p1/nota") == "# Nota"
    assert lectura.hay("p1/tabla") and lectura.hay("p1/datos") and lectura.hay("p1/nota")
    assert not lectura.hay("p1/no_existe")


def test_lectura_no_mezcla_carpetas_ni_se_queda_con_datos_viejos(tmp_path, monkeypatch):
    import lectura
    a, b = tmp_path / "a", tmp_path / "b"
    for carpeta, valor in ((a, 1), (b, 2)):
        carpeta.mkdir()
        pd.DataFrame({"v": [valor]}).to_parquet(carpeta / "t.parquet")
    monkeypatch.setenv("POAL_RESULTADOS", str(a))
    assert lectura.leer("t")["v"].tolist() == [1]
    monkeypatch.setenv("POAL_RESULTADOS", str(b))
    assert lectura.leer("t")["v"].tolist() == [2]
    pd.DataFrame({"v": [3]}).to_parquet(b / "t.parquet")
    assert lectura.leer("t")["v"].tolist() == [3]


def test_lectura_por_defecto_apunta_a_resultados_v4_del_repo(monkeypatch):
    import lectura
    monkeypatch.delenv("POAL_RESULTADOS", raising=False)
    assert lectura.carpeta() == REALES


def test_lectura_de_un_archivo_que_falta_dice_como_generarlo(tmp_path, monkeypatch):
    import lectura
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    with pytest.raises(FileNotFoundError, match="poal.analisis.v4"):
        lectura.leer("p1/conteo")


def test_datos_y_calidad_filtra_por_macrozona():
    at = _correr("pages/1_Datos_y_calidad.py")
    antes = at.metric[0].value
    at.multiselect[0].set_value(["norte"]).run()
    assert not at.exception
    assert at.metric[0].value != antes


def _filas_tabla(at, columna):
    for d in at.dataframe:
        if columna in d.value.columns:
            return d.value
    raise AssertionError(columna)


def test_p1_filtra_prioridad_por_macrozona_y_cambia_prueba():
    at = _correr("pages/2_P1_Donde_cuidarse.py")
    antes = len(_filas_tabla(at, "Puesto"))
    at.multiselect[0].set_value(["austral"]).run()
    assert not at.exception, [e.value for e in at.exception]
    despues = _filas_tabla(at, "Puesto")
    assert len(despues) < antes and set(despues["Macrozona"]) <= {"Austral"}
    titulos = [h.value for h in at.header]
    at.radio[0].set_value("1993-01_a_2002-17").run()
    assert not at.exception, [e.value for e in at.exception]
    assert "Segunda prueba" in str(at.radio[0].label) or at.radio[0].value == "1993-01_a_2002-17"
    assert any("episodios" in str(m.value) for m in at.markdown)
    assert [h.value for h in at.header] == titulos


def test_p2_widgets_cambian_la_salida():
    at = _correr("pages/3_P2_Lluvia.py")
    antes = _filas_tabla(at, "Grupo")
    at.checkbox[0].set_value(True).run()
    mas = _filas_tabla(at, "Grupo")
    assert not at.exception
    at.selectbox[0].set_value("macrozona").run()
    assert not at.exception
    zona = _filas_tabla(at, "Grupo")
    assert set(zona["Tipo"]) == {"macrozona"} and set(antes["Tipo"]) == {"total"}
    assert len(mas) >= 1


def test_p3_widgets_cambian_la_salida():
    at = _correr("pages/5_Calidad_Mejoro_el_mar.py")
    opciones = list(at.selectbox[1].options)
    at.selectbox[0].set_value("cromo_total").run()
    assert not at.exception, [e.value for e in at.exception]
    assert list(at.selectbox[1].options) != opciones
    clasif = [str(m.value) for m in at.markdown if "Clasificación de esta serie" in str(m.value)]
    assert clasif
    at.radio[0].set_value("2005-2017").run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.radio[0].value == "2005-2017"


def test_inicio_no_dice_1993_a_2019_y_usa_el_periodo_de_los_datos():
    texto = _texto(_correr("Inicio.py"))
    assert "1993 a 2019" not in texto
    assert "1993 a 2023" in texto and "2002 y 2017" in texto
