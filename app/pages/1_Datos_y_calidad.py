"""Datos y calidad: exploración con filtros, metacaracterísticas, censura por laboratorio y año y
lo que corrigió el preprocesamiento."""
import plotly.express as px
import streamlit as st

import estilo
import lectura
from estilo import entero, porcentaje

NOMBRES_VISTA = {"p1": "P1: dónde volver a medir", "p2": "P2: lluvia", "p3": "Tendencias (calidad de datos)"}
REGLAS = {
    "censura_izq": "Valores «menos que» el límite de detección (<LD), anotados como censurados",
    "censura_der": "Valores «más que» (>1600 coliformes), anotados como censurados",
    "decimal_corregido": "Decimales mal escritos (1846 en vez de 1,846)",
    "cuerpo_agua_normalizado": "Nombres de bahías o ríos escritos distinto, unificados",
    "fecha_aproximada": "Fechas que son la etiqueta de una campaña y no un día real",
    "fecha_campana": "Fechas de campaña (día 01) marcadas como aproximadas",
    "campana_anio_anterior": "Campañas fechadas en el año anterior, corregidas",
    "campana_mes_atipico": "Meses atípicos de campaña, marcados",
    "fuera_ventana_principal": "Filas fuera de la ventana principal (SGS 2002–2017)",
    "matriz_reasignada": "Muestras con el tipo de agua mal rotulado, reasignadas",
    "matriz_excluida": "Muestras excluidas por tipo de agua dudoso",
    "unidad_convertida": "Unidades distintas convertidas a una sola",
    "duplicados_exactos": "Filas repetidas exactas, eliminadas",
    "conflicto_exacto_vs_censurado": "Dos valores contradictorios para la misma medición",
    "conflicto_censurados": "Dos valores censurados contradictorios para la misma medición",
    "replicas_mediana": "Réplicas de una medición, resumidas con su mediana",
    "formas_equivalentes_fusionadas": "Formas equivalentes de un mismo contaminante, fusionadas",
    "reclasificado_ld": "Valores reclasificados como censurados por su límite de detección",
    "imposible": "Valores físicamente imposibles, marcados",
    "cero_relleno": "Ceros que en realidad eran datos faltantes, marcados",
    "unidad_incierta": "Unidad dudosa, marcada",
    "ld_no_informativo": "Límites de detección que no informan, marcados",
}

estilo.configurar("Datos y calidad")
st.title("Datos y calidad")
st.markdown(
    "**Antes de creerle a un resultado hay que mirar el dato.** Esta página muestra qué hay en "
    "el archivo del POAL, qué tan recortado está por el límite de detección del laboratorio y "
    "qué arregló el equipo antes de analizarlo. Lo que ves aquí es descriptivo: no hay modelos.")
estilo.requerir("eda/metacaracteristicas")
hay = lectura.hay_datos_procesados()
if not hay:
    st.info("No están los datos procesados (`data/processed/`); se muestra solo lo que viene "
            "de `resultados/v4/`. Genéralos con `uv run python -m poal`.")

