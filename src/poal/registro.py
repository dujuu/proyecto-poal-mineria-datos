"""Registro de reglas aplicadas por el pipeline (etapa, regla, filas afectadas)."""
import pandas as pd

COLUMNAS = ["etapa", "regla", "n_filas", "ejemplos"]
MAX_EJEMPLOS = 3


def _resumir(ejemplos: pd.DataFrame | None) -> str:
    if ejemplos is None or len(ejemplos) == 0:
        return ""
    filas = []
    for _, fila in ejemplos.head(MAX_EJEMPLOS).iterrows():
        filas.append(", ".join(f"{k}={v}" for k, v in fila.items()))
    return " / ".join(filas)


class Registro:
    def __init__(self) -> None:
        self._entradas: list[dict] = []

    def agregar(
        self,
        etapa: str,
        regla: str,
        n_filas: int,
        ejemplos: pd.DataFrame | None = None,
    ) -> None:
        self._entradas.append(
            {
                "etapa": etapa,
                "regla": regla,
                "n_filas": int(n_filas),
                "ejemplos": _resumir(ejemplos),
            }
        )

    def a_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self._entradas, columns=COLUMNAS)

    def a_markdown(self) -> str:
        def celda(x) -> str:
            return str(x).replace("|", "\\|").replace("\n", " ")

        lineas = ["| etapa | regla | n_filas | ejemplos |", "|---|---|---|---|"]
        for e in self._entradas:
            lineas.append("| " + " | ".join(celda(e[c]) for c in COLUMNAS) + " |")
        return "\n".join(lineas) + "\n"
