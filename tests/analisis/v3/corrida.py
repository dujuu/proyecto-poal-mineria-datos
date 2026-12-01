"""Corrida de `ejecutar(rapido=True)` sobre datos sintéticos, compartida por los tests de
resultados (test_ejecutar) y los de la app (test_app_smoke)."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analisis.v3.conftest import construir_cr2, construir_larga
from analisis.v3.test_robustez import _escenario
from poal.analisis.v3 import ejecutar as modulo

nan = np.nan


def larga_fixture() -> pd.DataFrame:
    """Coliformes con lluvia (escenario de robustez) y aceites con LD que baja (RQ2)."""
    filas, _, _ = _escenario(construir_cr2)
    for est in ("E1", "E2", "E3"):
        for i, anio in enumerate(range(2002, 2018)):
            for mes in (3, 9):
                filas.append(dict(id_estacion=est, cuerpo_agua=f"B{est}",
                                  fecha=f"{anio}-{mes:02d}-10", variable="aceites_grasas",
                                  valor=nan, ld=20.0 - i, censura="izq"))
    filas.append(dict(id_estacion="E1", fecha="2010-03-11", matriz="Sedimento",
                      variable="aceites_grasas", valor=nan, ld=5.0, censura="izq"))
    filas.append(dict(id_estacion="E1", fecha="2010-03-12", variable="aceites_grasas",
                      valor=3.0, excluida=True))
    larga = construir_larga(filas)
    larga["ld_no_informativo"] = False
    return larga


def generar_corrida(raiz: Path) -> tuple[Path, pd.DataFrame, dict[str, Path]]:
    """Corre el orquestador en modo rápido con las entradas sustituidas por la fixture.

    Devuelve (carpeta de resultados, vista larga usada, rutas de las entradas falsas).
    """
    larga = larga_fixture()
    _, pr, est = _escenario(construir_cr2)
    crudo = pd.DataFrame({"id_fila": larga["id_fila"], "valor_lab": "<1",
                          "valor_criterio": "0.5"})
    ruta_larga, ruta_cr2, ruta_crudo = (raiz / n for n in ("larga.csv", "cr2.txt", "crudo.csv"))
    for ruta, texto in ((ruta_larga, "larga"), (ruta_cr2, "cr2"), (ruta_crudo, "crudo")):
        ruta.write_text(texto, encoding="utf-8")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(modulo, "cargar_larga_rq2", lambda: larga.copy())
        mp.setattr(modulo, "cargar_cr2", lambda: (pr, est))
        mp.setattr(modulo, "cargar_crudo", lambda: crudo)
        mp.setattr(modulo, "ENTRADAS", {"mediciones_limpias.csv": ruta_larga,
                                        "cr2_prDaily_2018_ghcn.txt": ruta_cr2,
                                        "calidad-de-aguas.csv": ruta_crudo})
        mp.setattr(modulo, "MIN_N_RQ2", 10)
        salida = raiz / "resultados"
        modulo.ejecutar(rapido=True, salida=salida)
    return salida, larga, {"larga": ruta_larga, "cr2": ruta_cr2}
