"""Prueba de humo de la app Streamlit (páginas 1 a 5): cada página corre sin excepciones, ni
errores ni advertencias, sobre resultados generados por `ejecutar(rapido=True)` y sobre los
resultados reales commiteados en `resultados/v3/`. La app solo lee esos archivos."""
import json
import shutil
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
RQ2 = "pages/3_Tratamiento_LD.py"
CONCLUSIONES = "pages/4_Conclusiones.py"
CON_RESULTADOS = [INICIO, DATOS, RQ1, RQ2]
PAGINAS = [*CON_RESULTADOS, CONCLUSIONES]
COMANDO = "poal.analisis.v3"
CRITERIO = ["Qué decisión habilita y quién la toma",
            "Qué haría distinto si sale A y qué si sale B",
            "¿Se podía responder sin el algoritmo?", "¿Ya se sabía?",
            "Variables que faltaron y cómo podrían cambiar la conclusión"]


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


def _figuras(at: AppTest) -> list[dict]:
    """Especificación plotly (JSON) de cada gráfico que dibujó la página."""
    return [json.loads(g.proto.spec) for g in at.get("plotly_chart")]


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


@pytest.mark.parametrize("pagina", CON_RESULTADOS)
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
    assert [titulo for titulo, _ in secciones] == CRITERIO
    assert all(cuerpo for _, cuerpo in secciones)


def _tablas_markdown(texto: str) -> list[list[str]]:
    tablas, actual = [], []
    for linea in texto.splitlines():
        if linea.strip().startswith("|"):
            actual.append(linea.strip())
        elif actual:
            tablas.append(actual)
            actual = []
    return tablas + ([actual] if actual else [])


def _celdas(fila: str) -> int:
    return len(fila.replace("\\|", "").strip("|").split("|"))


@pytest.mark.parametrize("rq", ["rq1", "rq2"])
def test_tablas_de_relevancia_con_un_solo_encabezado_y_columnas_parejas(rq):
    texto = (REALES / rq / "relevancia.md").read_text(encoding="utf-8")
    tablas = _tablas_markdown(texto)
    assert tablas
    for tabla in tablas:
        separadores = [i for i, f in enumerate(tabla) if set(f) <= set("|-: ")]
        assert separadores == [1], tabla[:3]
        assert {_celdas(f) for f in tabla} == {_celdas(tabla[0])}, tabla[:3]


def test_inicio_presenta_problema_las_dos_rq_y_a_quien_sirven(con_reales):
    at = _correr(INICIO)
    texto = _texto(at)
    for esperado in ("RQ1", "RQ2", "SISS", "sanitaria", "Seremi", "MMA", "dato abierto"):
        assert esperado in texto, esperado
    meta = json.loads((REALES / "meta.json").read_text(encoding="utf-8"))
    etiquetas = {m.label: m.value for m in at.metric}
    assert etiquetas["Semilla"] == str(meta["semilla"])
    assert "Estaciones crónicas" in etiquetas and etiquetas["Estaciones crónicas"] == "5"
    assert etiquetas["Para fiscalizar"] == "1" and etiquetas["En el límite"] == "1"
    assert etiquetas["Para volver a medir"] == "3"


def test_inicio_compone_el_or_en_dos_pasos_con_la_advertencia_de_robustez(con_reales):
    texto = _texto(_correr(INICIO))
    for cifra in ("1,29", "1,68", "2,07", "57 estaciones"):
        assert cifra in texto, cifra
    assert "se pierde en 2 de las 8 variantes" in texto


def test_inicio_da_el_contexto_de_ld2_junto_al_porcentaje_oficial(con_reales):
    assert "(54,9 % con LD/2)" in _texto(_correr(INICIO))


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
    limite = tabla[tabla["Intervención"].str.startswith("Límite")]
    assert sorted(fiscalizar["Estación"]) == ["150-A-Pa"]
    assert limite["Estación"].tolist() == ["040-A-Pm"]
    assert sorted(volver["Estación"]) == ["110-A-Pa", "140-A-Vp", "250-A-Vp"]
    bellavista = tabla[tabla["Estación"] == "250-A-Vp"].iloc[0]
    assert bellavista["IC 95 % de Wilson"] == "16,7 – 47,9 %"
    assert bellavista["En seco (k/n)"] == "9/30 (30,0 %)"
    assert (tabla["Responsable"] == "SISS / sanitaria").all()


def test_rq1_mensaje_central_con_cifras_de_los_resultados(con_reales):
    texto = _texto(_correr(RQ1))
    for cifra in ("2,07", "1,29", "1,68", "0,50", "3,9 %", "5,0 %"):
        assert cifra in texto, cifra
    assert "sin utilidad demostrada" in texto
    assert "1 en el límite" in texto
    assert "se pierde en 2 de las 8 variantes" in texto


