"""P3: desde 2019 no se miden coliformes; ¿lo que se sigue midiendo sirve para detectar la
contaminación fecal? (clasificación), y qué dejó de vigilarse con el recorte de 2019.

Unidad: la misma de P1 (estación-fecha de agua de mar, SGS 2002-2017, `excede` = coliformes
fecales > 1000 NMP/100 mL). A cada fila se le agregan las variables que el programa SIGUE
midiendo desde 2019 (`variables_vigentes`: medidas en agua de mar 2019+ y detectadas en al
menos el 10 % de esas mediciones). Un valor bajo el límite de detección se reemplaza por LD/2
y lo que no se midió ese día queda en -1 (el árbol puede separarlo; no se imputa).

Modelos (misma partición temporal que P1: aprender 2002-2009, probar 2010-2017):
(0) regla simple = historial de la estación (la referencia de P1);
(1) árbol de decisión (entropía) solo con las variables vigentes;
(2) árbol con las variables vigentes más el historial (¿agregan algo sobre el historial?).
Hiperparámetros del árbol por GroupKFold por `grupo_validacion` (bahías completas fuera).

Recorte de 2019: qué estaciones de la ventana principal siguen con mediciones desde 2019,
cuántas excedencias tenían, y a qué distancia quedó la estación vigente más cercana.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.tree import DecisionTreeClassifier, export_text

from poal.analisis.config import SEMILLA
from poal.analisis.v3.excedencias import MATRIZ, VARIABLE
from poal.analisis.v4.p1_clasificacion import (
    B_BOOTSTRAP, N_PLIEGUES, REFERENCIA, REJILLA_ARBOL, TEST_PRINCIPAL, TRAIN_PRINCIPAL,
    VENTANA_PRIORIDAD, bootstrap_diferencia, curva_captura, historial_suavizado, particion)
from poal.rutas import RESULTADOS

ANIO_RECORTE = 2019
MIN_DETECCION_VIGENTE = 0.10
MIN_ESTACIONES_VIGENTE = 30
MIN_COBERTURA_HISTORICA = 0.20
MIN_EXC_CRONICA = 3
FALTANTE = -1.0
MODELOS = (REFERENCIA, "arbol_vigentes", "arbol_vigentes_historial")
DIRECTORIO = RESULTADOS / "v4" / "vigilancia"


# --------------------------------------------------------------------------- datos


def _agua(larga: pd.DataFrame) -> pd.DataFrame:
    return larga[(larga["matriz"] == MATRIZ) & ~larga["excluida"].astype(bool)]


def variables_vigentes(larga: pd.DataFrame, desde: int = ANIO_RECORTE,
                       min_deteccion: float = MIN_DETECCION_VIGENTE,
                       min_estaciones: int = MIN_ESTACIONES_VIGENTE) -> pd.DataFrame:
    """Variables medidas en agua de mar desde `desde`, con filas, estaciones y fracción
    detectada (`censura == "ninguna"`). `usable` = medida en >= `min_estaciones` estaciones
    y detectada en >= `min_deteccion` de esas mediciones."""
    d = _agua(larga)
    d = d[d["anio"] >= desde]
    t = (d.groupby("variable")
         .agg(filas=("anio", "size"), estaciones=("id_estacion", "nunique"),
              fraccion_detectada=("censura", lambda c: float((c == "ninguna").mean())))
         .reset_index().sort_values(["filas", "variable"], ascending=[False, True]))
    t["usable"] = (t["fraccion_detectada"] >= min_deteccion) & (t["estaciones"] >= min_estaciones)
    return t.reset_index(drop=True)


def predictores(larga: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    """Una fila por (id_estacion, fecha) con el máximo entre profundidades de cada variable
    (valores <LD como LD/2), solo fechas exactas. Índice: (id_estacion, fecha)."""
    d = _agua(larga)
    d = d[d["variable"].isin(variables) & ~d["fecha_aproximada"].astype(bool)].copy()
    d["v"] = d["valor"].where(d["censura"] != "izq", d["ld"] / 2)
    d = d.dropna(subset=["v"])
    t = d.pivot_table(index=["id_estacion", "fecha"], columns="variable", values="v",
                      aggfunc="max")
    return t.reindex(columns=variables)


def unir(p1: pd.DataFrame, pred: pd.DataFrame) -> pd.DataFrame:
    """`p1` con las columnas de `pred` (FALTANTE donde no se midió). Conserva el índice."""
    x = pred.reindex(pd.MultiIndex.from_frame(p1[["id_estacion", "fecha"]]))
    x.index = p1.index
    return pd.concat([p1, x.fillna(FALTANTE)], axis=1)


# --------------------------------------------------------------------------- modelos


def nuevo_arbol(max_depth: int, min_samples_leaf: int, semilla: int = SEMILLA):
    return DecisionTreeClassifier(criterion="entropy", max_depth=max_depth,
                                  min_samples_leaf=min_samples_leaf, random_state=semilla)


def elegir_arbol(x: pd.DataFrame, y: pd.Series, grupos: pd.Series,
                 rejilla: dict = REJILLA_ARBOL, n_pliegues: int = N_PLIEGUES,
                 semilla: int = SEMILLA) -> tuple[dict, pd.DataFrame]:
    """Como `p1_clasificacion.elegir_arbol`, pero con atributos numéricos (sin codificar)."""
    pliegues = list(GroupKFold(n_splits=n_pliegues).split(x, y, grupos))
    filas = []
    for prof in rejilla["max_depth"]:
        for hoja in rejilla["min_samples_leaf"]:
            aps = []
            for itr, iva in pliegues:
                if y.iloc[iva].sum() == 0 or y.iloc[itr].sum() == 0:
                    continue
                m = nuevo_arbol(prof, hoja, semilla).fit(x.iloc[itr], y.iloc[itr])
                aps.append(average_precision_score(y.iloc[iva], m.predict_proba(x.iloc[iva])[:, 1]))
            filas.append(dict(max_depth=prof, min_samples_leaf=hoja, pr_auc_cv=float(np.mean(aps)),
                              n_pliegues_validos=len(aps)))
    cv = pd.DataFrame(filas)
    orden = cv.sort_values(["pr_auc_cv", "max_depth", "min_samples_leaf"],
                           ascending=[False, True, False])
    cv["elegido"] = cv.index == orden.index[0]
    mejor = orden.iloc[0]
    return dict(max_depth=int(mejor["max_depth"]), min_samples_leaf=int(mejor["min_samples_leaf"])), cv


def evaluar(tr: pd.DataFrame, te: pd.DataFrame, variables: list[str], b: int = B_BOOTSTRAP,
            semilla: int = SEMILLA, rejilla: dict = REJILLA_ARBOL) -> dict:
    """Regla simple (historial) contra árbol con variables vigentes, con y sin historial."""
    h_tr, h_te = historial_suavizado(tr, te)
    y_tr, y_te = tr["excede"].astype(int), te["excede"].astype(int)
    conjuntos = {"arbol_vigentes": variables,
                 "arbol_vigentes_historial": [*variables, "historial"]}
    xs_tr = {"arbol_vigentes": tr[variables],
             "arbol_vigentes_historial": tr[variables].assign(historial=h_tr)}
    xs_te = {"arbol_vigentes": te[variables],
             "arbol_vigentes_historial": te[variables].assign(historial=h_te)}
    probs = {REFERENCIA: h_te.to_numpy()}
    cvs, textos, imp, hipers = [], {}, [], {}
    for n, cols in conjuntos.items():
        hiper, cv = elegir_arbol(xs_tr[n], y_tr, tr["grupo_validacion"], rejilla, semilla=semilla)
        arbol = nuevo_arbol(hiper["max_depth"], hiper["min_samples_leaf"], semilla)
        arbol.fit(xs_tr[n], y_tr)
        probs[n] = arbol.predict_proba(xs_te[n])[:, 1]
        cvs.append(cv.assign(modelo=n))
        hipers[n] = hiper
        textos[n] = export_text(arbol, feature_names=cols, show_weights=True, decimals=3)
        imp += [dict(modelo=n, atributo=a, importancia=float(v))
                for a, v in zip(cols, arbol.feature_importances_)]
    metricas = pd.DataFrame([dict(modelo=n, pr_auc=average_precision_score(y_te, p),
                                  roc_auc=roc_auc_score(y_te, p),
                                  prevalencia_prueba=float(y_te.mean()), n_prueba=len(te),
                                  excedencias_prueba=int(y_te.sum()),
                                  estaciones_prueba=te["id_estacion"].nunique())
                             for n, p in probs.items()])
    ic = bootstrap_diferencia(te, probs, b=b, semilla=semilla)
    metricas = metricas.merge(ic, on="modelo", how="left")
    metricas.loc[metricas["modelo"] == REFERENCIA, "supera_a_regla"] = False
    metricas["supera_a_regla"] = metricas["supera_a_regla"].astype(bool)
    metricas["peor_que_regla"] = metricas["ic95_sup"].lt(0).fillna(False).astype(bool)
    captura = pd.concat([curva_captura(te, p).assign(modelo=n) for n, p in probs.items()],
                        ignore_index=True)
    cobertura = pd.DataFrame([dict(variable=v, fraccion_medida_entrenamiento=float((tr[v] != FALTANTE).mean()),
                                   fraccion_medida_prueba=float((te[v] != FALTANTE).mean()))
                              for v in variables])
    return dict(metricas=metricas, captura=captura, cv_arbol=pd.concat(cvs, ignore_index=True),
                importancia=pd.DataFrame(imp), textos_arbol=textos, hiper=hipers,
                cobertura=cobertura, probs=probs)


# --------------------------------------------------------------------------- recorte


def _haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def recorte(larga: pd.DataFrame, p1: pd.DataFrame, comunas: pd.Series,
            desde: int = ANIO_RECORTE, ventana=VENTANA_PRIORIDAD,
            min_exc: int = MIN_EXC_CRONICA) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(estaciones, resumen).

    `estaciones`: una fila por estación con coliformes en la ventana principal: mediciones,
    excedencias, `sigue` (tiene alguna medición de agua de mar desde `desde`), `cronica`
    (>= `min_exc` excedencias) y distancia a la estación vigente más cercana (0 si sigue).
    `resumen`: por grupo (sigue / no sigue) y total, más las filas de coliformes desde `desde`.
    """
    agua = _agua(larga)
    vigentes = set(agua.loc[agua["anio"] >= desde, "id_estacion"])
    pos = agua.groupby("id_estacion")[["latitud", "longitud"]].median()
    d = p1[p1["ventana_principal"] & p1["anio"].between(*ventana)]
    t = (d.groupby("id_estacion")
         .agg(macrozona=("macrozona", "first"), tipo_sitio=("tipo_sitio", "first"),
              mediciones=("excede", "size"), excedencias=("excede", "sum"),
              ultimo_anio=("anio", "max"))
         .reset_index())
    t["comuna"] = t["id_estacion"].map(comunas)
    t["sigue"] = t["id_estacion"].isin(vigentes)
    t["cronica"] = t["excedencias"] >= min_exc
    t["pct_excedencia"] = 100.0 * t["excedencias"] / t["mediciones"]
    act = pos.loc[sorted(vigentes & set(pos.index))].dropna()
    dist = []
    for e, s in zip(t["id_estacion"], t["sigue"]):
        if s:
            dist.append(0.0)
        elif e in pos.index and len(act) and pos.loc[e].notna().all():
            p = pos.loc[e]
            dist.append(float(np.min(_haversine_km(p["latitud"], p["longitud"],
                                                   act["latitud"].to_numpy(),
                                                   act["longitud"].to_numpy()))))
        else:
            dist.append(np.nan)
    t["dist_vigente_km"] = dist
    t = t.sort_values(["pct_excedencia", "id_estacion"], ascending=[False, True]).reset_index(drop=True)

    def _fila(g: pd.DataFrame, nombre: str) -> dict:
        return dict(grupo=nombre, estaciones=len(g), mediciones=int(g["mediciones"].sum()),
                    excedencias=int(g["excedencias"].sum()),
                    pct_excedencia=100.0 * g["excedencias"].sum() / max(g["mediciones"].sum(), 1),
                    cronicas=int(g["cronica"].sum()))
    resumen = pd.DataFrame([_fila(t[t["sigue"]], "sigue"), _fila(t[~t["sigue"]], "eliminada"),
                            _fila(t, "total")])
    cf = agua[(agua["variable"] == VARIABLE) & (agua["anio"] >= desde)]
    resumen["filas_coliformes_desde_2019"] = len(cf)
    resumen["estaciones_nuevas_desde_2019"] = len(vigentes - set(t["id_estacion"]))
    return t, resumen


