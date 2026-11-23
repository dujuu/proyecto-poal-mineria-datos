"""E6: LD no informativo y escenarios de censura.

- `marcar_ld_no_informativo`: censura 'izq' con ld > P75 de los exactos (censura 'ninguna', valor
  no NaN) del mismo (variable, matriz, laboratorio_norm); las filas `excluida` no entran al
  cálculo del P75. Con menos de 5 exactos el grupo no es evaluable: False y se cuenta en
  `ld_sin_referencia`.
- `aplicar_censura`: sustitución por escenario (RQ4); el pipeline nunca sustituye valores.
"""
import numpy as np
import pandas as pd

from poal.registro import Registro

ETAPA = "E6"
GRUPO = ["variable", "matriz", "laboratorio_norm"]
MIN_EXACTOS_P75 = 5
METODOS_CENSURA = ("ld", "ld2", "ldraiz2", "binario", "na")
_EJ = ["id_fila", "id_estacion", "fecha", "matriz", "variable", "laboratorio_norm", "valor", "ld"]


def marcar_ld_no_informativo(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    out = df.copy()
    exacta = (out["censura"] == "ninguna") & out["valor"].notna() & ~out["excluida"].astype(bool)
    claves = [out[c] for c in GRUPO]
    ref = out["valor"].where(exacta)
    g = ref.groupby(claves, dropna=False)
    n = g.transform("count")
    p75 = g.transform(lambda s: s.quantile(0.75))
    izq = (out["censura"] == "izq") & out["ld"].notna() & ~out["excluida"].astype(bool)
    evaluable = n >= MIN_EXACTOS_P75
    out["ld_no_informativo"] = (izq & evaluable & (out["ld"] > p75)).astype(bool)
    sin_ref = izq & ~evaluable
    reg.agregar(ETAPA, "ld_no_informativo", int(out["ld_no_informativo"].sum()),
                out.loc[out["ld_no_informativo"], _EJ])
    reg.agregar(ETAPA, "ld_sin_referencia", int(sin_ref.sum()), out.loc[sin_ref, _EJ])
    return out


def aplicar_censura(valor: pd.Series, ld: pd.Series, censura: pd.Series, metodo: str) -> pd.Series:
    if metodo not in METODOS_CENSURA:
        raise ValueError(f"método de censura desconocido: {metodo!r}; válidos: {list(METODOS_CENSURA)}")
    valor = pd.Series(valor)
    ld = pd.Series(ld, index=valor.index)
    censura = pd.Series(censura, index=valor.index)
    v = valor.astype(float)
    izq = censura == "izq"
    anulada = (censura == "ninguna") & v.isna()
    if metodo == "binario":
        res = pd.Series(np.where(izq, 0.0, 1.0), index=v.index)
        res[censura.isna()] = np.nan  # celda no medida
    else:
        sust = {"ld": ld, "ld2": ld / 2, "ldraiz2": ld / np.sqrt(2), "na": np.nan}[metodo]
        res = v.where(~izq, sust)
    res = res.astype(float)
    res[anulada] = np.nan
    return res
