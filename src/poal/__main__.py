"""CLI: `python -m poal` ejecuta el pipeline completo."""
from poal.pipeline import ejecutar
from poal.rutas import RAIZ

if __name__ == "__main__":
    r = ejecutar(docs=RAIZ / "docs")
    print(f"larga: {len(r['larga']):,} filas | muestras: {len(r['ancha']):,} | reglas: {len(r['registro'])}")