st.header("1. Explorar el agua de mar")
if hay:
    larga = lectura.larga()
    mar = larga[larga["matriz"] == "Agua de Mar"]
    fa, fb, fc = st.columns(3)
    zonas = estilo.ordenar_macrozonas(mar["macrozona"].dropna().unique())
    elegidas = fa.multiselect("Macrozona", zonas, default=zonas, format_func=estilo.macrozona)
    anio_min, anio_max = int(mar["anio"].min()), int(mar["anio"].max())
    periodo = fb.slider("Período (años)", anio_min, anio_max, (anio_min, anio_max))
    variables = sorted(mar["variable"].dropna().unique())
    variable = fc.selectbox("Variable", ["Todas", *variables])
    f = mar[mar["macrozona"].isin(elegidas) & mar["anio"].between(*periodo)]
    if variable != "Todas":
        f = f[f["variable"] == variable]
    if f.empty:
        st.warning("No hay mediciones con esos filtros. Prueba con más macrozonas o años.")
    else:
        f = f.assign(censurada=f["censura"].isin(["izq", "der"]))
        m = st.columns(4)
        m[0].metric("Mediciones", entero(len(f)))
        m[1].metric("Estaciones", entero(f["id_estacion"].nunique()))
        m[2].metric("Con fecha aproximada", porcentaje(100 * f["fecha_aproximada"].mean()))
        m[3].metric("Bajo el límite de detección", porcentaje(100 * (f["censura"] == "izq").mean()))
        por_anio = f.groupby("anio").size().reset_index(name="mediciones")
        fig = px.bar(por_anio, x="anio", y="mediciones", color_discrete_sequence=[estilo.PRIMARIO],
                     labels={"anio": "Año", "mediciones": "Mediciones"})
        fig.update_xaxes(tickformat="d")
        estilo.figura(fig, 320)
        st.caption("Mediciones por año con los filtros elegidos.")
        c = f.groupby(["laboratorio_norm", "anio"])["censurada"].mean().reset_index()
        c["pct_censurado"] = 100 * c["censurada"]
        fig2 = px.line(c, x="anio", y="pct_censurado", color="laboratorio_norm", markers=True,
                       color_discrete_sequence=estilo.SERIE,
                       labels={"anio": "Año", "pct_censurado": "% de mediciones censuradas",
                               "laboratorio_norm": "Laboratorio"})
        fig2.update_xaxes(tickformat="d")
        fig2.update_yaxes(range=[0, 100])
        estilo.figura(fig2, 360)
        estilo.significado(
            "Una medición censurada es una que el laboratorio solo pudo informar como «menos "
            "que» su límite de detección. Si hay muchas, el dato esconde lo que pasa por debajo "
            "de ese límite. Un salto entre laboratorios o años puede ser un cambio de método y "
            "no del mar: por eso los análisis principales se limitan a SGS 2002–2017.")
        tabla = (f.groupby("variable").agg(mediciones=("valor", "size"),
                                           censuradas=("censurada", "sum"))
                 .assign(pct_censurado=lambda t: 100 * t["censuradas"] / t["mediciones"])
                 .sort_values("mediciones", ascending=False).reset_index())
        with estilo.detalle_tecnico("Detalle técnico: tabla por variable"):
            st.dataframe(tabla.rename(columns={"variable": "Variable", "mediciones": "Mediciones",
                                               "censuradas": "Censuradas",
                                               "pct_censurado": "% censurado"}),
                         hide_index=True, width="stretch")
else:
    st.caption("Los filtros necesitan los datos procesados.")

st.header("2. Cómo son los datos de cada pregunta")
st.markdown("Cada pregunta trabaja con una tabla distinta (`eda/metacaracteristicas`).")
meta = lectura.leer("eda/metacaracteristicas").copy()
meta["vista"] = meta["vista"].map(NOMBRES_VISTA).fillna(meta["vista"])
meta = meta.rename(columns={
    "vista": "Tabla", "n_instancias": "Filas", "n_atributos": "Atributos", "n_clases": "Clases",
    "pct_nulos_faltantes": "% datos faltantes", "pct_nulos_estructurales": "% faltantes por diseño",
    "prop_clase_minoritaria": "Proporción de la clase rara",
    "pct_atributos_con_outliers": "% atributos con valores extremos",
    "correlacion_maxima": "Correlación máxima", "pct_censurado": "% censurado"})
st.dataframe(meta, hide_index=True, width="stretch")
estilo.significado(
    "La clase rara es la proporción de episodios en que se pasó la norma: son pocos, por eso "
    "los resultados de las preguntas 1 y 2 tienen mucha incertidumbre. En la tabla de la "
    "pregunta 3, más de la mitad de las mediciones está bajo el límite de detección.")

st.header("3. Qué se corrigió antes de analizar")
if hay:
    reg = lectura.registro()
    resumen = (reg.groupby("regla", as_index=False)["n_filas"].max()
               .assign(que=lambda t: t["regla"].map(REGLAS)).dropna(subset=["que"])
               .sort_values("n_filas", ascending=False))
    st.markdown("El pipeline limpia el archivo oficial en siete etapas y deja un registro de cada "
                "regla aplicada. Las principales:")
    st.dataframe(resumen.rename(columns={"que": "Qué se hizo", "n_filas": "Filas afectadas"})
                 [["Qué se hizo", "Filas afectadas"]], hide_index=True, width="stretch")
    with estilo.detalle_tecnico("Detalle técnico: registro completo por etapa y regla"):
        completo = reg.groupby(["etapa", "regla"], as_index=False)["n_filas"].sum()
        st.dataframe(completo, hide_index=True, width="stretch")
else:
    st.caption("Falta `data/processed/registro_preprocesamiento.csv`.")
