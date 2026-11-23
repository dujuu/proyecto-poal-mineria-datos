"""Fixtures sintéticas de estructura conocida para los tests de poal.analisis."""
import numpy as np
import pandas as pd
import pytest

CONTEXTO = dict(
    id_estacion="010-A-Ar", grupo_validacion="ARICA", cuerpo_agua="ARICA",
    tipo_sitio="emisario", zona_sacrificio=False, macrozona="norte",
    fecha=pd.Timestamp("2010-10-15"), campana="2010-S2", temporada="resto",
    laboratorio_norm="SGS", ventana_principal=True, latitud=-18.47,
    longitud=-70.32, es_superficie_0m=True, profundidad_muestra=0.0,
    coord_dudosa=False, fecha_aproximada=False,
)


def construir_muestras(contexto: dict | None = None, **variables) -> pd.DataFrame:
    """Vista ancha con las convenciones de muestras.csv.

    Cada variable es una lista de tuplas (valor, ld, cens) con cens en
    {'ninguna', 'izq', 'der'}; genera v__valor, v__ld, v__cens, v__ldni,
    v__red y v__recl. Una fila por posición de la lista.
    """
    n = max((len(v) for v in variables.values()), default=1)
    ctx = {**CONTEXTO, **(contexto or {})}
    df = pd.DataFrame({k: [ctx[k]] * n if np.ndim(ctx[k]) == 0 else list(ctx[k])
                       for k in ctx})
    df.insert(0, "id_muestra", [f"{ctx['id_estacion']}|{i}" if np.ndim(ctx["id_estacion"]) == 0
                                else f"{e}|{i}" for i, e in enumerate(df.id_estacion)])
    df["id_sitio"] = (df.cuerpo_agua.str.lower() + "__" + df.id_estacion.str.lower())
    cols = {}
    for v, filas in variables.items():
        filas = list(filas) + [(np.nan, np.nan, np.nan)] * (n - len(filas))
        cols[f"{v}__valor"] = [f[0] for f in filas]
        cols[f"{v}__ld"] = [f[1] for f in filas]
        cols[f"{v}__cens"] = [f[2] for f in filas]
        cols[f"{v}__ldni"] = [False] * n
        cols[f"{v}__red"] = [False] * n
        cols[f"{v}__recl"] = [False] * n
    return pd.concat([df, pd.DataFrame(cols)], axis=1)


@pytest.fixture
def hacer_muestras():
    return construir_muestras


@pytest.fixture
def panel_sintetico():
    """720 muestras: 8 bahías x 3 estaciones x 2 campañas x 15 años (2002-2017 sin 2012).

    B1-B4 son zona de sacrificio e industriales; la macrozona norte cae en
    B1, B2, B5 y B6, así que no confunde con la presión. Coliformes sigue una
    regla plantada: n_amonio > P90 => CF > 1000 con prob. 0,9 (si no, 0,01).
    """
    rng = np.random.default_rng(0)
    bahias = [f"B{i}" for i in range(1, 9)]
    anios = [a for a in range(2002, 2018) if a != 2012]
    filas = []
    for b in bahias:
        imp = b in ("B1", "B2", "B3", "B4")
        for e in range(1, 4):
            for a in anios:
                for s in (1, 2):
                    filas.append(dict(
                        id_estacion=f"{b}-E{e}", grupo_validacion=b, cuerpo_agua=b,
                        tipo_sitio="industrial" if imp else "control",
                        zona_sacrificio=imp,
                        macrozona="norte" if b in ("B1", "B2", "B5", "B6") else "sur",
                        fecha=pd.Timestamp(a, 4 if s == 1 else 10, 15),
                        campana=f"{a}-S{s}", temporada="verano" if s == 1 else "resto",
                        latitud=-18.0 - bahias.index(b), longitud=-70.0 + e / 10,
                        mediana=10.0 if imp else 1.0))
    ctx = pd.DataFrame(filas)
    n = len(ctx)
    med = ctx.pop("mediana").to_numpy()
    cu = med * rng.lognormal(0, 0.4, n)
    pb = med * rng.lognormal(0, 0.4, n)
    am = rng.lognormal(0, 0.4, n)
    fo = rng.lognormal(0, 0.4, n)
    p90 = np.quantile(am, 0.9)
    alto = rng.random(n) < np.where(am > p90, 0.9, 0.01)
    cf = np.where(alto, rng.uniform(1001, 3000, n), rng.uniform(2, 999, n))
    ok = lambda x: [(float(v), np.nan, "ninguna") for v in x]
    hg_det = rng.random(n) >= 0.9
    hg = [(float(rng.lognormal(-1, 0.3)), np.nan, "ninguna") if d else (0.1, 0.1, "izq")
          for d in hg_det]
    cfv = [(1600.0, np.nan, "der") if v > 1600 else (float(v), np.nan, "ninguna") for v in cf]
    ctx_cols = {c: ctx[c].tolist() for c in ctx.columns}
    # id_muestra único por fila; construir_muestras lo deriva de id_estacion y posición
    df = construir_muestras(
        ctx_cols, cobre_disuelto=ok(cu), plomo_disuelto=ok(pb), n_amonio=ok(am),
        fosforo_total=ok(fo), mercurio_disuelto=hg, coliformes_fecales=cfv)
    return df
