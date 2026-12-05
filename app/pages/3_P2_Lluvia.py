"""P2: ¿empeora cuando llueve?"""
import plotly.graph_objects as go
import streamlit as st

import estilo
import lectura
from estilo import entero, num, porcentaje

NOMBRES_MODELO = {"crudo": "Sin ajustar", "+laboratorio": "Ajustado por laboratorio",
                  "crudo_misma_muestra": "Sin ajustar, solo estaciones con y sin episodios",
                  "+estacion": "Ajustado por estación",
                  "+laboratorio+estacion": "Ajustado por laboratorio y estación",
                  "mantel_haenszel": "Comparando cada estación consigo misma"}
TIPOS = {"total": "Total", "estacion_anio": "Época del año", "macrozona": "Macrozona",
         "tipo_sitio": "Tipo de sitio"}
ESTRATOS = {"estacion_anio": "época", "macrozona": "macrozona", "tipo_sitio": "tipo de sitio"}


def _antecedente(texto: str) -> str:
    """lluvia=fuerte & macrozona=centro -> Lluvia fuerte y zona central, en palabras simples."""
    reemplazos = {"lluvia=fuerte": "lluvia fuerte", "lluvia=seco": "tiempo seco",
                  "macrozona=": "zona ", "tipo_sitio=": "sitio ", "estacion_anio=": "",
                  " & ": ", "}
    for a, b in reemplazos.items():
        texto = texto.replace(a, b)
    return texto.replace("zona centro_sur", "zona centro-sur").replace("zona centro", "zona central")


estilo.configurar("P2 Lluvia")
st.title("P2. ¿Empeora cuando llueve?")
estilo.requerir("p2/hallazgo", "p2/relevancia", "p2/reglas_principal",
                "p2/grilla_umbrales_principal", "p2/lluvia_por_estrato_principal",
                "p2/lluvia_por_estrato_todos_principal", "p2/estabilidad_principal",
                "p2/heterogeneidad_principal", "p2/confirmacion_v3")
estilo.hallazgo("p2/hallazgo")
_est = lectura.leer("p2/lluvia_por_estrato_principal").set_index(["tipo", "estrato"])
_todos = lectura.leer("p2/lluvia_por_estrato_todos_principal").set_index(["tipo", "estrato"])
_inv, _cs = _est.loc[("estacion_anio", "invierno")], _est.loc[("macrozona", "centro_sur")]
_ce = _todos.loc[("macrozona", "centro")]
estilo.aviso(f"Los resultados por época, zona y tipo de sitio son pistas exploratorias con pocos "
             f"casos ({entero(_inv['k_fuerte'])} episodios en invierno, {entero(_cs['k_fuerte'])} "
             f"en centro-sur). En la zona central hubo solo {entero(_ce['n_fuerte'])} muestras con "
             "lluvia fuerte: es un punto ciego, no se puede decir si después de llover está más "
             "o menos segura.")

reglas = lectura.leer("p2/reglas_principal")
estab = lectura.leer("p2/estabilidad_principal")

st.header("1. Reglas que sobreviven y su riesgo")
sob = reglas[reglas["sobrevive"]].copy()
sob["texto"] = sob["antecedente"].map(_antecedente)
sob = sob.sort_values("confianza")
base = sob["tasa_base"].iloc[0] if len(sob) else None
fig = go.Figure()
fig.add_bar(y=sob["texto"], x=100 * sob["confianza"], orientation="h",
            marker_color=estilo.PRIMARIO, text=[porcentaje(100 * v) for v in sob["confianza"]],
            textposition="outside", customdata=sob[["n_antecedente", "n_regla"]],
            hovertemplate="%{y}<br>%{customdata[1]} episodios en %{customdata[0]} muestras"
                          "<extra></extra>")
if base is not None:
    fig.add_vline(x=100 * base, line_dash="dot", line_color=estilo.ACENTO,
                  annotation_text=f"Promedio general {porcentaje(100 * base)}",
                  annotation_position="bottom right")
fig.update_xaxes(title="% de las muestras en que se superó la norma de baño", rangemode="tozero")
estilo.figura(fig, 380)
_sin_centro = sob.loc[~sob["texto"].str.contains("central", case=False), "texto"].tolist()
_frase_centro = ("Todas las situaciones que sobreviven a las pruebas incluyen la zona central."
                 if not _sin_centro else
                 "Las situaciones que sobreviven a las pruebas incluyen la zona central, salvo "
                 + "; ".join(f"«{t}»" for t in _sin_centro) + ".")
estilo.significado(
    "Cada barra es una situación (lugar, época, lluvia) y qué porcentaje de las muestras ahí "
    "pasó la norma. " + _frase_centro + " La lluvia fuerte sola más que duplica el promedio, "
    "pero su riesgo absoluto sigue siendo bajo. Sirve para saber dónde pesa más el lugar que la lluvia.")
