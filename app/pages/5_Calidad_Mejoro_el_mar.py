"""Calidad de datos: ¿mejoró el mar entre 2002 y 2017, o cambió la forma de medir?

Era la P3 de la versión anterior; ahora es el análisis de calidad de datos (carpeta `p3/`)."""
import plotly.graph_objects as go
import streamlit as st

import estilo
import lectura
from estilo import entero
from poal.analisis.v4.p3_tendencias import ESCENARIOS_P3

ESCENARIOS = {"oficial": "Oficial (valor del archivo)", "ld": "Límite de detección entero",
              "ld2": "Mitad del límite de detección", "na": "Solo valores detectados",
              "recensura": "Todo bajo un límite común"}
CATEGORIAS = ["mejora robusta", "empeora robusta", "sin tendencia", "depende del tratamiento",
              "no evaluable en todos"]
COLORES = {"mejora robusta": "#009E73", "empeora robusta": estilo.ACENTO,
           "sin tendencia": estilo.CELESTE, "depende del tratamiento": "#E69F00",
           "no evaluable en todos": estilo.NEUTRO}

estilo.configurar("Calidad: ¿mejoró el mar?")
st.title("Calidad de datos: ¿mejoró el mar o cambió la forma de medir?")
st.caption("No es una de las tres preguntas: es una advertencia sobre los datos. El archivo "
           "oficial muestra muchas «mejoras» entre 2002 y 2017; aquí revisamos si son reales o si "
           "solo cambió el laboratorio y su forma de medir.")
estilo.requerir("p3/hallazgo", "p3/relevancia", "p3/resumen_categorias", "p3/resumen_variable",
                "p3/series", "p3/tendencias", "p3/mejoras_oficial_razones",
                "p3/sensibilidad_sin_na", "p3/ld_variable_anio", "p3/cobertura_variable")
estilo.hallazgo("p3/hallazgo")
_sens_t = lectura.leer("p3/sensibilidad_sin_na").set_index("variable")
if "total" not in _sens_t.index:
    st.error("Falta la fila «total» en `p3/sensibilidad_sin_na`. Genera los resultados con "
             f"`{lectura.COMANDO}`.")
    st.stop()
_sens = _sens_t.loc["total"]
_cob = lectura.leer("p3/cobertura_variable")
_N = len(ESCENARIOS_P3)
_sin_post = _sens_t[(_sens_t["sin_datos_post"] > 0) & (_sens_t.index != "total")].index
_ult = _cob[_cob["variable"].isin(_sin_post)]["ultimo_anio"]
_txt_dejan = (f"varios metales se dejaron de medir después de {int(_ult.max())}" if len(_ult)
              else "no hay variables sin datos después de 2005")
estilo.aviso(f"**No se puede afirmar que mejoró.** Las bajas del archivo oficial no resisten los "
             f"{_N} tratamientos del límite de detección. Aun con un criterio más relajado quedan "
             f"{entero(_sens['n_baja_en_evaluables'])} series con baja, y de ellas "
             f"{entero(_sens['confirmadas_post'])} se pueden confirmar después de 2005: se ve un "
             f"cambio de método en 2004 y 2005, y {_txt_dejan}.")

resumen = lectura.leer("p3/resumen_categorias").iloc[0]
m = st.columns(4)
m[0].metric("Series evaluadas (lugar × contaminante)", entero(resumen["n_series"]))
m[1].metric("Bajas en el archivo oficial", entero(resumen["mejora_oficial"]))
m[2].metric("Bajas que resisten todo", entero(resumen["mejora_creible"]))
m[3].metric("Sin tendencia clara", entero(resumen["sin tendencia"]))

st.header("1. Qué pasó con cada contaminante")
rv = lectura.leer("p3/resumen_variable").sort_values("n_series")
fig = go.Figure()
for cat in CATEGORIAS:
    fig.add_bar(y=rv["variable"].str.replace("_", " "), x=rv[cat], name=cat.capitalize(),
                orientation="h", marker_color=COLORES[cat])
fig.update_layout(barmode="stack")
fig.update_xaxes(title="Número de series (lugar × contaminante)")
estilo.figura(fig, 560)
estilo.significado(
    "Cada serie es un contaminante en un lugar. «Mejora robusta» exige que baje en los "
    f"{_N} tratamientos del límite de detección: ninguna lo logra. Gran parte de las series no se "
    "puede evaluar en todos los tratamientos por falta de datos detectados, porque la mayoría de "
    "las mediciones está bajo el límite de detección.")

st.header(f"2. Mira una serie en los {_N} tratamientos")
series = lectura.leer("p3/series")
tend = lectura.leer("p3/tendencias")
c1, c2, c3 = st.columns(3)
variable = c1.selectbox("Contaminante", sorted(series["variable"].unique()),
                        format_func=lambda v: v.replace("_", " "))
