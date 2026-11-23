"""Carga de los datos procesados y selección de ventanas temporales (spec-analisis §0)."""
from pathlib import Path

import pandas as pd

from poal.analisis.config import PERIODOS
from poal.rutas import LARGA, MUESTRAS

CATEGORIAS_CENS = ["ninguna", "izq", "der"]
BOOLEANAS = ["zona_sacrificio", "ventana_principal", "es_superficie_0m"]
VENTANAS = ("principal", "entrenamiento_rq3", "post2017", "completa", "superficie")


def cargar_muestras(ruta: Path = MUESTRAS) -> pd.DataFrame:
    m = pd.read_csv(ruta, low_memory=False)
    m["fecha"] = pd.to_datetime(m["fecha"])
    m["anio"] = m["fecha"].dt.year
    for c in BOOLEANAS:
        m[c] = m[c].astype(bool)
    for c in m.columns:
        if c.endswith(("__valor", "__ld")):
            m[c] = m[c].astype(float)
        elif c.endswith("__cens"):
            m[c] = pd.Categorical(m[c], categories=CATEGORIAS_CENS)
        elif c.endswith(("__ldni", "__red", "__recl")):
            m[c] = m[c].astype("boolean")
    return m


def cargar_larga(ruta: Path = LARGA, columnas: list[str] | None = None) -> pd.DataFrame:
    return pd.read_csv(ruta, usecols=columnas, low_memory=False)


def variables_en(muestras: pd.DataFrame) -> list[str]:
    """Variables con las tres columnas v__valor, v__ld y v__cens, en orden alfabético."""
    cols = set(muestras.columns)
    base = {c[: -len("__valor")] for c in cols if c.endswith("__valor")}
    return sorted(v for v in base if f"{v}__ld" in cols and f"{v}__cens" in cols)


def filtrar_ventana(muestras: pd.DataFrame, ventana: str) -> pd.DataFrame:
    anio = muestras["fecha"].dt.year
    if ventana == "principal":
        mask = muestras["ventana_principal"].astype(bool)
    elif ventana == "entrenamiento_rq3":
        mask = (muestras["laboratorio_norm"] == "SGS") & anio.between(2006, 2017)
    elif ventana == "post2017":
        mask = anio >= 2019
    elif ventana == "completa":
        mask = pd.Series(True, index=muestras.index)
    elif ventana == "superficie":
        mask = muestras["ventana_principal"].astype(bool) & muestras["es_superficie_0m"].astype(bool)
    else:
        raise ValueError(f"Ventana desconocida: {ventana!r}; opciones: {VENTANAS}")
    return muestras[mask]


def asignar_periodo(anio: pd.Series) -> pd.Series:
    """Etiqueta de período según config.PERIODOS; None para años fuera de todo período."""
    def etiqueta(a):
        for nombre, (ini, fin) in PERIODOS.items():
            if ini <= a <= fin:
                return nombre
        return None
    return pd.Series([etiqueta(a) for a in anio], index=anio.index, dtype=object)
