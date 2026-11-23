"""Escenarios de censura deterministas (spec-analisis, RQ4)."""
import pandas as pd

from poal.analisis.config import ESCENARIOS, SEMILLA
from poal.e6_censura import aplicar_censura

UMBRAL_BINARIO = 0.70
_DETERMINISTAS = ("ld", "ld2", "ldraiz2", "na")


def fraccion_censura(muestras: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    """Conteos de censura por variable; `n` cuenta solo filas medidas (v__cens no nulo)."""
    filas = []
    for v in variables:
        cens = muestras[f"{v}__cens"]
        n = int(cens.notna().sum())
        n_izq = int((cens == "izq").sum())
        col_ni = f"{v}__ldni"
        n_ni = int((muestras[col_ni] == True).sum()) if col_ni in muestras else 0  # noqa: E712
        filas.append(dict(variable=v, n=n, n_izq=n_izq, n_der=int((cens == "der").sum()),
                          pct_izq=n_izq / n if n else 0.0, n_ld_no_informativo=n_ni))
    return pd.DataFrame(filas, columns=["variable", "n", "n_izq", "n_der", "pct_izq",
                                        "n_ld_no_informativo"])


def variables_binarias(frac: pd.DataFrame, umbral: float = UMBRAL_BINARIO) -> list[str]:
    return frac.loc[frac["pct_izq"] > umbral, "variable"].tolist()


def imputar_estocastica(muestras: pd.DataFrame, variables: list[str], semilla: int) -> pd.DataFrame:
    raise NotImplementedError("Tarea 4")


def aplicar_escenario(muestras: pd.DataFrame, escenario: str, variables: list[str],
                      binarias: list[str], replica: int = 0, semilla: int = SEMILLA) -> pd.DataFrame:
    if escenario not in ESCENARIOS:
        raise ValueError(f"escenario desconocido: {escenario!r}; válidos: {list(ESCENARIOS)}")
    if escenario == "estocastica":
        return imputar_estocastica(muestras, variables, semilla + replica)
    out = muestras.copy()
    for v in variables:
        metodo = escenario
        if escenario == "binario":
            metodo = "binario" if v in binarias else "ld2"
        res = aplicar_censura(out[f"{v}__valor"], out[f"{v}__ld"], out[f"{v}__cens"], metodo)
        col_ni = f"{v}__ldni"
        if col_ni in out:
            res[(out[col_ni] == True).to_numpy()] = float("nan")  # noqa: E712
        out[v] = res.astype(float)
    return out
