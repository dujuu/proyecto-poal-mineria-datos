"""Presentación: el problema, las dos preguntas, a quién sirve cada una y de dónde salen los
números."""
from datetime import datetime

import pandas as pd
import streamlit as st

import estilo
import lectura
from estilo import entero, num, porcentaje

estilo.configurar("Inicio")
st.title("Contaminación fecal en las bahías de Chile y calidad del dato abierto del POAL")
st.caption("Proyecto final de Minería de datos (UTA) con datos del POAL de DIRECTEMAR, "
           "publicados como dato abierto por el MMA.")
estilo.requerir("meta", "robustez", "robustez_detalle", "rq1/prioridad",
                "rq1/descomposicion", "rq1/contraste", "rq2/resumen")

meta = lectura.leer_json("meta")
base = lectura.leer_json("robustez_detalle")["base"]
prioridad = lectura.leer("rq1/prioridad")
descomposicion = lectura.leer("rq1/descomposicion").set_index("modelo")
robustez = lectura.leer("robustez")
contraste = lectura.leer_json("rq1/contraste")
resumen = lectura.leer("rq2/resumen")

st.header("El problema")
st.markdown(
    "El POAL midió coliformes fecales en el agua de mar de las bahías del país durante 25 "
    "años y dejó de hacerlo en 2019. Con lo que quedó hay dos preguntas distintas, y cada "
    "una la usa una autoridad distinta: **qué tipo de problema fecal tiene cada bahía** "
    "(crónico, que se resuelve con obras, o ligado a la lluvia, que se resuelve con avisos) y "
    "**cuánto de lo que dice el dato abierto es confiable**.")
if meta["rapido"]:
    st.info("Esta es una **corrida rápida**: los resultados vienen de datos reducidos y sirven "
            "para probar la app, no para sacar conclusiones.")

izquierda, derecha = st.columns(2)

with izquierda, st.container(border=True):
    st.subheader("RQ1. ¿Dónde es crónica la contaminación fecal y cuánto agrega la lluvia?")
    st.markdown(
        "¿En qué estaciones la contaminación fecal persiste en tiempo seco, y cuánto sube el "
        "riesgo cuando llueve?\n\n"
        "**A quién le sirve**\n"
        "- **SISS y sanitarias:** dónde fiscalizar descargas y revisar el colector o el "
        "emisario, sin esperar lluvia.\n"
        "- **Seremi de Salud:** si hay base para un aviso de no bañarse después de llover.\n"
        "- **DIRECTEMAR:** en qué estaciones volver a medir coliformes en el POAL.")
    intervencion = prioridad["intervencion"]
    columnas = st.columns(4)
    columnas[0].metric("Estaciones crónicas", entero(len(prioridad)))
    columnas[1].metric("Para fiscalizar", entero(intervencion.str.startswith("Fiscalizar").sum()))
    columnas[2].metric("En el límite", entero(intervencion.str.startswith("Límite").sum()),
                       help="Crónicas con el límite inferior del IC a menos de 0,01 del umbral: "
                            "confirmar con nuevas mediciones antes de fiscalizar.")
    columnas[3].metric("Para volver a medir",
                       entero(intervencion.str.startswith("Volver a medir").sum()))
    por_estacion = descomposicion.loc["+estacion"]
    st.markdown(
        f"Dentro de cada estación, la lluvia multiplica por **{num(por_estacion['or'])}** la "
        f"odds de superar la norma (IC {num(por_estacion['ic_lo'])}–{num(por_estacion['ic_hi'])}), "
        f"pero {estilo.significancia_lluvia(robustez)}. "
        f"{estilo.composicion_lluvia(descomposicion)} Un aviso general por lluvia queda **sin "
        "utilidad demostrada**, y el modelo mixto no mejora al conteo (Jaccard "
        f"{num(contraste['jaccard'])}).")

with derecha, st.container(border=True):
    st.subheader("RQ2. ¿Qué del dato abierto cambia según el tratamiento del < LD?")
    st.markdown(
        "¿Qué tendencias, correlaciones y rankings del archivo oficial cambian según el "
        "tratamiento de los valores «< LD»?\n\n"
        "**A quién le sirve**\n"
        "- **MMA:** cómo publica `valor_criterio` y qué marca agregar al archivo.\n"
        "- **DIRECTEMAR:** si exige un límite de detección y un método fijos por variable.\n"
        "- **Usuarios del dato abierto** (Seremi, consultoras, investigadores): qué "
        "tendencias y correlaciones pueden afirmar.")
    tendencias = resumen[resumen["analisis"] == "tendencias"].set_index("escenario")
    if "oficial" in tendencias.index:
        cambia = porcentaje(tendencias.loc["oficial", "pct_cambia"])
        st.metric("Tendencias que cambian con el valor oficial", cambia)
        con_ld2 = (f" ({porcentaje(tendencias.loc['ld2', 'pct_cambia'])} con LD/2)"
                   if "ld2" in tendencias.index else "")
        st.markdown(
            f"Con el `valor_criterio` del archivo oficial, {cambia} de las "
            f"{entero(tendencias.loc['oficial', 'n_conclusiones'])} conclusiones de tendencia "
            f"difieren de las de la referencia, la re-censura al p95 de los LD{con_ld2}. El "
            "detalle por tratamiento y los ejemplos están en la página de RQ2.")

st.header("Cómo recorrer la app")
st.markdown(
    "El menú lateral lleva a cada sección: datos y calidad (qué hay y qué limita el "
    "análisis), RQ1 (dónde es crónica), RQ2 (qué cambia según el tratamiento del < LD) y "
    "conclusiones. Cada gráfico trae debajo una frase con qué significa y para qué sirve. "
    "La app solo muestra resultados ya calculados: no recalcula nada.")

st.header("De dónde salen estos números")
fecha = datetime.fromisoformat(meta["fecha"]).strftime("%Y-%m-%d %H:%M UTC")
columnas = st.columns(4)
columnas[0].metric("Semilla", str(meta["semilla"]))
columnas[1].metric("Generado", fecha)
columnas[2].metric("Duración", f"{num(meta['duracion_s'], 0)} s")
columnas[3].metric("Corrida", "Rápida (prueba)" if meta["rapido"] else "Completa")
st.caption(f"Muestra de RQ1: {entero(base['n_fechas'])} fechas-estación con fecha exacta y "
           f"{entero(base['n_exc'])} excedencias del umbral de 1.000 NMP/100 ml.")
with st.expander("Versiones y archivos de entrada"):
    versiones = pd.DataFrame({"Paquete": list(meta["versiones"]),
                              "Versión": [str(v) for v in meta["versiones"].values()]})
    st.dataframe(versiones, hide_index=True, width="content")
    entradas = pd.DataFrame({"Archivo": list(meta["entradas"]),
                             "SHA-256 (primeros 12)": [h[:12] for h in meta["entradas"].values()]})
    st.dataframe(entradas, hide_index=True, width="content")
