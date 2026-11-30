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


@pytest.fixture
def hacer_larga():
    return construir_larga
