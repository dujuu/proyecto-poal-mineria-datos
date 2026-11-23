"""E3: armonización de matriz, unidad canónica, forma química y corrección de unidad por grupo.

Orden: matriz -> unidad canónica -> factor de forma -> corrección de unidad por grupo.
E3 no elimina filas: las incompatibles quedan con `excluida=True` y `motivo_exclusion`.
"""
import numpy as np
import pandas as pd

from poal.catalogos import Catalogos, cargar_conversiones, unidad_canonica
from poal.registro import Registro

ETAPA = "E3"
UNIDADES_SEDIMENTO = {"mg/kg", "%", "ug/Kg"}
MATRIZ_SEDIMENTO = {"Agua de Mar": "Sedimento Marino", "Agua Continental": "Sedimento Continental"}
LETRA_SEDIMENTO = "S"
MOTIVO_MATRIZ = "matriz_unidad_incompatible"

LAB_REFERENCIA = "SGS"
MIN_EXACTOS_GRUPO = 10
SALTO_LOG = 3.0        # un factor 1000 en log10
TOLERANCIA_LOG = 0.75
CLAVE_GRUPO = ["laboratorio_norm", "variable", "matriz", "unidad_original"]

_EJ = ["cod_estacion", "fecha", "laboratorio", "parametro", "matriz_original", "unidad_original", "valor_lab"]


def _corregir_matriz(out: pd.DataFrame, cat: Catalogos, reg: Registro) -> None:
    letra = out["cod_estacion"].map(cat.estaciones.set_index("cod_estacion")["letra"])
    incompatible = out["matriz"].isin(list(MATRIZ_SEDIMENTO)) & out["unidad_original"].isin(UNIDADES_SEDIMENTO)
    reasignar = incompatible & (letra == LETRA_SEDIMENTO)
    excluir = incompatible & ~reasignar
    out.loc[reasignar, "matriz"] = out.loc[reasignar, "matriz"].map(MATRIZ_SEDIMENTO)
    out.loc[excluir, "excluida"] = True
    out.loc[excluir, "motivo_exclusion"] = MOTIVO_MATRIZ
    reg.agregar(ETAPA, "matriz_reasignada", int(reasignar.sum()), out.loc[reasignar, _EJ])
    reg.agregar(ETAPA, "matriz_excluida", int(excluir.sum()), out.loc[excluir, _EJ])


def _convertir_unidad_y_forma(out: pd.DataFrame, cat: Catalogos, reg: Registro) -> None:
    conversiones = cargar_conversiones()
    par = cat.parametros.set_index("parametro")
    activas = ~out["excluida"]
    combos = out.loc[activas, ["parametro", "matriz", "unidad_original"]].drop_duplicates()

    destino, factor = {}, {}
    for p, m, u in combos.itertuples(index=False):
        canon = unidad_canonica(cat.parametros, p, m)
        if canon is None:
            raise ValueError(f"sin unidad canónica para parametro={p!r} en matriz={m!r}")
        if u == canon:
            f = 1.0
        elif (u, canon) in conversiones:
            f = conversiones[(u, canon)]
        else:
            raise ValueError(
                f"conversión de unidad desconocida ({u!r}, {canon!r}) para parametro={p!r}, matriz={m!r}"
            )
        destino[(p, m, u)] = canon
        factor[(p, m, u)] = f * float(par.loc[p, "factor_forma"])

    claves = pd.Series(list(zip(out["parametro"], out["matriz"], out["unidad_original"])), index=out.index)
    out["unidad_canonica"] = claves.map(destino).where(activas)
    f_total = claves.map(factor).where(activas, 1.0).astype(float)
    out["valor"] = out["valor"] * f_total
    out["ld"] = out["ld"] * f_total

    convertida = activas & (out["unidad_original"] != out["unidad_canonica"])
    con_forma = activas & (out["parametro"].map(par["factor_forma"]) != 1.0)
    reg.agregar(ETAPA, "unidad_convertida", int(convertida.sum()), out.loc[convertida, _EJ + ["unidad_canonica"]])
    reg.agregar(ETAPA, "factor_forma", int(con_forma.sum()), out.loc[con_forma, _EJ])


def _corregir_unidad_grupo(out: pd.DataFrame, cat: Catalogos, reg: Registro) -> None:
    escala = out["parametro"].map(cat.parametros.set_index("parametro")["aplicar_regla_escala"]).astype(bool)
    candidatas = ~out["excluida"] & escala
    exacto = candidatas & (out["censura"] == "ninguna") & (out["valor"] > 0)
    log_v = np.log10(out["valor"].where(exacto))

    es_ref = exacto & (out["laboratorio_norm"] == LAB_REFERENCIA)
    ref = log_v[es_ref].groupby([out.loc[es_ref, "variable"], out.loc[es_ref, "matriz"]]).median()

    sub = out.loc[candidatas, CLAVE_GRUPO].assign(log_v=log_v[candidatas], exacto=exacto[candidatas])
    resumen = sub.groupby(CLAVE_GRUPO, sort=True).agg(
        n_filas=("exacto", "size"), n_exactos=("exacto", "sum"), mediana_log=("log_v", "median"),
    ).reset_index()
    resumen = resumen[resumen["n_exactos"] >= MIN_EXACTOS_GRUPO]

    registradas = {"unidad_grupo_x1000": 0, "unidad_grupo_div1000": 0, "sin_referencia": 0}
    for g in resumen.itertuples(index=False):
        ref_log = ref.get((g.variable, g.matriz))
        info = pd.DataFrame([{**{c: getattr(g, c) for c in CLAVE_GRUPO}, "n_exactos": int(g.n_exactos),
                              "mediana_log10": round(g.mediana_log, 3),
                              "ref_log10": None if ref_log is None else round(ref_log, 3)}])
        if ref_log is None:
            regla, f = "sin_referencia", None
        else:
            d = g.mediana_log - ref_log
            info["d"] = round(d, 3)
            if abs(d + SALTO_LOG) <= TOLERANCIA_LOG:
                regla, f = "unidad_grupo_x1000", 1000.0
            elif abs(d - SALTO_LOG) <= TOLERANCIA_LOG:
                regla, f = "unidad_grupo_div1000", 0.001
            else:
                continue
        reg.agregar(ETAPA, regla, int(g.n_filas), info)
        registradas[regla] += 1
        if f is None:
            continue
        mask = candidatas.copy()
        for c in CLAVE_GRUPO:
            mask &= out[c] == getattr(g, c)
        out.loc[mask, "valor"] = out.loc[mask, "valor"] * f
        out.loc[mask, "ld"] = out.loc[mask, "ld"] * f
        out.loc[mask, "unidad_corregida"] = True

    for regla, n in registradas.items():
        if n == 0:
            reg.agregar(ETAPA, regla, 0)


def armonizar(df: pd.DataFrame, cat: Catalogos, reg: Registro) -> pd.DataFrame:
    out = df.copy()
    out["matriz_original"] = out["matriz"]
    out["unidad_original"] = out["unidad"].astype(str).str.strip()
    out["valor_original_parseado"] = out["valor"]
    out["ld_original_parseado"] = out["ld"]
    out["excluida"] = False
    out["motivo_exclusion"] = ""
    out["unidad_corregida"] = False

    _corregir_matriz(out, cat, reg)
    _convertir_unidad_y_forma(out, cat, reg)
    _corregir_unidad_grupo(out, cat, reg)
    return out
