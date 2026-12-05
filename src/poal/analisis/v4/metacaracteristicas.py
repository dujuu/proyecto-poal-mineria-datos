"""Metacaracterísticas de cada vista minable (instancias, nulos, desbalance, outliers...)."""
from pathlib import Path

import numpy as np
import pandas as pd

from poal.rutas import RESULTADOS

COLUMNAS = ["vista", "n_instancias", "n_atributos", "n_clases", "pct_nulos_faltantes",
            "pct_nulos_estructurales", "prop_clase_minoritaria", "pct_atributos_con_outliers",
            "correlacion_maxima", "pct_censurado"]


def metacaracteristicas(df: pd.DataFrame, clase: str | None = None,
                        estructurales: tuple[str, ...] = (), vista: str = "") -> pd.DataFrame:
    """Una fila con las metacaracterísticas de `df`.

    Atributos = columnas salvo `clase`. Los nulos de las columnas `estructurales` (p. ej. la
    lluvia fuera de cobertura) se reportan aparte de los faltantes (% de celdas). Outliers:
    % de atributos numéricos (no booleanos) con algún valor fuera de 1.5 IQR. Correlación
    máxima: mayor |Pearson| entre pares de atributos numéricos. % censurado solo si hay
    columna `censura`.
    """
    attrs = df.drop(columns=[clase]) if clase else df
    est = [c for c in estructurales if c in attrs]
    resto = [c for c in attrs if c not in est]
    celdas = lambda cols: attrs[cols].size  # noqa: E731
    pct = lambda cols: (100.0 * attrs[cols].isna().to_numpy().sum() / celdas(cols)  # noqa: E731
                        if celdas(cols) else 0.0)
    num = attrs.select_dtypes("number").drop(columns=attrs.select_dtypes("bool").columns,
                                             errors="ignore")
    con_out = 0
    for c in num:
        x = num[c].dropna()
        if len(x) == 0:
            continue
        q1, q3 = x.quantile([0.25, 0.75])
        i = q3 - q1
        con_out += int(((x < q1 - 1.5 * i) | (x > q3 + 1.5 * i)).any())
    corr = np.nan
    if num.shape[1] >= 2:
        c = num.corr().abs().to_numpy()
        np.fill_diagonal(c, np.nan)
        if not np.isnan(c).all():
            corr = float(np.nanmax(c))
    n_clases, minoritaria = np.nan, np.nan
    if clase:
        frec = df[clase].value_counts(normalize=True)
        n_clases, minoritaria = len(frec), float(frec.min()) if len(frec) else np.nan
    cens = float((df["censura"] != "ninguna").mean() * 100) if "censura" in df else np.nan
    return pd.DataFrame([{
        "vista": vista, "n_instancias": len(df), "n_atributos": attrs.shape[1],
        "n_clases": n_clases, "pct_nulos_faltantes": pct(resto) if resto else 0.0,
        "pct_nulos_estructurales": pct(est) if est else 0.0,
        "prop_clase_minoritaria": minoritaria,
        "pct_atributos_con_outliers": 100.0 * con_out / num.shape[1] if num.shape[1] else np.nan,
        "correlacion_maxima": corr, "pct_censurado": cens}])[COLUMNAS]


def escribir_metacaracteristicas(tabla: pd.DataFrame, directorio: Path) -> None:
    """Escribe `metacaracteristicas.parquet` y `metacaracteristicas.md` en `directorio`."""
    directorio.mkdir(parents=True, exist_ok=True)
    tabla.to_parquet(directorio / "metacaracteristicas.parquet", index=False)
    lineas = ["# Metacaracteristicas de las vistas minables", "",
              "Fuente: `metacaracteristicas.parquet` (mismo directorio).", "",
              "| " + " | ".join(tabla.columns) + " |", "|" + "---|" * len(tabla.columns)]
    for _, f in tabla.iterrows():
        lineas.append("| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v)
                                        for v in f) + " |")
    (directorio / "metacaracteristicas.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def generar_eda(directorio: Path = RESULTADOS / "v4" / "eda") -> pd.DataFrame:
    """Construye las tres vistas con los datos reales y escribe sus metacaracterísticas."""
    from poal.analisis.v3.lluvia import cargar_cr2
    from poal.analisis.v4.vistas import cargar_larga_v4, vista_p1, vista_p2, vista_p3
    larga = cargar_larga_v4()
    pr, estaciones = cargar_cr2()
    p1 = vista_p1(larga, pr, estaciones)
    p2 = vista_p2(p1)
    p3 = vista_p3(larga)
    tabla = pd.concat([
        metacaracteristicas(p1.drop(columns=["id_estacion", "fecha"]), clase="excede",
                            estructurales=("lluvia_3d_mm", "dist_pluviometro_km"), vista="p1"),
        metacaracteristicas(p2, vista="p2"),
        metacaracteristicas(p3.drop(columns=["id_fila"]), vista="p3")], ignore_index=True)
    escribir_metacaracteristicas(tabla, directorio)
    return tabla


if __name__ == "__main__":
    print(generar_eda().to_string())
