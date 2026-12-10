# Receta de PyInstaller para POAL.exe (modo carpeta). Se corre desde la raíz del repo:
#   pyinstaller empaquetado/poal_app.spec
# Las páginas de Streamlit se ejecutan como scripts, así que PyInstaller no ve sus imports:
# se declaran en `ocultos`.
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

RAIZ = Path(SPECPATH).parent

datos = [
    (str(RAIZ / "app"), "app"),
    (str(RAIZ / "resultados" / "v4"), "resultados/v4"),
    (str(RAIZ / "data" / "processed"), "data/processed"),
]
datos += collect_data_files("streamlit")
datos += collect_data_files("plotly")
for paquete in ("streamlit", "pandas", "plotly", "pyarrow", "numpy", "altair"):
    datos += copy_metadata(paquete)

ocultos = [
    "plotly.express",
    "plotly.graph_objects",
    "pyarrow.parquet",
    "poal.rutas",
    "poal.analisis.v3.excedencias",
    "poal.analisis.v4.p3_tendencias",
]
ocultos += collect_submodules("streamlit")

a = Analysis(
    [str(RAIZ / "empaquetado" / "ejecutar_app.py")],
    pathex=[str(RAIZ / "src")],
    datas=datos,
    hiddenimports=ocultos,
    excludes=["sklearn", "statsmodels", "shap", "mlxtend", "seaborn", "matplotlib",
               "kaleido", "pyvis", "IPython", "pytest", "tkinter"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="POAL",
    console=True,
)
coll = COLLECT(exe, a.binaries, a.datas, name="POAL")
