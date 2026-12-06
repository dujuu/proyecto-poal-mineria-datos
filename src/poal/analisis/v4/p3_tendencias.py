"""Calidad de datos (era la P3 de v4; carpeta `p3/` por historia): ¿mejoró el mar entre 2002 y 2017? (regresión de tendencia por serie).

Unidad: serie estación × variable de `vista_p3` (agua de mar, SGS 2002-2017, >= 8 años).
Cada serie se evalúa en 5 tratamientos del <LD (`multiverso.aplicar_escenario_larga`):
`oficial` (valor del CSV del MMA, LD/2), `ld`, `ld2`, `na` (solo detectados) y `recensura`
(LD común = p95 de los LD censurados de cada variable en el marco recibido).

Por serie y escenario: mediana anual de `valor_esc` (en `na` los años sin detectados no
existen); la serie es evaluable si tiene >= 8 años con dato en ese escenario. Sobre la
mediana anual: pendiente de Theil-Sen con IC95, regresión lineal de log(valor) contra el año
(con R², solo si todos los valores son > 0) y prueba de Mann-Kendall (tau de Kendall contra
el año). Una serie constante es evaluable con tau = 0 y p = 1 (no aporta evidencia). p de
Mann-Kendall corregido por Benjamini-Hochberg dentro de cada escenario (y período);
`signo` = signo de la pendiente de Theil-Sen si q < 0,05, si no 0.

Categorías (`clasificar`):
- `mejora robusta` / `empeora robusta` / `sin tendencia`: evaluable en los 5 escenarios y el
  mismo signo (-1 / +1 / 0) en los 5.
- `depende del tratamiento`: los escenarios evaluables no coinciden en el signo.
- `no evaluable en todos`: los evaluables coinciden, pero no son los 5 (típicamente `na`,
  con pocos años con detectados). `sentido_evaluables` dice hacia dónde apuntan.

Descarte de cambios de medición:
- `posible_artefacto_ld`: la pendiente de Theil-Sen de la mediana anual del LD (filas
  censuradas, todas, incluidas las de LD no informativo, porque las ve el usuario del
  archivo) es < 0 y, además, esa caída es significativa (Mann-Kendall, q < 0,05 con BH entre
  series) o la serie está censurada en más del 50 %. Hace falta >= 3 años con LD. Excepción
  (regla de la revisión): NO se marca si la serie igual baja significativamente en
  `recensura` 2002-2017, porque ese tratamiento lleva todo a un LD común y elimina el efecto
  de que el LD baje. `ld_cae` guarda la regla sin la excepción y `artefacto_quitado_por_recensura`
  cuántas banderas quita la excepción.
- `posible_cambio_metodo`: mejora robusta en 2002-2017 que en 2005-2017 (después del cambio
  de método de SGS de 2004-05) no sigue bajando significativamente en todos los escenarios
  evaluables (o no tiene ninguno evaluable). El análisis 2005-2017 es independiente: el LD
  común de `recensura` se recalcula en ese subconjunto y BH se aplica dentro de él.
- `mejora_creible` = mejora robusta, sin `posible_artefacto_ld` ni `posible_cambio_metodo`.
- Sensibilidad (sin exigir `na`, que en las variables muy censuradas casi nunca es
  evaluable): `baja_en_evaluables` = >= 3 escenarios evaluables y todos bajan
  significativamente; `mejora_creible_relajada` = `baja_en_evaluables`, sin
  `posible_artefacto_ld` y sigue bajando en 2005-2017. Tabla `sensibilidad_sin_na`.

Todo es determinista (no hay azar; `SEMILLA` no se usa).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import false_discovery_control, kendalltau, linregress, theilslopes

from poal.analisis.v3.multiverso import aplicar_escenario_larga
from poal.analisis.v4.vistas import MIN_ANIOS_P3, VENTANA_PRINCIPAL
from poal.rutas import RESULTADOS

ESCENARIOS_P3 = ("oficial", "ld", "ld2", "na", "recensura")
PERIODO_POST = (2005, 2017)
ALFA = 0.05
MIN_ANIOS = MIN_ANIOS_P3
MIN_ANIOS_LD = 3
MIN_EVALUABLES_RELAJADO = 3
UMBRAL_CENSURA = 0.5
NIVEL_IC = 0.95
LLAVE = ["id_estacion", "variable"]
MEJORA, EMPEORA, SIN, DEPENDE, NO_EVAL = ("mejora robusta", "empeora robusta", "sin tendencia",
                                          "depende del tratamiento", "no evaluable en todos")
CATEGORIAS = (MEJORA, EMPEORA, SIN, DEPENDE, NO_EVAL)
MOTIVOS = ("mejora creíble", "cambia con el tratamiento del <LD", "no evaluable en todos",
           "posible artefacto del LD", "posible cambio de método 2004-05")
DIRECTORIO = RESULTADOS / "v4" / "p3"
COLUMNAS_TENDENCIA = ["escenario", "periodo", "id_estacion", "variable", "n_anios", "evaluable",
                      "tau", "p_mk", "q_mk", "pendiente_ts", "ic_bajo_ts", "ic_alto_ts",
                      "pendiente_log", "r2_log", "p_log", "cambio_pct_anual", "signo"]


# --------------------------------------------------------------------------- estadística


def mann_kendall(anios, valores) -> tuple[float, float]:
    """(tau, p) de Mann-Kendall (tau de Kendall contra el año). Constante: (0, 1)."""
    v = np.asarray(valores, float)
    if len(v) < 3 or np.unique(v).size == 1:
        return 0.0, 1.0
    r = kendalltau(np.asarray(anios, float), v)
    return float(r.statistic), float(r.pvalue)


def theil_sen(anios, valores, nivel: float = NIVEL_IC) -> tuple[float, float, float]:
    """(pendiente, ic_bajo, ic_alto) de Theil-Sen en unidades del valor por año."""
    r = theilslopes(np.asarray(valores, float), np.asarray(anios, float), alpha=nivel)
    return float(r.slope), float(r.low_slope), float(r.high_slope)


def regresion_log(anios, valores) -> tuple[float, float, float]:
    """Regresión lineal de log(valor) contra el año: (pendiente, R², p). NaN si hay valores
    <= 0, menos de 3 puntos o valores constantes."""
    v = np.asarray(valores, float)
    if len(v) < 3 or (v <= 0).any() or np.unique(v).size == 1:
        return np.nan, np.nan, np.nan
    r = linregress(np.asarray(anios, float), np.log(v))
    return float(r.slope), float(r.rvalue ** 2), float(r.pvalue)


def _bh(p: pd.Series) -> pd.Series:
    q = pd.Series(np.nan, index=p.index)
    ok = p.notna()
    if ok.any():
        q[ok] = false_discovery_control(p[ok].to_numpy())
    return q


# --------------------------------------------------------------------------- tendencias


def mediana_anual(larga_esc: pd.DataFrame, columna: str = "valor_esc") -> pd.DataFrame:
    """Mediana anual por serie (id_estacion, variable, anio) de las filas con dato."""
    d = larga_esc[larga_esc[columna].notna()]
    return (d.groupby([*LLAVE, "anio"])[columna].median().rename("valor").reset_index())


def tendencias_series(anual: pd.DataFrame, min_anios: int = MIN_ANIOS,
                      series: pd.DataFrame | None = None) -> pd.DataFrame:
    """Tendencia por serie sobre su mediana anual. `series` (id_estacion, variable) fija el
    universo: las series sin datos suficientes salen como no evaluables. BH entre las
    evaluables."""
    filas = []
    for (est, var), g in anual.groupby(LLAVE, sort=True):
        g = g.sort_values("anio")
        x, y = g["anio"].to_numpy(), g["valor"].to_numpy()
        f = dict(id_estacion=est, variable=var, n_anios=len(g), evaluable=len(g) >= min_anios)
        if f["evaluable"]:
            f["tau"], f["p_mk"] = mann_kendall(x, y)
            f["pendiente_ts"], f["ic_bajo_ts"], f["ic_alto_ts"] = theil_sen(x, y)
            f["pendiente_log"], f["r2_log"], f["p_log"] = regresion_log(x, y)
        filas.append(f)
    t = pd.DataFrame(filas, columns=["id_estacion", "variable", "n_anios", "evaluable", "tau",
                                     "p_mk", "pendiente_ts", "ic_bajo_ts", "ic_alto_ts",
                                     "pendiente_log", "r2_log", "p_log"])
    if series is not None:
        t = series[LLAVE].drop_duplicates().merge(t, on=LLAVE, how="left")
        t["n_anios"] = t["n_anios"].fillna(0).astype(int)
        t["evaluable"] = t["evaluable"].astype("boolean").fillna(False).astype(bool)
    t["q_mk"] = _bh(t["p_mk"])
    t["cambio_pct_anual"] = 100 * (np.exp(t["pendiente_log"]) - 1)
    sig = t["q_mk"] < ALFA
    t["signo"] = np.where(t["evaluable"], np.where(sig, np.sign(t["pendiente_ts"]), 0.0), np.nan)
    return t


def tendencias_escenarios(vista: pd.DataFrame, oficial: pd.Series | None = None,
                          periodo: tuple[int, int] | None = None,
                          escenarios=ESCENARIOS_P3, crudo: pd.DataFrame | None = None,
                          min_anios: int = MIN_ANIOS) -> pd.DataFrame:
    """Tabla larga serie × escenario. Con `periodo`, se filtra la vista ANTES de aplicar los
    escenarios (el LD común de `recensura` se recalcula en ese subconjunto). `oficial` es el
    valor del archivo para las filas de `vista` (mismo índice)."""
    periodo = periodo or VENTANA_PRINCIPAL
    d = vista[vista["anio"].between(*periodo)]
    universo = d[LLAVE].drop_duplicates()
    partes = []
    for esc in escenarios:
        of = oficial.loc[d.index] if (esc == "oficial" and oficial is not None) else None
        le = aplicar_escenario_larga(d, esc, oficial=of, crudo=crudo)
        t = tendencias_series(mediana_anual(le), min_anios, series=universo)
        t.insert(0, "periodo", f"{periodo[0]}-{periodo[1]}")
        t.insert(0, "escenario", esc)
        partes.append(t)
    return pd.concat(partes, ignore_index=True)[COLUMNAS_TENDENCIA]


def clasificar(tend: pd.DataFrame, n_escenarios: int = len(ESCENARIOS_P3)) -> pd.DataFrame:
    """Categoría por serie a partir de `signo` en cada escenario (ver docstring del módulo)."""
    s = tend.set_index([*LLAVE, "escenario"])["signo"].unstack("escenario")
    ev = s.notna()
    out = pd.DataFrame(index=s.index)
    out["n_evaluables"] = ev.sum(axis=1)
    out["n_baja"] = (s == -1).sum(axis=1)
    out["n_sube"] = (s == 1).sum(axis=1)
    out["n_sin"] = (s == 0).sum(axis=1)
    distintos = (out[["n_baja", "n_sube", "n_sin"]] > 0).sum(axis=1)
    sentido = np.select([distintos > 1, out["n_baja"] > 0, out["n_sube"] > 0, out["n_sin"] > 0],
                        ["mixto", "baja", "sube", "sin tendencia"], "sin datos")
    out["sentido_evaluables"] = sentido
    completo = out["n_evaluables"] == n_escenarios
    out["categoria"] = np.select(
        [distintos > 1, ~completo, sentido == "baja", sentido == "sube"],
        [DEPENDE, NO_EVAL, MEJORA, EMPEORA], SIN)
    return out.reset_index()


def baja_en_evaluables(clasif: pd.DataFrame,
                       minimo: int = MIN_EVALUABLES_RELAJADO) -> pd.Series:
    """Criterio relajado: >= `minimo` escenarios evaluables y todos bajan significativamente
    (una serie evaluable solo en `oficial` no cuenta)."""
    return clasif["sentido_evaluables"].eq("baja") & (clasif["n_evaluables"] >= minimo)


def tendencia_ld(vista: pd.DataFrame, min_anios_ld: int = MIN_ANIOS_LD) -> pd.DataFrame:
    """Por serie: fracción censurada y tendencia de la mediana anual del LD (filas 'izq').
    `ld_cae` = pendiente_ld < 0 y (q_ld < 0,05 o pct_censura > 0,5). La excepción por
    `recensura` se aplica en `evaluar_series`."""
    pct = (vista.assign(izq=vista["censura"].eq("izq")).groupby(LLAVE)["izq"].mean()
           .rename("pct_censura"))
    cens = vista[vista["censura"].eq("izq") & vista["ld"].notna()]
    anual = mediana_anual(cens, "ld")
    filas = []
    for (est, var), g in anual.groupby(LLAVE, sort=True):
        g = g.sort_values("anio")
        f = dict(id_estacion=est, variable=var, n_anios_ld=len(g))
        if len(g) >= min_anios_ld:
            f["pendiente_ld"] = theil_sen(g["anio"], g["valor"])[0]
            f["p_ld"] = mann_kendall(g["anio"], g["valor"])[1]
        filas.append(f)
    t = pd.DataFrame(filas, columns=["id_estacion", "variable", "n_anios_ld", "pendiente_ld",
                                     "p_ld"])
    t = pct.reset_index().merge(t, on=LLAVE, how="left")
    t["n_anios_ld"] = t["n_anios_ld"].fillna(0).astype(int)
    t["q_ld"] = _bh(t["p_ld"])
    t["ld_baja_significativa"] = (t["pendiente_ld"] < 0) & (t["q_ld"] < ALFA)
    t["ld_cae"] = (t["pendiente_ld"] < 0) & (
        (t["q_ld"] < ALFA) | (t["pct_censura"] > UMBRAL_CENSURA))
    return t


def _motivo(r) -> str:
    """Primer motivo (en orden) por el que una mejora del archivo oficial no es creíble."""
    if r["mejora_creible"]:
        return MOTIVOS[0]
    if r["categoria"] == DEPENDE:
        return MOTIVOS[1]
    if r["categoria"] == NO_EVAL:
        return MOTIVOS[2]
    if r["posible_artefacto_ld"]:
        return MOTIVOS[3]
    return MOTIVOS[4]


def evaluar_series(vista: pd.DataFrame, oficial: pd.Series | None = None,
                   crudo: pd.DataFrame | None = None,
                   atributos: pd.DataFrame | None = None,
                   unidades: pd.Series | None = None) -> dict[str, pd.DataFrame]:
    """Corre todo P3 sobre `vista` (salida de `vista_p3`). `atributos` (opcional) es una tabla
    por id_estacion con `macrozona` (y otras columnas descriptivas) para los resúmenes;
    `unidades` (opcional) es la unidad de cada variable (índice = variable)."""
    t_full = tendencias_escenarios(vista, oficial, VENTANA_PRINCIPAL, crudo=crudo)
    t_post = tendencias_escenarios(vista, oficial, PERIODO_POST, crudo=crudo)
    c_full = clasificar(t_full)
    c_post = clasificar(t_post).rename(columns=lambda c: c if c in LLAVE else f"{c}_post")
    ld = tendencia_ld(vista)
    of = t_full[t_full["escenario"] == "oficial"].set_index(LLAVE)
    pend_post = (t_post[t_post["evaluable"]].groupby(LLAVE)["pendiente_ts"]
                 .agg(lambda s: bool((s < 0).all())).rename("post_misma_direccion"))
    s = (c_full.merge(c_post, on=LLAVE, how="left").merge(ld, on=LLAVE, how="left")
         .merge(pend_post.reset_index(), on=LLAVE, how="left"))
    cuerpo = vista.drop_duplicates("id_estacion").set_index("id_estacion")["cuerpo_agua"]
    s.insert(2, "cuerpo_agua", s["id_estacion"].map(cuerpo))
    if atributos is not None:
        s = s.merge(atributos, left_on="id_estacion", right_index=True, how="left")
    s["signo_oficial"] = s.set_index(LLAVE).index.map(of["signo"]).to_numpy()
    s["mejora_oficial"] = s["signo_oficial"].eq(-1)
    s["n_evaluables_post"] = s["n_evaluables_post"].fillna(0).astype(int)
    s["n_baja_post"] = s["n_baja_post"].fillna(0).astype(int)
    s["post_misma_direccion"] = s["post_misma_direccion"].astype("boolean").fillna(False).astype(bool)
    sigue = (s["n_evaluables_post"] > 0) & (s["n_baja_post"] == s["n_evaluables_post"])
    s["sigue_bajando_post"] = sigue
    robusta = s["categoria"].eq(MEJORA)
    s["ld_cae"] = s["ld_cae"].astype("boolean").fillna(False).astype(bool)
    rec = t_full[t_full["escenario"] == "recensura"].set_index(LLAVE)["signo"]
    s["baja_recensura"] = s.set_index(LLAVE).index.map(rec).to_numpy() == -1
    s["artefacto_quitado_por_recensura"] = s["ld_cae"] & s["baja_recensura"]
    s["posible_artefacto_ld"] = s["ld_cae"] & ~s["baja_recensura"]
    s["posible_cambio_metodo"] = robusta & ~sigue
    s["mejora_creible"] = robusta & ~s["posible_artefacto_ld"] & ~s["posible_cambio_metodo"]
    # Sensibilidad: bajan todos los escenarios evaluables (>= 3, aunque no sean los 5).
    s["baja_en_evaluables"] = baja_en_evaluables(s)
    s["mejora_creible_relajada"] = s["baja_en_evaluables"] & ~s["posible_artefacto_ld"] & sigue
    s["motivo"] = np.where(s["mejora_oficial"] | robusta, s.apply(_motivo, axis=1), "")
    return {"tendencias": pd.concat([t_full, t_post], ignore_index=True), "series": s,
            **resumenes(s), "ld_variable_anio": ld_variable_anio(vista, unidades),
            "cobertura_variable": cobertura_variable(vista)}


def ld_variable_anio(vista: pd.DataFrame, unidades: pd.Series | None = None) -> pd.DataFrame:
    """Mediana del LD de las filas censuradas por variable y año (para ver sus saltos)."""
    c = vista[vista["censura"].eq("izq") & vista["ld"].notna()]
    t = (c.groupby(["variable", "anio"])["ld"].agg(ld_mediana="median", n_censuradas="size")
         .reset_index())
    t["unidad"] = t["variable"].map(unidades) if unidades is not None else pd.NA
    return t


def cobertura_variable(vista: pd.DataFrame) -> pd.DataFrame:
    """Primer y último año con mediciones de cada variable, y % censurado."""
    g = vista.groupby("variable")
    return pd.DataFrame({"primer_anio": g["anio"].min(), "ultimo_anio": g["anio"].max(),
                         "n_anios": g["anio"].nunique(), "n": g.size(),
                         "pct_censura": 100 * g["censura"].agg(lambda c: (c == "izq").mean())
                         }).reset_index()


# --------------------------------------------------------------------------- resúmenes


def _conteo(s: pd.DataFrame, por: str | None) -> pd.DataFrame:
    g = s.groupby(por) if por else s.assign(_t="todas").groupby("_t")
    t = g["categoria"].value_counts().unstack(fill_value=0).reindex(columns=list(CATEGORIAS),
                                                                     fill_value=0)
    t.insert(0, "n_series", g.size())
    t["mejora_oficial"] = g["mejora_oficial"].sum()
    clave = s[por] if por else pd.Series("todas", index=s.index)
    t["oficial_ld_cae"] = (s["mejora_oficial"] & s["ld_cae"]).groupby(clave).sum()
    t["oficial_artefacto_ld"] = (s["mejora_oficial"] & s["posible_artefacto_ld"]).groupby(clave).sum()
    t["artefacto_quitado_por_recensura"] = g["artefacto_quitado_por_recensura"].sum()
    t["robusta_artefacto_ld"] = (s["categoria"].eq(MEJORA) & s["posible_artefacto_ld"]).groupby(
        clave).sum()
    t["robusta_cambio_metodo"] = g["posible_cambio_metodo"].sum()
    t["mejora_creible"] = g["mejora_creible"].sum()
    t["baja_en_evaluables"] = g["baja_en_evaluables"].sum()
    t["mejora_creible_relajada"] = g["mejora_creible_relajada"].sum()
    t.columns.name = None
    return t.reset_index().rename(columns={"_t": "grupo"})


def resumenes(s: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Conteos por categoría: total, por variable, por macrozona y por variable × macrozona;
    y desglose de las mejoras que vería un usuario del archivo oficial."""
    out = {"resumen_categorias": _conteo(s, None),
           "resumen_variable": _conteo(s, "variable").sort_values(
               ["mejora_creible", MEJORA, "variable"], ascending=[False, False, True])}
    if "macrozona" in s:
        out["resumen_macrozona"] = _conteo(s, "macrozona")
        cv = s[s["mejora_creible"]].groupby(["variable", "macrozona"]).agg(
            n_mejora_creible=("mejora_creible", "size"),
            cuerpos_agua=("cuerpo_agua", lambda c: ", ".join(sorted(set(c.dropna())))))
        out["mejora_creible_variable_macrozona"] = cv.reset_index()
    m = s[s["mejora_oficial"]]
    mo = m["motivo"].value_counts().reindex(list(MOTIVOS), fill_value=0)
    mo = mo.rename_axis("motivo").reset_index(name="n")
    mo["pct"] = 100 * mo["n"] / max(len(m), 1)
    out["mejoras_oficial"] = mo
    out["mejoras_oficial_razones"] = razones_mejoras_oficiales(s)
    out["sensibilidad_sin_na"] = sensibilidad_sin_na(s)
    return out


