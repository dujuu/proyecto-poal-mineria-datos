"""Lanzador de la app POAL v4 empaquetada (POAL.exe).

Arranca Streamlit con `app/Inicio.py` en un puerto libre y abre el navegador. Los
resultados (`resultados/v4/`) y los datos procesados (`data/processed/`) viajan dentro
del paquete; la app solo los lee.
"""
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path


def base() -> Path:
    """Carpeta con app/, resultados/ y data/: la del paquete o la raíz del repo."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[1]


def puerto_libre(desde: int = 8501, hasta: int = 8600) -> int:
    for puerto in range(desde, hasta):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", puerto)) != 0:
                return puerto
    raise RuntimeError("No hay un puerto libre entre 8501 y 8599.")


def apuntar_rutas(raiz: Path) -> None:
    """Hace que `poal.rutas` apunte a los datos del paquete antes de que la app lo importe."""
    from poal import rutas
    rutas.RAIZ = raiz
    rutas.PROCESADOS = raiz / "data" / "processed"
    rutas.MUESTRAS = rutas.PROCESADOS / "muestras.csv"
    rutas.LARGA = rutas.PROCESADOS / "mediciones_limpias.csv"
    rutas.RESULTADOS = raiz / "resultados"
    rutas.APP = raiz / "app"


def abrir_navegador_cuando_este_listo(puerto: int) -> None:
    url = f"http://localhost:{puerto}"
    for _ in range(120):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", puerto)) == 0:
                webbrowser.open(url)
                return
        time.sleep(0.5)


def main() -> None:
    raiz = base()
    os.environ["POAL_RESULTADOS"] = str(raiz / "resultados" / "v4")
    apuntar_rutas(raiz)
    puerto = puerto_libre()
    print(f"App POAL v4 en http://localhost:{puerto}  (cierra esta ventana para salir)")
    if os.environ.get("POAL_SIN_NAVEGADOR") != "1":
        threading.Thread(target=abrir_navegador_cuando_este_listo, args=(puerto,),
                         daemon=True).start()

    from streamlit.web import cli as stcli
    sys.argv = [
        "streamlit", "run", str(raiz / "app" / "Inicio.py"),
        "--global.developmentMode=false",
        "--server.headless=true",
        "--server.address=localhost",
        "--client.toolbarMode=minimal",
        f"--server.port={puerto}",
        "--server.fileWatcherType=none",
        "--browser.gatherUsageStats=false",
    ]
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()
