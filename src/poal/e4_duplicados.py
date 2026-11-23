"""E4: duplicados exactos y resolución de conflictos por clave de medición.

1. Duplicados exactos: idénticos en las 19 columnas originales (se ignora `id_fila`);
   se conserva la primera por `id_fila`. Se cuentan sobre todas las filas (incluidas las excluidas).
2. Conflictos: solo sobre filas no excluidas, clave (id_estacion, fecha, profundidad, matriz, variable).
   - censura 'der' presente (desviación deliberada de la regla "exacto gana": p. ej. coliformes ">1600"
     lleva información de excedencia que un exacto menor ocultaría): se conserva esa fila (la de mayor cota `valor`) y se descarta el resto (`conflicto_der`).
   - exactos y censurados 'izq': se descartan los censurados (`conflicto_exacto_vs_censurado`).
   - varios exactos: una fila con valor = mediana; `replicas` = nº de exactos. Las filas quitadas se
     registran en `replicas_mediana` (mismo `parametro` original) o `formas_equivalentes_fusionadas`
     (otro `parametro`, p. ej. Nitrato vs Nitrógeno Nitrato); `fusion_formas` marca la fila resultante.
   - solo censurados 'izq': se conserva el menor LD (`conflicto_censurados`).
Las filas excluidas pasan sin tocar. Cada fila final tiene `replicas` (int >= 1) e `ids_fusionados`
(id_fila de todas las demás filas absorbidas, incluidos duplicados exactos; "" si ninguna).
"""
import pandas as pd

from poal.registro import Registro

ETAPA = "E4"
COLUMNAS_ORIGINALES = [
    "region", "provincia", "comuna", "cod_estacion", "nombre", "latitud",
    "longitud", "fecha", "cuerpo_agua", "profundidad", "matriz", "semestre",
    "laboratorio", "cod_informe", "parametro", "indicador", "valor_lab",
    "valor_criterio", "unidad",
]
CLAVE = ["id_estacion", "fecha", "profundidad", "matriz", "variable"]
REGLAS = ["duplicados_exactos", "conflicto_exacto_vs_censurado", "conflicto_censurados",
          "replicas_mediana", "conflicto_der", "formas_equivalentes_fusionadas"]
_EJ = ["id_fila", "id_estacion", "fecha", "profundidad", "matriz", "variable", "operador", "valor", "ld"]


def _ids(filas: pd.DataFrame) -> str:
    return ",".join(str(i) for i in sorted(filas["id_fila"]))


def _resolver_grupo(g: pd.DataFrame) -> tuple[pd.Series, dict[str, int]]:
    """Devuelve (fila sobreviviente, filas quitadas por regla) para un grupo de >1 filas."""
    g = g.sort_values("id_fila", kind="stable")
    der = g[g["censura"] == "der"]
    exa = g[g["censura"] == "ninguna"]
    izq = g[g["censura"] == "izq"]
    quitadas: dict[str, int] = {}
    replicas = 1
    if len(der):
        # en 'der' la cota inferior vive en `valor` (ld es NaN): se conserva la de mayor valor
        base = der.sort_values("valor", ascending=False, kind="stable").iloc[0].copy()
        quitadas["conflicto_der"] = len(g) - 1
    elif len(exa):
        base = exa.iloc[0].copy()
        replicas = len(exa)
        base["valor"] = exa["valor"].median()
        if len(izq):
            quitadas["conflicto_exacto_vs_censurado"] = len(izq)
        formas = exa["parametro"].nunique() - 1  # filas que son otra expresión de la misma magnitud
        if formas:
            quitadas["formas_equivalentes_fusionadas"] = formas
        if replicas - 1 - formas:
            quitadas["replicas_mediana"] = replicas - 1 - formas
    else:
        base = izq.sort_values("ld", kind="stable").iloc[0].copy()
        quitadas["conflicto_censurados"] = len(g) - 1
    base["replicas"] = replicas
    base["fusion_formas"] = g["parametro"].nunique() > 1
    base["ids_fusionados"] = _ids(g[g["id_fila"] != base["id_fila"]])
    return base, quitadas


def resolver_duplicados(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    out = df.copy()

    # 1. duplicados exactos (sobre todas las filas)
    ordenado = out.sort_values("id_fila", kind="stable")
    dup = ordenado.duplicated(subset=COLUMNAS_ORIGINALES, keep="first")
    ids_dup: dict = {}
    if dup.any():
        llave = ordenado[COLUMNAS_ORIGINALES].astype(str).agg("\x1f".join, axis=1)
        primera = ordenado.loc[~dup].assign(_k=llave[~dup]).set_index("_k")["id_fila"]
        for idx in ordenado.index[dup]:
            ids_dup.setdefault(primera[llave[idx]], []).append(ordenado.at[idx, "id_fila"])
    reg.agregar(ETAPA, "duplicados_exactos", int(dup.sum()), ordenado.loc[dup, _EJ])
    out = out.loc[~out["id_fila"].isin(ordenado.loc[dup, "id_fila"])]

    out["replicas"] = 1
    out["fusion_formas"] = False
    out["ids_fusionados"] = out["id_fila"].map(lambda i: ",".join(map(str, sorted(ids_dup.get(i, [])))))

    # 2. conflictos (solo filas no excluidas)
    activas = ~out["excluida"]
    tam = out.groupby(CLAVE, dropna=False, sort=False)["id_fila"].transform("size")
    multi = activas & (tam > 1)
    quitadas = {r: 0 for r in REGLAS[1:]}
    ejemplos: dict[str, list] = {r: [] for r in REGLAS[1:]}
    nuevas, quitar = [], []
    for _, g in out[multi].groupby(CLAVE, dropna=False, sort=False):
        fila, q = _resolver_grupo(g)
        # ids de filas absorbidas ahora + duplicados exactos ya absorbidos antes
        absorbidas = set(fila["ids_fusionados"].split(",")) | {i for x in g["ids_fusionados"] for i in x.split(",")}
        fila["ids_fusionados"] = ",".join(sorted(filter(None, absorbidas), key=int))
        for regla, n in q.items():
            quitadas[regla] += n
            ejemplos[regla].append(g.head(2))
        nuevas.append(fila)
        quitar.extend(g.index)
    out = out.drop(index=quitar)
    if nuevas:
        out = pd.concat([out, pd.DataFrame(nuevas)], ignore_index=False)
    out = out.sort_values("id_fila", kind="stable").reset_index(drop=True)
    out["replicas"] = out["replicas"].astype(int)
    out["fusion_formas"] = out["fusion_formas"].astype(bool)

    for regla in REGLAS[1:]:
        ej = pd.concat(ejemplos[regla])[_EJ] if ejemplos[regla] else None
        reg.agregar(ETAPA, regla, quitadas[regla], ej)
    return out
