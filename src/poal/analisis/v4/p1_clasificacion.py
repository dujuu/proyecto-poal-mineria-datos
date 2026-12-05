"""P1: ¿dónde hay que tener más cuidado con el agua de mar y se puede anticipar? (clasificación).

Unidad: estación-fecha de agua de mar (`vista_p1`). Clase: `excede` (coliformes fecales
> 1000 NMP/100 mL). Partición temporal: entrenamiento 2002-2009 y prueba 2010-2017 (SGS);
como transferencia, entrenamiento 1993-2001 y prueba 2002-2017.

El atributo `historial` es la tasa de excedencia suavizada de la estación,
(k + m·base) / (n + m), calculada SOLO con el entrenamiento: dentro del entrenamiento con
leave-one-out (sin la propia fila, tampoco en la tasa base) y en la prueba con todo el
entrenamiento. Las estaciones sin historial reciben la tasa base.

Modelos: (0) regla simple = ordenar por historial; (1) árbol de decisión con entropía
(poda elegida con GroupKFold por `grupo_validacion`); (2) regresión logística balanceada;
(3) bosque aleatorio. Métrica principal: PR-AUC (precisión promedio); IC95 de la diferencia
contra la regla simple por bootstrap de estaciones.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

from poal.analisis.config import SEMILLA
from poal.rutas import RESULTADOS

M_SUAVIZADO = 10
TRAIN_PRINCIPAL, TEST_PRINCIPAL = (2002, 2009), (2010, 2017)
TRAIN_TRANSFERENCIA, TEST_TRANSFERENCIA = (1993, 2001), (2002, 2017)
VENTANA_PRIORIDAD = (2002, 2017)
KS_CAPTURA = (5, 10, 20, 30)
TOP_UMBRAL = 20
ANIO_RECIENTE = 2012
B_BOOTSTRAP = 1000
N_PLIEGUES = 5
N_REPETICIONES_PERMUTACION = 20
REJILLA_ARBOL = {"max_depth": (2, 3, 4, 5, 6), "min_samples_leaf": (5, 10, 20, 40, 80)}
REFERENCIA = "regla_simple"
MODELOS = (REFERENCIA, "arbol", "logistica", "bosque")
CATEGORICAS = ["macrozona", "tipo_sitio", "estacion_anio"]
ATRIBUTOS = ["historial", *CATEGORICAS, "lluvia_3d_mm", "lluvia_faltante"]
DIRECTORIO = RESULTADOS / "v4" / "p1"


# --------------------------------------------------------------------------- partición


def particion(p1: pd.DataFrame, train: tuple[int, int], test: tuple[int, int],
              train_solo_ventana: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(entrenamiento, prueba) por años. La prueba usa siempre la ventana principal (SGS);
    el entrenamiento también, salvo `train_solo_ventana=False` (transferencia 1993-2001,
    que es anterior a SGS)."""
    if train[1] >= test[0]:
        raise ValueError("El entrenamiento debe terminar antes de que empiece la prueba")
    mtr = p1["anio"].between(*train)
    if train_solo_ventana:
        mtr &= p1["ventana_principal"]
    mte = p1["anio"].between(*test) & p1["ventana_principal"]
    return p1[mtr].copy(), p1[mte].copy()


# --------------------------------------------------------------------------- historial


def historial_suavizado(tr: pd.DataFrame, te: pd.DataFrame,
                        m: float = M_SUAVIZADO) -> tuple[pd.Series, pd.Series]:
    """(historial de entrenamiento, historial de prueba), alineados con los índices.

    Entrenamiento: leave-one-out, (k_s - y_i + m·base_i) / (n_s - 1 + m) con
    base_i = (K - y_i) / (N - 1). Prueba: (k_s + m·base) / (n_s + m) con k_s, n_s y base
    del entrenamiento completo; estaciones sin filas de entrenamiento reciben `base`.
    La etiqueta de una fila de prueba nunca entra en ningún historial.
    """
    y = tr["excede"].astype(float)
    g = tr.groupby("id_estacion")["excede"]
    k_s = tr["id_estacion"].map(g.sum()).astype(float)
    n_s = tr["id_estacion"].map(g.size()).astype(float)
    K, N = float(y.sum()), float(len(y))
    base_loo = (K - y) / (N - 1)
    h_tr = (k_s - y + m * base_loo) / (n_s - 1 + m)
    base = K / N
    k_te = te["id_estacion"].map(g.sum()).fillna(0).astype(float)
    n_te = te["id_estacion"].map(g.size()).fillna(0).astype(float)
    h_te = (k_te + m * base) / (n_te + m)
    return h_tr.rename("historial"), h_te.rename("historial")


