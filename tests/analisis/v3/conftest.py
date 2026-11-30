"""Fixtures sintéticas de la vista larga para los tests de poal.analisis.v3."""
import numpy as np
import pandas as pd
import pytest

DEFECTOS = dict(
    id_estacion="010-A-Ar", cuerpo_agua="ARICA", grupo_validacion="ARICA",
    macrozona="norte", tipo_sitio="emisario", latitud=-18.47, longitud=-70.32,
    fecha="2010-10-15", temporada="resto", fecha_aproximada=False,
    laboratorio_norm="SGS", matriz="Agua de Mar", profundidad_m=0.0,
    variable="coliformes_fecales", valor=1.0, ld=np.nan, censura="ninguna",
    excluida=False, ids_fusionados="",
)
ORDEN = [
    "id_fila", "id_estacion", "id_sitio", "cuerpo_agua", "grupo_validacion", "macrozona",
    "tipo_sitio", "latitud", "longitud", "fecha", "anio", "mes", "temporada",
    "fecha_aproximada", "laboratorio_norm", "matriz", "profundidad_m", "variable",
    "valor", "ld", "censura", "excluida", "ids_fusionados",
]


def construir_larga(filas: list[dict]) -> pd.DataFrame:
    """Vista larga con las convenciones de mediciones_limpias.csv: una fila por dict.

    Cada dict completa los valores por defecto (DEFECTOS); `fecha` acepta texto o
    Timestamp, y `anio`, `mes`, `id_sitio` e `id_fila` se derivan si no se dan.
    """
    registros = []
    for i, f in enumerate(filas, start=1):
        r = {**DEFECTOS, **f}
        r["fecha"] = pd.Timestamp(r["fecha"])
        r.setdefault("anio", r["fecha"].year)
        r.setdefault("mes", r["fecha"].month)
        r.setdefault("id_sitio", f"{r['cuerpo_agua'].lower()}__{r['id_estacion'].lower()}")
        r.setdefault("id_fila", i)
        registros.append(r)
    df = pd.DataFrame(registros)
    extras = [c for c in df.columns if c not in ORDEN]
    return df[[c for c in ORDEN if c in df.columns] + extras].reset_index(drop=True)


def construir_cr2(estaciones: list[dict],
                  series: dict[str, pd.Series]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(pr, estaciones) en memoria con el formato que devuelve cargar_cr2.

    `estaciones` lleva un dict por pluviómetro con `codigo`, `latitud` y `longitud`
    (`nombre` y `altura` se completan). `series` mapea cada código a una Series de
    precipitación diaria indexada por fecha; `pr` queda con índice diario continuo
    (los días ausentes son NaN) y float32.
    """
    est = pd.DataFrame([{"nombre": e["codigo"], "altura": 0.0, **e} for e in estaciones])
    est = est[["codigo", "nombre", "altura", "latitud", "longitud"]]
    pr = pd.DataFrame({c: pd.Series(s).astype("float32") for c, s in series.items()})
    pr.index = pd.to_datetime(pr.index)
    pr = pr.sort_index().asfreq("D").astype("float32")
    pr.index.name = "fecha"
    return pr[est["codigo"].tolist()], est


@pytest.fixture
def hacer_larga():
    return construir_larga


@pytest.fixture
def hacer_cr2():
    return construir_cr2
