"""Constantes con nombre y configuración de los análisis (spec-analisis §0, §11)."""
from dataclasses import dataclass, replace

SEMILLA = 20261123
ESCENARIOS = ("ld", "ld2", "ldraiz2", "binario", "na", "estocastica", "recensura")
REFERENCIA = "ld2"

PERIODOS: dict[str, tuple[int, int]] = {
    "P0a": (1993, 1996),
    "P0b": (1997, 2001),
    "P1": (2002, 2005),
    "P2": (2006, 2009),
    "P3": (2010, 2013),
    "P4": (2014, 2017),
    "P5": (2019, 2023),
}


@dataclass(frozen=True)
class ConfigAnalisis:
    # RQ1
    k_min: int = 2
    k_max: int = 8
    min_tam_cluster: int = 5
    b_bootstrap: int = 200
    n_permutaciones: int = 9999
    # RQ2
    n_perm_reglas: int = 999
    soporte_min: float = 0.05
    confianza_min: float = 0.6
    soporte_raro: float = 0.01
    conteo_min_raro: int = 10
    largo_max_itemset: int = 4
    mejora_min: float = 0.05
    # RQ3
    pliegues: int = 5
    repeticiones_cv: int = 10
    pliegues_internos: int = 3
    sensibilidad_objetivo: float = 0.5
    # RQ4 / escenarios
    umbral_censura_binario: float = 0.70
    n_replicas_estocastica: int = 5

    @classmethod
    def rapida(cls) -> "ConfigAnalisis":
        """Copia con costos reducidos, para tests."""
        return replace(cls(), b_bootstrap=10, n_permutaciones=99, n_perm_reglas=49,
                       repeticiones_cv=2, n_replicas_estocastica=2)
