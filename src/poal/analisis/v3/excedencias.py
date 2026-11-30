"""Tabla de excedencias de coliformes fecales por fecha-estación (spec-analisis-v3 §1)."""
from pathlib import Path

import numpy as np
import pandas as pd

from poal.analisis.datos import cargar_larga
from poal.rutas import LARGA

UMBRAL_CF = 1000
CAPAS = ("max", "superficie")
VARIABLE = "coliformes_fecales"
MATRIZ = "Agua de Mar"
CLAVE = ["id_estacion", "fecha"]
CONTEXTO = ["cuerpo_agua", "anio", "mes", "laboratorio_norm", "macrozona", "tipo_sitio",
            "latitud", "longitud"]
COLUMNAS_LARGA_V3 = [
    "id_estacion", "cuerpo_agua", "fecha", "anio", "mes", "laboratorio_norm", "macrozona",
    "tipo_sitio", "latitud", "longitud", "matriz", "profundidad_m", "variable", "valor", "ld",
    "censura", "excluida", "fecha_aproximada", "ids_fusionados",
]


def cargar_larga_v3(ruta: Path = LARGA) -> pd.DataFrame:
    larga = cargar_larga(ruta, columnas=COLUMNAS_LARGA_V3)[COLUMNAS_LARGA_V3]
    larga["fecha"] = pd.to_datetime(larga["fecha"])
    return larga


def _clasificar(cf: pd.DataFrame, umbral: float) -> tuple[pd.Series, pd.Series]:
    """(positiva, negativa) por medición; ninguna de las dos significa indeterminada.

    exacta: valor > umbral. der: la cota inferior `valor` ya alcanza el umbral. izq: la cota
    superior `ld` no pasa del umbral. der bajo el umbral e izq sobre él no permiten decidir.
    """
    exacta, der, izq = (cf["censura"] == c for c in ("ninguna", "der", "izq"))
    positiva = (exacta & (cf["valor"] > umbral)) | (der & (cf["valor"] >= umbral))
    negativa = (exacta & (cf["valor"] <= umbral)) | (izq & (cf["ld"] <= umbral))
    return positiva, negativa


def tabla_excedencias(larga: pd.DataFrame, umbral: float = UMBRAL_CF, capa: str = "max",
                      solo_fecha_exacta: bool = True,
                      excluir_conflictos: bool = False) -> pd.DataFrame:
    """Una fila por (id_estacion, fecha) de agua de mar con coliformes y sin `excluida`.

    `exc` es True si alguna profundidad de la capa supera el umbral. Si ninguna lo supera
    pero alguna es indeterminada (izq con ld > umbral, der bajo el umbral), la fecha no
    aparece. `capa="superficie"` usa solo profundidad_m == 0. `log_cf` es el log10 del
    máximo entre profundidades (con ld para las izq) y `n_profundidades` cuenta las
    profundidades medidas en la capa. `excluir_conflictos` quita las filas con
    `ids_fusionados` no vacío (NaN y "" son "sin conflicto").
    """
    if capa not in CAPAS:
        raise ValueError(f"Capa desconocida: {capa!r}; opciones: {CAPAS}")
    seleccion = ((larga["variable"] == VARIABLE) & (larga["matriz"] == MATRIZ)
                 & ~larga["excluida"].astype(bool))
    if capa == "superficie":
        seleccion &= larga["profundidad_m"] == 0
    if solo_fecha_exacta:
        seleccion &= ~larga["fecha_aproximada"].astype(bool)
    if excluir_conflictos:
        seleccion &= larga["ids_fusionados"].fillna("").astype(str).str.strip() == ""
    cf = larga.loc[seleccion].copy()
    positiva, negativa = _clasificar(cf, umbral)
    cf["_pos"], cf["_ind"] = positiva, ~(positiva | negativa)
    cf["_cota"] = cf["valor"].where(cf["censura"] != "izq", cf["ld"])
    cf["_prof"] = cf["profundidad_m"].fillna(-1.0)

    por_fecha = cf.groupby(CLAVE, sort=True)
    tabla = por_fecha[CONTEXTO].first()
    exc = por_fecha["_pos"].any()
    tabla["exc"] = exc.astype("boolean")
    tabla["log_cf"] = np.log10(por_fecha["_cota"].max())
    tabla["n_profundidades"] = por_fecha["_prof"].nunique()
    tabla = tabla[exc | (por_fecha["_ind"].sum() == 0)].reset_index()
    return tabla[["id_estacion", "cuerpo_agua", "fecha", "anio", "mes", "laboratorio_norm",
                  "macrozona", "tipo_sitio", "latitud", "longitud", "exc", "log_cf",
                  "n_profundidades"]]
