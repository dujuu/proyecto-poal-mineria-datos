"""Rutas del proyecto, relativas a la raíz del repositorio."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CRUDO = RAIZ / "data" / "raw" / "calidad-de-aguas_-sedimentos-y-biota.csv"
CATALOGOS = RAIZ / "catalogos"
PROCESADOS = RAIZ / "data" / "processed"
RESULTADOS = RAIZ / "resultados"
MODELOS = RAIZ / "modelos"
APP = RAIZ / "app"
MUESTRAS = PROCESADOS / "muestras.csv"
LARGA = PROCESADOS / "mediciones_limpias.csv"
CR2 = RAIZ.parent / "datos_externos" / "cr2_prdaily_2018" / "cr2_prDaily_2018_ghcn"
