"""Robustez de las conclusiones de RQ1 frente a 8 variantes del análisis (spec-analisis-v3 §1)."""
import warnings

import numpy as np
import pandas as pd

from poal.analisis.v3.cronica_lluvia import modelo_mixto
from poal.analisis.v3.excedencias import UMBRAL_CF, tabla_excedencias
from poal.analisis.v3.lluvia import RADIO_KM, UMBRAL_LLUVIA_MM, asignar_lluvia
from poal.analisis.v3.prioridad import conteo_estaciones, contraste_modelo, descomponer_lluvia

ALFA = 0.05
TOP = 5
JACCARD_MIN = 0.5
CONCLUSIONES = ("or_lluvia_crudo", "or_lluvia_mantel_haenszel", "n_cronicas_conteo",
                "top5_cronicas", "jaccard_conteo_modelo")
COLUMNAS = ["variante", "conclusion", "valor", "igual_a_base"]
COLUMNAS_DETALLE = ["n_fechas", "n_exc", "or_crudo", "p_crudo", "or_mantel_haenszel",
                    "p_mantel_haenszel", "jaccard"]


def _variante(excedencias: dict | None = None, lluvia: dict | None = None,
              umbral_lluvia: float = UMBRAL_LLUVIA_MM, laboratorio: str | None = None) -> dict:
    return {
        "excedencias": {"umbral": UMBRAL_CF, "capa": "max", "solo_fecha_exacta": True,
                        "excluir_conflictos": False, **(excedencias or {})},
        "lluvia": {"radio_km": RADIO_KM, **(lluvia or {})},
        "umbral_lluvia": umbral_lluvia,
        "laboratorio": laboratorio,
    }


VARIANTES: dict[str, dict] = {
    "base": _variante(),
    "radio_10km": _variante(lluvia={"radio_km": 10}),
    "lluvia_5mm": _variante(umbral_lluvia=5.0),
    "umbral_500": _variante(excedencias={"umbral": 500}),
    "umbral_2000": _variante(excedencias={"umbral": 2000}),
    "solo_sgs": _variante(laboratorio="SGS"),
    "superficie": _variante(excedencias={"capa": "superficie"}),
    "sin_conflictos": _variante(excedencias={"excluir_conflictos": True}),
}


def tabla_variante(larga: pd.DataFrame, pr: pd.DataFrame, estaciones: pd.DataFrame,
                   variante: str) -> pd.DataFrame:
    """Tabla de excedencias con la lluvia previa que usa la variante (`pr{w}`, `pluviometro`)."""
    cfg = VARIANTES[variante]
    tabla = tabla_excedencias(larga, **cfg["excedencias"])
    if cfg["laboratorio"] is not None:
        tabla = tabla[tabla["laboratorio_norm"] == cfg["laboratorio"]]
    return asignar_lluvia(tabla, pr, estaciones, **cfg["lluvia"])


def _significativo(razon: float, p: float) -> bool | float:
    """OR > 1 con p < 0,05; NaN si el cálculo no produjo ninguno de los dos."""
    if pd.isna(razon) or pd.isna(p):
        return np.nan
    return bool(razon > 1 and p < ALFA)


def _descomposicion(t: pd.DataFrame, umbral_lluvia: float) -> dict:
    """OR y p de la lluvia, crudo y Mantel-Haenszel; vacío si la tabla no permite estimarlos.

    Con todas las fechas sin excedencia (o todas con ella) el ajuste crudo desborda antes de
    fallar en los modelos con estación; esos avisos no dicen nada que el resultado vacío no diga.
    """
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            d = descomponer_lluvia(t, umbral_lluvia=umbral_lluvia).set_index("modelo")
    except ValueError:
        return {}
    crudo, mh = d.loc["crudo"], d.loc["mantel_haenszel"]
    return {"or_crudo": float(crudo["or"]), "p_crudo": float(crudo["p"]),
            "or_mantel_haenszel": float(mh["or"]), "p_mantel_haenszel": float(mh["p"])}


def _jaccard(conteo: pd.DataFrame, t: pd.DataFrame, semilla: int,
             umbral_lluvia: float) -> float:
    try:
        mixto = modelo_mixto(t, semilla, umbral_lluvia=umbral_lluvia)
    except ValueError:
        return np.nan
    return contraste_modelo(conteo, mixto)["jaccard"]


def _calcular(t: pd.DataFrame, umbral_lluvia: float, semilla: int) -> tuple[dict, dict]:
    """(valor de cada conclusión, números detrás de ellas) para la tabla de una variante."""
    detalle = {**dict.fromkeys(COLUMNAS_DETALLE, np.nan), "n_fechas": len(t),
               "n_exc": int(t["exc"].sum())}
    valores = dict.fromkeys(CONCLUSIONES, np.nan)
    if t["pr3"].isna().all():
        return valores, detalle
    detalle.update(_descomposicion(t, umbral_lluvia))
    valores["or_lluvia_crudo"] = _significativo(detalle["or_crudo"], detalle["p_crudo"])
    valores["or_lluvia_mantel_haenszel"] = _significativo(detalle["or_mantel_haenszel"],
                                                          detalle["p_mantel_haenszel"])
    conteo = conteo_estaciones(t, umbral_lluvia=umbral_lluvia)
    cronicas = conteo.loc[conteo["cronica"].astype(bool), "id_estacion"]
    valores["n_cronicas_conteo"] = len(cronicas)
    valores["top5_cronicas"] = ",".join(sorted(cronicas.head(TOP)))
    detalle["jaccard"] = _jaccard(conteo, t, semilla, umbral_lluvia)
    if not pd.isna(detalle["jaccard"]):
        valores["jaccard_conteo_modelo"] = bool(detalle["jaccard"] >= JACCARD_MIN)
    return valores, detalle


def _igual(valor, base) -> bool:
    return False if pd.isna(valor) or pd.isna(base) else bool(valor == base)


def evaluar_robustez(larga: pd.DataFrame, pr: pd.DataFrame, estaciones: pd.DataFrame,
                     semilla: int) -> pd.DataFrame:
    """Repite las conclusiones de RQ1 en cada variante de `VARIANTES` y las compara con `base`.

    Una fila por (variante, conclusión). `valor` es de tipo object: bool para `or_lluvia_*`
    (OR > 1 con p < 0,05) y `jaccard_conteo_modelo` (Jaccard >= 0,5), int para
    `n_cronicas_conteo` y texto para `top5_cronicas` (las 5 primeras crónicas del conteo, sus
    ids ordenados y unidos por ","). Si una variante no permite calcular algo, `valor` es NaN
    y `igual_a_base` es False. En `base`, `igual_a_base` es siempre True.

    `attrs["detalle"]` es un dict por variante (apto para JSON y para el parquet) con las
    fechas y excedencias de la tabla, el OR y el p de la lluvia (crudo y Mantel-Haenszel) y el
    Jaccard, de donde salen los booleanos; NaN si no se pudo calcular.
    """
    filas, detalles = [], {}
    for nombre, cfg in VARIANTES.items():
        t = tabla_variante(larga, pr, estaciones, nombre)
        valores, detalles[nombre] = _calcular(t, cfg["umbral_lluvia"], semilla)
        if nombre == "base":
            base = valores
        filas += [{"variante": nombre, "conclusion": c, "valor": valores[c],
                   "igual_a_base": nombre == "base" or _igual(valores[c], base[c])}
                  for c in CONCLUSIONES]
    salida = pd.DataFrame(filas, columns=COLUMNAS)
    salida["valor"] = pd.Series([f["valor"] for f in filas], dtype=object)
    salida.attrs["detalle"] = detalles
    return salida
