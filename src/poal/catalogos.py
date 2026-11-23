"""Catálogos curados (parámetros, estaciones, laboratorios) y validación de cobertura."""
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from poal.rutas import CATALOGOS

COLUMNAS_PARAMETROS = [
    "parametro", "variable", "analito", "fraccion", "expresado_como", "familia",
    "unidad_canonica", "factor_forma", "aplicar_regla_escala", "min_fisico", "max_fisico", "nota",
]
COLUMNAS_ESTACIONES = [
    "cod_estacion", "id_estacion", "id_sitio", "letra", "tipo_sitio", "tipo_sitio_origen",
    "macrozona", "tipo_cuerpo", "grupo_validacion", "zona_sacrificio", "coord_dudosa",
    "precision_coord",
]
COLUMNAS_LABORATORIOS = ["laboratorio", "laboratorio_norm", "era_lab", "anio_ini", "anio_fin"]


class ClaveDesconocida(ValueError):
    """El crudo contiene claves (parámetro, estación o laboratorio) ausentes de los catálogos."""


@dataclass(frozen=True)
class Catalogos:
    parametros: pd.DataFrame
    estaciones: pd.DataFrame
    laboratorios: pd.DataFrame


def _leer(ruta: Path, columnas: list[str], bools: list[str]) -> pd.DataFrame:
    df = pd.read_csv(ruta, encoding="utf-8", dtype={"cod_estacion": str})
    faltan = set(columnas) - set(df.columns)
    if faltan:
        raise ValueError(f"{ruta.name}: faltan columnas {sorted(faltan)}")
    for c in bools:
        df[c] = df[c].astype(bool)
    return df[columnas]


def cargar_catalogos(dir: Path = CATALOGOS) -> Catalogos:
    """Carga los tres catálogos desde `dir` con las columnas exactas de la spec."""
    return Catalogos(
        parametros=_leer(dir / "parametros.csv", COLUMNAS_PARAMETROS, ["aplicar_regla_escala"]),
        estaciones=_leer(dir / "estaciones.csv", COLUMNAS_ESTACIONES, ["zona_sacrificio", "coord_dudosa"]),
        laboratorios=_leer(dir / "laboratorios.csv", COLUMNAS_LABORATORIOS, []),
    )


def validar_cobertura(df: pd.DataFrame, cat: Catalogos) -> None:
    """Lanza ClaveDesconocida si `df` usa claves que los catálogos no cubren."""
    pares = [
        ("parametro", "parametro", cat.parametros),
        ("cod_estacion", "cod_estacion", cat.estaciones),
        ("laboratorio", "laboratorio", cat.laboratorios),
    ]
    faltantes = {}
    for tipo, col, tabla in pares:
        desconocidas = sorted(set(df[col].unique()) - set(tabla[col]))
        if desconocidas:
            faltantes[tipo] = desconocidas
    if faltantes:
        detalle = "; ".join(f"{t}: {v}" for t, v in faltantes.items())
        raise ClaveDesconocida(f"claves desconocidas en catálogos -> {detalle}")