sv = series[series["variable"] == variable].sort_values("id_estacion")
estacion = c2.selectbox("Estación", list(sv["id_estacion"]))
periodo = c3.radio("Período", ["2002-2017", "2005-2017"], horizontal=True)
fila = sv[sv["id_estacion"] == estacion].iloc[0]
t = tend[(tend["variable"] == variable) & (tend["id_estacion"] == estacion)
         & (tend["periodo"] == periodo)].set_index("escenario").reindex(list(ESCENARIOS))
evalu = t[t["evaluable"].fillna(False).astype(bool)]
st.markdown(f"Clasificación de esta serie: **{fila['categoria']}**"
            + (" · el archivo oficial la muestra como una baja." if fila["mejora_oficial"] else "."))
if evalu.empty:
    st.info("Esta serie no tiene suficientes años con datos en este período para ver su "
            "tendencia en ningún tratamiento.")
else:
    fig = go.Figure()
    fig.add_scatter(x=evalu["pendiente_ts"], y=[ESCENARIOS[e] for e in evalu.index],
                    mode="markers", marker=dict(size=11, color=estilo.PRIMARIO),
                    error_x=dict(type="data", symmetric=False,
                                 array=evalu["ic_alto_ts"] - evalu["pendiente_ts"],
                                 arrayminus=evalu["pendiente_ts"] - evalu["ic_bajo_ts"]),
                    showlegend=False,
                    hovertemplate="%{y}: %{x:.3g} por año<extra></extra>")
    fig.add_vline(x=0, line_dash="dot", line_color="#999")
    fig.update_xaxes(title="Cambio por año (negativo = baja); barra = intervalo de 95 %")
    estilo.figura(fig, 320)
    faltan = [ESCENARIOS[e] for e in t.index if e not in evalu.index]
    if faltan:
        st.caption("Sin datos suficientes en: " + ", ".join(faltan) + ".")
    estilo.significado(
        "Si la serie realmente mejora, la pendiente debería ser negativa con cualquier "
        "tratamiento. Si cambia de lado o la barra cruza el cero según el tratamiento, la "
        "supuesta baja depende de cómo se trató el límite de detección.")
    with estilo.detalle_tecnico("Detalle técnico: tabla de tendencias de la serie"):
        st.dataframe(t.reset_index(), hide_index=True, width="stretch")

st.header("3. Las mejoras del archivo oficial que no se sostienen")
razones = lectura.leer("p3/mejoras_oficial_razones")
st.dataframe(razones.rename(columns={"razon": "Qué pasa con las bajas del archivo oficial",
                                     "n": "Series", "pct": "% de las bajas"}),
             hide_index=True, width="stretch")
estilo.significado(
    "Casi todas las bajas oficiales coinciden con que el límite de detección del laboratorio "
    "bajó: si el instrumento detecta cantidades más pequeñas, los valores «bajan» sin que el mar "
    "esté más limpio. Con un límite común, la mayoría de esas bajas desaparece.")
ld = lectura.leer("p3/ld_variable_anio")
var_ld = st.selectbox("Ver cómo cambió el límite de detección de", sorted(ld["variable"].unique()),
                      format_func=lambda v: v.replace("_", " "))
g = ld[ld["variable"] == var_ld].sort_values("anio")
fig = go.Figure(go.Scatter(x=g["anio"], y=g["ld_mediana"], mode="lines+markers",
                           line=dict(color=estilo.ACENTO)))
fig.update_xaxes(title="Año", tickformat="d")
fig.update_yaxes(title=f"Límite de detección mediano ({g['unidad'].iloc[0]})", type="log")
estilo.figura(fig, 300)

st.header(f"4. El criterio relajado: {entero(_sens['n_baja_en_evaluables'])} series")
sens = lectura.leer("p3/sensibilidad_sin_na").rename(columns={
    "variable": "Contaminante", "n_baja_en_evaluables": "Series con baja en los tratamientos evaluables",
    "con_ld_cae": "Con límite de detección que bajó", "con_artefacto_ld": "Posible artefacto",
    "sin_datos_post": "Sin datos después de 2005", "evaluables_post": "Evaluables después de 2005",
    "confirmadas_post": "Confirmadas después de 2005", "mejora_creible_relajada": "Mejora creíble"})
st.dataframe(sens, hide_index=True, width="stretch")
st.caption("La fila «total» suma las series con baja cuando se exigen al menos 3 tratamientos "
           f"evaluables en vez de {_N}. Confirmadas en 2005-2017: {entero(_sens['confirmadas_post'])}.")
cob = lectura.leer("p3/cobertura_variable")
with estilo.detalle_tecnico("Detalle técnico: años con datos y % bajo el límite por contaminante"):
    st.dataframe(cob.rename(columns={
        "variable": "Contaminante", "primer_anio": "Primer año", "ultimo_anio": "Último año",
        "n_anios": "Años con datos", "n": "Mediciones", "pct_censura": "% bajo el límite"}),
        hide_index=True, width="stretch")
with estilo.detalle_tecnico("Criterio de relevancia (decisión, quién decide, qué falta)"):
    st.markdown(lectura.leer_texto("p3/relevancia"))
