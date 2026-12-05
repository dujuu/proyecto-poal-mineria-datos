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
estilo.requerir("meta", "p1/hallazgo", "p2/hallazgo", "p3/hallazgo")

st.header("El problema")
st.markdown(
    "Durante años el POAL tomó muestras de agua en las bahías y puertos del país: coliformes "
    "fecales (la señal de contaminación por aguas servidas), metales y nutrientes. **Dejó de "
    "medir coliformes en 2019.** Con lo que quedó nos preguntamos tres cosas útiles para quien "
    "decide dónde medir, qué avisar y si el mar mejora.")

st.header("Las tres preguntas")
c1, c2, c3 = st.columns(3)
with c1, st.container(border=True):
    st.subheader("1. ¿Dónde cuidarse?")
    st.markdown("¿Se puede saber de antemano en qué puntos de la costa conviene volver a medir "
                "porque ahí el mar suele pasar la norma de baño?")
    st.page_link("pages/2_P1_Donde_cuidarse.py", label="Ver la respuesta")
with c2, st.container(border=True):
    st.subheader("2. ¿Empeora cuando llueve?")
    st.markdown("¿Después de una lluvia fuerte sube el riesgo de contaminación fecal? ¿Sirve un "
                "aviso de «no bañarse después de llover»?")
    st.page_link("pages/3_P2_Lluvia.py", label="Ver la respuesta")
with c3, st.container(border=True):
    st.subheader("3. ¿Mejoró el mar?")
    st.markdown("Entre 2002 y 2017, ¿bajó de verdad la contaminación por metales y nutrientes, "
                "o solo cambió la forma de medir?")
    st.page_link("pages/4_P3_Mejoro.py", label="Ver la respuesta")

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
    "- **Pregunta 3:** a **MMA y DIRECTEMAR**, que operan el POAL: antes de declarar que el mar "
    "mejora hay que arreglar cómo se mide.")
st.info("Los datos no permiten saber quién es el responsable de una descarga: muestran "
        "dónde y cuándo se pasa la norma, no por qué.")
st.markdown("Navega con el menú de la izquierda. Cada página parte con lo que encontramos, "
            "en palabras simples; el detalle técnico está en los desplegables.")
meta = lectura.leer_json("meta")
st.caption(f"Resultados generados el {meta['fecha'][:10]} con semilla {meta['semilla']} "
           "(dos corridas dan lo mismo).")