def sensibilidad_sin_na(s: pd.DataFrame) -> pd.DataFrame:
    """Series que bajan significativamente en todos sus escenarios evaluables (>= 3), por
    variable y total: cuántas llevan bandera del LD, cuántas no se pueden evaluar en 2005-2017,
    cuántas se evalúan ahí y cuántas se confirman."""
    b = s[s["baja_en_evaluables"]]
    def fila(g):
        return pd.Series({"n_baja_en_evaluables": len(g),
                          "con_ld_cae": int(g["ld_cae"].sum()),
                          "con_artefacto_ld": int(g["posible_artefacto_ld"].sum()),
                          "sin_datos_post": int(g["n_evaluables_post"].eq(0).sum()),
                          "evaluables_post": int(g["n_evaluables_post"].gt(0).sum()),
                          "confirmadas_post": int(g["sigue_bajando_post"].sum()),
                          "mejora_creible_relajada": int(g["mejora_creible_relajada"].sum())})
    cols = ["variable", "n_baja_en_evaluables", "con_ld_cae", "con_artefacto_ld",
            "sin_datos_post", "evaluables_post", "confirmadas_post", "mejora_creible_relajada"]
    if b.empty:
        t = pd.DataFrame(columns=cols)
    else:
        t = (b.groupby("variable").apply(fila, include_groups=False).reset_index()
             .sort_values(["n_baja_en_evaluables", "variable"], ascending=[False, True]))
    total = fila(b).to_frame().T.assign(variable="total")
    return pd.concat([t, total], ignore_index=True)[cols].astype(
        {c: int for c in cols[1:]})