def test_rq1_nota_de_multiplicidad_con_cifras_calculadas(con_reales):
    texto = _texto(_correr(RQ1))
    assert "73 estaciones" in texto and "1,8 crónicas" in texto and "3,9 %" in texto
    assert "040-A-Pm (2/11" in texto and "p = 0,066" in texto


def test_rq1_el_forest_muestra_el_crudo_en_la_misma_muestra(con_reales):
    forest = next(f for f in _figuras(_correr(RQ1))
                  if f["layout"].get("xaxis", {}).get("type") == "log")
    filas = [y for traza in forest["data"] for y in traza["y"]]
    assert any(y.startswith("Crudo en las 57 estaciones") and "1,68" in y for y in filas)


def test_rq1_muestra_mapa_forest_contraste_y_robustez(con_reales):
    at = _correr(RQ1)
    assert len(at.get("plotly_chart")) >= 3
    variantes = _tabla(at, "Variante")
    assert len(variantes) == 8 and variantes["Variante"].iloc[0] == "Base"
    texto = _texto(at)
    assert "Jaccard" in texto and "110-A-Pa" in texto and "030-A-Ar" in texto


def test_rq1_trae_el_criterio_de_relevancia_en_cinco_desplegables(con_reales):
    at = _correr(RQ1)
    assert [e.label for e in at.expander][-5:] == CRITERIO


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


def test_rq1_la_leyenda_de_la_robustez_distingue_el_si_del_or_y_el_del_jaccard(con_reales):
    texto = _texto(_correr(RQ1))
    assert "En las columnas de OR, «Sí» significa OR mayor que 1 con p < 0,05" in texto
    assert "en la de Jaccard, «Sí» significa Jaccard ≥ 0,5" in texto


def test_rq1_las_marcas_del_forest_usan_dos_decimales_para_0_25_y_0_75(tmp_path, monkeypatch):
    shutil.copytree(REALES, tmp_path / "v3")
    ruta = tmp_path / "v3" / "rq1" / "descomposicion.parquet"
    descomposicion = pd.read_parquet(ruta)
    descomposicion.loc[descomposicion["modelo"] == "crudo", "ic_lo"] = 0.2
    descomposicion.to_parquet(ruta)
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path / "v3"))
    at = _correr(RQ1)
    _sin_problemas(at)
    forest = next(f for f in _figuras(at) if f["layout"].get("xaxis", {}).get("type") == "log")
    assert forest["layout"]["xaxis"]["ticktext"] == ["0,25", "0,5", "0,75", "1", "1,5", "2", "3"]


def _rq2_modificada(tmp_path, monkeypatch, archivo, cambiar) -> None:
    """Copia los resultados reales de RQ2 a una carpeta temporal y deja `cambiar(tabla)`
    aplicado a `rq2/<archivo>.parquet`, para ver cómo reacciona la página a otras cifras."""
    shutil.copytree(REALES / "rq2", tmp_path / "rq2")
    ruta = tmp_path / "rq2" / f"{archivo}.parquet"
    tabla = pd.read_parquet(ruta)
    cambiar(tabla)
    tabla.to_parquet(ruta)
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))


def test_rq2_resumen_con_las_cifras_del_archivo_oficial(con_reales):
    at = _correr(RQ2)
    etiquetas = {m.label: m.value for m in at.metric}
    assert list(etiquetas.values()) == ["66,7 %", "61,3 %", "26,1 %"]
    texto = _texto(at)
    assert "66,7 % de las tendencias" in texto and "61,3 % de las correlaciones" in texto
    assert "26,1 % de las bahías del top 10" in texto


def test_rq2_la_referencia_no_se_describe_como_sin_valores_inventados(con_reales):
    at = _correr(RQ2)
    texto = _texto(at)
    assert "no inventa valores" not in texto
    assert "usa un único valor bajo un LD común, que no cambia con los años" in texto
    tratamientos = _tabla(at, "Tratamiento").set_index("Tratamiento")
    fila = tratamientos.loc["Todos menos Oficial"].iloc[0]
    assert "LD no informativo" in fila


