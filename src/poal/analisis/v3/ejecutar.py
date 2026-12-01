"""Orquestador del análisis v3: corre RQ1, robustez y RQ2 y escribe resultados/v3/.

La app solo lee lo que se escribe aquí. Los `attrs` de las tablas no sobreviven al parquet:
se guardan en `rq1/atributos.json` y `rq2/atributos.json`.
"""
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from poal.analisis.config import SEMILLA
from poal.analisis.resultados import (
    ESQUEMAS_V3,
    _sha256,
    _version,
    guardar_json,
    guardar_tabla,
    validar_v3,
)
from poal.analisis.v3.cronica_lluvia import (
    dosis_respuesta,
    mejor_ventana,
    modelo_mixto,
    resumen_global,
)
from poal.analisis.v3.excedencias import MATRIZ, tabla_excedencias
from poal.analisis.v3.lluvia import ARCHIVO_CR2, asignar_lluvia, cargar_cr2, sesgo_muestreo
from poal.analisis.v3.multiverso import MIN_N_VARIABLE, cargar_larga_rq2, ejecutar_multiverso
from poal.analisis.v3.prioridad import (
    conteo_estaciones,
    contraste_modelo,
    descomponer_lluvia,
    tabla_prioridad,
)
from poal.analisis.v3.robustez import evaluar_robustez
from poal.lectura import leer_original
from poal.rutas import CR2, CRUDO, LARGA, RESULTADOS

MIN_N_RQ2 = MIN_N_VARIABLE
ENTRADAS: dict[str, Path] = {
    LARGA.name: LARGA,
    ARCHIVO_CR2: CR2 / ARCHIVO_CR2,
    CRUDO.name: CRUDO,
}
VERSIONES = ("pandas", "numpy", "scipy", "statsmodels", "pyarrow")


def cargar_crudo() -> pd.DataFrame:
    return leer_original(CRUDO)


def calidad_censura(larga: pd.DataFrame) -> pd.DataFrame:
    """% de mediciones censuradas (izq o der) por laboratorio y año, en agua de mar y sin
    filas `excluida`, sobre todas las variables. `pct_censurado` va de 0 a 100."""
    d = larga[(larga["matriz"] == MATRIZ) & ~larga["excluida"].astype(bool)]
    d = d.assign(_cens=d["censura"].isin(["izq", "der"]))
    salida = (d.groupby(["laboratorio_norm", "anio"])
              .agg(n=("_cens", "size"), n_censurado=("_cens", "sum")).reset_index())
    salida["n_censurado"] = salida["n_censurado"].astype(int)
    salida["pct_censurado"] = 100.0 * salida["n_censurado"] / salida["n"]
    return salida[ESQUEMAS_V3["eda/calidad.parquet"]]


def cobertura_lluvia(t: pd.DataFrame) -> pd.DataFrame:
    """Por macrozona: fechas-estación, cuántas tienen pluviómetro asignado (`pr3` conocido),
    su % (0 a 100) y la mediana de la distancia al pluviómetro en km."""
    d = t.assign(_con=t["pr3"].notna())
    salida = (d.groupby("macrozona")
              .agg(n=("_con", "size"), n_con_pluviometro=("_con", "sum"),
                   mediana_dist_km=("dist_km", "median")).reset_index())
    salida["n_con_pluviometro"] = salida["n_con_pluviometro"].astype(int)
    salida["pct_con_pluviometro"] = 100.0 * salida["n_con_pluviometro"] / salida["n"]
    return salida[ESQUEMAS_V3["eda/lluvia_cobertura.parquet"]]


def valor_robustez(valor: pd.Series) -> tuple[pd.Series, pd.Series]:
    """(`valor` como texto, `valor_num`) para la columna object de `evaluar_robustez`.

    Texto: None → "" (la conclusión no se pudo calcular), bool → "True"/"False", int → su
    número y str tal cual. `valor_num`: bool → 1.0/0.0, int → float, str y None → NaN.
    """
    texto = valor.map(lambda v: "" if v is None else str(v)).astype(object)
    num = valor.map(lambda v: float(v) if isinstance(v, (bool, int, np.integer, np.bool_))
                    else np.nan).astype(float)
    return texto, num


