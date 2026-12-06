"""Conclusiones y limitaciones: se leen de `resultados/v4/conclusiones.md`."""
import streamlit as st

import estilo
import lectura

estilo.configurar("Conclusiones")
st.title("Conclusiones y limitaciones")
estilo.requerir("conclusiones")
st.markdown(lectura.leer_texto("conclusiones"))
