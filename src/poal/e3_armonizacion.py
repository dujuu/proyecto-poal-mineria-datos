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
MIN_EXACTOS_REF = 10
MIN_DISTINTOS_REF = 3
MIN_GRUPOS_HERENCIA = 2
REGLAS_GRUPO = ["unidad_grupo_x1000", "unidad_grupo_div1000", "unidad_grupo_heredada",
                "sin_referencia", "referencia_degenerada", "fuera_de_ventana"]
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


def _aplicar_factor(out: pd.DataFrame, mask: pd.Series, f: float) -> None:
    out.loc[mask, "valor"] = out.loc[mask, "valor"] * f
    out.loc[mask, "ld"] = out.loc[mask, "ld"] * f
    out.loc[mask, "unidad_corregida"] = True


def _corregir_unidad_grupo(out: pd.DataFrame, cat: Catalogos, reg: Registro) -> None:
    """Corrige grupos (lab, variable, matriz, unidad_original) etiquetados con unidad errada (x1000).

    1. Referencia por (variable, matriz): mediana log10 de exactos SGS; válida solo con
       >= MIN_EXACTOS_REF exactos y >= MIN_DISTINTOS_REF valores distintos.
    2. Grupos con >= MIN_EXACTOS_GRUPO exactos: d = mediana - ref; |d+3|<=0,75 -> x1000,
       |d-3|<=0,75 -> /1000; |d|<=0,75 consistente; si no, `fuera_de_ventana`.
    3. Grupos chicos (< MIN_EXACTOS_GRUPO exactos) heredan el factor si el mismo
       (laboratorio_norm, unidad_original, familia) se corrigió con ese factor (y solo ese)
       en >= MIN_GRUPOS_HERENCIA grupos.
    Parámetros con aplicar_regla_escala=False quedan fuera.
    """
    escala = out["parametro"].map(cat.parametros.set_index("parametro")["aplicar_regla_escala"]).astype(bool)
    candidatas = ~out["excluida"] & escala
    exacto = candidatas & (out["censura"] == "ninguna") & (out["valor"] > 0)
    log_v = np.log10(out["valor"].where(exacto))

    es_ref = exacto & (out["laboratorio_norm"] == LAB_REFERENCIA)
    ref = log_v[es_ref].groupby([out.loc[es_ref, "variable"], out.loc[es_ref, "matriz"]]).agg(
        ["median", "size", "nunique"])

    sub = out.loc[candidatas, CLAVE_GRUPO + ["familia"]].assign(
        log_v=log_v[candidatas], exacto=exacto[candidatas])
    resumen = sub.groupby(CLAVE_GRUPO, sort=True).agg(
        familia=("familia", "first"), n_filas=("exacto", "size"), n_exactos=("exacto", "sum"),
        mediana_log=("log_v", "median"),
    ).reset_index()

    def mascara(g) -> pd.Series:
        m = candidatas.copy()
        for c in CLAVE_GRUPO:
            m &= out[c] == getattr(g, c)
        return m

    def info(g, **extra) -> pd.DataFrame:
        base = {c: getattr(g, c) for c in CLAVE_GRUPO}
        return pd.DataFrame([{**base, "n_exactos": int(g.n_exactos), **extra}])

    registradas = dict.fromkeys(REGLAS_GRUPO, 0)

    def registrar(regla: str, g, **extra) -> None:
        reg.agregar(ETAPA, regla, int(g.n_filas), info(g, **extra))
        registradas[regla] += 1

    corregidos: dict[tuple, list[float]] = {}
    grandes = resumen[resumen["n_exactos"] >= MIN_EXACTOS_GRUPO]
    for g in grandes.itertuples(index=False):
        clave_ref = (g.variable, g.matriz)
        if clave_ref not in ref.index:
            registrar("sin_referencia", g, mediana_log10=round(g.mediana_log, 3))
            continue
        r = ref.loc[clave_ref]
        if r["size"] < MIN_EXACTOS_REF or r["nunique"] < MIN_DISTINTOS_REF:
            registrar("referencia_degenerada", g, ref_n=int(r["size"]), ref_distintos=int(r["nunique"]))
            continue
        d = g.mediana_log - r["median"]
        detalle = dict(mediana_log10=round(g.mediana_log, 3), ref_log10=round(r["median"], 3), d=round(d, 3))
        if abs(d + SALTO_LOG) <= TOLERANCIA_LOG:
            regla, f = "unidad_grupo_x1000", 1000.0
        elif abs(d - SALTO_LOG) <= TOLERANCIA_LOG:
            regla, f = "unidad_grupo_div1000", 0.001
        elif abs(d) <= TOLERANCIA_LOG:
            continue  # consistente con la referencia
        else:
            registrar("fuera_de_ventana", g, **detalle)
            continue
        registrar(regla, g, **detalle)
        _aplicar_factor(out, mascara(g), f)
        corregidos.setdefault((g.laboratorio_norm, g.unidad_original, g.familia), []).append(f)

    herencia = {}
    for clave, factores in corregidos.items():
        distintos = set(factores)
        if len(distintos) == 1 and len(factores) >= MIN_GRUPOS_HERENCIA:
            herencia[clave] = factores[0]
    chicos = resumen[resumen["n_exactos"] < MIN_EXACTOS_GRUPO]
    for g in chicos.itertuples(index=False):
        f = herencia.get((g.laboratorio_norm, g.unidad_original, g.familia))
        if f is None:
            continue
        m = mascara(g)
        _aplicar_factor(out, m, f)
        out.loc[m, "unidad_corregida_heredada"] = True
        registrar("unidad_grupo_heredada", g, familia=g.familia, factor=f)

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
    out["unidad_corregida_heredada"] = False

    _corregir_matriz(out, cat, reg)
    _convertir_unidad_y_forma(out, cat, reg)
    _corregir_unidad_grupo(out, cat, reg)
    return out
