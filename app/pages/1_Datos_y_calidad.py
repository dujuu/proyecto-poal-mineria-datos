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

# ---------------------------------------------------------------------------------------------
# Secciones 4 a 6: estadísticas descriptivas, distribución, relaciones y clase (pauta, módulo 2).
# Mismos colores que la presentación: azul = cumple / se mide; naranja = problema.
# ---------------------------------------------------------------------------------------------
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from estilo import num  # noqa: E402

CENSURADAS = ["izq", "der"]
NOMBRE_VAR = {"coliformes_fecales": "Coliformes fecales", "coliformes_totales": "Coliformes totales",
              "fosfato_p": "Fosfato", "n_amonio": "Amonio", "n_nitrato": "Nitrato",
              "n_nitrito": "Nitrito", "fosforo_total": "Fósforo total", "aceites_grasas": "Aceites y grasas",
              "nitrogeno_kjeldahl": "Nitrógeno Kjeldahl"}


def nombre_var(v: str) -> str:
    return NOMBRE_VAR.get(v, v.replace("_", " ").capitalize())


st.header("4. ¿Qué valores son comunes? Estadísticas y distribución de una variable")
if hay:
    unidades = lectura.unidades()
    det_mar = mar[~mar["censura"].isin(CENSURADAS)]
    opciones = det_mar["variable"].value_counts().index.tolist()
    inicial = opciones.index("coliformes_fecales") if "coliformes_fecales" in opciones else 0
    v = st.selectbox("Variable a describir", opciones, index=inicial, format_func=nombre_var,
                     key="eda_variable")
    d = mar[(mar["variable"] == v) & mar["macrozona"].isin(elegidas) & mar["anio"].between(*periodo)]
    detectados = d.loc[~d["censura"].isin(CENSURADAS), "valor"].dropna()
    unidad = unidades.get(v, "")
    st.caption(f"Usa los mismos filtros de macrozona y período de la sección 1. Unidad: {unidad or 'sin unidad en el catálogo'}.")
    if detectados.empty:
        st.warning("Con estos filtros no hay valores detectados de esta variable.")
    else:
        k = st.columns(4)
        k[0].metric("Mediciones", entero(len(d)))
        k[1].metric("Bajo el límite de detección", porcentaje(100 * (d["censura"] == "izq").mean()))
        k[2].metric("Valor típico (mediana)", f"{num(detectados.median())} {unidad}")
        k[3].metric("La mitad central está entre",
                    f"{num(detectados.quantile(0.25))} y {num(detectados.quantile(0.75))}")
        positivos = detectados[detectados > 0]
        if len(positivos) >= 5:
            lg = np.log10(positivos)
            fig = px.histogram(x=lg, nbins=40, color_discrete_sequence=[estilo.PRIMARIO],
                               labels={"x": f"Valor medido ({unidad}, escala que multiplica por 10)",
                                       "count": "Mediciones"})
            exps = list(range(int(np.floor(lg.min())), int(np.ceil(lg.max())) + 1))
            fig.update_xaxes(tickvals=exps, ticktext=[entero(10 ** e) if e >= 0 else num(10 ** e, 3)
                                                      for e in exps])
            fig.update_yaxes(title_text="Cantidad de mediciones")
            if v == "coliformes_fecales":
                fig.add_vline(x=3, line_dash="dash", line_color=estilo.ACENTO,
                              annotation_text="Norma de baño: 1.000 NMP/100 mL",
                              annotation_position="top right")
            fig.update_layout(bargap=0.05, showlegend=False)
            st.markdown(f"**Cuántas mediciones de {nombre_var(v).lower()} hubo en cada rango de valores**")
            estilo.figura(fig, 380)
        estilo.significado(
            "Cada barra cuenta cuántas mediciones cayeron en ese rango de valores. El eje avanza "
            "multiplicando por 10 (1, 10, 100, 1.000) porque los valores van de muy bajos a muy "
            "altos. Solo se grafican los valores que el laboratorio alcanzó a medir; los «menos que» "
            "el límite de detección se cuentan arriba, en «Bajo el límite de detección».")
        with estilo.detalle_tecnico("Detalle técnico: estadísticas descriptivas (valores detectados)"):
            desc = detectados.describe(percentiles=[0.25, 0.5, 0.75])
            st.dataframe(pd.DataFrame({
                "Estadístico": ["Valores detectados", "Media", "Desviación estándar", "Mínimo",
                                "Percentil 25", "Mediana", "Percentil 75", "Máximo"],
                f"Valor ({unidad})": [entero(desc["count"]), num(desc["mean"]), num(desc["std"]),
                                      num(desc["min"]), num(desc["25%"]), num(desc["50%"]),
                                      num(desc["75%"]), num(desc["max"])]}),
                hide_index=True, width="stretch")

