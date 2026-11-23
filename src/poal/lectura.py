"""Lectura del CSV original del MMA y verificación de integridad."""
import hashlib
from pathlib import Path

import pandas as pd


def leer_original(ruta: Path) -> pd.DataFrame:
    """Lee el CSV original: todo como str, sin convertir vacíos a NaN (quedan como ""), con `id_fila` desde 1."""
    df = pd.read_csv(
        ruta,
        sep=";",
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=False,
    )
    df["id_fila"] = range(1, len(df) + 1)
    return df


def verificar_hash(ruta: Path, esperado: str) -> str:
    """Devuelve el sha256 del archivo; lanza ValueError si no coincide con `esperado`."""
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    obtenido = h.hexdigest()
    if obtenido != esperado.lower():
        raise ValueError(
            f"hash sha256 no coincide para {ruta}: esperado {esperado}, obtenido {obtenido}"
        )
    return obtenido
