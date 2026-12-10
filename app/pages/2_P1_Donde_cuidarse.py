"""P1: ¿dónde conviene volver a medir la contaminación fecal?"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import estilo
import lectura
from estilo import entero, porcentaje

MODELOS = {"regla_simple": "Historial (regla simple)", "arbol": "Árbol de decisión",
           "logistica": "Regresión logística", "bosque": "Bosque aleatorio"}
COLORES = {"regla_simple": estilo.PRIMARIO, "arbol": "#C7CCD4",
           "logistica": estilo.NEUTRO, "bosque": "#6B7280"}
ASSETS = Path(__file__).resolve().parents[1] / "assets"
EXPERIMENTOS = {"2002-09_a_2010-17": "Prueba principal: aprender con 2002–2009, comprobar en 2010–2017",
                "1993-01_a_2002-17": "Segunda prueba: aprender con 1993–2001, comprobar en 2002–2017"}

estilo.configurar("P1 Dónde volver a medir")
st.title("P1. ¿Dónde conviene volver a medir la contaminación fecal?")
estilo.requerir("p1/hallazgo", "p1/relevancia", "p1/metricas", "p1/captura", "p1/confusion",
                "p1/prioridad", "p1/transferencia", "p1/transferencia_captura", "p1/errores",
                "p1/cv_arbol")
estilo.hallazgo("p1/hallazgo")
estilo.aviso("En la prueba principal, el historial basta: ningún modelo supera con seguridad a la "
             "regla simple de mirar dónde ya se pasó la norma. Los modelos con más información "
             "solo ayudaron en la segunda prueba, y ahí el cambio de laboratorio entre períodos "
             "amenaza la comparación. Tómalo con cautela.")

captura = pd.concat([lectura.leer("p1/captura"), lectura.leer("p1/transferencia_captura")])
metricas = pd.concat([lectura.leer("p1/metricas"), lectura.leer("p1/transferencia")])
confusion = lectura.leer("p1/confusion")
errores = lectura.leer("p1/errores")

exp = st.radio("Prueba", list(EXPERIMENTOS), format_func=EXPERIMENTOS.get)

st.header("1. ¿Cuántos episodios se cubren si se vuelve a medir en k puntos?")
cap = captura[captura["experimento"] == exp]
total = int(cap["excedencias_totales"].iloc[0])
fig = go.Figure()
for modelo, nombre, trazo in [("regla_simple", "Elegir por historial (regla simple)", dict(color=estilo.PRIMARIO, width=4)),
                              ("logistica", "Elegir con un modelo (regresión logística)", dict(color=estilo.NEUTRO, width=2.5, dash="dash"))]:
    g = cap[cap["modelo"] == modelo].sort_values("k")
    fig.add_scatter(x=g["k"], y=g["excedencias_capturadas"], mode="lines+markers", name=nombre, line=trazo,
                    hovertemplate="%{y:.0f} de " + str(total) + " episodios con %{x} puntos<extra></extra>")
az = cap.drop_duplicates("k").sort_values("k")
fig.add_scatter(x=az["k"], y=az["pct_azar"] / 100 * total, mode="lines+markers", name="Elegir al azar",
                line=dict(color=estilo.ACENTO, width=3),
                hovertemplate="%{y:.0f} de " + str(total) + " episodios con %{x} puntos<extra></extra>")
fig.update_xaxes(title="Puntos que se vuelven a medir", tickvals=sorted(az["k"].unique()))
fig.update_yaxes(title=f"Episodios sobre la norma que se habrían cubierto (de {total})", rangemode="tozero")
st.markdown("**Con pocos puntos elegidos por historial se cubren muchos más episodios que al azar**")
estilo.figura(fig, 400)
with estilo.detalle_tecnico("Detalle técnico: los cuatro modelos, en % de episodios cubiertos"):
  fig = go.Figure()
  for modelo, g in cap.groupby("modelo"):
    g = g.sort_values("k")
    fig.add_scatter(x=g["k"], y=g["pct_capturado"], mode="lines+markers", name=MODELOS[modelo],
                    line=dict(color=COLORES[modelo]),
                    hovertemplate="%{y:.1f} % de los episodios con %{x} puntos<extra></extra>")
  azar = cap.drop_duplicates("k").sort_values("k")
  fig.add_scatter(x=azar["k"], y=azar["pct_azar"], mode="lines", name="Al azar",
                line=dict(color=estilo.ACENTO, dash="dot"))
  fig.update_xaxes(title="Puntos donde se vuelve a medir (k)", dtick=5)
  fig.update_yaxes(title="% de episodios cubiertos", rangemode="tozero")
  estilo.figura(fig, 380)
estilo.significado(
    "Ordenamos los puntos de la costa del que parece más problemático al que menos y miramos "
    "cuántos de los episodios reales de contaminación habríamos cubierto midiendo solo en los "
    "primeros k. Cuanto más arriba de la línea naranja (elegir al azar), mejor. Sirve para decidir "
    "con cuántos puntos conviene empezar.")

st.header("2. Comparación de modelos")
met = metricas[metricas["experimento"] == exp].copy()
ref = met[met["modelo"] == "regla_simple"].iloc[0]
st.markdown(f"Esta prueba tiene **{entero(ref['excedencias_prueba'])} episodios** en "
            f"{entero(ref['n_prueba'])} mediciones de {entero(ref['estaciones_prueba'])} "
            f"puntos; {entero(ref['estaciones_nuevas_prueba'])} puntos no tenían historia.")
comp = met[met["modelo"] != "regla_simple"]
fig = go.Figure()
fig.add_scatter(x=comp["dif_pr_auc"], y=comp["modelo"].map(MODELOS), mode="markers",
                marker=dict(size=11, color=estilo.PRIMARIO),
                error_x=dict(type="data", symmetric=False,
                             array=comp["ic95_sup"] - comp["dif_pr_auc"],
                             arrayminus=comp["dif_pr_auc"] - comp["ic95_inf"]),
                hovertemplate="%{y}: %{x:.3f}<extra></extra>", showlegend=False)
fig.add_vline(x=0, line_dash="dot", line_color="#999")
fig.update_xaxes(title="Ventaja sobre el historial (positivo: mejor); barra = intervalo de 95 %")
estilo.figura(fig, 280)
estilo.significado(
    "Cada punto es cuánto mejor (o peor) que mirar el historial es un modelo, con su margen de "
    "error. Si la barra cruza la línea del cero, no se puede afirmar que sea mejor: puede ser "
    "azar, porque hay pocos episodios.")
tabla = met[["modelo", "pr_auc", "roc_auc", "dif_pr_auc", "ic95_inf", "ic95_sup",
             "supera_a_regla"]].copy()
tabla["modelo"] = tabla["modelo"].map(MODELOS)
with estilo.detalle_tecnico():
    st.markdown("PR-AUC y ROC-AUC miden qué tan bien ordena el modelo los puntos "
                "(`metricas.parquet` y `transferencia.parquet`).")
    st.dataframe(tabla.rename(columns={
        "modelo": "Modelo", "pr_auc": "PR-AUC", "roc_auc": "ROC-AUC",
        "dif_pr_auc": "Diferencia de PR-AUC", "ic95_inf": "IC 95 % inf.",
        "ic95_sup": "IC 95 % sup.", "supera_a_regla": "Supera a la regla"}),
        hide_index=True, width="stretch")

conf = confusion[confusion["experimento"] == exp]
K = int(confusion["top_estaciones"].iloc[0])
st.header(f"3. Qué tan bien acierta con {K} puntos")
if conf.empty:
    st.caption("La matriz de confusión se calculó solo para la prueba principal.")
else:
    modelo = st.selectbox("Modelo", list(conf["modelo"]), format_func=MODELOS.get)
    c = conf[conf["modelo"] == modelo].iloc[0]
    st.dataframe(pd.DataFrame(
        {"Hubo episodio": [entero(c["vp"]), entero(c["fn"])],
         "No hubo episodio": [entero(c["fp"]), entero(c["vn"])]},
        index=[f"Entre los {K} puntos elegidos", "Fuera de ellos"]), width="content")
    st.caption(f"Se cubre {porcentaje(100 * c['sensibilidad'])} de los episodios; de las "
               f"mediciones en los {K} puntos, {porcentaje(100 * c['precision'])} tuvo episodio.")

st.header("4. El árbol de decisión")
st.markdown("Un árbol es una cadena de preguntas de sí o no. El de aquí se apoya casi solo en el "
            "historial del punto y no supera a la regla simple.")
ruta = lectura.carpeta() / "p1" / "arbol.txt"
with estilo.detalle_tecnico("Detalle técnico: árbol y su validación"):
    if ruta.exists():
        st.code(ruta.read_text(encoding="utf-8"), language="text")
    cv = lectura.leer("p1/cv_arbol")
    st.dataframe(cv[cv["experimento"] == exp].drop(columns="experimento").rename(columns={
        "max_depth": "Profundidad", "min_samples_leaf": "Mín. por hoja",
        "pr_auc_cv": "PR-AUC (validación)", "pr_auc_cv_de": "Desv. estándar",
        "n_pliegues_validos": "Pliegues válidos", "elegido": "Elegido"}),
        hide_index=True, width="stretch")

st.header("5. Puntos prioritarios para volver a medir")
st.image(str(ASSETS / "f2_mapa_prioridad.png"), width=300,
         caption="Mapa de 18 de los 20 puntos prioritarios (2 sin coordenadas confiables). "
                 "Azul: aún se mide. Naranja: dejó de medirse en 2019. Gris: otros puntos.")
prio = lectura.leer("p1/prioridad")
zonas = estilo.ordenar_macrozonas(prio["macrozona"].dropna().unique())
elegidas = st.multiselect("Macrozona", zonas, default=zonas, format_func=estilo.macrozona)
solo = st.checkbox(f"Mostrar solo los {int(prio['prioritaria'].sum())} prioritarios", value=True)
p = prio[prio["macrozona"].isin(elegidas)]
if solo:
    p = p[p["prioritaria"]]
if p.empty:
    st.info("Ningún punto cumple con ese filtro.")
else:
    t = p.assign(macrozona=p["macrozona"].map(estilo.macrozona),
                 riesgo=(100 * p["riesgo_estimado"]).round(1),
                 volver=p["volver_a_medir_primero"].map({True: "Sí", False: ""}))
    st.dataframe(t[["rango", "id_estacion", "comuna", "macrozona", "tipo_sitio", "riesgo",
                    "excedencias_k", "mediciones_n", "ultimo_anio_medicion", "volver"]].rename(
        columns={"rango": "Puesto", "id_estacion": "Estación", "comuna": "Comuna",
                 "macrozona": "Macrozona", "tipo_sitio": "Tipo de sitio",
                 "riesgo": "Riesgo estimado (%)", "excedencias_k": "Episodios",
                 "mediciones_n": "Mediciones", "ultimo_anio_medicion": "Última medición",
                 "volver": "Volver a medir primero"}), hide_index=True, width="stretch")
    st.caption("«Volver a medir primero»: puntos prioritarios sin mediciones recientes.")

st.header("6. Dónde falla")
e = errores[errores["experimento"] == exp]
if e.empty:
    st.caption("El análisis de errores se hizo solo para la prueba principal.")
else:
    modelo_e = st.selectbox("Modelo", list(MODELOS), format_func=MODELOS.get, key="err")
    ee = e[e["modelo"] == modelo_e]
    nuevos = int(ee["estacion_nueva"].sum())
    st.markdown(f"Con {K} puntos, **{len(ee)} episodios** quedan sin cubrir; **{nuevos}** ocurren "
                "en puntos sin historia previa, donde un modelo basado en el historial no puede "
                "avisar.")
    por_zona = ee.groupby("macrozona").size().rename("Episodios sin cubrir").reset_index()
    por_zona["macrozona"] = por_zona["macrozona"].map(estilo.macrozona)
    st.dataframe(por_zona.rename(columns={"macrozona": "Macrozona"}), hide_index=True,
                 width="content")
    with estilo.detalle_tecnico("Detalle técnico: episodios sin cubrir"):
        st.dataframe(ee.drop(columns="experimento"), hide_index=True, width="stretch")

with estilo.detalle_tecnico("Criterio de relevancia (decisión, quién decide, qué falta)"):
    st.markdown(lectura.leer_texto("p1/relevancia"))
