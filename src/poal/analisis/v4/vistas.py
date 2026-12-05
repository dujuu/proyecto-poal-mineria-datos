"""Vistas minables de v4: una por pregunta (P1 clasificación, P2 Apriori, P3 tendencias)."""
import numpy as np
import pandas as pd

from poal.analisis.datos import cargar_larga
from poal.analisis.v3.excedencias import MATRIZ, tabla_excedencias
from poal.analisis.v3.lluvia import asignar_lluvia
from poal.analisis.v3.multiverso import COLUMNAS_LARGA_RQ2
from poal.rutas import LARGA

PERIODO_P1 = (1993, 2017)
VENTANA_PRINCIPAL = (2002, 2017)
LABORATORIO_PRINCIPAL = "SGS"
RADIO_KM = 30.0
MIN_ANIOS_P3 = 8
COLUMNAS_LARGA_V4 = [*COLUMNAS_LARGA_RQ2, "grupo_validacion", "unidad_incierta"]
COLUMNAS_P1 = ["id_estacion", "fecha", "anio", "mes", "estacion_anio", "macrozona", "tipo_sitio",
               "grupo_validacion", "laboratorio_norm", "lluvia_3d_mm", "dist_pluviometro_km",
               "excede", "ventana_principal"]
COLUMNAS_P3 = ["id_estacion", "cuerpo_agua", "variable", "fecha", "anio", "valor", "ld",
               "censura", "laboratorio_norm", "id_fila", "ld_no_informativo"]
CORTE_SECO, CORTE_FUERTE = 1.0, 10.0


def cargar_larga_v4(ruta=LARGA) -> pd.DataFrame:
    """Larga con las columnas de v3 (RQ2) más `grupo_validacion` y `unidad_incierta`."""
    larga = cargar_larga(ruta, columnas=COLUMNAS_LARGA_V4)[COLUMNAS_LARGA_V4]
    larga["fecha"] = pd.to_datetime(larga["fecha"])
    return larga


def estacion_del_anio(mes: pd.Series) -> pd.Series:
    """verano (dic-feb), otono (mar-may), invierno (jun-ago), primavera (sep-nov)."""
    mapa = {12: "verano", 1: "verano", 2: "verano", 3: "otono", 4: "otono", 5: "otono",
            6: "invierno", 7: "invierno", 8: "invierno", 9: "primavera", 10: "primavera",
            11: "primavera"}
    return mes.map(mapa)


def vista_p1(larga: pd.DataFrame, pr: pd.DataFrame, estaciones: pd.DataFrame) -> pd.DataFrame:
    """Unidad estación-fecha (agua de mar, máximo entre profundidades), 1993-2017.

    `excede` (0/1) viene de `tabla_excedencias` (fecha exacta, mismas reglas de censura).
    `lluvia_3d_mm` y `dist_pluviometro_km` son NaN si no hay pluviómetro CR2 a <= 30 km con
    datos (faltante estructural). `ventana_principal` es True para SGS 2002-2017.
    """
    t = asignar_lluvia(tabla_excedencias(larga), pr, estaciones, radio_km=RADIO_KM)
    t = t[t["anio"].between(*PERIODO_P1)].copy()
    grupo = (larga.dropna(subset=["grupo_validacion"]).drop_duplicates("id_estacion")
             .set_index("id_estacion")["grupo_validacion"])
    t["grupo_validacion"] = t["id_estacion"].map(grupo)
    t["estacion_anio"] = estacion_del_anio(t["mes"])
    t["excede"] = t["exc"].astype(int)
    t["lluvia_3d_mm"] = t["pr3"]
    t["dist_pluviometro_km"] = t["dist_km"]
    t["ventana_principal"] = (t["laboratorio_norm"].eq(LABORATORIO_PRINCIPAL)
                              & t["anio"].between(*VENTANA_PRINCIPAL))
    return t[COLUMNAS_P1].reset_index(drop=True)


def vista_p2(p1: pd.DataFrame) -> pd.DataFrame:
    """Transacciones booleanas (ítems) para Apriori, solo filas con lluvia conocida.

    Columnas: `lluvia=seco|leve|fuerte`, `estacion_anio=*`, `macrozona=*`, `tipo_sitio=*` y
    `excede=si`. No hay ID ni fecha ni `anio`. El índice se conserva de `p1`: para separar
    períodos (2002-09 vs 2010-17) usar `p1.loc[items.index, "anio"]`.
    """
    d = p1[p1["lluvia_3d_mm"].notna()]
    lluvia = pd.cut(d["lluvia_3d_mm"], [-np.inf, CORTE_SECO, CORTE_FUERTE, np.inf],
                    labels=["seco", "leve", "fuerte"], right=False)
    # leve = [1, 10]; fuerte = > 10 mm
    lluvia = pd.Series(np.where(d["lluvia_3d_mm"] > CORTE_FUERTE, "fuerte", lluvia.astype(object)),
                       index=d.index)
    partes = [pd.get_dummies(lluvia, prefix="lluvia", prefix_sep="=")]
    for c in ("estacion_anio", "macrozona", "tipo_sitio"):
        partes.append(pd.get_dummies(d[c], prefix=c, prefix_sep="="))
    items = pd.concat(partes, axis=1).astype(bool)
    items["excede=si"] = d["excede"].eq(1)
    return items


def vista_p3(larga: pd.DataFrame, solo_sgs: bool = True) -> pd.DataFrame:
    """Filas largas para tendencias: agua de mar, 2002-2017, sin `excluida`,
    `unidad_incierta` ni `fecha_aproximada`; SGS si `solo_sgs` (ventana principal).

    Solo series (id_estacion, variable) con >= 8 años distintos y >= 1 valor detectado
    (`censura == "ninguna"`). Conserva `id_fila` y `ld_no_informativo`, que necesita
    `multiverso.aplicar_escenario_larga`.
    """
    m = ((larga["matriz"] == MATRIZ) & larga["anio"].between(*VENTANA_PRINCIPAL)
         & ~larga["excluida"].astype(bool) & ~larga["fecha_aproximada"].astype(bool))
    if "unidad_incierta" in larga:
        m &= ~larga["unidad_incierta"].fillna(False).astype(bool)
    if solo_sgs:
        m &= larga["laboratorio_norm"] == LABORATORIO_PRINCIPAL
    d = larga[m]
    g = d.groupby(["id_estacion", "variable"])
    ok = (g["anio"].nunique() >= MIN_ANIOS_P3) & g["censura"].agg(lambda c: (c == "ninguna").any())
    llaves = ok[ok].index
    d = d[pd.MultiIndex.from_frame(d[["id_estacion", "variable"]]).isin(llaves)]
    cols = [c for c in COLUMNAS_P3 if c in d.columns]
    return d[cols].reset_index(drop=True)
