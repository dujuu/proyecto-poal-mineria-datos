"""Inicio: el problema, las tres preguntas en lenguaje simple, las fuentes y a quién sirve cada
respuesta."""
import streamlit as st

import estilo
import lectura

estilo.configurar("Inicio")
st.title("¿Está limpio el mar de Chile? Tres preguntas con datos del POAL")
st.caption("Proyecto de Minería de datos (UTA). Datos del Programa de Observación del Ambiente "
           "Litoral (POAL) de DIRECTEMAR, publicados como dato abierto por el Ministerio del "
           "Medio Ambiente (MMA).")
estilo.requerir("meta", "p1/hallazgo", "p2/hallazgo", "vigilancia/hallazgo", "p3/hallazgo")

st.header("El problema")
st.markdown(
    "Durante años el POAL tomó muestras de agua en las bahías y puertos del país: coliformes "
    "fecales (la señal de contaminación por aguas servidas), metales y nutrientes. **En 2019 "
    "dejó de medir coliformes y casi la mitad de sus puntos.** Con lo que quedó nos preguntamos "
    "tres cosas que cuentan una sola historia: **dónde está el problema, qué lo empeora y por "
    "qué hoy nadie lo está viendo.**")

st.header("Las tres preguntas")
c1, c2, c3 = st.columns(3)
with c1, st.container(border=True):
    st.subheader("1. ¿Dónde volver a medir?")
    st.markdown("¿En qué puntos de la costa conviene volver a medir la contaminación fecal? "
                "¿Basta con mirar dónde ya pasó, o un modelo lo hace mejor?")
    st.page_link("pages/2_P1_Donde_cuidarse.py", label="Ver la respuesta")
with c2, st.container(border=True):
    st.subheader("2. ¿Empeora cuando llueve?")
    st.markdown("¿Después de una lluvia fuerte sube el riesgo de contaminación fecal? ¿Sirve un "
                "aviso de «no bañarse después de llover»?")
    st.page_link("pages/3_P2_Lluvia.py", label="Ver la respuesta")
with c3, st.container(border=True):
    st.subheader("3. ¿Lo que se mide hoy la detecta?")
    st.markdown("Desde 2019 no se miden coliformes. ¿Lo que se sigue midiendo sirve para "
                "detectar la contaminación fecal? ¿Qué puntos quedaron sin vigilar?")
    st.page_link("pages/4_P3_Vigilancia.py", label="Ver la respuesta")
st.markdown("Además, una advertencia sobre los datos: el archivo oficial muestra cientos de "
            "«mejoras» entre 2002 y 2017 que en realidad se explican por cambios en la forma de "
            "medir.")
st.page_link("pages/5_Calidad_Mejoro_el_mar.py", label="Ver la advertencia de calidad de datos")

st.header("Objetivos del análisis")
st.markdown(
    "**Objetivo general.** Usar los datos del POAL para responder tres preguntas que apoyan "
    "decisiones sobre la vigilancia del agua de mar, con técnicas del curso (árbol de decisión, "
    "regresión logística, reglas de asociación y regresión de tendencia) y con una evaluación que "
    "diga, para cada resultado, qué decisión habilita, quién la toma y qué se haría distinto si el "
    "resultado fuera otro.\n\n"
    "**Objetivos específicos.**\n"
    "- Evaluar si un modelo de clasificación prioriza mejor que el historial de cada punto dónde "
    "volver a medir la contaminación fecal (pregunta 1).\n"
    "- Medir cuánto sube el riesgo de pasar la norma de baño después de una lluvia fuerte y dónde, "
    "con reglas de asociación filtradas contra el azar (pregunta 2).\n"
    "- Evaluar si lo que se mide desde 2019 sirve para detectar la contaminación fecal e identificar "
    "los puntos que quedaron sin vigilar (pregunta 3).\n"
    "- Revisar si las «mejoras» del archivo oficial entre 2002 y 2017 resisten el tratamiento del "
    "límite de detección (advertencia de calidad de datos).")

try:
    _anios = lectura.larga()["anio"] if lectura.hay_datos_procesados() else None
    PERIODO = f"{int(_anios.min())} a {int(_anios.max())}"
except Exception:
    PERIODO = "1993 a 2023"

st.header("De dónde salen los datos")
st.markdown(
    f"- **POAL (DIRECTEMAR / MMA):** mediciones de calidad de agua, {PERIODO}. "
    "Los análisis principales usan agua de mar medida por el laboratorio SGS entre 2002 y 2017.\n"
    "- **CR2 (Centro de Ciencia del Clima y la Resiliencia):** lluvia diaria de pluviómetros, "
    "hasta 2018. Se usa en las preguntas 1 y 2.\n"
    "- **Subpesca:** solo como contexto; no se usó en los cálculos.")

st.header("A quién le sirve cada respuesta")
st.markdown(
    "- **Pregunta 1:** a la **Seremi de Salud** (Autoridad Sanitaria, que fiscaliza la norma de "
    "baño, DS 144) y a los municipios: una lista de puntos donde retomar mediciones.\n"
    "- **Pregunta 2:** a la **Seremi de Salud**, para decidir si un aviso general después de "
    "llover tiene respaldo en los datos.\n"
    "- **Pregunta 3:** a **MMA y DIRECTEMAR**, que operan el POAL y deciden qué se mide: "
    "si lo que se mide hoy no detecta la contaminación fecal, hay que volver a medir "
    "coliformes, empezando por los puntos que se eliminaron.")
st.info("Los datos no permiten saber quién es el responsable de una descarga: muestran "
        "dónde y cuándo se pasa la norma, no por qué.")
st.markdown("Navega con el menú de la izquierda. Cada página parte con lo que encontramos, "
            "en palabras simples; el detalle técnico está en los desplegables.")
meta = lectura.leer_json("meta")
st.caption(f"Resultados generados el {meta['fecha'][:10]} con semilla {meta['semilla']} "
           "(dos corridas dan lo mismo).")
