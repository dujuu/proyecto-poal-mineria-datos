"""Datos y calidad: censura por laboratorio y año, lluvia disponible, sesgo de muestreo y fechas
de campaña."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import estilo
import lectura
from estilo import entero, num, porcentaje

FECHAS_CAMPANA = ("1993-10-01", "1994-04-01", "2008-01-02", "2008-07-02", "2009-01-01")
ULTIMO_ANIO_ANALISIS = 2017

estilo.configurar("Datos y calidad")
st.title("Datos y calidad")
st.markdown("Qué hay en el archivo, qué tan recortado está por el límite de detección y qué "
            "parte sirve para estudiar la lluvia.")
estilo.requerir("eda/calidad", "eda/lluvia_cobertura", "eda/sesgo_muestreo", "rq1/global",
                "rq1/atributos", "robustez_detalle")

calidad = lectura.leer("eda/calidad")
cobertura = lectura.leer("eda/lluvia_cobertura")
sesgo = lectura.leer("eda/sesgo_muestreo")
base = lectura.leer_json("robustez_detalle")["base"]
global_ = lectura.leer("rq1/global").set_index("grupo")
sin_pluviometro = lectura.leer_json("rq1/atributos")["global"]["n_sin_lluvia"]


def _linea_censura(c: pd.DataFrame) -> go.Figure:
    fig = px.line(c.sort_values(["laboratorio_norm", "anio"]), x="anio", y="pct_censurado",
                  color="laboratorio_norm", markers=True, color_discrete_sequence=estilo.SERIE,
                  custom_data=["n", "n_censurado"],
                  labels={"anio": "Año", "pct_censurado": "% de mediciones censuradas",
                          "laboratorio_norm": "Laboratorio"})
    fig.update_traces(hovertemplate="<b>%{fullData.name}</b>, %{x}<br>%{y:.1f} % censurado"
                                    "<br>%{customdata[1]:,} de %{customdata[0]:,} mediciones"
                                    "<extra></extra>")
    fig.update_yaxes(range=[0, 100])
    fig.update_xaxes(tickformat="d", dtick=2)
    if c["anio"].max() > ULTIMO_ANIO_ANALISIS:
        fig.add_vrect(x0=ULTIMO_ANIO_ANALISIS + 0.5, x1=c["anio"].max() + 0.5,
                      fillcolor=estilo.NEUTRO, opacity=0.15, line_width=0,
                      annotation_text="Después de 2017: fuera de los análisis",
                      annotation_position="top left")
    return fig


def _barras_cobertura(c: pd.DataFrame) -> go.Figure:
    c = c.set_index("macrozona").loc[estilo.ordenar_macrozonas(c["macrozona"])].reset_index()
    nombres = c["macrozona"].map(estilo.macrozona)
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=("% de fechas con pluviómetro",
                                        "Distancia mediana al pluviómetro (km)"))
    fig.add_bar(y=nombres, x=c["pct_con_pluviometro"], orientation="h",
                marker_color=estilo.PRIMARIO, showlegend=False,
                text=c["pct_con_pluviometro"].map(porcentaje), textposition="outside",
                customdata=c[["n_con_pluviometro", "n"]],
                hovertemplate="%{y}: %{customdata[0]:,} de %{customdata[1]:,} fechas"
                              "<extra></extra>", row=1, col=1)
    fig.add_bar(y=nombres, x=c["mediana_dist_km"], orientation="h",
                marker_color=estilo.NEUTRO, showlegend=False,
                text=c["mediana_dist_km"].map(lambda v: num(v, 1)), textposition="outside",
                hovertemplate="%{y}: %{x:.1f} km<extra></extra>", row=1, col=2)
    fig.update_xaxes(range=[0, 118], row=1, col=1)
    fig.update_xaxes(range=[0, max(1.0, c["mediana_dist_km"].max() * 1.3)], row=1, col=2)
    fig.update_yaxes(autorange="reversed")
    return fig


def _barras_sesgo(s: pd.DataFrame) -> go.Figure:
    s = s.set_index("macrozona").loc[estilo.ordenar_macrozonas(s["macrozona"])].reset_index()
    nombres = s["macrozona"].map(estilo.macrozona)
    fig = go.Figure()
    for columna, nombre, color in (
            ("frac_muestras_con_lluvia", "Muestras del POAL con lluvia (pr3 ≥ 1 mm)",
             estilo.PRIMARIO),
            ("frac_dias_con_lluvia_climatologia",
             "Días con lluvia en el mismo pluviómetro y mes (climatología)", estilo.NEUTRO)):
        valores = 100 * s[columna]
        fig.add_bar(y=nombres, x=valores, orientation="h", name=nombre, marker_color=color,
                    text=valores.map(porcentaje), textposition="outside",
                    hovertemplate=f"%{{y}}: %{{x:.1f}} %<br>{nombre}<extra></extra>")
    fig.update_layout(barmode="group")
    fig.update_xaxes(title="% de fechas con lluvia", range=[0, 105])
    fig.update_yaxes(autorange="reversed")
    return fig


st.header("1. Qué muestra usa RQ1")
columnas = st.columns(4)
columnas[0].metric("Fechas-estación con fecha exacta", entero(base["n_fechas"]))
columnas[1].metric("Excedencias del umbral", entero(base["n_exc"]))
columnas[2].metric("Con pluviómetro cercano",
                   entero(global_.loc["seco", "n"] + global_.loc["lluvia", "n"]))
columnas[3].metric("Sin pluviómetro (se descartan)", entero(sin_pluviometro))
estilo.significado(
    "Una fecha-estación es una estación medida un día. Solo entran las de fecha exacta con "
    "coliformes en agua de mar, y para estudiar la lluvia, las que además tienen un pluviómetro "
    "cercano con datos. Sirve para saber con cuántos datos se sostiene cada resultado de RQ1.")

st.header("2. Censura por laboratorio y año")
estilo.mostrar(_linea_censura(calidad))
sgs = calidad[calidad["laboratorio_norm"] == "SGS"]
if not sgs.empty:
    menor, mayor = sgs.loc[sgs["pct_censurado"].idxmin()], sgs.loc[sgs["pct_censurado"].idxmax()]
    rango = (" En SGS, el laboratorio de la ventana principal, va de "
             f"{porcentaje(menor['pct_censurado'])} ({int(menor['anio'])}) a "
             f"{porcentaje(mayor['pct_censurado'])} ({int(mayor['anio'])}).")
else:
    rango = ""
estilo.significado(
    "Un valor censurado es uno que el laboratorio solo pudo informar como «menos que» su límite "
    f"de detección (< LD).{rango} Sirve para ver dónde el dato está más recortado: ahí las "
    "tendencias y correlaciones dependen de cómo se trate el < LD, que es lo que evalúa RQ2.")
antiguos = calidad[calidad["anio"] < 2002]
sin_marca = (" Antes de 2002 la censura figura como 0 %: puede ser que esos laboratorios no "
             "marcaran los valores bajo el límite de detección."
             if not antiguos.empty and (antiguos["n_censurado"] == 0).all() else "")
st.info("**Ojo: este porcentaje mezcla variables.** Cuenta todas las mediciones de agua de mar "
        "de cada laboratorio y año (metales, nutrientes, hidrocarburos, coliformes). Un salto "
        "no prueba que un laboratorio sea peor: cambian las variables medidas y su límite de "
        "detección. Por eso RQ1 usa el laboratorio como control y RQ2 se limita a SGS "
        f"2002–2017.{sin_marca}")
with st.expander("Ver la tabla por laboratorio y año"):
    tabla = calidad.rename(columns={
        "laboratorio_norm": "Laboratorio", "anio": "Año", "n": "Mediciones",
        "n_censurado": "Censuradas", "pct_censurado": "% censurado"})
    st.dataframe(tabla, hide_index=True, width="stretch")

st.header("3. Lluvia disponible por macrozona")
estilo.mostrar(_barras_cobertura(cobertura), altura=420)
peor = cobertura.loc[cobertura["pct_con_pluviometro"].idxmin()]
lejos = cobertura.loc[cobertura["mediana_dist_km"].idxmax()]
estilo.significado(
    "A cada fecha-estación se le busca el pluviómetro de CR2 más cercano (a 30 km o menos y a "
    "500 m o menos de altura) con datos en la ventana de lluvia. El más bajo es "
    f"{estilo.macrozona(peor['macrozona'])} ({porcentaje(peor['pct_con_pluviometro'])} de las "
    f"fechas) y el más lejano, {estilo.macrozona(lejos['macrozona'])} (mediana de "
    f"{num(lejos['mediana_dist_km'], 1)} km). Sirve para saber dónde el efecto de la lluvia se "
    "estima con menos fechas y con un pluviómetro menos representativo de la bahía.")

st.header("4. Sesgo de muestreo")
estilo.mostrar(_barras_sesgo(sesgo), altura=460)
dif = 100 * (sesgo["frac_muestras_con_lluvia"] - sesgo["frac_dias_con_lluvia_climatologia"])
mayor_dif = sesgo.loc[dif.abs().idxmax()]
estilo.significado(
    "Compara la fracción de muestras tomadas con lluvia con la fracción de días con lluvia en el "
    "mismo pluviómetro y los mismos meses. Si el muestreo no buscara ni evitara los días de "
    "lluvia, las dos barras serían iguales. La mayor diferencia es de "
    f"{num(abs(dif.loc[mayor_dif.name]), 1)} puntos en {estilo.macrozona(mayor_dif['macrozona'])}. "
    "Sirve para saber si el calendario de muestreo distorsiona el efecto de la lluvia.")

st.header("5. Fechas de campaña")
anios = pd.to_datetime(pd.Series(FECHAS_CAMPANA)).dt.year


def _laboratorios(anio: int) -> str:
    labs = calidad.loc[(calidad["anio"] == anio) & (calidad["n"] > 0), "laboratorio_norm"]
    return ", ".join(sorted(labs.unique())) or "—"


st.dataframe(pd.DataFrame({
    "Fecha de campaña": list(FECHAS_CAMPANA), "Año": anios.astype(str),
    "Laboratorio con datos ese año": anios.map(_laboratorios)}),
    hide_index=True, width="content")
estilo.significado(
    "Cinco fechas funcionan como la etiqueta de una campaña completa y no como un día de "
    "muestreo confiable, igual que las de Fundación Chile con día 01. Se marcan como fecha "
    "aproximada y temporada «desconocida», y quedan fuera de todo análisis con lluvia, porque no "
    f"se sabe qué día llovió antes de la toma. Por eso RQ1 parte de {entero(base['n_fechas'])} "
    "fechas-estación exactas y no del total del archivo.")
