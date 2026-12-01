"""Lectura de `resultados/v3/` para la app. La app no calcula: solo lee lo que dejó
`uv run python -m poal.analisis.v3`.

La carpeta es `resultados/v3/` del repo; el test la cambia con `POAL_RESULTADOS`."""
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

CARPETA_POR_DEFECTO = Path(__file__).resolve().parents[1] / "resultados" / "v3"
COMANDO = "uv run python -m poal.analisis.v3"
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
