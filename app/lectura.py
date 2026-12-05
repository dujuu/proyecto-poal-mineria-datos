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
    return _abrir(nombre, ".md").read_text(encoding="utf-8")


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


def hay_datos_procesados() -> bool:
    from poal import rutas
    return rutas.LARGA.exists() and (rutas.PROCESADOS / "registro_preprocesamiento.csv").exists()
