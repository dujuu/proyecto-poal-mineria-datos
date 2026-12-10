"""P3: desde 2019 no se miden coliformes; ¿lo que se sigue midiendo sirve para detectar la
contaminación fecal? Y qué dejó de vigilarse con el recorte de 2019."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import estilo
import lectura
from estilo import entero, porcentaje

MODELOS = {"regla_simple": "Historial del punto (regla simple)",
           "arbol_vigentes": "Árbol solo con lo que se sigue midiendo",
           "arbol_vigentes_historial": "Árbol con lo que se sigue midiendo + historial"}
ASSETS = Path(__file__).resolve().parents[1] / "assets"
NOMBRES_VAR = {"n_amonio": "Amonio", "n_nitrato": "Nitrato", "fosfato_p": "Fosfato",
               "dbo5": "DBO5 (materia orgánica)"}

estilo.configurar("P3 Lo que ya no se ve")
st.title("P3. Desde 2019 no se miden coliformes: ¿lo que se sigue midiendo sirve para detectar "
         "la contaminación fecal?")
estilo.requerir("vigilancia/hallazgo", "vigilancia/relevancia", "vigilancia/metricas",
                "vigilancia/recorte_resumen", "vigilancia/recorte_estaciones",
                "vigilancia/variables_vigentes", "vigilancia/cv_arbol")
estilo.hallazgo("vigilancia/hallazgo")

met = lectura.leer("vigilancia/metricas")
resumen = lectura.leer("vigilancia/recorte_resumen").set_index("grupo")
est = lectura.leer("vigilancia/recorte_estaciones")
vig = lectura.leer("vigilancia/variables_vigentes")

st.header("1. ¿Lo que se sigue midiendo avisa la contaminación fecal?")
usadas = [NOMBRES_VAR.get(v, v) for v in vig.loc[vig["usada"], "variable"]]
st.markdown(f"Desde 2019 el programa sigue midiendo **{', '.join(usadas)}** (además de metales "
            "disueltos e hidrocarburos que casi nunca se detectan). Entrenamos un árbol de "
            "decisión con 2002–2009 para ver si esas variables anticipan cuándo el mar pasa la "
            "norma de baño, y lo comprobamos en 2010–2017.")
fig = go.Figure()
_orden = ["arbol_vigentes", "arbol_vigentes_historial", "regla_simple"]
m = met.set_index("modelo").loc[_orden]
fig.add_bar(x=["Lo que se mide desde 2019 (fosfato, amonio, nitrato)", "Esas variables + historial del punto",
               "Solo el historial de cada punto"], y=m["roc_auc"],
            marker_color=[estilo.ACENTO, estilo.NEUTRO, estilo.PRIMARIO],
            text=[f"{v:.2f}".replace(".", ",") for v in m["roc_auc"]], textposition="outside",
            hovertemplate="%{x}: %{y:.3f}<extra></extra>")
fig.add_hline(y=0.5, line_dash="dash", line_color="#1F2937",
              annotation_text="Nivel del azar (0,50)", annotation_position="top left")
fig.update_yaxes(title="ROC-AUC en 2010–2017 (1 = perfecto, 0,5 = azar)", range=[0.4, 0.75])
st.markdown("**Fosfato, amonio y nitrato distinguen los episodios igual que el azar**")
estilo.figura(fig, 380)
estilo.significado(
    "El ROC-AUC mide qué tan bien separa el modelo los días con contaminación de los días "
    "sin ella. Un 0,5 es lo mismo que tirar una moneda. Si lo que se sigue midiendo no supera "
    "a la moneda, el programa hoy no ve la contaminación fecal, y la única forma de verla es "
    "volver a medir coliformes.")
with estilo.detalle_tecnico():
    st.markdown("PR-AUC es la métrica principal porque los episodios son raros; la diferencia "
                "con el historial lleva un intervalo de 95 % por bootstrap de estaciones "
                "(`vigilancia/metricas.parquet`). Los valores bajo el límite de detección entran "
                "como la mitad del límite y lo no medido como -1.")
    st.dataframe(met[["modelo", "pr_auc", "roc_auc", "dif_pr_auc", "ic95_inf", "ic95_sup",
                      "excedencias_prueba", "n_prueba"]].assign(
        modelo=lambda d: d["modelo"].map(MODELOS)).rename(columns={
            "modelo": "Modelo", "pr_auc": "PR-AUC", "roc_auc": "ROC-AUC",
            "dif_pr_auc": "Diferencia de PR-AUC con el historial", "ic95_inf": "IC 95 % inf.",
            "ic95_sup": "IC 95 % sup.", "excedencias_prueba": "Episodios en la prueba",
            "n_prueba": "Mediciones en la prueba"}), hide_index=True, width="stretch")
    ruta = lectura.carpeta() / "vigilancia" / "arbol.txt"
    if ruta.exists():
        st.code(ruta.read_text(encoding="utf-8"), language="text")
    st.dataframe(vig.rename(columns={
        "variable": "Variable", "filas": "Filas desde 2019", "estaciones": "Estaciones desde 2019",
        "fraccion_detectada": "Fracción detectada", "usable": "Cumple 2019+",
        "cobertura_2002_2017": "Fracción medida 2002–2017", "usada": "Usada"}),
        hide_index=True, width="stretch")

st.header("2. ¿Qué se dejó de medir en 2019?")
c1, c2, c3 = st.columns(3)
c1.metric("Estaciones con coliformes 2002–2017", entero(resumen.loc["total", "estaciones"]))
c2.metric("Dejaron de medirse", entero(resumen.loc["eliminada", "estaciones"]))
c3.metric("Mediciones de coliformes desde 2019",
          entero(resumen.loc["total", "filas_coliformes_desde_2019"]))
fig = go.Figure()
grupos = {"eliminada": "Dejaron de medirse", "sigue": "Siguen midiéndose"}
fig.add_bar(x=[f"{grupos[g]} ({entero(resumen.loc[g, 'estaciones'])} puntos)" for g in grupos],
            y=[resumen.loc[g, "pct_excedencia"] for g in grupos],
            marker_color=[estilo.ACENTO, estilo.PRIMARIO],
            text=[f"{porcentaje(resumen.loc[g, 'pct_excedencia'])}<br>{entero(resumen.loc[g, 'excedencias'])} de "
                  f"{entero(resumen.loc[g, 'mediciones'])} muestras" for g in grupos],
            textposition="outside", hovertemplate="%{x}: %{y:.2f} %<extra></extra>")
fig.update_yaxes(title="% de muestras sobre la norma de baño (2002–2017)", rangemode="tozero", range=[0, 4.6])
st.markdown("**Los puntos que dejaron de medirse pasaban más la norma que los que siguen**")
estilo.figura(fig, 360)
st.image(str(ASSETS / "f1_mapa_recorte.png"), width=300,
         caption="Mapa de 155 de los 183 puntos (sin coordenadas dudosas, islas ni Antártica). "
                 "Azul: siguen midiéndose. Naranja: dejaron de medirse. Anillo: puntos crónicos eliminados.")
estilo.significado(
    f"Si el recorte hubiera seguido el riesgo, se habrían eliminado los puntos más limpios. Fue al "
    f"revés: los puntos que se dejaron de medir pasaban la norma más seguido. De las "
    f"{entero(resumen.loc['total', 'cronicas'])} estaciones con 3 o más episodios, "
    f"{entero(resumen.loc['eliminada', 'cronicas'])} ya no se miden. Sirve para decidir dónde "
    "retomar primero.")

st.header("3. Los puntos con más episodios que ya no se miden")
st.image(str(ASSETS / "f3_mapa_valparaiso.png"), width=480,
         caption="Valparaíso: las tres estaciones con más episodios (42 %, 28 % y 20 % de sus muestras sobre la norma) "
                 "dejaron de medirse; la estación vigente más cercana queda a unos 30 km.")
zonas = estilo.ordenar_macrozonas(est["macrozona"].dropna().unique())
elegidas = st.multiselect("Macrozona", zonas, default=zonas, format_func=estilo.macrozona)
e = est[~est["sigue"] & est["macrozona"].isin(elegidas) & (est["excedencias"] > 0)]
if e.empty:
    st.info("Ningún punto cumple con ese filtro.")
else:
    st.dataframe(e.assign(macrozona=e["macrozona"].map(estilo.macrozona),
                          pct=e["pct_excedencia"].round(1),
                          dist=e["dist_vigente_km"].round(1))[
        ["id_estacion", "comuna", "macrozona", "tipo_sitio", "excedencias", "mediciones", "pct",
         "ultimo_anio", "dist"]].rename(columns={
            "id_estacion": "Estación", "comuna": "Comuna", "macrozona": "Macrozona",
            "tipo_sitio": "Tipo de sitio", "excedencias": "Episodios", "mediciones": "Mediciones",
            "pct": "% sobre la norma", "ultimo_anio": "Última medición",
            "dist": "Estación vigente más cercana (km)"}), hide_index=True, width="stretch")
    st.caption("Solo puntos con al menos un episodio entre 2002 y 2017. «Estación vigente más "
               "cercana»: la estación con mediciones desde 2019 más próxima, en línea recta.")

with estilo.detalle_tecnico("Criterio de relevancia (decisión, quién decide, qué falta)"):
    st.markdown(lectura.leer_texto("vigilancia/relevancia"))