# --------------------------------------------------------------------------- textos


def _fmt(x: float, d: int = 0) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def _nombres(variables: list[str]) -> str:
    bonito = {"n_amonio": "amonio", "n_nitrato": "nitrato", "fosfato_p": "fosfato",
              "dbo5": "DBO5 (materia orgánica)"}
    v = [bonito.get(x, x) for x in variables]
    return ", ".join(v[:-1]) + " y " + v[-1] if len(v) > 1 else v[0]


def texto_hallazgo(res: dict, est: pd.DataFrame, resumen: pd.DataFrame,
                   variables: list[str]) -> str:
    met = res["metricas"].set_index("modelo")
    r = resumen.set_index("grupo")
    av, ref = met.loc["arbol_vigentes"], met.loc[REFERENCIA]
    sirve = bool(av["supera_a_regla"]) or av["roc_auc"] >= 0.7
    frases = [
        f"**Desde 2019 el programa no tiene ni una medición de coliformes fecales** "
        f"({int(r.loc['total', 'filas_coliformes_desde_2019'])} filas), y lo que sigue midiendo "
        f"({_nombres(variables)}) "
        + ("no sirve para reemplazarlos: " if not sirve else "ayuda en parte: ")
        + f"un árbol de decisión que aprendió con 2002-2009 solo con esas variables distinguió los "
        f"episodios sobre la norma de 2010-2017 con un ROC-AUC de {_fmt(av['roc_auc'], 2)} "
        f"(0,5 es el azar), contra {_fmt(ref['roc_auc'], 2)} del historial de cada punto.",
        f"Con el recorte, {int(r.loc['eliminada', 'estaciones'])} de "
        f"{int(r.loc['total', 'estaciones'])} estaciones con coliformes en 2002-2017 dejaron de "
        f"medirse, y no eran las más limpias: pasaban la norma en "
        f"{_fmt(r.loc['eliminada', 'pct_excedencia'], 1)} % de las muestras, contra "
        f"{_fmt(r.loc['sigue', 'pct_excedencia'], 1)} % en las que siguen.",
        f"De las {int(r.loc['total', 'cronicas'])} estaciones con {MIN_EXC_CRONICA} o más "
        f"episodios, {int(r.loc['eliminada', 'cronicas'])} ya no se miden.",
    ]
    peor = est[~est["sigue"]].head(3)
    if len(peor):
        lugares = "; ".join(f"{row.id_estacion} ({row.comuna}, {_fmt(row.pct_excedencia)} %, la "
                            f"vigente más cercana a {_fmt(row.dist_vigente_km)} km)"
                            for row in peor.itertuples())
        frases.append(f"Las eliminadas con más episodios: {lugares}.")
    fuentes = ("Fuentes: `metricas.parquet`, `recorte_resumen.parquet`, `recorte_estaciones.parquet` "
               "y `variables_vigentes.parquet`.")
    return "# P3. Hallazgo\n\n" + " ".join(frases) + "\n\n" + fuentes + "\n"