with estilo.detalle_tecnico("Detalle técnico: reglas, soporte, lift y estabilidad entre mitades"):
    st.markdown("Una regla es «si ocurre X, hay un episodio»; `confianza` es el % de episodios "
                "cuando ocurre X, `lift` cuántas veces el promedio, `q_bh` el valor p de "
                "permutaciones corregido por comparaciones múltiples. «Estable» quiere decir que "
                "la regla aparece en ambas mitades de los datos.")
    st.dataframe(reglas, hide_index=True, width="stretch")
    st.dataframe(estab, hide_index=True, width="stretch")

st.header("2. ¿Cuántas reglas salen según qué tan exigentes seamos?")
grilla = lectura.leer("p2/grilla_umbrales_principal").rename(columns={
    "soporte_min": "Proporción mínima de muestras que cumplen la regla", "lift_min": "Veces el promedio, como mínimo",
    "n_reglas_sin_condicion_confianza": "Reglas",
    "n_reglas_con_confianza_2x_base": "Reglas con riesgo al menos el doble del promedio"})
st.dataframe(grilla, hide_index=True, width="stretch")
estilo.significado(
    "Al exigir más casos por regla y más diferencia con el promedio, quedan "
    "menos reglas. Sirve para ver que las conclusiones no dependen de un umbral elegido a mano.")

st.header("3. Lluvia fuerte por época, zona y tipo de sitio (exploratorio)")
st.info("Esta parte es **exploratoria**: son pocos casos por grupo y se miran muchos grupos a la "
        "vez, así que algunas diferencias pueden ser azar.")
todos = st.checkbox("Incluir todos los años desde 1993 (más datos, otro laboratorio)", value=False)
tabla = lectura.leer("p2/lluvia_por_estrato_todos_principal" if todos
                     else "p2/lluvia_por_estrato_principal")
tipo = st.selectbox("Agrupar por", list(TIPOS), format_func=TIPOS.get)
t = tabla[tabla["tipo"] == tipo]
if t.empty:
    st.info("No hay grupos de ese tipo con suficientes datos.")
else:
    fig = go.Figure()
    fig.add_bar(x=t["estrato"], y=t["riesgo_no_fuerte_pct"], name="Sin lluvia fuerte",
                marker_color=estilo.NEUTRO)
    fig.add_bar(x=t["estrato"], y=t["riesgo_fuerte_pct"], name="Con lluvia fuerte",
                marker_color=estilo.PRIMARIO, customdata=t[["k_fuerte", "n_fuerte"]],
                hovertemplate="%{y:.1f} % (%{customdata[0]} episodios en "
                              "%{customdata[1]} muestras)<extra></extra>")
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="% de muestras que superó la norma")
    estilo.figura(fig, 360)
    st.dataframe(t.rename(columns={
        "tipo": "Tipo", "estrato": "Grupo", "n_fuerte": "Muestras con lluvia fuerte",
        "k_fuerte": "Episodios con lluvia fuerte", "riesgo_fuerte_pct": "Riesgo con lluvia fuerte (%)",
        "n_no_fuerte": "Muestras sin lluvia fuerte", "k_no_fuerte": "Episodios sin lluvia fuerte",
        "riesgo_no_fuerte_pct": "Riesgo sin lluvia fuerte (%)", "diferencia_pp": "Diferencia (puntos)",
        "p_fisher": "p (Fisher)", "q_bh": "q (corregido)"}), hide_index=True, width="stretch")

st.header("4. Qué dijo el análisis anterior (v3)")
conf = lectura.leer("p2/confirmacion_v3")
fig = go.Figure()
fig.add_scatter(x=conf["or"], y=conf["modelo"].map(NOMBRES_MODELO), mode="markers",
                marker=dict(size=10, color=estilo.PRIMARIO),
                error_x=dict(type="data", symmetric=False, array=conf["ic_hi"] - conf["or"],
                             arrayminus=conf["or"] - conf["ic_lo"]), showlegend=False,
                hovertemplate="%{y}: razón de chances %{x:.2f}<extra></extra>")
fig.add_vline(x=1, line_dash="dot", line_color="#999")
fig.update_xaxes(title="Razón de chances (OR) con lluvia; 1 = sin efecto", type="log")
estilo.figura(fig, 330)
estilo.significado(
    "La razón de chances (OR) dice cuántas veces más chances hay de superar la norma con lluvia. "
    "Sin ajustar por estación, el intervalo cruza el 1 (no se distingue de «sin efecto"
    "»); al comparar cada estación consigo misma, la lluvia sí aumenta las chances. Es el mismo "
    "resultado de la versión anterior del análisis.")
with estilo.detalle_tecnico("Detalle técnico: OR, intervalos y heterogeneidad"):
    st.dataframe(conf, hide_index=True, width="stretch")
    st.markdown("Prueba de si el efecto de la lluvia cambia según época, zona o sitio "
                "(`heterogeneidad_principal`): ninguna interacción llega a p < 0,05.")
    st.dataframe(lectura.leer("p2/heterogeneidad_principal"), hide_index=True, width="stretch")

with estilo.detalle_tecnico("Criterio de relevancia (decisión, quién decide, qué falta)"):
    st.markdown(lectura.leer_texto("p2/relevancia"))
