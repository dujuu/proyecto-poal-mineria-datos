"""E2: enriquecimiento con catálogos (laboratorio, estación, parámetro) y variables de tiempo."""
import pandas as pd

from poal.catalogos import Catalogos, validar_cobertura
from poal.registro import Registro

ETAPA = "E2"
CUERPO_AGUA_NORMALIZADO = {"CHANARAL": "CHAÑARAL"}
MESES_VERANO = {12, 1, 2, 3}
LAB_PRINCIPAL = "SGS"
LAB_FECHA_APROX = "Fundación Chile"
FECHAS_CAMPANA = frozenset(pd.Timestamp(f) for f in (
    "1993-10-01", "1994-04-01", "2008-01-02", "2008-07-02", "2009-01-01"))

_COLS_LAB = ["laboratorio_norm", "era_lab"]
_COLS_EST = ["id_estacion", "id_sitio", "tipo_sitio", "macrozona", "tipo_cuerpo",
             "grupo_validacion", "zona_sacrificio", "coord_dudosa"]
_COLS_PAR = ["variable", "analito", "fraccion", "familia"]


def _unir(out: pd.DataFrame, tabla: pd.DataFrame, clave: str, cols: list[str]) -> None:
    if tabla[clave].duplicated().any():
        raise ValueError(f"catálogo con clave {clave} duplicada")
    t = tabla.set_index(clave)
    for c in cols:
        out[c] = out[clave].map(t[c])


def enriquecer(df: pd.DataFrame, cat: Catalogos, reg: Registro) -> pd.DataFrame:
    validar_cobertura(df, cat)
    out = df.copy()
    _unir(out, cat.laboratorios, "laboratorio", _COLS_LAB)
    _unir(out, cat.estaciones, "cod_estacion", _COLS_EST)
    _unir(out, cat.parametros, "parametro", _COLS_PAR)

    cuerpo = out["cuerpo_agua"].astype(str).str.strip()
    normalizado = cuerpo.replace(CUERPO_AGUA_NORMALIZADO)
    cambio = normalizado != out["cuerpo_agua"]
    out["cuerpo_agua"] = normalizado

    out["fecha"] = pd.to_datetime(out["fecha"], format="%Y-%m-%d")  # falla si hay fechas inválidas
    out["anio"] = out["fecha"].dt.year
    out["mes"] = out["fecha"].dt.month
    semestre = out["semestre"].astype(str).str.strip().astype(int)
    enero_s2 = (out["mes"] == 1) & (semestre == 2)
    out["anio_campana"] = out["anio"] - enero_s2.astype(int)
    out["campana"] = out["anio_campana"].astype(str) + "-S" + semestre.astype(str)

    # informativa: mes atípico para su semestre (S1 con mes 7-12; S2 con mes 2-6); no cambia valores
    out["mes_atipico"] = ((semestre == 1) & out["mes"].between(7, 12)) | (
        (semestre == 2) & out["mes"].between(2, 6))

    fecha_campana = out["fecha"].isin(FECHAS_CAMPANA)
    out["fecha_aproximada"] = (
        (out["laboratorio_norm"] == LAB_FECHA_APROX) & (out["fecha"].dt.day == 1)
    ) | fecha_campana
    out["temporada"] = (out["mes"].isin(MESES_VERANO).map({True: "verano", False: "resto"})
                        .mask(fecha_campana, "desconocida"))
    out["ventana_principal"] = out["laboratorio_norm"] == LAB_PRINCIPAL

    ej = ["cod_estacion", "fecha", "laboratorio", "cuerpo_agua", "semestre"]
    for regla, mask in (
        ("cuerpo_agua_normalizado", cambio),
        ("campana_anio_anterior", enero_s2),
        ("campana_mes_atipico", out["mes_atipico"]),
        ("fecha_aproximada", out["fecha_aproximada"]),
        ("fecha_campana", fecha_campana),
        ("fuera_ventana_principal", ~out["ventana_principal"]),
    ):
        reg.agregar(ETAPA, regla, int(mask.sum()), df.loc[mask, ej])
    return out
