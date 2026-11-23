"""E1: parseo de valor_lab en operador, valor, LD y censura."""
import numpy as np
import pandas as pd

from poal.registro import Registro

ETAPA = "E1"
_CAMPOS = ["parametro", "valor_lab", "valor_criterio"]


def parsear_valores(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    out = df.copy()
    lab = out["valor_lab"].astype(str).str.strip()
    op = lab.str.extract(r"^([<>])")[0].fillna("=")
    num = pd.to_numeric(lab.str.replace(r"^[<>]\s*", "", regex=True), errors="coerce")
    malos = num.isna()
    if malos.any():
        raise ValueError(
            "valor_lab no parseable: " + ", ".join(repr(v) for v in lab[malos].unique()[:10])
        )
    crit = pd.to_numeric(out["valor_criterio"].astype(str).str.strip(), errors="coerce")

    # decimal perdido: solo en '=' y criterio/valor ~ 0,001
    with np.errstate(divide="ignore", invalid="ignore"):
        razon = crit / num
    corr = (op == "=") & ((razon - 0.001).abs() < 1e-6)

    valor = pd.Series(np.nan, index=out.index, dtype=float)
    ld = pd.Series(np.nan, index=out.index, dtype=float)
    valor[op == "="] = num[op == "="]
    valor[corr] = crit[corr]
    valor[op == ">"] = num[op == ">"]
    ld[op == "<"] = num[op == "<"]

    out["operador"] = op
    out["valor"] = valor
    out["ld"] = ld
    out["censura"] = op.map({"<": "izq", ">": "der", "=": "ninguna"})
    out["decimal_corregido"] = corr.astype(bool)

    for regla, mask in (
        ("censura_izq", op == "<"),
        ("censura_der", op == ">"),
        ("decimal_corregido", corr),
    ):
        reg.agregar(ETAPA, regla, int(mask.sum()), out.loc[mask, _CAMPOS])
    return out