def atributos(d: pd.DataFrame, historial: pd.Series) -> pd.DataFrame:
    """Matriz de atributos: historial, macrozona, tipo_sitio, estacion_anio, lluvia_3d_mm
    (0 si falta) y `lluvia_faltante` (sin pluviómetro a <= 30 km)."""
    x = d[CATEGORICAS].copy()
    x.insert(0, "historial", historial.reindex(d.index).to_numpy())
    x["lluvia_faltante"] = d["lluvia_3d_mm"].isna().astype(int)
    x["lluvia_3d_mm"] = d["lluvia_3d_mm"].fillna(0.0)
    return x[ATRIBUTOS]


# --------------------------------------------------------------------------- modelos


def _codificador(escalar: bool) -> ColumnTransformer:
    cat = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    if not escalar:
        return ColumnTransformer([("cat", cat, CATEGORICAS)], remainder="passthrough",
                                 verbose_feature_names_out=False)
    lluvia = Pipeline([("log1p", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
                       ("esc", StandardScaler())])
    return ColumnTransformer([("cat", cat, CATEGORICAS), ("lluvia", lluvia, ["lluvia_3d_mm"]),
                              ("hist", StandardScaler(), ["historial"])],
                             remainder="passthrough", verbose_feature_names_out=False)


def nuevo_arbol(max_depth: int, min_samples_leaf: int, semilla: int = SEMILLA) -> Pipeline:
    """Árbol de decisión con entropía (ganancia de información, ID3/C4.5 del ramo)."""
    return Pipeline([("cod", _codificador(False)),
                     ("modelo", DecisionTreeClassifier(criterion="entropy", max_depth=max_depth,
                                                       min_samples_leaf=min_samples_leaf,
                                                       random_state=semilla))])


def nueva_logistica() -> Pipeline:
    return Pipeline([("cod", _codificador(True)),
                     ("modelo", LogisticRegression(class_weight="balanced", max_iter=2000))])


def nuevo_bosque(semilla: int = SEMILLA) -> Pipeline:
    return Pipeline([("cod", _codificador(False)),
                     ("modelo", RandomForestClassifier(n_estimators=500, min_samples_leaf=5,
                                                       random_state=semilla, n_jobs=1))])


def elegir_arbol(x: pd.DataFrame, y: pd.Series, grupos: pd.Series,
                 rejilla: dict = REJILLA_ARBOL, n_pliegues: int = N_PLIEGUES,
                 semilla: int = SEMILLA) -> tuple[dict, pd.DataFrame]:
    """Elige `max_depth` y `min_samples_leaf` por PR-AUC media en GroupKFold por
    `grupo_validacion` (bahías completas fuera de cada pliegue). Pliegues sin
    excedencias se omiten. Empate: el árbol más simple (menos profundo, hojas mayores).
    """
    pliegues = list(GroupKFold(n_splits=n_pliegues).split(x, y, grupos))
    filas = []
    for prof in rejilla["max_depth"]:
        for hoja in rejilla["min_samples_leaf"]:
            aps = []
            for itr, iva in pliegues:
                if y.iloc[iva].sum() == 0 or y.iloc[itr].sum() == 0:
                    continue
                mod = nuevo_arbol(prof, hoja, semilla).fit(x.iloc[itr], y.iloc[itr])
                aps.append(average_precision_score(y.iloc[iva], mod.predict_proba(x.iloc[iva])[:, 1]))
            filas.append(dict(max_depth=prof, min_samples_leaf=hoja, pr_auc_cv=float(np.mean(aps)),
                              pr_auc_cv_de=float(np.std(aps)), n_pliegues_validos=len(aps)))
    cv = pd.DataFrame(filas)
    cv["elegido"] = False
    orden = cv.sort_values(["pr_auc_cv", "max_depth", "min_samples_leaf"],
                           ascending=[False, True, False])
    cv.loc[orden.index[0], "elegido"] = True
    mejor = orden.iloc[0]
    return dict(max_depth=int(mejor["max_depth"]), min_samples_leaf=int(mejor["min_samples_leaf"])), cv


# --------------------------------------------------------------------------- métricas


def riesgo_por_estacion(te: pd.DataFrame, prob: np.ndarray) -> pd.DataFrame:
    """Riesgo de cada estación = probabilidad media de sus filas de prueba, ordenado de
    mayor a menor (empates por `id_estacion`, determinista). Incluye `rango` (1 = mayor)."""
    r = (pd.DataFrame({"id_estacion": te["id_estacion"].to_numpy(), "riesgo": prob,
                       "excede": te["excede"].to_numpy()})
         .groupby("id_estacion").agg(riesgo=("riesgo", "mean"), excedencias=("excede", "sum"),
                                     mediciones=("excede", "size"))
         .reset_index().sort_values(["riesgo", "id_estacion"], ascending=[False, True]))
    r["rango"] = np.arange(1, len(r) + 1)
    return r.reset_index(drop=True)


def _esperado_top(r: pd.DataFrame, k: int, col: str) -> float:
    """Suma esperada de `col` en las k primeras estaciones si los empates de riesgo en el
    corte se rompen al azar: lo que está estrictamente sobre el corte cuenta entero y el
    grupo empatado aporta su total por la fracción de cupos que le quedan."""
    if k >= len(r):
        return float(r[col].sum())
    riesgo = r["riesgo"].to_numpy()
    corte = riesgo[k - 1]
    tie = np.isclose(riesgo, corte, rtol=0, atol=1e-12)
    sobre = (riesgo > corte) & ~tie
    cupos = k - sobre.sum()
    return float(r.loc[sobre, col].sum() + cupos / tie.sum() * r.loc[tie, col].sum())


def curva_captura(te: pd.DataFrame, prob: np.ndarray, ks=KS_CAPTURA) -> pd.DataFrame:
    """% de las excedencias de prueba en las k estaciones de mayor riesgo, contra el azar
    (k estaciones al azar capturan en esperanza k/N de las excedencias). También el % de
    mediciones que implica revisar esas estaciones. Si hay empates de riesgo en el corte
    (p. ej. muchas estaciones nuevas con la tasa base), se informa la ESPERANZA bajo un
    desempate al azar (`excedencias_capturadas` puede no ser entero) y `empate_en_corte`."""
    r = riesgo_por_estacion(te, prob)
    tot_exc, tot_med, n_est = r["excedencias"].sum(), r["mediciones"].sum(), len(r)
    filas = []
    for k in ks:
        empate = k < n_est and np.isclose(r["riesgo"].iloc[k - 1], r["riesgo"].iloc[k],
                                          rtol=0, atol=1e-12)
        exc = _esperado_top(r, k, "excedencias")
        filas.append(dict(k=k, n_estaciones=n_est, excedencias_capturadas=exc,
                          excedencias_totales=int(tot_exc),
                          pct_capturado=100.0 * exc / tot_exc,
                          pct_azar=100.0 * min(k, n_est) / n_est,
                          pct_mediciones_revisadas=100.0 * _esperado_top(r, k, "mediciones") / tot_med,
                          empate_en_corte=bool(empate)))
    return pd.DataFrame(filas)


def matriz_confusion_top(te: pd.DataFrame, prob: np.ndarray, top: int = TOP_UMBRAL) -> dict:
    """Matriz de confusión marcando positivas todas las filas de las `top` estaciones de
    mayor riesgo (empates en el corte: orden por `id_estacion`, ver `empate_en_corte`)."""
    r = riesgo_por_estacion(te, prob)
    marcadas = set(r["id_estacion"].iloc[:top])
    pred = te["id_estacion"].isin(marcadas).to_numpy()
    y = te["excede"].to_numpy().astype(bool)
    vp, fp = int((pred & y).sum()), int((pred & ~y).sum())
    fn, vn = int((~pred & y).sum()), int((~pred & ~y).sum())
    empate = top < len(r) and np.isclose(r["riesgo"].iloc[top - 1], r["riesgo"].iloc[top],
                                         rtol=0, atol=1e-12)
    return dict(vp=vp, fp=fp, fn=fn, vn=vn, empate_en_corte=bool(empate),
                sensibilidad=vp / (vp + fn) if vp + fn else np.nan,
                precision=vp / (vp + fp) if vp + fp else np.nan,
                especificidad=vn / (vn + fp) if vn + fp else np.nan)


def bootstrap_diferencia(te: pd.DataFrame, probs: dict[str, np.ndarray],
                         referencia: str = REFERENCIA, b: int = B_BOOTSTRAP,
                         semilla: int = SEMILLA) -> pd.DataFrame:
    """IC95 percentil de PR-AUC(modelo) - PR-AUC(referencia) remuestreando ESTACIONES
    con reemplazo (bootstrap por conglomerado) en la prueba. Réplicas sin excedencias se
    descartan (se informa cuántas quedaron)."""
    rng = np.random.default_rng(semilla)
    ids = te["id_estacion"].to_numpy()
    y = te["excede"].to_numpy()
    estaciones = np.unique(ids)
    filas_de = {e: np.flatnonzero(ids == e) for e in estaciones}
    otros = [m for m in probs if m != referencia]
    difs = {m: [] for m in otros}
    for _ in range(b):
        elegidas = rng.choice(estaciones, size=len(estaciones), replace=True)
        idx = np.concatenate([filas_de[e] for e in elegidas])
        if y[idx].sum() == 0:
            continue
        ap_ref = average_precision_score(y[idx], probs[referencia][idx])
        for m in otros:
            difs[m].append(average_precision_score(y[idx], probs[m][idx]) - ap_ref)
    filas = []
    for m in otros:
        d = np.asarray(difs[m])
        dif = average_precision_score(y, probs[m]) - average_precision_score(y, probs[referencia])
        li, ls = np.percentile(d, [2.5, 97.5])
        filas.append(dict(modelo=m, dif_pr_auc=dif, ic95_inf=li, ic95_sup=ls,
                          replicas_validas=len(d), supera_a_regla=bool(li > 0)))
    return pd.DataFrame(filas)


def _importancia_permutacion(modelo, x: pd.DataFrame, y: pd.Series, semilla: int,
                             n_rep: int = N_REPETICIONES_PERMUTACION) -> dict[str, float]:
    """Caída media de PR-AUC al permutar cada atributo original (antes de codificar)."""
    rng = np.random.default_rng(semilla)
    base = average_precision_score(y, modelo.predict_proba(x)[:, 1])
    res = {}
    for col in x.columns:
        caidas = []
        for _ in range(n_rep):
            xp = x.copy()
            xp[col] = rng.permutation(xp[col].to_numpy())
            caidas.append(base - average_precision_score(y, modelo.predict_proba(xp)[:, 1]))
        res[col] = float(np.mean(caidas))
    return res


# --------------------------------------------------------------------------- experimento


def evaluar(tr: pd.DataFrame, te: pd.DataFrame, experimento: str, b: int = B_BOOTSTRAP,
            semilla: int = SEMILLA, rejilla: dict = REJILLA_ARBOL,
            n_rep_perm: int = N_REPETICIONES_PERMUTACION) -> dict:
    """Ajusta los cuatro modelos en `tr` y los evalúa en `te`. Devuelve tablas y modelos."""
    h_tr, h_te = historial_suavizado(tr, te)
    x_tr, x_te = atributos(tr, h_tr), atributos(te, h_te)
    y_tr, y_te = tr["excede"].astype(int), te["excede"].astype(int)
    hiper, cv = elegir_arbol(x_tr, y_tr, tr["grupo_validacion"], rejilla, semilla=semilla)
    ajustados = {"arbol": nuevo_arbol(hiper["max_depth"], hiper["min_samples_leaf"], semilla),
                 "logistica": nueva_logistica(), "bosque": nuevo_bosque(semilla)}
    for mod in ajustados.values():
        mod.fit(x_tr, y_tr)
    probs = {REFERENCIA: x_te["historial"].to_numpy()}
    probs |= {n: m.predict_proba(x_te)[:, 1] for n, m in ajustados.items()}

    nuevas = set(te["id_estacion"]) - set(tr["id_estacion"])
    metricas = pd.DataFrame([dict(experimento=experimento, modelo=n,
                                  pr_auc=average_precision_score(y_te, p),
                                  roc_auc=roc_auc_score(y_te, p),
                                  prevalencia_prueba=float(y_te.mean()),
                                  n_entrenamiento=len(tr), excedencias_entrenamiento=int(y_tr.sum()),
                                  n_prueba=len(te), excedencias_prueba=int(y_te.sum()),
                                  estaciones_prueba=te["id_estacion"].nunique(),
                                  estaciones_nuevas_prueba=len(nuevas),
                                  excedencias_en_estaciones_nuevas=int(
                                      te.loc[te["id_estacion"].isin(nuevas), "excede"].sum()))
                             for n, p in probs.items()])
    ic = bootstrap_diferencia(te, probs, b=b, semilla=semilla)
    metricas = metricas.merge(ic, on="modelo", how="left")
    metricas.loc[metricas["modelo"] == REFERENCIA, "supera_a_regla"] = False
    metricas["supera_a_regla"] = metricas["supera_a_regla"].astype(bool)

    captura = pd.concat([curva_captura(te, p).assign(modelo=n) for n, p in probs.items()])
    captura.insert(0, "experimento", experimento)
    confusion = pd.DataFrame([dict(experimento=experimento, modelo=n, top_estaciones=TOP_UMBRAL,
                                   **matriz_confusion_top(te, p)) for n, p in probs.items()])

    errores = []
    for n, p in probs.items():
        r = riesgo_por_estacion(te, p)
        top = set(r["id_estacion"].iloc[:TOP_UMBRAL])
        e = te[(te["excede"] == 1) & ~te["id_estacion"].isin(top)]
        errores.append(pd.DataFrame({
            "experimento": experimento, "modelo": n, "id_estacion": e["id_estacion"],
            "fecha": e["fecha"], "macrozona": e["macrozona"], "tipo_sitio": e["tipo_sitio"],
            "lluvia_3d_mm": e["lluvia_3d_mm"], "estacion_nueva": e["id_estacion"].isin(nuevas),
            "rango_estacion": e["id_estacion"].map(r.set_index("id_estacion")["rango"]),
            "empatada_en_corte": np.isclose(e["id_estacion"].map(r.set_index("id_estacion")["riesgo"]),
                                            r["riesgo"].iloc[min(TOP_UMBRAL, len(r)) - 1], rtol=0, atol=1e-12)}))
    errores = pd.concat(errores, ignore_index=True)

    imp = []
    nombres = ajustados["arbol"]["cod"].get_feature_names_out()
    for n in ("arbol", "bosque"):
        for atr, v in zip(ajustados[n]["cod"].get_feature_names_out(),
                          ajustados[n]["modelo"].feature_importances_):
            imp.append(dict(experimento=experimento, modelo=n, tipo="impureza_entropia" if n == "arbol"
                            else "impureza_gini", atributo=atr, importancia=float(v)))
    for n, mod in ajustados.items():
        for atr, v in _importancia_permutacion(mod, x_te, y_te, semilla, n_rep_perm).items():
            imp.append(dict(experimento=experimento, modelo=n, tipo="permutacion_pr_auc_prueba",
                            atributo=atr, importancia=v))
    texto_arbol = export_text(ajustados["arbol"]["modelo"], feature_names=list(nombres),
                              show_weights=True, decimals=3)
    return dict(metricas=metricas, captura=captura.reset_index(drop=True), confusion=confusion,
                errores=errores, importancia=pd.DataFrame(imp),
                cv_arbol=cv.assign(experimento=experimento), hiper_arbol=hiper,
                texto_arbol=texto_arbol, probs=probs, prueba=te, modelos=ajustados)


# --------------------------------------------------------------------------- prioridad


def prioridad(p1: pd.DataFrame, comunas: pd.Series, ventana=VENTANA_PRIORIDAD,
              m: float = M_SUAVIZADO, top: int = TOP_UMBRAL) -> pd.DataFrame:
    """Lista de estaciones ordenada por riesgo estimado = historial suavizado con TODA la
    ventana principal (no es evaluación: es la recomendación). `comunas` mapea
    id_estacion -> comuna."""
    d = p1[p1["ventana_principal"] & p1["anio"].between(*ventana)]
    base = d["excede"].mean()
    g = d.groupby("id_estacion")
    t = g.agg(macrozona=("macrozona", "first"), tipo_sitio=("tipo_sitio", "first"),
              excedencias_k=("excede", "sum"), mediciones_n=("excede", "size"),
              ultimo_anio_medicion=("anio", "max")).reset_index()
    ult = d[d["excede"] == 1].groupby("id_estacion")["anio"].max()
    t["ultimo_anio_excedencia"] = t["id_estacion"].map(ult).astype("Int64")
    t["riesgo_estimado"] = (t["excedencias_k"] + m * base) / (t["mediciones_n"] + m)
    t["comuna"] = t["id_estacion"].map(comunas)
    t = t.sort_values(["riesgo_estimado", "id_estacion"], ascending=[False, True])
    t["rango"] = np.arange(1, len(t) + 1)
    t["prioritaria"] = t["rango"] <= top
    # El ranking ignora cuán reciente es la última medición: se marca, no se descarta.
    t["volver_a_medir_primero"] = t["ultimo_anio_medicion"] < ANIO_RECIENTE
    return t[["rango", "id_estacion", "comuna", "macrozona", "tipo_sitio", "riesgo_estimado",
              "excedencias_k", "mediciones_n", "ultimo_anio_excedencia", "ultimo_anio_medicion",
              "prioritaria", "volver_a_medir_primero"]].reset_index(drop=True)


# --------------------------------------------------------------------------- textos


def _fmt(x: float, d: int = 0) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def texto_hallazgo(res: dict, prior: pd.DataFrame, transf: dict | None = None) -> str:
    """3 a 5 frases para un vecino o un concejal; todas las cifras salen de las tablas."""
    met, cap = res["metricas"], res["captura"]
    supera = met.loc[met["modelo"] != REFERENCIA, "supera_a_regla"].any()
    c = cap[cap["modelo"] == REFERENCIA].set_index("k")
    c10, c20 = c.loc[10], c.loc[20]
    ref = met.set_index("modelo").loc[REFERENCIA]
    n_exc = int(c20["excedencias_totales"])
    frases = []
    if not supera:
        frases.append("**El historial de cada playa basta para decidir dónde mirar:** al aprender "
                      "con 2002-2009 y comprobar en 2010-2017, ningún modelo que además usa la "
                      "zona, el tipo de sitio, la época del año y la lluvia de los días previos "
                      "anticipó con seguridad mejor que mirar dónde ya se había pasado la norma.")
    else:
        mejor = met[met["supera_a_regla"]].sort_values("pr_auc", ascending=False).iloc[0]["modelo"]
        frases.append(f"Un modelo ({mejor}) que suma la zona, la época y la lluvia anticipó mejor "
                      "que solo mirar el historial de cada lugar.")
    frases.append(
        f"Si en 2010-2017 se hubiera vuelto a medir en los 10 puntos con peor historial (de "
        f"{int(c10['n_estaciones'])} medidos), se habrían cubierto "
        f"{_fmt(c10['excedencias_capturadas'])} de los {n_exc} episodios en que el mar pasó la "
        f"norma de baño, y con 20 puntos cerca de {_fmt(c20['excedencias_capturadas'])}; 20 "
        f"puntos elegidos al azar cubrirían cerca de {_fmt(c20['pct_azar'] * n_exc / 100)}.")
    frases.append(
        f"{int(ref['excedencias_en_estaciones_nuevas'])} de esos {n_exc} episodios ocurrieron en "
        f"puntos no medidos en 2002-2009, donde no hay historia que mirar.")
    if transf is not None:
        mt = transf["metricas"].set_index("modelo")
        gana = mt.drop(REFERENCIA)
        gana = gana[gana["supera_a_regla"]]
        if len(gana):
            m = gana.sort_values("pr_auc", ascending=False).index[0]
            ct = transf["captura"].set_index(["modelo", "k"])
            frases.append(
                f"En una segunda prueba (aprender con 1993-2001 y comprobar en 2002-2017), donde "
                f"{int(mt.loc[REFERENCIA, 'estaciones_nuevas_prueba'])} de "
                f"{int(mt.loc[REFERENCIA, 'estaciones_prueba'])} puntos eran nuevos, sí ayudó "
                f"sumar la zona del país, el tipo de lugar y la lluvia: con 20 puntos se cubrían cerca de "
                f"{_fmt(ct.loc[(m, 20), 'pct_capturado'] / 10)} de cada 10 episodios, contra "
                f"{_fmt(ct.loc[(REFERENCIA, 20), 'pct_capturado'] / 10)} de cada 10 con solo el "
                f"historial.")
    top = prior[prior["prioritaria"]]
    comunas = ", ".join(pd.unique(top["comuna"].dropna())[:4])
    n_viejos = int(top["volver_a_medir_primero"].sum())
    frases.append(
        f"La lista de los {len(top)} puntos donde conviene volver a medir coliformes está en "
        f"`prioridad.parquet` (los primeros están en {comunas}); "
        + (f"{n_viejos} de ellos no tienen mediciones desde {ANIO_RECIENTE} y conviene volver a "
           f"medirlos primero." if n_viejos != 1 else
           f"1 de ellos no tiene mediciones desde {ANIO_RECIENTE} y conviene volver a medirlo "
           f"primero."))
    fuentes = ("Fuentes: `metricas.parquet` y `captura.parquet` (prueba 2010-2017), "
               "`transferencia.parquet` y `transferencia_captura.parquet` (prueba 2002-2017) y "
               "`prioridad.parquet`.")
    return "# P1. Hallazgo\n\n" + " ".join(frases) + "\n\n" + fuentes + "\n"


def _tabla_md(met: pd.DataFrame) -> str:
    met = met.set_index("modelo")
    filas = []
    for m in MODELOS:
        dif = ("referencia" if m == REFERENCIA else
               f"{_fmt(met.loc[m, 'dif_pr_auc'], 3)} [{_fmt(met.loc[m, 'ic95_inf'], 3)}; "
               f"{_fmt(met.loc[m, 'ic95_sup'], 3)}]")
        filas.append(f"| {m} | {_fmt(met.loc[m, 'pr_auc'], 3)} | {_fmt(met.loc[m, 'roc_auc'], 3)} | {dif} |")
    return ("| modelo | PR-AUC | ROC-AUC | diferencia de PR-AUC con la regla simple [IC95, bootstrap por estación] |\n"
            "|---|---|---|---|\n" + "\n".join(filas))


def texto_relevancia(res: dict, transf: dict) -> str:
    met, mt = res["metricas"], transf["metricas"]
    supera = met.loc[met["modelo"] != REFERENCIA, "supera_a_regla"].any()
    supera_t = mt.loc[mt["modelo"] != REFERENCIA, "supera_a_regla"].any()
    ref, ref_t = met.set_index("modelo").loc[REFERENCIA], mt.set_index("modelo").loc[REFERENCIA]
    if supera:
        b = ("Salió A en la prueba principal: conviene un modelo que use zona, época y lluvia "
             "para decidir cuándo y dónde medir.")
    elif supera_t:
        b = ("En la prueba principal salió B (ningún modelo supera con seguridad a la regla): "
             "basta una lista fija ordenada por historial (`prioridad.parquet`). Pero en la "
             "transferencia (con muchos puntos nuevos y cambio de laboratorio) la regresión "
             "logística, que suma zona, tipo de sitio, época y lluvia, sí la supera. Esto "
             "sugiere usar el historial para los puntos que lo tienen y la zona y el tipo de "
             "sitio para decidir sobre los puntos sin historia; no es concluyente porque en "
             "la prueba principal la ventaja no se confirma.")
    else:
        b = ("Salió B: ningún modelo supera a la regla en ninguna de las dos pruebas; basta una "
             "lista fija ordenada por historial (`prioridad.parquet`).")
    return f"""# P1. Por qué importa

Pregunta: ¿dónde hay que tener más cuidado con el agua de mar y se puede anticipar?

**Prueba principal** (`metricas.parquet`; entrenamiento 2002-2009, prueba 2010-2017, SGS;
{int(ref['excedencias_prueba'])} excedencias en {int(ref['n_prueba'])} mediciones;
{int(ref['estaciones_nuevas_prueba'])} de {int(ref['estaciones_prueba'])} estaciones sin historial):

{_tabla_md(met)}

**Transferencia** (`transferencia.parquet`; entrenamiento 1993-2001, prueba 2002-2017;
{int(ref_t['excedencias_prueba'])} excedencias en {int(ref_t['n_prueba'])} mediciones;
{int(ref_t['estaciones_nuevas_prueba'])} de {int(ref_t['estaciones_prueba'])} estaciones sin historial):

{_tabla_md(mt)}

Amenaza a la validez de la transferencia: entre ambos períodos cambia el laboratorio
(Fundación Chile, Ambiotec, CENMA, Ingemar -> SGS), por eso el laboratorio no es atributo.

**(a) Decisión que habilita y quién la toma.** Dónde volver a medir coliformes fecales en el
agua de mar (o vigilar con más frecuencia) con un número limitado de puntos. La toman la
Autoridad Sanitaria (Seremi de Salud), que fiscaliza la norma de baño (DS 144), y la
municipalidad que pide o financia mediciones en sus playas. El POAL (DIRECTEMAR/MMA) dejó
de medir coliformes en 2019, así que la lista sirve para decidir dónde retomar.

**(b) Qué se haría distinto según el resultado.** Si un modelo con zona, época y lluvia
superara a la regla (A), convendría programar mediciones según el calendario y la lluvia.
Si no (B), basta una lista fija ordenada por historial. {b} Los episodios que se escapan
están en `errores.parquet`.

**Chequeos y cautelas.** (1) Durante la revisión se comprobó que la codificación del historial
con "dejar uno fuera" no cambia la conclusión al reemplazarla por una codificación fuera de
pliegue por año: principal, logística +0,048 [-0,010; 0,117], sigue sin superar a la regla;
transferencia, logística +0,052 [0,024; 0,085] (cifras de la revisión, no de las tablas de
`resultados/v4/p1/`). (2) El riesgo por estación de los modelos aprendidos promedia sus
predicciones sobre las filas de 2010-2017 (usa la lluvia y la época de ese período), algo que
la regla simple no recibe; esto favorece levemente a los modelos y puede inflar la cobertura de
la transferencia. (3) El ranking de `prioridad.parquet` no mira cuán reciente es la última
medición: `ultimo_anio_medicion` va a la vista y las estaciones sin mediciones desde
{ANIO_RECIENTE} quedan marcadas en `volver_a_medir_primero` (se mantienen en la lista).

**(c) ¿Se podía sin algoritmo?** La regla simple es contar excedencias por punto y ordenar,
sin algoritmo. El aporte de la minería es la evaluación honesta (entrenar en el pasado,
probar en el futuro, intervalo por estación) que dice si los modelos agregan anticipación,
y la cifra de cobertura por número de puntos (`captura.parquet`).

**(d) ¿Ya se sabía?** Que la contaminación fecal se repite en los mismos lugares (bahías
urbanas, emisarios) es conocido por quienes trabajan en el tema; lo nuevo es cuantificar
cuántos episodios cubre una lista de k puntos y qué tanto (o qué tan poco) agregan la zona,
la época y la lluvia sobre el historial.

**(e) Variables que faltaron.** Caudal y estado de emisarios y colectores, rebalses de
alcantarillado, población flotante en verano, marea y oleaje, hora del muestreo, y mediciones
más frecuentes (el POAL mide pocas veces al año por punto). Los datos no identifican al
responsable de una descarga. La lluvia CR2 falta en los puntos sin pluviómetro a <= 30 km.
"""


# --------------------------------------------------------------------------- ejecución


def ejecutar_p1(directorio: Path = DIRECTORIO, b: int = B_BOOTSTRAP) -> dict:
    """Corre P1 con los datos reales y escribe las salidas en `resultados/v4/p1/`."""
    from poal.analisis.datos import cargar_larga
    from poal.analisis.v3.lluvia import cargar_cr2
    from poal.analisis.v4.vistas import cargar_larga_v4, vista_p1
    larga = cargar_larga_v4()
    pr, estaciones = cargar_cr2()
    p1 = vista_p1(larga, pr, estaciones)
    comunas = (cargar_larga(columnas=["id_estacion", "comuna"]).dropna()
               .drop_duplicates("id_estacion").set_index("id_estacion")["comuna"])

    res = evaluar(*particion(p1, TRAIN_PRINCIPAL, TEST_PRINCIPAL), "2002-09_a_2010-17", b=b)
    transf = evaluar(*particion(p1, TRAIN_TRANSFERENCIA, TEST_TRANSFERENCIA,
                                train_solo_ventana=False), "1993-01_a_2002-17", b=b)
    prior = prioridad(p1, comunas)

    directorio.mkdir(parents=True, exist_ok=True)
    res["metricas"].to_parquet(directorio / "metricas.parquet", index=False)
    res["captura"].to_parquet(directorio / "captura.parquet", index=False)
    res["confusion"].to_parquet(directorio / "confusion.parquet", index=False)
    res["errores"].to_parquet(directorio / "errores.parquet", index=False)
    pd.concat([res["importancia"], transf["importancia"]]).to_parquet(
        directorio / "importancia.parquet", index=False)
    pd.concat([res["cv_arbol"], transf["cv_arbol"]]).to_parquet(directorio / "cv_arbol.parquet",
                                                                 index=False)
    transf["metricas"].to_parquet(directorio / "transferencia.parquet", index=False)
    transf["captura"].to_parquet(directorio / "transferencia_captura.parquet", index=False)
    prior.to_parquet(directorio / "prioridad.parquet", index=False)
    h = res["hiper_arbol"]
    (directorio / "arbol.txt").write_text(
        f"# Árbol de decisión (entropía), entrenamiento 2002-2009 (SGS)\n"
        f"# max_depth={h['max_depth']}, min_samples_leaf={h['min_samples_leaf']} "
        f"(elegidos con GroupKFold por grupo_validacion, ver cv_arbol.parquet)\n"
        f"# weights: [no excede, excede] = n de filas de entrenamiento en la hoja\n\n"
        + res["texto_arbol"], encoding="utf-8")
    (directorio / "hallazgo.md").write_text(texto_hallazgo(res, prior, transf), encoding="utf-8")
    (directorio / "relevancia.md").write_text(texto_relevancia(res, transf), encoding="utf-8")
    return dict(principal=res, transferencia=transf, prioridad=prior)