def _tabla_md(met: pd.DataFrame) -> str:
    met = met.set_index("modelo")
    filas = []
    for m in MODELOS:
        dif = ("referencia" if m == REFERENCIA else
               f"{_fmt(met.loc[m, 'dif_pr_auc'], 3)} [{_fmt(met.loc[m, 'ic95_inf'], 3)}; "
               f"{_fmt(met.loc[m, 'ic95_sup'], 3)}]")
        filas.append(f"| {m} | {_fmt(met.loc[m, 'pr_auc'], 3)} | {_fmt(met.loc[m, 'roc_auc'], 3)} | {dif} |")
    return ("| modelo | PR-AUC | ROC-AUC | diferencia de PR-AUC con el historial [IC95, bootstrap por estación] |\n"
            "|---|---|---|---|\n" + "\n".join(filas))


def texto_relevancia(res: dict, resumen: pd.DataFrame, vig: pd.DataFrame) -> str:
    met = res["metricas"]
    ref = met.set_index("modelo").loc[REFERENCIA]
    r = resumen.set_index("grupo")
    usadas = vig[vig["usada"]]
    descartadas = vig[~vig["usable"]]
    poco_historicas = vig[vig["usable"] & ~vig["usada"]]
    return f"""# P3. Por qué importa

Pregunta: desde 2019 no se miden coliformes; ¿lo que se sigue midiendo sirve para detectar la
contaminación fecal?

**Variables vigentes usadas** (`variables_vigentes.parquet`; medidas en agua de mar desde
{ANIO_RECORTE} en al menos {MIN_ESTACIONES_VIGENTE} estaciones, detectadas en al menos
{_fmt(100 * MIN_DETECCION_VIGENTE)} % de esas mediciones y medidas en al menos
{_fmt(100 * MIN_COBERTURA_HISTORICA)} % de las muestras de 2002-2017): {", ".join(usadas["variable"])}.
Quedan fuera {len(descartadas)} variables que casi no se detectan o se miden en pocas
estaciones desde {ANIO_RECORTE} (metales disueltos, HAP y otras)
y {len(poco_historicas)} que casi no se midió o midieron en 2002-2017 ({", ".join(poco_historicas["variable"]) or "ninguna"}). Oxígeno disuelto y sólidos no se
miden desde {ANIO_RECORTE}, y el archivo no trae temperatura.

**Prueba** (`metricas.parquet`; aprender 2002-2009, probar 2010-2017, SGS;
{int(ref['excedencias_prueba'])} excedencias en {int(ref['n_prueba'])} mediciones):

{_tabla_md(met)}

**Recorte de {ANIO_RECORTE}** (`recorte_resumen.parquet`): siguen {int(r.loc['sigue', 'estaciones'])}
estaciones ({_fmt(r.loc['sigue', 'pct_excedencia'], 2)} % de muestras sobre la norma), se dejaron
de medir {int(r.loc['eliminada', 'estaciones'])} ({_fmt(r.loc['eliminada', 'pct_excedencia'], 2)} %).
Crónicas (>= {MIN_EXC_CRONICA} excedencias): {int(r.loc['eliminada', 'cronicas'])} de
{int(r.loc['total', 'cronicas'])} quedaron sin medir. Desde {ANIO_RECORTE} hay
{int(r.loc['total', 'estaciones_nuevas_desde_2019'])} estaciones nuevas, sin historial de coliformes.

**(a) Decisión que habilita y quién la toma.** Si el protocolo del POAL (DIRECTEMAR y MMA)
debe volver a incluir coliformes fecales y en qué puntos. También le sirve a la Seremi de
Salud, que fiscaliza la norma de baño (DS 144), para saber que el POAL ya no le entrega esa
información.

**(b) Qué se haría distinto según el resultado.** Si las variables vigentes anticiparan las
excedencias (A), se podría seguir sin coliformes usando esas variables como alerta. Si no (B),
el programa hoy no ve la contaminación fecal y hay que volver a medirla, empezando por las
estaciones eliminadas con más episodios (`recorte_estaciones.parquet`) y la lista de P1.

**(c) ¿Se podía sin algoritmo?** El recorte es un conteo, sin algoritmo. Saber si las
variables vigentes reemplazan a los coliformes sí necesita un modelo evaluado en años que no
vio: una correlación sola no dice cuánto se anticipa.

**(d) ¿Ya se sabía?** Que los nutrientes no son un buen sustituto de las bacterias fecales es
esperable (tienen otras fuentes: afloramiento, ríos, acuicultura). Lo nuevo es medirlo con
los datos del propio programa y mostrar qué dejó de vigilarse.

**(e) Cautelas.** Los valores bajo el límite de detección entran como LD/2 y lo no medido
como -1; las variables vigentes se miden en 2002-2017 con el laboratorio SGS y desde 2019
con ANAM (otro laboratorio, otros límites), así que un modelo aprendido con SGS no se puede
aplicar tal cual a 2019+. Que una estación "siga" significa que tiene alguna medición de agua
de mar desde {ANIO_RECORTE}, no que se mida igual que antes.
"""


