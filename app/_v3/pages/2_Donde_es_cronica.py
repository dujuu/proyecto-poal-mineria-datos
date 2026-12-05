"""RQ1: dónde la contaminación fecal es crónica y cuánto agrega la lluvia."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import estilo
import lectura
from estilo import entero, intervalo, num, porcentaje, valor_p

MODELOS = {"crudo": "Crudo", "+laboratorio": "+ laboratorio",
           "crudo_misma_muestra": "Crudo en las {n} estaciones con y sin excedencia",
           "+estacion": "+ estación",
           "+laboratorio+estacion": "+ laboratorio + estación",
           "mantel_haenszel": "Mantel-Haenszel por estación"}
VARIANTES = {"base": "Base", "radio_10km": "Pluviómetro a 10 km (base: 30 km)",
             "lluvia_5mm": "Lluvia de 5 mm (base: 1 mm)",
             "umbral_500": "Umbral de excedencia 500 (base: 1.000)",
             "umbral_2000": "Umbral de excedencia 2.000", "solo_sgs": "Solo laboratorio SGS",
             "superficie": "Solo superficie (base: máximo entre profundidades)",
             "sin_conflictos": "Sin conflictos de duplicados"}
CONCLUSIONES = {"or_lluvia_crudo": "OR crudo significativo",
                "or_lluvia_mantel_haenszel": "OR de Mantel-Haenszel significativo",
                "n_cronicas_conteo": "N.º de crónicas por conteo",
                "top5_cronicas": "Primeras 5 crónicas",
                "jaccard_conteo_modelo": "Jaccard conteo-modelo ≥ 0,5"}
ES_BOOLEANA = ("or_lluvia_crudo", "or_lluvia_mantel_haenszel", "jaccard_conteo_modelo")

estilo.configurar("Dónde es crónica (RQ1)")
st.title("RQ1. ¿Dónde es crónica la contaminación fecal y cuánto agrega la lluvia?")
estilo.requerir("rq1/conteo", "rq1/prioridad", "rq1/global", "rq1/dosis", "rq1/ventanas",
                "rq1/descomposicion", "rq1/contraste", "rq1/atributos", "robustez",
                "robustez_detalle")

conteo = lectura.leer("rq1/conteo")
prioridad = lectura.leer("rq1/prioridad")
global_ = lectura.leer("rq1/global").set_index("grupo")
dosis = lectura.leer("rq1/dosis")
ventanas = lectura.leer("rq1/ventanas")
descomposicion = lectura.leer("rq1/descomposicion")
contraste = lectura.leer_json("rq1/contraste")
multiplicidad = lectura.leer_json("rq1/atributos")["prioridad"]["multiplicidad"]
robustez = lectura.leer("robustez")
detalle = lectura.leer_json("robustez_detalle")


def _resumen() -> None:
    por_estacion = descomposicion.set_index("modelo").loc["+estacion"]
    intervencion = prioridad["intervencion"]
    fiscalizar = int(intervencion.str.startswith("Fiscalizar").sum())
    limite = int(intervencion.str.startswith("Límite").sum())
    volver = int(intervencion.str.startswith("Volver a medir").sum())
    con_lluvia = global_.loc["lluvia"]
    st.markdown(
        f"- **{len(prioridad)} estaciones crónicas** por conteo con IC de Wilson: "
        f"{fiscalizar} con excedencias recientes (**fiscalizar**), {limite} en el límite "
        "(**confirmar con nuevas mediciones antes de fiscalizar**) y "
        f"{volver} sin excedencias recientes (**volver a medir antes de fiscalizar**).\n"
        f"- **La lluvia multiplica por {num(por_estacion['or'])} la odds de excedencia dentro de "
        f"cada estación** (IC {num(por_estacion['ic_lo'])}–{num(por_estacion['ic_hi'])}), pero "
        f"{estilo.significancia_lluvia(robustez)}. "
        f"{estilo.composicion_lluvia(descomposicion)}\n"
        "- **Un aviso general por lluvia queda sin utilidad demostrada.** Con lluvia la tasa de "
        f"excedencia pasa de {porcentaje(100 * global_.loc['seco', 'tasa'])} a "
        f"{porcentaje(100 * con_lluvia['tasa'])}: {porcentaje(100 * (1 - con_lluvia['tasa']))} de "
        "las fechas con lluvia siguen bajo la norma.\n"
        f"- **El modelo mixto no aporta sobre el conteo** (Jaccard {num(contraste['jaccard'])}).")


def _tabla_prioridad(p: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "Estación": p["id_estacion"], "Bahía": p["cuerpo_agua"],
        "En seco (k/n)": (p["k_seco"].astype(str) + "/" + p["n_seco"].astype(str) + " ("
                          + (100 * p["tasa_seco"]).map(porcentaje) + ")"),
        "IC 95 % de Wilson": [intervalo(100 * lo, 100 * hi)
                              for lo, hi in zip(p["ic_lo"], p["ic_hi"])],
        "Recientes (k/n)": p["k_recientes"].astype(str) + "/" + p["n_recientes"].astype(str),
        "Último año con exc.": p["ultimo_anio"].map(lambda a: "—" if pd.isna(a) else str(int(a))),
        "Intervención": p["intervencion"], "Responsable": p["responsable"]}).set_index("Estación")


def _color_intervencion(valor: str) -> str:
    fondo = (estilo.NARANJA if valor.startswith("Fiscalizar") else
             estilo.AMARILLO if valor.startswith("Límite") else estilo.CELESTE)
    return f"background-color: {fondo}; color: {estilo.TEXTO}"


def _nota_multiplicidad() -> str:
    limite = prioridad[prioridad["intervencion"].str.startswith("Límite")]
    casos = _enumerar([f"{f['id_estacion']} ({f['k_seco']}/{f['n_seco']} en seco, "
                       f"p = {valor_p(f['p_tasa_base'])} frente a la tasa base)"
                       for _, f in limite.iterrows()])
    nota = (f"La regla se aplica a {entero(multiplicidad['n_evaluables'])} estaciones con al "
            "menos 10 fechas en seco: si todas tuvieran la tasa base en seco "
            f"({porcentaje(100 * multiplicidad['tasa_base'])}), se esperarían "
            f"{num(multiplicidad['cronicas_falsas_esperadas'], 1)} crónicas por azar.")
    if not casos:
        return nota
    return (f"{nota} Por eso una crónica cuyo límite inferior queda a menos de "
            f"{num(multiplicidad['margen_limite'])} del umbral pasa a **confirmar con nuevas "
            f"mediciones antes de fiscalizar**: {casos}.")


def _enumerar(items: list[str]) -> str:
    return "" if not items else items[0] if len(items) == 1 else (
        f"{', '.join(items[:-1])} y {items[-1]}")


def _ajuste_mapa(lat: pd.Series, lon: pd.Series) -> tuple[dict, float]:
    dlat = max(1.15 * (lat.max() - lat.min()), 0.05)
    dlon = max(1.15 * (lon.max() - lon.min()), 0.05)
    centro = {"lat": float((lat.max() + lat.min()) / 2), "lon": float((lon.max() + lon.min()) / 2)}
    z_lon = np.log2(900 * 360 / (512 * dlon))
    z_lat = np.log2(520 * 360 * np.cos(np.radians(centro["lat"])) / (512 * dlat))
    return centro, float(np.clip(min(z_lon, z_lat) - 0.6, 2.0, 11.0))


def _texto_estacion(c: pd.DataFrame) -> pd.Series:
    return ("<b>" + c["id_estacion"] + "</b> · " + c["cuerpo_agua"] + "<br>En seco: "
            + c["k_seco"].astype(str) + " de " + c["n_seco"].astype(str) + " fechas ("
            + (100 * c["tasa_seco"]).map(porcentaje) + ")<br>IC 95 % de Wilson: "
            + pd.Series([intervalo(100 * lo, 100 * hi) for lo, hi in zip(c["ic_lo"], c["ic_hi"])],
                        index=c.index))


def _mapa(c: pd.DataFrame) -> go.Figure:
    centro, zoom = _ajuste_mapa(c["latitud"], c["longitud"])
    con = c[c["tasa_seco"].notna()].assign(texto=lambda d: _texto_estacion(d))
    fig = go.Figure()
    cronicas = c[c["cronica"]].assign(texto=lambda d: _texto_estacion(d))
    fig.add_trace(go.Scattermap(
        lat=cronicas["latitud"], lon=cronicas["longitud"], mode="markers",
        marker=dict(size=26, color=estilo.ACENTO, opacity=0.9), name="Estación crónica",
        hovertext=cronicas["texto"], hoverinfo="text"))
    sin = c[c["tasa_seco"].isna()]
    if not sin.empty:
        fig.add_trace(go.Scattermap(
            lat=sin["latitud"], lon=sin["longitud"], mode="markers",
            marker=dict(size=6, color=estilo.NEUTRO, opacity=0.7),
            name="Sin fechas en seco", hovertext=sin["id_estacion"] + " · " + sin["cuerpo_agua"],
            hoverinfo="text"))
    if not con.empty:
        base = px.scatter_map(con, lat="latitud", lon="longitud", color="tasa_seco",
                              size="n_seco", size_max=14, range_color=(0, 1),
                              color_continuous_scale=estilo.ESCALA_SECUENCIAL,
                              custom_data=["texto"], labels={"tasa_seco": "Tasa en seco"})
        base.update_traces(hovertemplate="%{customdata[0]}<extra></extra>", showlegend=False)
        for traza in base.data:
            fig.add_trace(traza)
        fig.update_layout(coloraxis=base.layout.coloraxis)
    fig.update_layout(map=dict(style="carto-positron", center=centro, zoom=zoom),
                      coloraxis_colorbar=dict(title="Tasa en seco", tickformat=".0%",
                                              orientation="h", x=0, xanchor="left", y=-0.02,
                                              yanchor="top", len=0.3, thickness=12))
    return fig


def _marca(valor: float) -> str:
    return num(valor, 2 if (2 * valor) % 1 else 1 if valor % 1 else 0)


def _forest(d: pd.DataFrame) -> go.Figure:
    d = d.assign(etiqueta=[MODELOS.get(m, m).format(n=entero(n))
                           for m, n in zip(d["modelo"], d["n_estaciones"])])
    d = d.assign(fila=d["etiqueta"] + "  ·  OR " + d["or"].map(num) + " ("
                 + d["ic_lo"].map(num) + "–" + d["ic_hi"].map(num) + ")")
    dentro = d["modelo"].str.contains("estacion") | (d["modelo"] == "mantel_haenszel")
    fig = go.Figure()
    for grupo, nombre, color in ((~dentro, "Mezcla estaciones", estilo.NEUTRO),
                                 (dentro, "Compara dentro de cada estación", estilo.PRIMARIO)):
        g = d[grupo]
        fig.add_trace(go.Scatter(
            x=g["or"], y=g["fila"], mode="markers", name=nombre,
            marker=dict(size=11, color=color),
            error_x=dict(type="data", symmetric=False, array=g["ic_hi"] - g["or"],
                         arrayminus=g["or"] - g["ic_lo"], color=color, thickness=2),
            customdata=g[["p", "n", "n_estaciones"]],
            hovertemplate="%{y}<br>p = %{customdata[0]:.3f}<br>%{customdata[1]:,} fechas, "
                          "%{customdata[2]} estaciones<extra></extra>"))
    candidatos = np.array([0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8])
    inferior, superior = d["ic_lo"].min() * 0.85, d["ic_hi"].max() * 1.15
    marcas = candidatos[(candidatos >= inferior) & (candidatos <= superior)]
    fig.add_vline(x=1, line_dash="dash", line_color=estilo.TEXTO)
    fig.update_xaxes(type="log", range=[np.log10(inferior), np.log10(superior)],
                     tickvals=marcas, ticktext=[_marca(m) for m in marcas],
                     title="Odds ratio de la lluvia (escala logarítmica; 1 = sin efecto)")
    fig.update_yaxes(autorange="reversed")
    return fig


def _barras_dosis(d: pd.DataFrame) -> go.Figure:
    nombres = d["categoria"].map(lambda c: {"0": "Sin lluvia (0 mm)", "1-10": "1–10 mm",
                                            ">10": "Más de 10 mm"}.get(c, c))
    fig = go.Figure(go.Bar(
        x=nombres, y=100 * d["tasa"], marker_color=estilo.PRIMARIO,
        error_y=dict(type="data", symmetric=False, array=100 * (d["ic_hi"] - d["tasa"]),
                     arrayminus=100 * (d["tasa"] - d["ic_lo"]), color=estilo.TEXTO),
        text=(100 * d["tasa"]).map(porcentaje), textposition="inside",
        insidetextanchor="start", textfont_color="white",
        customdata=d[["k", "n"]],
        hovertemplate="%{x}: %{customdata[0]} de %{customdata[1]:,} fechas<extra></extra>"))
    fig.update_yaxes(title="% sobre el umbral", rangemode="tozero")
    fig.update_xaxes(title="Lluvia de los 3 días anteriores (pr3)")
    return fig


def _estacion(id_estacion: str) -> str:
    fila = conteo[conteo["id_estacion"] == id_estacion]
    if fila.empty:
        return f"**{id_estacion}**"
    f = fila.iloc[0]
    return f"**{id_estacion}** · {f['cuerpo_agua']}: {f['k_seco']}/{f['n_seco']} en seco"


def _lista(ids: list[str]) -> None:
    if not ids:
        st.markdown("_Ninguna_")
    for i in ids:
        st.markdown(f"- {_estacion(i)}")


def _tabla_robustez(r: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    r = r.assign(texto=r["valor"].map(lambda v: "—" if v == "" else v.replace(",", ", ")))
    es_bool = r["conclusion"].isin(ES_BOOLEANA)
    r.loc[es_bool, "texto"] = r.loc[es_bool, "valor"].map({"True": "Sí", "False": "No"}).fillna("—")
    texto = r.pivot(index="variante", columns="conclusion", values="texto")
    igual = r.pivot(index="variante", columns="conclusion", values="igual_a_base")
    orden = [v for v in VARIANTES if v in texto.index]
    texto = texto.loc[orden, list(CONCLUSIONES)].rename(columns=CONCLUSIONES)
    igual = igual.loc[orden, list(CONCLUSIONES)].rename(columns=CONCLUSIONES)
    texto.index = igual.index = pd.Index([VARIANTES[v] for v in orden], name="Variante")
    return texto, igual


st.header("Lo que muestran los datos")
_resumen()

st.header("1. Estaciones crónicas y qué hacer en cada una")
macrozonas = estilo.ordenar_macrozonas(conteo["macrozona"])
elegidas = st.multiselect("Macrozona (filtra la tabla y el mapa; lo demás es nacional)",
                          macrozonas, default=macrozonas, format_func=estilo.macrozona,
                          key="filtro_macrozona")
prioridad_vista = prioridad[prioridad["macrozona"].isin(elegidas)]
if prioridad_vista.empty:
    st.info("No hay estaciones crónicas en las macrozonas elegidas.")
else:
    tabla = _tabla_prioridad(prioridad_vista)
    st.table(tabla.style.map(_color_intervencion, subset=["Intervención"]))
    recomendaciones = " · ".join(prioridad_vista["recomendacion_poal"].unique())
    st.caption("En seco: excedencias sobre fechas en tiempo seco, con su tasa. Recientes: "
               "excedencias sobre fechas medidas desde 2012, en seco o con lluvia. "
               f"Recomendación para el POAL: {recomendaciones}.")
estilo.significado(
    "Una estación es crónica si tiene al menos 10 fechas en seco y el límite inferior del IC de "
    "Wilson de su tasa en seco supera el 5 %. Se propone **fiscalizar** si hubo excedencias "
    "desde 2012 y **volver a medir antes de fiscalizar** si no, porque el dato es viejo. "
    f"{_nota_multiplicidad()} Sirve a la SISS y a las sanitarias para decidir dónde actuar sobre "
    "la fuente en tiempo seco, sin esperar lluvia, y a DIRECTEMAR para decidir dónde reincorporar "
    "los coliformes al POAL. Las tasas son históricas (1993–2017).")

conteo_vista = conteo[conteo["macrozona"].isin(elegidas)]
if conteo_vista.empty:
    st.info("Elige al menos una macrozona para ver el mapa.")
else:
    estilo.mostrar(_mapa(conteo_vista), altura=560)
    mas = prioridad_vista["macrozona"].value_counts()
    concentracion = (f" {mas.iloc[0]} de las {len(prioridad_vista)} crónicas están en "
                     f"{estilo.macrozona(mas.index[0])}." if not prioridad_vista.empty else "")
    estilo.significado(
        "Cada círculo es una estación: el color es su tasa de excedencia en tiempo seco y el "
        "tamaño, cuántas fechas en seco la sustentan (un círculo chico es poco dato). El anillo "
        f"naranja marca las crónicas.{concentracion} Sirve para ver si el problema se concentra "
        "en una zona y dónde medir primero.")

st.header("2. Cuánto agrega la lluvia")
estilo.mostrar(_forest(descomposicion), altura=340)
con_estacion = descomposicion.set_index("modelo").loc["+estacion"]
estilo.significado(
    "Compara cuánto sube la odds de superar la norma cuando llovió en los 3 días previos "
    f"(pr3 ≥ 1 mm), según qué se controle. {estilo.composicion_lluvia(descomposicion)} El "
    "ajustado por laboratorio también mezcla estaciones y, como el crudo, casi no se distingue "
    "de 1. Parte "
    "del cambio viene de dejar fuera las estaciones sin excedencias y parte de comparar cada "
    "estación consigo misma: las estaciones donde más llueve tienen menos excedencias. Los "
    f"modelos con estación usan {entero(con_estacion['n'])} fechas. Sirve para no leer el efecto "
    "de la lluvia a nivel nacional.")

estilo.mostrar(_barras_dosis(dosis), altura=340)
alta = dosis[dosis["categoria"] == ">10"]
mejor = ventanas[ventanas["mejor"]]
frase_ventana = ("Ninguna ventana de 1, 3 o 7 días da un OR crudo significativo (p entre "
                 f"{valor_p(ventanas['p'].min())} y {valor_p(ventanas['p'].max())}), así que "
                 "los datos no respaldan un «X días» para un aviso." if mejor.empty else
                 f"La ventana de {int(mejor['ventana'].iloc[0])} día(s) es la de mayor asociación "
                 f"(OR {num(mejor['or'].iloc[0])}).")
frase_dosis = "" if alta.empty else (
    f"Con más de 10 mm la tasa sube a {porcentaje(100 * alta['tasa'].iloc[0])} (IC "
    f"{intervalo(100 * alta['ic_lo'].iloc[0], 100 * alta['ic_hi'].iloc[0])}), pero "
    f"{porcentaje(100 * (1 - alta['tasa'].iloc[0]))} de esas fechas siguen bajo la norma. ")
estilo.significado(
    f"{frase_dosis}{frase_ventana} Sirve a la Seremi de Salud para juzgar un aviso: con estos "
    "números un aviso general por lluvia no tiene utilidad demostrada; lo defendible es un aviso "
    "precautorio solo en las estaciones crónicas.")

st.header("3. Conteo frente a modelo")
solo_conteo, solo_modelo = contraste["solo_conteo"], contraste["solo_modelo"]
en_ambos = [i for i in prioridad["id_estacion"] if i not in solo_conteo]
st.metric("Jaccard entre las dos listas", num(contraste["jaccard"]),
          help="Estaciones en común sobre estaciones en cualquiera de las dos listas "
               "(1 = iguales).")
izquierda, centro, derecha = st.columns(3)
with izquierda:
    st.markdown(f"**Solo por conteo ({len(solo_conteo)})**")
    _lista(solo_conteo)
with centro:
    st.markdown(f"**En ambas ({len(en_ambos)})**")
    _lista(en_ambos)
with derecha:
    st.markdown(f"**Solo por el modelo ({len(solo_modelo)})**")
    _lista(solo_modelo)
secos = conteo.set_index("id_estacion").reindex(solo_modelo)["n_seco"].dropna()
poco = (f" Las {len(solo_modelo)} que solo marca el modelo tienen entre {int(secos.min())} y "
        f"{int(secos.max())} fechas en seco; el conteo exige 10." if not secos.empty else "")
estilo.significado(
    "El conteo cuenta excedencias por estación y pone un IC de Wilson. El modelo mixto (logística "
    "bayesiana con intercepto y pendiente de la lluvia por estación) es la alternativa compleja. "
    f"Con un Jaccard de {num(contraste['jaccard'])} coinciden en {len(en_ambos)} de "
    f"{contraste['n_conteo']} estaciones del conteo.{poco} Sirve para decidir si vale la pena el "
    "modelo: aquí no entrega una lista mejor, así que se usa el conteo, que es más simple y "
    "se puede auditar.")

st.header("4. Robustez: qué se mantiene en las 8 variantes")
tabla_texto, tabla_igual = _tabla_robustez(robustez)
colores = tabla_igual.map(lambda i: f"background-color: {estilo.CELESTE if i else estilo.NARANJA};"
                                    f" color: {estilo.TEXTO}")
st.table(tabla_texto.style.apply(lambda _: colores, axis=None))
st.caption("Celeste: igual a la base. Naranja: cambia. En las columnas de OR, «Sí» significa OR "
           "mayor que 1 con p < 0,05; en la de Jaccard, «Sí» significa Jaccard ≥ 0,5.")
otras = robustez[robustez["variante"] != "base"]
mantiene = otras.groupby("conclusion")["igual_a_base"].agg(["sum", "count"])
st.markdown("\n".join(
    f"- **{CONCLUSIONES[c]}:** igual a la base en {int(mantiene.loc[c, 'sum'])} de "
    f"{int(mantiene.loc[c, 'count'])} variantes."
    for c in CONCLUSIONES if c in mantiene.index))
or_mh = pd.Series({v: d["or_mantel_haenszel"] for v, d in detalle.items()})
direccion = ("la dirección del efecto (OR mayor que 1) se mantiene en todas las variantes"
             if or_mh.min() > 1 else "la dirección del efecto cambia en alguna variante")
estilo.significado(
    "Repite el análisis cambiando una decisión a la vez: radio del pluviómetro, umbral de lluvia "
    "o de excedencia, solo SGS, solo superficie y sin conflictos de duplicados. Sirve para saber "
    f"qué conclusión es sólida. El OR de Mantel-Haenszel va de {num(or_mh.min())} a "
    f"{num(or_mh.max())}: {direccion}. Su significancia y la lista exacta de crónicas dependen "
    "de la definición, así que la lista se muestra como candidata, no como cierta.")
with st.expander("Ver los números de cada variante"):
    numeros = pd.DataFrame(detalle).T.rename(columns={
        "n_fechas": "Fechas", "n_exc": "Excedencias", "or_crudo": "OR crudo", "p_crudo": "p crudo",
        "or_mantel_haenszel": "OR Mantel-Haenszel", "p_mantel_haenszel": "p Mantel-Haenszel",
        "jaccard": "Jaccard"})
    numeros.index = [VARIANTES.get(v, v) for v in numeros.index]
    st.dataframe(numeros.astype(float), width="stretch", column_config={
        "Fechas": st.column_config.NumberColumn(format="%d"),
        "Excedencias": st.column_config.NumberColumn(format="%d")})

estilo.criterio_de_relevancia("rq1/relevancia")