def razones_mejoras_oficiales(s: pd.DataFrame) -> pd.DataFrame:
    """Razones NO excluyentes por las que no se sostienen las mejoras del archivo oficial."""
    m = s[s["mejora_oficial"]]
    no_robusta = ~m["categoria"].eq(MEJORA)
    filas = [("mejoras en el archivo oficial", len(m)),
             ("no baja en los 5 tratamientos", int(no_robusta.sum())),
             ("  cambia de signo según el tratamiento", int(m["categoria"].eq(DEPENDE).sum())),
             ("  sin datos suficientes en algún tratamiento", int(m["categoria"].eq(NO_EVAL).sum())),
             ("el límite de detección bajó en la serie", int(m["ld_cae"].sum())),
             ("  y no baja con el LD común (posible artefacto del LD)",
              int(m["posible_artefacto_ld"].sum())),
             ("no sigue bajando en 2005-2017", int((~m["sigue_bajando_post"]).sum())),
             ("  sin datos suficientes en 2005-2017", int(m["n_evaluables_post"].eq(0).sum())),
             ("  evaluable en 2005-2017 y sin baja significativa",
              int((m["n_evaluables_post"].gt(0) & ~m["sigue_bajando_post"]).sum())),
             ("mejora creíble", int(m["mejora_creible"].sum())),
             ("mejora creíble (criterio relajado)", int(m["mejora_creible_relajada"].sum()))]
    t = pd.DataFrame(filas, columns=["razon", "n"])
    t["pct"] = 100 * t["n"] / max(len(m), 1)
    return t


