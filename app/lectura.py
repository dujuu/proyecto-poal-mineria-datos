"""Lectura de `resultados/v4/` para la app. La app no calcula: solo lee lo que dejó
`uv run python -m poal.analisis.v4`.

La carpeta es `resultados/v4/` del repo; el test la cambia con `POAL_RESULTADOS`."""
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

CARPETA_POR_DEFECTO = Path(__file__).resolve().parents[1] / "resultados" / "v4"
COMANDO = "uv run python -m poal.analisis.v4"
EXTENSIONES = (".parquet", ".json", ".md")
_ARCH = r"`[\w./*-]+\.(?:parquet|md|csv|json)`"


def _sin_nombres_de_archivo(texto: str) -> str:
    """El usuario no necesita ver nombres de archivos internos: se quitan de los textos."""
    import re
    texto = re.sub(rf"(?m)^Fuentes?:[^\n]*{_ARCH}[^\n]*$|^Fuente: \(mismo directorio\)\.?$", "", texto)
    texto = re.sub(rf"\s*\({_ARCH}\)", "", texto)                      # (`x.md`)
    texto = re.sub(rf"\((?:{_ARCH}(?:, | y )?)+;\s*", "(", texto)       # (`x.parquet`; ...
    texto = re.sub(rf"\((?:{_ARCH}(?:, | y )?)+ ?\(", "(", texto)
    texto = re.sub(rf",\s*{_ARCH}\)", ")", texto)                      # , `x.parquet`)
    texto = re.sub(rf"\s+(?:en|de|y)\s+{_ARCH}", "", texto)
    texto = re.sub(rf"{_ARCH}\s*", "", texto)
    texto = re.sub(r"Todas las cifras salen de los hallazgos[^\n]*\n?", "", texto)
    return re.sub(r"[ \t]+([.,;)])", r"\1", re.sub(r"\(\s*\)", "", texto))


def carpeta() -> Path:
    return Path(os.environ.get("POAL_RESULTADOS") or CARPETA_POR_DEFECTO)


def _ruta(nombre: str, extension: str) -> Path:
    return carpeta() / f"{nombre}{extension}"


def hay(nombre: str) -> bool:
    """True si `nombre` (por ejemplo "rq1/conteo") existe como parquet, json o md."""
    return any(_ruta(nombre, e).exists() for e in EXTENSIONES)


def _abrir(nombre: str, extension: str) -> Path:
    ruta = _ruta(nombre, extension)
    if not ruta.exists():
        raise FileNotFoundError(f"Falta {ruta}. Genera los resultados con `{COMANDO}`.")
    return ruta


@st.cache_data(show_spinner=False)
def _leer_parquet(ruta: str, modificado_ns: int) -> pd.DataFrame:
    return pd.read_parquet(ruta)


def leer(nombre: str) -> pd.DataFrame:
    """Tabla `<carpeta>/<nombre>.parquet`; se vuelve a leer si el archivo cambia."""
    ruta = _abrir(nombre, ".parquet")
    return _leer_parquet(str(ruta), ruta.stat().st_mtime_ns)


def leer_json(nombre: str) -> dict:
    return json.loads(_abrir(nombre, ".json").read_text(encoding="utf-8"))


def leer_texto(nombre: str) -> str:
    return _sin_nombres_de_archivo(_abrir(nombre, ".md").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def _leer_larga() -> pd.DataFrame:
    from poal.analisis.v3.excedencias import cargar_larga_v3
    return cargar_larga_v3()


def larga() -> pd.DataFrame:
    """Vista larga procesada (`data/processed/`), solo para describir (filtros del EDA)."""
    return _leer_larga()


@st.cache_data(show_spinner=False)
def registro() -> pd.DataFrame:
    """Registro del pipeline: qué corrigió cada etapa del preprocesamiento."""
    from poal import rutas
    return pd.read_csv(rutas.PROCESADOS / "registro_preprocesamiento.csv")


@st.cache_data(show_spinner=False)
def excedencias() -> pd.DataFrame:
    """Muestras de agua de mar (estación-fecha) con su clase `exc` (sobre la norma de baño),
    1993-2017: la misma tabla que da la vista P1 (4.112 filas, 3,7 % sobre la norma)."""
    from poal.analisis.v3.excedencias import tabla_excedencias
    t = tabla_excedencias(_leer_larga())
    return t[t["anio"].between(1993, 2017)].reset_index(drop=True)


@st.cache_data(show_spinner=False)
def muestras() -> pd.DataFrame:
    """Vista ancha de agua de mar (una fila por estación y fecha, una columna por variable)."""
    from poal import rutas
    m = pd.read_csv(rutas.MUESTRAS, low_memory=False)
    m["anio"] = pd.to_datetime(m["fecha"]).dt.year
    return m


@st.cache_data(show_spinner=False)
def unidades() -> dict:
    """Unidad de cada variable en agua (catálogo de parámetros)."""
    from poal import rutas
    p = pd.read_csv(rutas.CATALOGOS / "parametros.csv")
    p = p.dropna(subset=["variable", "unidad_canonica"]).drop_duplicates("variable")
    return dict(zip(p["variable"], p["unidad_canonica"]))


def hay_datos_procesados() -> bool:
    from poal import rutas
    return rutas.LARGA.exists() and (rutas.PROCESADOS / "registro_preprocesamiento.csv").exists()