def test_rq2_barras_de_pct_cambia_por_analisis_y_escenario(con_reales):
    at = _correr(RQ2)
    barras = _figuras(at)[0]["data"]
    assert [b["name"] for b in barras] == ["Oficial", "LD", "LD/2", "LD/√2", "Solo detectados",
                                           "Binario"]
    assert barras[0]["x"] == ["Tendencias", "Correlaciones",
                              "Ranking top 10 de bahías (Cu total y Pb total)"]
    texto = {b["name"]: b["text"] for b in barras}
    assert texto["Oficial"] == ["66,7 %", "61,3 %", "26,1 %"]
    assert texto["LD/2"] == ["54,9 %", "25,0 %", "0,0 %"]
    assert texto["Solo detectados"] == ["100,0 %", "75,7 %", "40,0 %"]
    assert texto["Binario"] == ["32,3 %", "57,5 %", "75,0 %"]


def test_rq2_rq1_se_rotula_invariante_por_construccion_y_no_como_control(con_reales):
    at = _correr(RQ2)
    texto = _texto(at)
    assert "invariante por construcción (no evaluado)" in texto and "153" in texto
    assert "control negativo" not in texto
    assert not any("RQ1" in x for b in _figuras(at)[0]["data"] for x in b["x"])


def test_rq2_zinc_queda_indeterminado_y_sale_del_ranking(con_reales):
    texto = _texto(_correr(RQ2))
    assert "El ranking de Zn total queda **indeterminado**" in texto
    assert "compara solo Cu total y Pb total" in texto


def test_rq2_ranking_igual_con_los_rellenos_y_distinto_con_oficial_na_y_binario(con_reales):
    texto = _texto(_correr(RQ2))
    assert ("coincide con la referencia con LD, LD/2 y LD/√2 (0,0 % de cambio) y cambia con "
            "Oficial (26,1 %), Solo detectados (40,0 %) y Binario (75,0 %)") in texto


def test_rq2_el_100_por_ciento_de_na_es_perdida_de_datos_no_un_efecto(con_reales):
    texto = _texto(_correr(RQ2))
    assert "Con solo detectados quedan 2 tendencias significativas frente a 226" in texto
    assert "pérdida de datos" in texto


def test_rq2_de_donde_sale_el_porcentaje_de_tendencias(con_reales):
    t = _tabla(_correr(RQ2), "Escenario").set_index("Escenario")
    assert t.loc["Referencia (re-censura)", "Tendencias significativas"] == "226"
    oficial = t.loc["Oficial"]
    assert oficial["Tendencias significativas"] == "678"
    assert oficial["En común con la referencia"] == "226"
    assert oficial["Solo en el escenario"] == "452" and oficial["Solo en la referencia"] == "0"
    assert oficial["% que cambia"] == "66,7 %"
    assert t.loc["LD/2", "En común con la referencia"] == "225"
    assert t.loc["Solo detectados", "En común con la referencia"] == "0"
    assert t.loc["Binario", "Tendencias significativas"] == "324"
    assert t.loc["Binario", "En común con la referencia"] == "222"


def test_rq2_tabla_de_ejemplos_por_variable_y_escenario(con_reales):
    t = _tabla(_correr(RQ2), "Variable").set_index("Variable")
    assert list(t.columns) == ["Oficial", "Oficial sin ldni (diagnóstico)", "LD", "LD/2",
                               "LD/√2", "Solo detectados", "Binario", "Referencia (re-censura)"]
    assert list(t.loc[["Aceites y grasas", "Fósforo total", "Hg total"], "Oficial"]) == [
        "57", "35", "34"]
    assert list(t.loc[["Aceites y grasas", "Fósforo total", "Hg total"],
                      "Oficial sin ldni (diagnóstico)"]) == ["0", "0", "34"]
    assert t.loc["Hg total", "LD/2"] == "0" and t.loc["Hg total", "Referencia (re-censura)"] == "0"
    assert t.loc["Hg disuelto", "LD/2"] == "113"
    assert t.loc["Hg disuelto", "Referencia (re-censura)"] == "0"
    assert t.loc["Cd total", "Binario"] == "73"
    assert t.loc["Fosfato", "Binario"] == "0 (+25 empeoran)"
    assert t.loc["Total", "Oficial"] == "678"
    assert t.loc["Total", "Binario"] == "299 (+25 empeoran)"
    assert "Zn total" not in t.index


def test_rq2_atribuye_las_mejoras_a_su_causa_con_las_cifras_y_con_cautela(con_reales):
    texto = _texto(_correr(RQ2))
    assert ("desaparecen al quitar las filas de LD no informativo: Aceites y grasas (57), "
            "Fósforo total (35)") in texto
    assert "persisten sin esas filas: Hg total (34)" in texto
    assert "probablemente" in texto and "no demuestra" in texto
    assert "Hg disuelto (113)" in texto
    assert "Cd total (43)" in texto and "Pb total (66)" in texto