# --------------------------------------------------------------------------- ejecución


def ejecutar_p3(directorio: Path = DIRECTORIO) -> dict:
    """Corre P3 con los datos reales y escribe las salidas en `resultados/v4/p3/`."""
    from poal.analisis.v3.ejecutar import cargar_crudo
    from poal.analisis.v3.multiverso import valor_oficial
    from poal.analisis.v4.p3_textos import texto_hallazgo, texto_relevancia
    from poal.analisis.v4.vistas import cargar_larga_v4, vista_p3
    larga = cargar_larga_v4()
    vista = vista_p3(larga)
    oficial = valor_oficial(vista, cargar_crudo())
    atr = (larga.dropna(subset=["macrozona"]).drop_duplicates("id_estacion")
           .set_index("id_estacion")[["macrozona", "tipo_sitio"]])
    from poal.analisis.datos import cargar_larga
    u = cargar_larga(columnas=["variable", "unidad_canonica"]).dropna()
    unidades = u.groupby("variable")["unidad_canonica"].agg(lambda x: x.mode().iloc[0])
    res = evaluar_series(vista, oficial, atributos=atr, unidades=unidades)
    res["oficial_attrs"] = dict(oficial.attrs)
    directorio.mkdir(parents=True, exist_ok=True)
    for k, v in res.items():
        if isinstance(v, pd.DataFrame):
            v.to_parquet(directorio / f"{k}.parquet", index=False)
    (directorio / "hallazgo.md").write_text(texto_hallazgo(res), encoding="utf-8")
    (directorio / "relevancia.md").write_text(texto_relevancia(res), encoding="utf-8")
    return res
