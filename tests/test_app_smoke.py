"""Prueba de humo de la app v4: cada una de las 6 páginas corre sin excepciones y abre con su
hallazgo. La app solo lee `resultados/v4/` (resultados reales commiteados)."""
from pathlib import Path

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
    "pages/4_P3_Mejoro.py": "p3",
    "pages/5_Conclusiones.py": None,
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
                 *at.warning]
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
    at = _correr("pages/5_Conclusiones.py")
    assert "Conclusiones del análisis v4" in _texto(at)


def test_sin_resultados_avisa_como_generarlos(tmp_path, monkeypatch):
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    at = _correr("pages/2_P1_Donde_cuidarse.py")
    assert not at.exception
    assert at.error and "poal.analisis.v4" in at.error[0].value


def test_datos_y_calidad_filtra_por_macrozona():
    at = _correr("pages/1_Datos_y_calidad.py")
    antes = at.metric[0].value
    at.multiselect[0].set_value(["norte"]).run()
    assert not at.exception
    assert at.metric[0].value != antes


def test_p1_filtra_prioridad_por_macrozona_y_cambia_prueba():
    at = _correr("pages/2_P1_Donde_cuidarse.py")
    at.multiselect[0].set_value(["austral"]).run()
    assert not at.exception, [e.value for e in at.exception]
    at.radio[0].set_value("1993-01_a_2002-17").run()
    assert not at.exception, [e.value for e in at.exception]


def test_p2_y_p3_widgets_sin_excepciones():
    at = _correr("pages/3_P2_Lluvia.py")
    at.checkbox[0].set_value(True).run()
    at.selectbox[0].set_value("macrozona").run()
    assert not at.exception, [e.value for e in at.exception]
    at = _correr("pages/4_P3_Mejoro.py")
    at.selectbox[0].set_value("cromo_total").run()
    at.radio[0].set_value("2005-2017").run()
    assert not at.exception, [e.value for e in at.exception]
