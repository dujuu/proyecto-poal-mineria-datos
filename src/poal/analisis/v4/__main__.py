"""`uv run python -m poal.analisis.v4 [--rapido]`: escribe resultados/v4/."""
import argparse

from poal.analisis.v4.ejecutar import ejecutar

parser = argparse.ArgumentParser(prog="python -m poal.analisis.v4")
parser.add_argument("--rapido", action="store_true",
                    help="menos remuestreos (bootstrap y permutaciones); solo para pruebas")
ejecutar(rapido=parser.parse_args().rapido)
