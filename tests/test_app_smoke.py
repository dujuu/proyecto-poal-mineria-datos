"""Prueba de humo de la app Streamlit (páginas 1 a 3): cada página corre sin excepciones, ni
errores ni advertencias, sobre resultados generados por `ejecutar(rapido=True)` y sobre los
resultados reales commiteados en `resultados/v3/`. La app solo lee esos archivos."""
import json
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
APP = RAIZ / "app"
REALES = RAIZ / "resultados" / "v3"
INICIO = "Inicio.py"
DATOS = "pages/1_Datos_y_calidad.py"
RQ1 = "pages/2_Donde_es_cronica.py"
PAGINAS = [INICIO, DATOS, RQ1]
COMANDO = "poal.analisis.v3"


def _correr(pagina: str) -> AppTest:
    return AppTest.from_file(str(APP / pagina), default_timeout=120).run()


def _texto(at: AppTest) -> str:
    """Todo el texto visible que producen los elementos de markdown, títulos y avisos."""
    elementos = [*at.markdown, *at.caption, *at.title, *at.header, *at.subheader, *at.info,
                 *at.success]
    return "\n".join(str(e.value) for e in elementos)


def _tabla(at: AppTest, columna: str) -> pd.DataFrame:
    for d in [*at.dataframe, *at.table]:
        tabla = d.value.reset_index()
        if columna in tabla.columns:
            return tabla
    raise AssertionError(f"ninguna tabla tiene la columna {columna!r}")


def _sin_problemas(at: AppTest) -> None:
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    assert not at.warning, [e.value for e in at.warning]


@pytest.fixture(autouse=True)
def _app_en_el_path(monkeypatch):
    """Las páginas hacen `import lectura`, que `streamlit run` resuelve por la carpeta app/."""
    monkeypatch.syspath_prepend(str(APP))


@pytest.fixture
def con_fixture(corrida_v3, monkeypatch):
    monkeypatch.setenv("POAL_RESULTADOS", str(corrida_v3[0]))


@pytest.fixture
def con_reales(monkeypatch):
    if not (REALES / "meta.json").exists():
        pytest.skip("no están los resultados reales en resultados/v3")
    monkeypatch.setenv("POAL_RESULTADOS", str(REALES))


@pytest.mark.parametrize("pagina", PAGINAS)
def test_paginas_cargan_sobre_la_fixture(con_fixture, pagina):
    at = _correr(pagina)
    _sin_problemas(at)
    assert at.title and at.title[0].value


@pytest.mark.parametrize("pagina", PAGINAS)
def test_paginas_cargan_con_resultados_reales(con_reales, pagina):
    at = _correr(pagina)
    _sin_problemas(at)
    assert at.title and at.title[0].value


@pytest.mark.parametrize("pagina", PAGINAS)
def test_sin_resultados_avisa_como_generarlos_y_no_falla(tmp_path, monkeypatch, pagina):
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    at = _correr(pagina)
    assert not at.exception, [e.value for e in at.exception]
    assert at.error and COMANDO in at.error[0].value


def test_lectura_lee_parquet_json_y_texto_de_la_carpeta_indicada(tmp_path, monkeypatch):
    import lectura
    (tmp_path / "rq1").mkdir()
    pd.DataFrame({"a": [1, 2]}).to_parquet(tmp_path / "rq1" / "tabla.parquet")
    (tmp_path / "rq1" / "datos.json").write_text(json.dumps({"x": 3}), encoding="utf-8")
    (tmp_path / "rq1" / "nota.md").write_text("# Nota", encoding="utf-8")
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    assert lectura.leer("rq1/tabla")["a"].tolist() == [1, 2]
    assert lectura.leer_json("rq1/datos") == {"x": 3}
    assert lectura.leer_texto("rq1/nota") == "# Nota"
    assert lectura.hay("rq1/tabla") and lectura.hay("rq1/datos") and lectura.hay("rq1/nota")
    assert not lectura.hay("rq1/no_existe")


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


def test_lectura_por_defecto_apunta_a_resultados_v3_del_repo(monkeypatch):
    import lectura
    monkeypatch.delenv("POAL_RESULTADOS", raising=False)
    assert lectura.carpeta() == REALES


def test_lectura_de_un_archivo_que_falta_dice_como_generarlo(tmp_path, monkeypatch):
    import lectura
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    with pytest.raises(FileNotFoundError, match=COMANDO):
        lectura.leer("rq1/conteo")


def test_formatos_en_espanol():
    import estilo
    assert estilo.num(1234.5, 1) == "1.234,5" and estilo.entero(4112) == "4.112"
    assert estilo.porcentaje(5.43) == "5,4 %"
    assert estilo.intervalo(16.66, 47.88) == "16,7 – 47,9 %"
    assert estilo.valor_p(0.0004) == "< 0,001" and estilo.valor_p(0.148) == "0,148"
    assert estilo.num(float("nan")) == "—" and estilo.intervalo(float("nan"), 1.0) == "—"


