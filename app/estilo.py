"""Paleta, formatos en español y piezas de interfaz compartidas por las páginas de la app."""
import re

import pandas as pd
import streamlit as st

import lectura

PRIMARIO = "#1F3F73"
ACENTO = "#D55E00"
NEUTRO = "#8A8F98"
TEXTO = "#1a1a1a"
CELESTE = "#DCE6F4"
NARANJA = "#F7D9C4"
ESCALA_SECUENCIAL = ["#A9BFDD", "#5B7FB5", PRIMARIO]
SERIE = ["#1F3F73", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#7F7F7F"]

ORDEN_MACROZONAS = ["norte", "norte_chico", "centro", "centro_sur", "sur", "austral",
                    "insular", "antartica"]
NOMBRES_MACROZONAS = {"norte_chico": "Norte chico", "centro_sur": "Centro sur",
                      "antartica": "Antártica"}
_ITEM_RELEVANCIA = re.compile(r"^\d+\.\s+\*\*(.+?)\*\*(.*)$")


def _a_espanol(texto: str) -> str:
    return texto.replace(",", "\0").replace(".", ",").replace("\0", ".")


def num(valor: float, decimales: int = 2) -> str:
    """1.234,56: coma decimal y punto de miles; "—" si no hay valor."""
    return "—" if pd.isna(valor) else _a_espanol(f"{valor:,.{decimales}f}")


def entero(valor: float) -> str:
    return num(valor, 0)


def porcentaje(valor: float, decimales: int = 1) -> str:
    """`valor` ya está en porcentaje (0 a 100): 5,4 %."""
    return "—" if pd.isna(valor) else f"{num(valor, decimales)} %"


def intervalo(inferior: float, superior: float, decimales: int = 1) -> str:
    """16,7 – 47,9 % para un intervalo en porcentaje."""
    if pd.isna(inferior) or pd.isna(superior):
        return "—"
    return f"{num(inferior, decimales)} – {num(superior, decimales)} %"


def valor_p(p: float) -> str:
    return "—" if pd.isna(p) else "< 0,001" if p < 0.001 else num(p, 3)


def macrozona(codigo: str) -> str:
    return NOMBRES_MACROZONAS.get(codigo, codigo.replace("_", " ").capitalize())


def ordenar_macrozonas(codigos) -> list[str]:
    rango = {m: i for i, m in enumerate(ORDEN_MACROZONAS)}
    return sorted(set(codigos), key=lambda m: (rango.get(m, len(rango)), m))


def secciones_relevancia(texto: str) -> list[tuple[str, str]]:
    """(título, cuerpo) de cada punto numerado de un `relevancia.md`."""
    secciones: list[tuple[str, list[str]]] = []
    for linea in texto.splitlines():
        punto = _ITEM_RELEVANCIA.match(linea)
        if punto:
            secciones.append((punto.group(1).rstrip(". "), [punto.group(2).strip()]))
        elif secciones:
            secciones[-1][1].append(linea)
    return [(titulo, "\n".join(cuerpo).strip()) for titulo, cuerpo in secciones]


def configurar(titulo: str) -> None:
    st.set_page_config(page_title=f"{titulo} · POAL", layout="wide")


def requerir(*nombres: str) -> None:
    """Detiene la página con el aviso de cómo generar los resultados si falta alguno."""
    faltan = [n for n in nombres if not lectura.hay(n)]
    if faltan:
        st.error(f"Faltan resultados en `{lectura.carpeta()}`: {', '.join(faltan)}. "
                 f"Genéralos con `{lectura.COMANDO}`.")
        st.stop()


def significado(texto: str) -> None:
    st.markdown(f"> **Qué significa y para qué sirve.** {texto}")


def mostrar(figura, altura: int = 420) -> None:
    figura.update_layout(height=altura, margin=dict(l=10, r=10, t=40, b=10), separators=",.",
                         font=dict(color=TEXTO),
                         legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    st.plotly_chart(figura, width="stretch", config={"displaylogo": False, "scrollZoom": False})


def criterio_de_relevancia(nombre: str) -> None:
    """Los cinco puntos del `relevancia.md` de una RQ, uno por desplegable."""
    if not lectura.hay(nombre):
        return
    st.subheader("Criterio de relevancia")
    st.caption(f"Texto de `{nombre}.md`: qué decisión habilita el resultado, quién la toma y "
               "qué falta para afirmarlo.")
    for titulo, cuerpo in secciones_relevancia(lectura.leer_texto(nombre)):
        with st.expander(titulo):
            st.markdown(cuerpo)
