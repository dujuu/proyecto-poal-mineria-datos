"""Lluvia previa a cada muestra desde los pluviómetros diarios de CR2 (spec-analisis-v3 §2)."""
from pathlib import Path

import numpy as np
import pandas as pd

from poal.rutas import CR2

ARCHIVO_CR2 = "cr2_prDaily_2018_ghcn.txt"
FILAS_METADATOS = 14
FALTANTE = -9999
RADIO_KM = 30
ALTURA_MAX = 500
VENTANAS = (1, 3, 7)
UMBRAL_LLUVIA_MM = 1.0
RADIO_TIERRA_KM = 6371.0


def cargar_cr2(directorio: Path = CR2, desde: str = "1992-12-01", hasta: str = "2017-12-31",
               altura_max: float = ALTURA_MAX) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(pr, estaciones) de los pluviómetros con altura <= altura_max entre `desde` y `hasta`.

    `pr` tiene índice `fecha` y una columna por pluviómetro, con el código sin ceros a la
    izquierda, en float32 y con -9999 como NaN. `estaciones` trae `codigo, nombre, altura,
    latitud, longitud` en el mismo orden de las columnas de `pr`. Los metadatos salen de las
    filas de encabezado del propio archivo de series. Se leen solo las columnas y las filas
    necesarias.
    """
    ruta = Path(directorio) / ARCHIVO_CR2
    meta = pd.read_csv(ruta, header=None, nrows=FILAS_METADATOS + 1, index_col=0, dtype=str).T
    altura = pd.to_numeric(meta["altura"], errors="coerce")
    elegidas = meta[(altura <= altura_max).to_numpy()]
    codigos_crudos = elegidas["codigo_estacion"].tolist()
    codigos = [c.lstrip("0") or "0" for c in codigos_crudos]
    estaciones = pd.DataFrame({
        "codigo": codigos,
        "nombre": elegidas["nombre"].to_numpy(),
        "altura": pd.to_numeric(elegidas["altura"]).to_numpy(),
        "latitud": pd.to_numeric(elegidas["latitud"]).to_numpy(),
        "longitud": pd.to_numeric(elegidas["longitud"]).to_numpy(),
    })

    omitir_metadatos = range(1, FILAS_METADATOS + 1)
    fechas = pd.to_datetime(pd.read_csv(ruta, skiprows=omitir_metadatos, usecols=[0],
                                        dtype=str).iloc[:, 0])
    dentro = np.flatnonzero((fechas >= pd.Timestamp(desde)) & (fechas <= pd.Timestamp(hasta)))
    if len(dentro) == 0:
        pr = pd.DataFrame(columns=codigos, index=pd.DatetimeIndex([], name="fecha"),
                          dtype="float32")
        return pr, estaciones
    primera, ultima = dentro[0], dentro[-1]
    posiciones = [0, *elegidas.index]
    pr = pd.read_csv(
        ruta, skiprows=range(1, FILAS_METADATOS + 1 + primera), nrows=ultima - primera + 1,
        usecols=posiciones, index_col=0, na_values=[FALTANTE],
        dtype={c: "float32" for c in codigos_crudos},
    )
    pr.columns = codigos
    pr.index = pd.DatetimeIndex(pd.to_datetime(pr.index), name="fecha")
    return pr, estaciones


def _acumulados(pr: pd.DataFrame, ventanas: tuple[int, ...]) -> dict[int, pd.DataFrame]:
    """Para cada w, la suma de los w días anteriores (sin el día mismo); NaN si falta alguno.

    La suma se hace en float64 y se redondea a 3 decimales para que 0.9 + 0.1 mm no quede
    bajo 1 mm por el error de float32.
    """
    diario = pr.astype("float64").asfreq("D")
    suma = pd.DataFrame(0.0, index=diario.index, columns=diario.columns)
    salida = {}
    for rezago in range(1, max(ventanas) + 1):
        suma = suma + diario.shift(rezago)
        if rezago in ventanas:
            salida[rezago] = suma.round(3).astype("float32")
    return salida


def _distancias_km(lat: np.ndarray, lon: np.ndarray, lat_p: np.ndarray,
                   lon_p: np.ndarray) -> np.ndarray:
    """Haversine entre cada punto (filas) y cada pluviómetro (columnas), en km."""
    f1, f2 = np.radians(lat)[:, None], np.radians(lat_p)[None, :]
    dl = np.radians(lon_p)[None, :] - np.radians(lon)[:, None]
    a = np.sin((f2 - f1) / 2) ** 2 + np.cos(f1) * np.cos(f2) * np.sin(dl / 2) ** 2
    return 2 * RADIO_TIERRA_KM * np.arcsin(np.sqrt(a))


def asignar_lluvia(tabla: pd.DataFrame, pr: pd.DataFrame, estaciones: pd.DataFrame,
                   radio_km: float = RADIO_KM,
                   ventanas: tuple[int, ...] = VENTANAS) -> pd.DataFrame:
    """Agrega `pluviometro, dist_km` y `pr{w}` (mm de los w días previos, sin el día de la muestra).

    Cada fila toma el pluviómetro más cercano dentro de `radio_km` que tenga las sumas de
    todas las ventanas sin NaN en su fecha. Si ninguno cumple, las columnas nuevas quedan en NaN.
    """
    ubicacion = estaciones.drop_duplicates("codigo").set_index("codigo")
    codigos = np.array([c for c in pr.columns if c in ubicacion.index], dtype=object)
    pr = pr[list(codigos)]
    acum = _acumulados(pr, tuple(ventanas))
    n = len(tabla)

    posicion = acum[ventanas[0]].index.get_indexer(pd.DatetimeIndex(tabla["fecha"]))
    sin_fecha = posicion < 0
    valores = {}
    for w in ventanas:
        v = acum[w].to_numpy()[posicion]
        v[sin_fecha] = np.nan
        valores[w] = v
    completo = np.logical_and.reduce([~np.isnan(v) for v in valores.values()])

    dist = _distancias_km(tabla["latitud"].to_numpy(float), tabla["longitud"].to_numpy(float),
                          ubicacion.loc[codigos, "latitud"].to_numpy(float),
                          ubicacion.loc[codigos, "longitud"].to_numpy(float))
    candidatas = np.where((dist <= radio_km) & completo, dist, np.inf)
    elegida = candidatas.argmin(axis=1)
    fila = np.arange(n)
    mejor = candidatas[fila, elegida]
    hay = np.isfinite(mejor)

    salida = tabla.copy()
    salida["pluviometro"] = pd.Series(codigos[elegida], index=tabla.index,
                                      dtype=object).where(hay)
    salida["dist_km"] = np.where(hay, mejor, np.nan)
    for w in ventanas:
        salida[f"pr{w}"] = np.where(hay, valores[w][fila, elegida].astype("float64"), np.nan).round(3)
    return salida


def sesgo_muestreo(tabla_con_lluvia: pd.DataFrame, pr: pd.DataFrame, ventana: int = 3,
                   umbral_mm: float = UMBRAL_LLUVIA_MM) -> pd.DataFrame:
    """Compara, por macrozona, la fracción de muestras con lluvia con la climatología.

    Una muestra "con lluvia" tiene `pr{ventana}` >= umbral_mm. La climatología es la fracción
    de días con lluvia con esa misma definición en el mismo pluviómetro y el mismo mes de cada
    muestra, promediada sobre las muestras de la macrozona. Si el muestreo fuera independiente
    del tiempo, ambas columnas coincidirían.
    """
    acum = _acumulados(pr, (ventana,))[ventana]
    llovio_dia = (acum >= umbral_mm).astype("float32").where(acum.notna())
    clima = llovio_dia.groupby(llovio_dia.index.month).mean().reindex(range(1, 13))

    pr_muestra = tabla_con_lluvia[f"pr{ventana}"]
    observado = (pr_muestra >= umbral_mm).astype(float).where(pr_muestra.notna())
    col = clima.columns.get_indexer(tabla_con_lluvia["pluviometro"])
    mes = pd.DatetimeIndex(tabla_con_lluvia["fecha"]).month.to_numpy() - 1
    esperado = np.where(col >= 0, clima.to_numpy()[mes, col], np.nan)

    por_muestra = pd.DataFrame({
        "macrozona": tabla_con_lluvia["macrozona"].to_numpy(),
        "frac_muestras_con_lluvia": observado.to_numpy(),
        "frac_dias_con_lluvia_climatologia": esperado,
    })
    return por_muestra.groupby("macrozona", as_index=False).mean()
