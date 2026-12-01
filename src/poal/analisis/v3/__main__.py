"""`uv run python -m poal.analisis.v3 [--rapido]`: escribe resultados/v3/."""
import argparse

from poal.analisis.v3.ejecutar import ejecutar

parser = argparse.ArgumentParser(prog="python -m poal.analisis.v3")
parser.add_argument("--rapido", action="store_true",
                    help="solo se registra en meta.json; no cambia ningún cálculo")
ejecutar(rapido=parser.parse_args().rapido)
