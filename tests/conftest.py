import pandas as pd
import pytest

COLUMNAS_ORIGINALES = [
    "region", "provincia", "comuna", "cod_estacion", "nombre", "latitud",
    "longitud", "fecha", "cuerpo_agua", "profundidad", "matriz", "semestre",
    "laboratorio", "cod_informe", "parametro", "indicador", "valor_lab",
    "valor_criterio", "unidad",
]

DEFECTOS = {
    "region": "Arica y Parinacota",
    "provincia": "Arica",
    "comuna": "Arica",
    "cod_estacion": "010-A-Ar",
    "nombre": "Desembocadura Río Lluta",
    "latitud": "-18.416667",
    "longitud": "-70.325000",
    "fecha": "2010-10-15",
    "cuerpo_agua": "ARICA",
    "profundidad": "0.0",
    "matriz": "Agua de Mar",
    "semestre": "2",
    "laboratorio": "SGS",
    "cod_informe": "SGS_000001",
    "parametro": "Cobre Total",
    "indicador": "Metales y metaloides",
    "valor_lab": "1.2",
    "valor_criterio": "1.2",
    "unidad": "ug/L",
}


def _hacer_filas(n=1, **overrides):
    """DataFrame de n filas con las 19 columnas originales (todas str).

    Cada override puede ser un escalar (se repite) o una lista de largo n.
    """
    datos = {}
    for col in COLUMNAS_ORIGINALES:
        v = overrides.get(col, DEFECTOS[col])
        datos[col] = list(v) if isinstance(v, (list, tuple)) else [v] * n
    desconocidas = set(overrides) - set(COLUMNAS_ORIGINALES)
    assert not desconocidas, f"columnas desconocidas: {desconocidas}"
    largos = {len(v) for v in datos.values()}
    assert len(largos) == 1, "overrides de distinto largo"
    return pd.DataFrame(datos, dtype=object)


@pytest.fixture
def df_crudo_mini():
    """Devuelve el constructor hacer_filas(**overrides) -> DataFrame."""
    def hacer_filas(**overrides):
        n = max(
            (len(v) for v in overrides.values() if isinstance(v, (list, tuple))),
            default=1,
        )
        return _hacer_filas(n, **overrides)
    return hacer_filas


@pytest.fixture
def hacer_filas(df_crudo_mini):
    """Alias de df_crudo_mini con el nombre usado en los briefs."""
    return df_crudo_mini


@pytest.fixture(scope="session")
def cat():
    from poal.catalogos import cargar_catalogos
    return cargar_catalogos()


@pytest.fixture(scope="session")
def corrida_v3(tmp_path_factory):
    """(carpeta de resultados, vista larga, rutas de entrada) de ejecutar(rapido=True) sobre
    la fixture sintética de analisis/v3/corrida.py; se genera una sola vez por sesión."""
    from analisis.v3.corrida import generar_corrida
    return generar_corrida(tmp_path_factory.mktemp("v3"))


def R():
    """Atajo: Registro() vacío."""
    from poal.registro import Registro
    return Registro()


def parsear(df):
    """Atajo: E1 con un Registro descartable."""
    from poal.e1_parseo import parsear_valores
    return parsear_valores(df, R())