st.header("5. ¿Qué variables suben juntas? Relaciones con los coliformes fecales")
if hay:
    mu = lectura.muestras()
    mu = mu[mu["macrozona"].isin(elegidas) & mu["anio"].between(*periodo)]
    cols = [c[:-len("__valor")] for c in mu.columns if c.endswith("__valor")]
    medidos = {}
    for c in cols:
        ok = mu[f"{c}__valor"].notna() & ~mu[f"{c}__cens"].isin(CENSURADAS)
        medidos[c] = mu[f"{c}__valor"].where(ok)
    X = pd.DataFrame(medidos)
    if "coliformes_fecales" not in X or X["coliformes_fecales"].notna().sum() < 30:
        st.warning("Con estos filtros hay muy pocos valores detectados de coliformes fecales.")
    else:
        top = X.notna().sum().sort_values(ascending=False)
        vigentes = [c for c in ["coliformes_fecales", "fosfato_p", "n_amonio", "n_nitrato"] if c in top and top[c] >= 30]
        top = vigentes + [c for c in top.index if top[c] >= 30 and c not in vigentes][:8 - len(vigentes)]
        corr = X[top].corr(method="spearman", min_periods=30)
        rel = (corr["coliformes_fecales"].drop("coliformes_fecales").dropna()
               .sort_values(key=lambda s: s.abs(), ascending=True))
        if rel.empty:
            st.warning("No hay suficientes mediciones el mismo día para comparar.")
        else:
            etiqueta = pd.cut(rel.abs(), [-0.01, 0.1, 0.3, 0.5, 1.0],
                              labels=["casi ninguna", "débil", "moderada", "fuerte"]).astype(str)
            fig = px.bar(x=rel.values, y=[nombre_var(i) for i in rel.index], orientation="h",
                         color=etiqueta, text=[f"{num(x)} ({e})" for x, e in zip(rel.values, etiqueta)],
                         color_discrete_map={"casi ninguna": estilo.NEUTRO, "débil": "#A9BFDD",
                                             "moderada": estilo.PRIMARIO, "fuerte": estilo.ACENTO},
                         labels={"x": "Relación con los coliformes fecales (-1 a 1; 0 = ninguna)",
                                 "y": "", "color": "Relación"})
            fig.update_xaxes(range=[-1, 1])
            fig.add_vline(x=0, line_color=estilo.TEXTO, line_width=1)
            st.markdown("**¿Cuánto se mueve cada variable junto con los coliformes fecales?**")
            estilo.figura(fig, 380)
            estilo.significado(
                "Cada barra dice si una variable tiende a estar alta cuando los coliformes fecales "
                "están altos (en el mismo punto y el mismo día). Una barra cerca de 0 significa que "
                "casi no hay relación. Esto anticipa la pregunta 3: si lo que se sigue midiendo casi "
                "no se mueve con los coliformes, no sirve para reemplazarlos. Una relación no "
                "prueba causa.")
            with estilo.detalle_tecnico("Detalle técnico: matriz de correlación de Spearman"):
                m = corr.rename(index=nombre_var, columns=nombre_var)
                fig2 = px.imshow(m, zmin=-1, zmax=1, color_continuous_scale="RdBu", text_auto=".2f",
                                 labels={"color": "Spearman"})
                estilo.figura(fig2, 520)
                st.caption("Correlación de Spearman entre variables medidas el mismo día en el mismo "
                           "punto (capa más somera), solo con valores detectados y al menos 30 pares; "
                           "las casillas vacías no tienen pares suficientes.")

st.header("6. ¿Cuántas veces se pasó la norma de baño? (la clase que predice la pregunta 1)")
if hay:
    ex = lectura.excedencias()
    ex = ex[ex["macrozona"].isin(elegidas) & ex["anio"].between(*periodo)]
    if ex.empty:
        st.warning("No hay muestras con coliformes fecales con estos filtros.")
    else:
        k = st.columns(3)
        k[0].metric("Muestras con coliformes fecales", entero(len(ex)))
        k[1].metric("Sobre la norma de baño", entero(ex["exc"].sum()))
        k[2].metric("Porcentaje sobre la norma", porcentaje(100 * ex["exc"].mean()))
        por = (ex.assign(clase=np.where(ex["exc"], "Sobre la norma", "Cumple la norma"))
               .groupby(["anio", "clase"]).size().reset_index(name="muestras"))
        fig = px.bar(por, x="anio", y="muestras", color="clase",
                     color_discrete_map={"Cumple la norma": estilo.PRIMARIO,
                                         "Sobre la norma": estilo.ACENTO},
                     category_orders={"clase": ["Cumple la norma", "Sobre la norma"]},
                     labels={"anio": "Año", "muestras": "Muestras", "clase": ""})
        fig.update_xaxes(tickformat="d")
        st.markdown("**Muestras que cumplen y que superan la norma de baño (1.000 NMP/100 mL), por año**")
        estilo.figura(fig, 380)
        estilo.significado(
            "Casi todas las muestras cumplen la norma: con todos los datos (1993-2017), solo 3,7 % "
            "la supera. Por eso los episodios son «raros» y un modelo que siempre dijera «cumple» "
            "acertaría más de 96 % de las veces sin servir para nada. Esa es la razón por la que en "
            "la pregunta 1 no medimos la exactitud, sino cuántos episodios se encuentran.")