# --------------------------------------------------------------------------- ejecución


def ejecutar_p3(directorio: Path = DIRECTORIO, b: int = B_BOOTSTRAP) -> dict:
    """Corre P3 con los datos reales y escribe `resultados/v4/vigilancia/`."""
    from poal.analisis.datos import cargar_larga
    from poal.analisis.v3.lluvia import cargar_cr2
    from poal.analisis.v4.vistas import cargar_larga_v4, vista_p1
    larga = cargar_larga_v4()
    pr, estaciones = cargar_cr2()
    p1 = vista_p1(larga, pr, estaciones)
    comunas = (cargar_larga(columnas=["id_estacion", "comuna"]).dropna()
               .drop_duplicates("id_estacion").set_index("id_estacion")["comuna"])
    vig = variables_vigentes(larga)
    candidatas = list(vig.loc[vig["usable"], "variable"])
    datos = unir(p1, predictores(larga, candidatas))
    ventana = datos[datos["ventana_principal"]]
    cobertura = {v: float((ventana[v] != FALTANTE).mean()) for v in candidatas}
    vig["cobertura_2002_2017"] = vig["variable"].map(cobertura)
    vig["usada"] = vig["variable"].map(lambda v: cobertura.get(v, 0.0) >= MIN_COBERTURA_HISTORICA)
    variables = list(vig.loc[vig["usada"], "variable"])
    res = evaluar(*particion(datos, TRAIN_PRINCIPAL, TEST_PRINCIPAL), variables, b=b)
    est, resumen = recorte(larga, p1, comunas)

    directorio.mkdir(parents=True, exist_ok=True)
    vig.to_parquet(directorio / "variables_vigentes.parquet", index=False)
    res["metricas"].to_parquet(directorio / "metricas.parquet", index=False)
    res["captura"].to_parquet(directorio / "captura.parquet", index=False)
    res["cv_arbol"].to_parquet(directorio / "cv_arbol.parquet", index=False)
    res["importancia"].to_parquet(directorio / "importancia.parquet", index=False)
    res["cobertura"].to_parquet(directorio / "cobertura.parquet", index=False)
    est.to_parquet(directorio / "recorte_estaciones.parquet", index=False)
    resumen.to_parquet(directorio / "recorte_resumen.parquet", index=False)
    h = res["hiper"]["arbol_vigentes"]
    (directorio / "arbol.txt").write_text(
        f"# Árbol de decisión (entropía) solo con variables vigentes, entrenamiento 2002-2009 (SGS)\n"
        f"# max_depth={h['max_depth']}, min_samples_leaf={h['min_samples_leaf']}\n"
        f"# -1 = no medido ese día; valores <LD como LD/2\n"
        f"# weights: [no excede, excede] = n de filas de entrenamiento en la hoja\n\n"
        + res["textos_arbol"]["arbol_vigentes"], encoding="utf-8")
    (directorio / "hallazgo.md").write_text(texto_hallazgo(res, est, resumen, variables),
                                            encoding="utf-8")
    (directorio / "relevancia.md").write_text(texto_relevancia(res, resumen, vig), encoding="utf-8")
    return dict(resultado=res, recorte=est, resumen=resumen, variables=vig)