def _escribir(df: pd.DataFrame, salida: Path, clave: str) -> None:
    sin_attrs = df.copy()
    sin_attrs.attrs = {}
    guardar_tabla(sin_attrs.reset_index(drop=True), salida / clave)


def _attrs_rq1(tablas: dict[str, pd.DataFrame]) -> dict:
    atributos = {nombre: dict(t.attrs) for nombre, t in tablas.items()}
    glob, dosis = tablas["global"], tablas["dosis"]
    atributos["global"].update({"or": float(glob["or"].iloc[0]), "p": float(glob["p"].iloc[0])})
    atributos["dosis"].update(z_tendencia=float(dosis["z_tendencia"].iloc[0]),
                              p_tendencia=float(dosis["p_tendencia"].iloc[0]))
    return atributos


def _rq1(larga: pd.DataFrame, pr: pd.DataFrame, estaciones: pd.DataFrame,
         salida: Path) -> None:
    t = asignar_lluvia(tabla_excedencias(larga), pr, estaciones)
    _escribir(calidad_censura(larga), salida, "eda/calidad.parquet")
    _escribir(cobertura_lluvia(t), salida, "eda/lluvia_cobertura.parquet")
    _escribir(sesgo_muestreo(t, pr), salida, "eda/sesgo_muestreo.parquet")

    conteo = conteo_estaciones(t)
    mixto = modelo_mixto(t, SEMILLA)
    tablas = {
        "global": resumen_global(t),
        "dosis": dosis_respuesta(t),
        "ventanas": mejor_ventana(t),
        "estaciones_modelo": mixto,
        "conteo": conteo,
        "descomposicion": descomponer_lluvia(t),
    }
    for nombre, tabla in tablas.items():
        _escribir(tabla, salida, f"rq1/{nombre}.parquet")
    _escribir(tabla_prioridad(conteo), salida, "rq1/prioridad.parquet")
    guardar_json(contraste_modelo(conteo, mixto), salida / "rq1/contraste.json")
    guardar_json(_attrs_rq1(tablas), salida / "rq1/atributos.json")


def _robustez(larga: pd.DataFrame, pr: pd.DataFrame, estaciones: pd.DataFrame,
              salida: Path) -> None:
    rob = evaluar_robustez(larga, pr, estaciones, SEMILLA)
    rob["valor"], rob["valor_num"] = valor_robustez(rob["valor"])
    _escribir(rob[ESQUEMAS_V3["robustez.parquet"]], salida, "robustez.parquet")
    guardar_json(rob.attrs["detalle"], salida / "robustez_detalle.json")


def _rq2(larga: pd.DataFrame, salida: Path) -> None:
    r = ejecutar_multiverso(larga, SEMILLA, crudo=cargar_crudo(), min_n=MIN_N_RQ2)
    _escribir(r["resumen"], salida, "rq2/resumen.parquet")
    _escribir(r["ejemplos"], salida, "rq2/ejemplos.parquet")
    guardar_json(dict(r["resumen"].attrs), salida / "rq2/atributos.json")


def _meta(rapido: bool, inicio: float) -> dict:
    return {
        "semilla": SEMILLA,
        "rapido": rapido,
        "versiones": {"python": platform.python_version(),
                      **{p: _version(p) for p in VERSIONES}},
        "entradas": {nombre: _sha256(Path(ruta)) for nombre, ruta in ENTRADAS.items()},
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "duracion_s": round(time.perf_counter() - inicio, 1),
    }


def ejecutar(rapido: bool = False, salida: Path = RESULTADOS / "v3") -> None:
    """Corre el análisis v3 completo y escribe los archivos de ESQUEMAS_V3 y JSON_V3.

    Ningún análisis v3 usa bootstrap ni remuestreo, así que no hay un B que reducir:
    `rapido` no cambia ningún cálculo y solo queda registrado en `meta.json` (los tests y la
    app lo usan sobre fixtures chicas). Todo es determinista con `SEMILLA`.
    """
    inicio = time.perf_counter()
    salida = Path(salida)
    larga = cargar_larga_rq2()
    pr, estaciones = cargar_cr2()
    _rq1(larga, pr, estaciones, salida)
    _robustez(larga, pr, estaciones, salida)
    _rq2(larga, salida)
    guardar_json(_meta(rapido, inicio), salida / "meta.json")
    validar_v3(salida)