def test_rq2_el_exceso_del_oficial_sobre_la_referencia_se_lista_y_no_se_atribuye(con_reales):
    texto = _texto(_correr(RQ2))
    assert ("El archivo oficial da más estaciones que la referencia en:** Amonio (+63), "
            "Cd total (+37), Pb total (+14), Cr total (+8)") in texto
    assert "suma 122 de las 452 tendencias que salen solo con el archivo oficial" in texto
    assert "Este análisis no atribuye esa diferencia a una causa" in texto
    assert "No dependen del tratamiento" not in texto
    assert "no dependen de este tratamiento" not in texto


def test_rq2_el_exceso_sigue_a_las_cifras(con_reales, tmp_path, monkeypatch):
    def amonio_como_la_referencia(ejemplos):
        ejemplos.loc[(ejemplos["escenario"] == "oficial") & (ejemplos["variable"] == "n_amonio"),
                     "n_mejora"] = 45

    _rq2_modificada(tmp_path, monkeypatch, "ejemplos", amonio_como_la_referencia)
    texto = _texto(_correr(RQ2))
    assert ("da más estaciones que la referencia en:** Cd total (+37), Pb total (+14), "
            "Cr total (+8)") in texto
    assert "Amonio (+" not in texto


def test_rq2_hap_no_se_atribuye_a_deriva_del_ld_ni_entra_en_la_decision_de_directemar(con_reales):
    parrafos = [str(m.value) for m in _correr(RQ2).markdown]
    lectura = next(t for t in parrafos if "Salen también con la referencia" in t)
    assert "sin causa documentada:** HAPs (77)" in lectura
    assert ("Los archivos no distinguen si es deriva del LD o una serie que la referencia "
            "descarta") in lectura
    assert ("Fosfato (19), Hg disuelto (113). El criterio de relevancia las atribuye a una "
            "deriva del LD") in lectura
    utilidad = next(t for t in parrafos if t.startswith("> **Qué significa") and "DIRECTEMAR" in t)
    assert "(Aceites y grasas, Fósforo total, Fosfato y Hg disuelto)" in utilidad
    assert "HAPs" not in utilidad and "no tienen causa documentada" in utilidad


def test_rq2_trae_el_criterio_de_relevancia_en_cinco_desplegables(con_reales):
    at = _correr(RQ2)
    assert [e.label for e in at.expander][-5:] == CRITERIO


def test_rq2_el_veredicto_sigue_a_las_cifras_y_no_es_texto_fijo(con_reales, tmp_path,
                                                                  monkeypatch):
    assert "no se deben afirmar tendencias ni correlaciones" in _texto(_correr(RQ2))

    def sin_cambios(resumen):
        resumen.loc[resumen["escenario"] == "oficial", "pct_cambia"] = 0.0

    _rq2_modificada(tmp_path, monkeypatch, "resumen", sin_cambios)
    texto = _texto(_correr(RQ2))
    assert "Con el archivo oficial no cambian" in texto
    assert "no se deben afirmar" not in texto


def test_rq2_sobre_la_corrida_rapida_no_inventa_porcentajes_sin_conclusiones(con_fixture):
    at = _correr(RQ2)
    _sin_problemas(at)
    barras = {b["name"]: b["text"] for b in _figuras(at)[0]["data"]}
    assert barras["Oficial"] == ["100,0 %", "sin datos", "sin datos"]
    texto = _texto(at)
    assert "No hay correlaciones ni bahías del top 10 que comparar" in texto
    assert not any(e.label.startswith("Qué decisión") for e in at.expander)


def test_conclusiones_muestra_el_texto_que_escribio_el_equipo(tmp_path, monkeypatch):
    (tmp_path / "conclusiones.md").write_text(
        "## Hallazgo del equipo\n\nLa lluvia importa dentro de cada estación.",
        encoding="utf-8")
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    at = _correr(CONCLUSIONES)
    _sin_problemas(at)
    assert at.title[0].value == "Conclusiones"
    texto = _texto(at)
    assert "## Hallazgo del equipo" in texto
    assert "La lluvia importa dentro de cada estación." in texto
    assert not at.info


def test_conclusiones_sin_el_archivo_avisa_que_lo_escribe_el_equipo(tmp_path, monkeypatch):
    monkeypatch.setenv("POAL_RESULTADOS", str(tmp_path))
    at = _correr(CONCLUSIONES)
    _sin_problemas(at)
    assert len(at.info) == 1
    aviso = at.info[0].value
    assert "equipo" in aviso
    assert "`resultados/v3/conclusiones.md`" in aviso
    assert str(tmp_path) not in aviso and "/home/" not in aviso
