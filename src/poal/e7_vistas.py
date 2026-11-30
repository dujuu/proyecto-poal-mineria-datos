"""E7: vistas minables.

- `vista_larga`: una fila por medición, sin las filas excluidas en E3 (las anuladas conservan sus banderas).
- `vista_muestras`: una fila por muestra = (id_estacion, fecha) de agua de mar en su capa más somera
  (profundidad numérica mínima; la profundidad vacía cuenta solo si no hay ninguna numérica ese día).
  Por variable: `{variable}__valor`, `__ld`, `__cens`, y las banderas `__ldni` (ld_no_informativo),
  `__red` (redundante), `__recl` (reclasificado_ld); NaN si no se midió.
- `vista_larga` incluye `profundidad_m` (float), `latitud`, `longitud` (float) y `comuna`.
"""
import pandas as pd

MATRIZ_MAR = "Agua de Mar"
ORIGINALES = ["id_fila", "cod_estacion", "parametro", "unidad", "valor_lab", "cod_informe"]
DERIVADAS = [
    "operador", "valor", "ld", "censura", "variable", "analito", "fraccion", "familia",
    "unidad_canonica", "matriz", "matriz_original", "excluida", "motivo_exclusion",
    "id_estacion", "id_sitio", "comuna", "profundidad", "profundidad_m", "latitud", "longitud", "tipo_sitio", "macrozona", "tipo_cuerpo", "grupo_validacion",
    "zona_sacrificio", "coord_dudosa", "cuerpo_agua", "fecha", "anio", "mes", "anio_campana",
    "campana", "mes_atipico", "fecha_aproximada", "temporada", "ventana_principal", "laboratorio_norm", "era_lab",
    "replicas", "ids_fusionados", "fusion_formas", "escala", "reclasificado_ld", "imposible",
    "cero_relleno", "redundante", "unidad_incierta", "ld_no_informativo", "unidad_corregida",
    "unidad_corregida_heredada", "decimal_corregido",
]
COLUMNAS_LARGA = ORIGINALES + DERIVADAS
CONTEXTO = ["id_estacion", "cuerpo_agua", "grupo_validacion", "tipo_sitio", "zona_sacrificio",
            "macrozona", "coord_dudosa", "id_sitio", "fecha_aproximada", "latitud", "longitud", "fecha", "campana", "temporada",
            "laboratorio_norm", "ventana_principal"]


def vista_larga(df: pd.DataFrame) -> pd.DataFrame:
    d = df.loc[~df["excluida"].astype(bool)].copy()
    d["profundidad_m"] = pd.to_numeric(d["profundidad"], errors="coerce").astype(float)
    d["latitud"] = pd.to_numeric(d["latitud"], errors="coerce").astype(float)
    d["longitud"] = pd.to_numeric(d["longitud"], errors="coerce").astype(float)
    return d[COLUMNAS_LARGA].reset_index(drop=True)


def _capa_somera(d: pd.DataFrame) -> pd.DataFrame:
    d = d.assign(_prof=pd.to_numeric(d["profundidad"], errors="coerce"))
    clave = [d["id_estacion"], d["fecha"]]
    minima = d["_prof"].groupby(clave).transform("min")  # NaN si el día solo tiene vacías
    return d[(d["_prof"] == minima) | (minima.isna() & d["_prof"].isna())]


def vista_muestras(df: pd.DataFrame) -> pd.DataFrame:
    d = df[(df["matriz"] == MATRIZ_MAR) & ~df["excluida"].astype(bool)]
    nulos = d["id_estacion"].isna() | d["fecha"].isna()
    if nulos.any():
        raise ValueError(f"id_estacion o fecha nulos en filas id_fila={d.loc[nulos, 'id_fila'].tolist()[:10]}")
    d = _capa_somera(d).copy()
    d["id_muestra"] = d["id_estacion"].astype(str) + "|" + d["fecha"].dt.strftime("%Y-%m-%d")

    dup = d.duplicated(["id_muestra", "variable"], keep=False)
    if dup.any():
        claves = sorted(set(zip(d.loc[dup, "id_muestra"], d.loc[dup, "variable"])))
        raise ValueError(f"más de una fila por (muestra, variable): {claves[:10]} ({len(claves)} claves)")

    sufijo = {"valor": "valor", "ld": "ld", "censura": "cens", "ld_no_informativo": "ldni",
              "redundante": "red", "reclasificado_ld": "recl"}
    ancho = d.pivot(index="id_muestra", columns="variable", values=list(sufijo))
    ancho.columns = [f"{v}__{sufijo[t]}" for t, v in ancho.columns]
    for c in ancho.columns:
        if c.endswith(("__valor", "__ld")):
            ancho[c] = ancho[c].astype(float)
        elif c.endswith(("__ldni", "__red", "__recl")):
            # bool donde se midió, NaN donde no (dtype object)
            ancho[c] = ancho[c].map(lambda x: x if pd.isna(x) else bool(x)).astype(object)
    ancho = ancho[sorted(ancho.columns)]

    d["latitud"] = pd.to_numeric(d["latitud"], errors="coerce")
    d["longitud"] = pd.to_numeric(d["longitud"], errors="coerce")
    distintos = d.groupby("id_muestra")[CONTEXTO].nunique(dropna=True)
    malas = distintos.gt(1)
    if malas.to_numpy().any():
        detalle = [(m, c) for c in CONTEXTO for m in malas.index[malas[c]]]
        raise ValueError(f"contexto no constante dentro de la muestra (muestra, columna): "
                         f"{detalle[:10]} ({len(detalle)} casos)")
    ctx = d.groupby("id_muestra", sort=True).agg(
        {**{c: "first" for c in CONTEXTO}, "_prof": "first"})
    ctx = ctx.rename(columns={"_prof": "profundidad_muestra"})
    ctx["profundidad_muestra"] = ctx["profundidad_muestra"].astype(float)
    ctx["es_superficie_0m"] = ctx["profundidad_muestra"] == 0

    out = ctx.join(ancho).sort_index()
    out.index.name = "id_muestra"
    out = out.reset_index()
    return out[["id_muestra"] + [c for c in out.columns if c != "id_muestra"]]
