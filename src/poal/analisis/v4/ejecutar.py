"""Orquestador del análisis v4: EDA, P1, P2, P3 (vigilancia) y el análisis de tendencias
(calidad de datos, carpeta `p3/` por historia); escribe resultados/v4/ y meta.json.

Cada módulo de pregunta carga sus propias entradas (la carga es barata frente al cálculo);
todo es determinista con `SEMILLA`. `rapido` reduce solo el bootstrap de P1 y las
permutaciones de P2 (para pruebas); la corrida oficial usa los valores completos.
"""
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

from poal.analisis.config import SEMILLA
from poal.analisis.resultados import _sha256, _version, guardar_json
from poal.analisis.v3.lluvia import ARCHIVO_CR2
from poal.analisis.v4 import p1_clasificacion, p2_asociacion, p3_tendencias, p3_vigilancia
from poal.analisis.v4.metacaracteristicas import generar_eda
from poal.rutas import CR2, CRUDO, LARGA, RESULTADOS

ENTRADAS: dict[str, Path] = {
    LARGA.name: LARGA,
    ARCHIVO_CR2: CR2 / ARCHIVO_CR2,
    CRUDO.name: CRUDO,
}
VERSIONES = ("pandas", "numpy", "scipy", "statsmodels", "scikit-learn", "mlxtend", "pyarrow")
B_RAPIDO, N_PERM_RAPIDO = 30, 20


def _meta(rapido: bool, inicio: float, b: int, n_perm: int) -> dict:
    return {
        "semilla": SEMILLA,
        "rapido": rapido,
        "parametros": {"bootstrap_p1": b, "permutaciones_p2": n_perm},
        "versiones": {"python": platform.python_version(),
                      **{p: _version(p) for p in VERSIONES}},
        "entradas": {nombre: _sha256(Path(ruta)) for nombre, ruta in ENTRADAS.items()},
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "duracion_s": round(time.perf_counter() - inicio, 1),
    }


def ejecutar(rapido: bool = False, salida: Path = RESULTADOS / "v4") -> None:
    """Corre EDA, P1, P2, P3 y tendencias; escribe `salida/{eda,p1,p2,vigilancia,p3}/` y
    `salida/meta.json`.

    `conclusiones.md` lo escribe el equipo a mano y no se toca aquí.
    """
    inicio = time.perf_counter()
    salida = Path(salida)
    b = B_RAPIDO if rapido else p1_clasificacion.B_BOOTSTRAP
    n_perm = N_PERM_RAPIDO if rapido else p2_asociacion.N_PERMUTACIONES
    generar_eda(salida / "eda")
    p1_clasificacion.ejecutar_p1(salida / "p1", b=b)
    p2_asociacion.ejecutar_p2(salida / "p2", n_perm=n_perm)
    p3_vigilancia.ejecutar_p3(salida / "vigilancia", b=b)
    p3_tendencias.ejecutar_p3(salida / "p3")
    guardar_json(_meta(rapido, inicio, b, n_perm), salida / "meta.json")