@pytest.mark.parametrize("rq", ["rq1", "rq2"])
def test_secciones_de_relevancia_son_los_cinco_puntos_del_md(rq):
    import estilo
    secciones = estilo.secciones_relevancia(
        (REALES / rq / "relevancia.md").read_text(encoding="utf-8"))
    assert [titulo for titulo, _ in secciones] == [
        "Qué decisión habilita y quién la toma",
        "Qué haría distinto si sale A y qué si sale B",
        "¿Se podía responder sin el algoritmo?", "¿Ya se sabía?",
        "Variables que faltaron y cómo podrían cambiar la conclusión"]
    assert all(cuerpo for _, cuerpo in secciones)


def test_inicio_presenta_problema_las_dos_rq_y_a_quien_sirven(con_reales):
    at = _correr(INICIO)
    texto = _texto(at)
    for esperado in ("RQ1", "RQ2", "SISS", "sanitaria", "Seremi", "MMA", "dato abierto"):
        assert esperado in texto, esperado
    meta = json.loads((REALES / "meta.json").read_text(encoding="utf-8"))
    etiquetas = {m.label: m.value for m in at.metric}
    assert etiquetas["Semilla"] == str(meta["semilla"])
    assert "Estaciones crónicas" in etiquetas and etiquetas["Estaciones crónicas"] == "5"


def test_inicio_dice_si_la_corrida_fue_rapida(con_fixture):
    at = _correr(INICIO)
    assert "rápida" in _texto(at)


def test_datos_muestra_censura_lluvia_sesgo_y_fechas_de_campana(con_reales):
    at = _correr(DATOS)
    assert len(at.get("plotly_chart")) >= 3
    texto = _texto(at)
    assert "mezcla" in texto and "variables" in texto
    fechas = _tabla(at, "Fecha de campaña")
    assert fechas["Fecha de campaña"].tolist() == [
        "1993-10-01", "1994-04-01", "2008-01-02", "2008-07-02", "2009-01-01"]


def test_rq1_tabla_priorizada_con_wilson_intervencion_responsable_y_recencia(con_reales):
    at = _correr(RQ1)
    tabla = _tabla(at, "Intervención")
    assert tabla["Estación"].tolist() == ["250-A-Vp", "150-A-Pa", "110-A-Pa", "140-A-Vp",
                                          "040-A-Pm"]
    assert {"IC 95 % de Wilson", "Recientes (k/n)", "Responsable"} <= set(tabla.columns)
    fiscalizar = tabla[tabla["Intervención"].str.startswith("Fiscalizar")]
    volver = tabla[tabla["Intervención"].str.startswith("Volver a medir")]
    assert sorted(fiscalizar["Estación"]) == ["040-A-Pm", "150-A-Pa"]
    assert sorted(volver["Estación"]) == ["110-A-Pa", "140-A-Vp", "250-A-Vp"]
    bellavista = tabla[tabla["Estación"] == "250-A-Vp"].iloc[0]
    assert bellavista["IC 95 % de Wilson"] == "16,7 – 47,9 %"
    assert bellavista["En seco (k/n)"] == "9/30 (30,0 %)"
    assert (tabla["Responsable"] == "SISS / sanitaria").all()


def test_rq1_mensaje_central_con_cifras_de_los_resultados(con_reales):
    texto = _texto(_correr(RQ1))
    for cifra in ("2,07", "1,29", "0,50", "3,9 %", "5,0 %"):
        assert cifra in texto, cifra
    assert "sin utilidad demostrada" in texto


def test_rq1_muestra_mapa_forest_contraste_y_robustez(con_reales):
    at = _correr(RQ1)
    assert len(at.get("plotly_chart")) >= 3
    variantes = _tabla(at, "Variante")
    assert len(variantes) == 8 and variantes["Variante"].iloc[0] == "Base"
    texto = _texto(at)
    assert "Jaccard" in texto and "110-A-Pa" in texto and "030-A-Ar" in texto


def test_rq1_trae_el_criterio_de_relevancia_en_cinco_desplegables(con_reales):
    at = _correr(RQ1)
    assert [e.label for e in at.expander][-5:] == [
        "Qué decisión habilita y quién la toma",
        "Qué haría distinto si sale A y qué si sale B",
        "¿Se podía responder sin el algoritmo?", "¿Ya se sabía?",
        "Variables que faltaron y cómo podrían cambiar la conclusión"]


def test_rq1_sin_relevancia_md_igual_carga(con_fixture):
    at = _correr(RQ1)
    assert not any(e.label.startswith("Qué decisión") for e in at.expander)


def test_rq1_filtro_por_macrozona_recorta_tabla_y_mapa(con_reales):
    at = _correr(RQ1)
    filtro = at.multiselect(key="filtro_macrozona")
    assert len(filtro.value) == len(filtro.options) == 8 and "centro" in filtro.value
    at = filtro.set_value(["sur"]).run()
    _sin_problemas(at)
    assert _tabla(at, "Intervención")["Estación"].tolist() == ["040-A-Pm"]
    at = at.multiselect(key="filtro_macrozona").set_value(["norte"]).run()
    _sin_problemas(at)
    assert at.info and "No hay estaciones crónicas" in _texto(at)
