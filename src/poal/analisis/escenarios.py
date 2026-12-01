"""Escenarios de censura deterministas (spec-analisis, RQ4; spec-analisis-v3 §3)."""
import numpy as np
import pandas as pd

from poal.analisis.config import ESCENARIOS, SEMILLA
from poal.e6_censura import aplicar_censura

UMBRAL_BINARIO = 0.70
_DETERMINISTAS = ("ld", "ld2", "ldraiz2", "na")
PERCENTIL_LD_COMUN = 95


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


def recensurar(valor: pd.Series, ld: pd.Series, censura: pd.Series, ld_comun: float) -> pd.Series:
    """Re-censura a un LD común: exactos < ld_comun y censurados con ld <= ld_comun pasan a
    ld_comun/2; censurados con ld > ld_comun (o sin ld) pasan a NaN. 'der' y exactos >= ld_comun
    no cambian; los exactos sin valor siguen en NaN."""
    v = pd.Series(valor).astype(float)
    ld = pd.Series(ld, index=v.index).astype(float)
    censura = pd.Series(censura, index=v.index)
    izq = censura == "izq"
    bajo = ((censura == "ninguna") & (v < ld_comun)) | (izq & (ld <= ld_comun))
    res = v.where(~izq, np.nan)
    return res.mask(bajo, ld_comun / 2).astype(float)


def ld_comun(ld: pd.Series, censura: pd.Series, ldni: pd.Series | None = None) -> float:
    """Percentil 95 de los LD de las filas 'izq' (NaN si no hay). Excluye las filas con `ldni`
    (LD no informativo): valen NaN en todos los escenarios y sus LD altos degenerarían la
    referencia (Ruling R14)."""
    usar = (pd.Series(censura) == "izq").to_numpy()
    if ldni is not None:
        usar &= ~(pd.Series(ldni) == True).to_numpy(dtype=bool, na_value=False)  # noqa: E712
    lds = pd.Series(ld)[usar].dropna()
    return float(np.percentile(lds, PERCENTIL_LD_COMUN)) if len(lds) else float("nan")


def valor_escenario(valor: pd.Series, ld: pd.Series, censura: pd.Series, escenario: str,
                    binaria: bool = False, ldni: pd.Series | None = None,
                    ld_com: float | None = None) -> pd.Series:
    """Valor de una serie (una variable) en un escenario determinista.

    `binario` vale 1/0 (detectado/no) solo si `binaria`; si no, cae en ld2. `recensura` usa
    `ld_com` (por defecto, `ld_comun` de la propia serie sin las filas `ldni`). Las filas con `ldni` quedan en NaN.
    """
    metodo = escenario
    if escenario == "binario":
        metodo = "binario" if binaria else "ld2"
    if metodo == "recensura":
        if ld_com is None:
            ld_com = ld_comun(ld, censura, ldni)
        res = recensurar(valor, ld, censura, ld_com)
    else:
        res = aplicar_censura(valor, ld, censura, metodo)
    if ldni is not None:
        res[(pd.Series(ldni) == True).to_numpy()] = float("nan")  # noqa: E712
    return res.astype(float)


def aplicar_escenario(muestras: pd.DataFrame, escenario: str, variables: list[str],
                      binarias: list[str], replica: int = 0, semilla: int = SEMILLA) -> pd.DataFrame:
    if escenario not in ESCENARIOS:
        raise ValueError(f"escenario desconocido: {escenario!r}; válidos: {list(ESCENARIOS)}")
    if escenario == "estocastica":
        return imputar_estocastica(muestras, variables, semilla + replica)
    out = muestras.copy()
    for v in variables:
        out[v] = valor_escenario(out[f"{v}__valor"], out[f"{v}__ld"], out[f"{v}__cens"],
                                 escenario, binaria=v in binarias,
                                 ldni=out.get(f"{v}__ldni"))
    return out
