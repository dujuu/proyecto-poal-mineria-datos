"""Conclusiones del equipo: se leen de `conclusiones.md` en la carpeta de resultados."""
import streamlit as st

import estilo
import lectura

NOMBRE = "conclusiones"
RUTA_EN_EL_REPO = f"resultados/v3/{NOMBRE}.md"

estilo.configurar("Conclusiones")
st.title("Conclusiones")
try:
    st.markdown(lectura.leer_texto(NOMBRE))
except FileNotFoundError:
    st.info(f"Todavía no hay conclusiones. Las escribe el equipo en `{RUTA_EN_EL_REPO}`; "
            "cuando el archivo exista, esta página lo muestra.")
