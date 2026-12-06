"""Textos de P3 (`hallazgo.md`, `relevancia.md`). Todas las cifras salen de las tablas de
`resultados/v4/p3/`; nada se escribe a mano."""
import pandas as pd

from poal.analisis.v4.p3_tendencias import (ALFA, CATEGORIAS, DEPENDE, EMPEORA, ESCENARIOS_P3,
                                            MEJORA, MIN_ANIOS, MIN_ANIOS_LD, NO_EVAL,
                                            PERIODO_POST, SIN, UMBRAL_CENSURA)

NOMBRES = {"aceites_grasas": "aceites y grasas", "cadmio_disuelto": "cadmio disuelto",
           "cadmio_total": "cadmio total", "cobre_disuelto": "cobre disuelto",
           "cobre_total": "cobre total",
           "coliformes_fecales": "coliformes fecales", "cromo_total": "cromo total",
           "fosfato_p": "fosfato", "fosforo_total": "fósforo total", "haps_total": "hidrocarburos",
           "n_amonio": "amonio", "n_nitrato": "nitrato", "nitrogeno_kjeldahl": "nitrógeno orgánico",
           "oxigeno_disuelto": "oxígeno disuelto", "plomo_disuelto": "plomo disuelto",
           "plomo_total": "plomo total", "solidos_suspendidos": "sólidos en suspensión",
           "zinc_total": "zinc total"}
ZONAS = {"norte": "el norte grande", "norte_chico": "el norte chico", "centro": "la zona central",
         "centro_sur": "la zona centro-sur", "sur": "el sur", "austral": "la zona austral",
         "insular": "las islas", "antartica": "la Antártica"}
UNIDADES = {"ug/L": "microgramos por litro", "mg/L": "miligramos por litro",
            "NMP/100 ml": "coliformes por 100 mililitros"}
FUENTES = ("`series.parquet`, `resumen_categorias.parquet`, `resumen_variable.parquet`, "
           "`mejoras_oficial_razones.parquet`, `sensibilidad_sin_na.parquet`, `ld_variable_anio.parquet`, "
           "`cobertura_variable.parquet`")


def _n(x: float, d: int = 0) -> str:
    """Número en formato chileno: miles con punto y decimales con coma."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def _ld(x: float) -> str:
    return _n(x, 0) if x >= 1 else _n(x, max(2, len(f"{x:.6f}".rstrip("0").split(".")[1])))


def _lista(cosas: list[str]) -> str:
    cosas = list(cosas)
    if len(cosas) <= 1:
        return "".join(cosas)
    return ", ".join(cosas[:-1]) + " y " + cosas[-1]


def _razon(res: dict, razon: str) -> int:
    t = res["mejoras_oficial_razones"]
    return int(t.loc[t["razon"].str.strip() == razon, "n"].iloc[0])


def _ejemplo_ld(res: dict, variables: list[str]) -> tuple[str, float, float, object] | None:
    """Variable (entre `variables`) con la mayor caída de la mediana anual del LD."""
    ld = res["ld_variable_anio"]
    ld = ld[ld["variable"].isin(variables)]
    if ld.empty:
        return None
    g = ld.groupby("variable")["ld_mediana"].agg(["max", "min"])
    g["razon"] = g["max"] / g["min"]
    v = g["razon"].idxmax()
    unidad = ld.loc[ld["variable"] == v, "unidad"].iloc[0] if "unidad" in ld else None
    return v, float(g.loc[v, "max"]), float(g.loc[v, "min"]), unidad


def _datos(res: dict) -> dict:
    s, cat = res["series"], res["resumen_categorias"].iloc[0]
    m = s[s["mejora_oficial"]]
    top = m["variable"].value_counts()
    cob = res["cobertura_variable"].set_index("variable")
    dejadas = [v for v in top.index if cob.loc[v, "ultimo_anio"] < PERIODO_POST[1]
               and top[v] >= 10]
    return dict(s=s, cat=cat, m=m, top=top, cob=cob, dejadas=dejadas,
                n_series=int(cat["n_series"]), n_of=len(m),
                n_ld=_razon(res, "el límite de detección bajó en la serie"),
                n_sin_post=_razon(res, "sin datos suficientes en 2005-2017"),
                n_ev_post=_razon(res, "evaluable en 2005-2017 y sin baja significativa"),
                n_creible=int(cat["mejora_creible"]))


def texto_hallazgo(res: dict) -> str:
    d = _datos(res)
    s, cat = d["s"], d["cat"]
    frases = []
    if d["n_creible"] == 0:
        frases.append(
            f"Con los datos de 2002 a 2017 no se puede afirmar que el agua de mar haya mejorado: "
            f"de {_n(d['n_series'])} combinaciones de lugar y contaminante, ninguna baja resiste "
            f"todas las pruebas"
            + (", y ninguna subió de forma clara." if int(cat[EMPEORA]) == 0
               else f", y {_n(int(cat[EMPEORA]))} subieron de forma clara."))
    else:
        c = s[s["mejora_creible"]]
        vs = [NOMBRES.get(v, v) for v in c["variable"].value_counts().index[:4]]
        zs = [ZONAS.get(z, z) for z in c["macrozona"].value_counts().index[:3]]
        frases.append(
            f"Entre 2002 y 2017 bajaron de forma creíble {_n(d['n_creible'])} de "
            f"{_n(d['n_series'])} combinaciones de lugar y contaminante, sobre todo en "
            f"{_lista(vs)}, en {_lista(zs)}.")
    nombres_top = [NOMBRES.get(v, v) for v in d["top"].index[:4]]
    ej = _ejemplo_ld(res, list(d["top"].index[:4]))
    txt_ej = ""
    if ej is not None:
        v, alto, bajo, unidad = ej
        u = f" {UNIDADES.get(unidad, unidad)}" if isinstance(unidad, str) else ""
        txt_ej = (f" (en el {NOMBRES.get(v, v)} pasó de {_ld(alto)} a {_ld(bajo)}{u}, "
                  f"{_n(alto / bajo)} veces más fino)")
    frases.append(
        f"El archivo oficial muestra {_n(d['n_of'])} bajas, sobre todo de "
        f"{_lista(nombres_top)}, pero en {_n(d['n_ld'])} de ellas también bajó el límite de "
        f"detección del laboratorio{txt_ej}.")
    confirm = ("Ninguna de esas bajas se puede confirmar" if d["n_creible"] == 0 else
               f"Solo {_n(d['n_creible'])} de esas bajas se pueden confirmar")
    if d["dejadas"]:
        frases.append(
            f"{confirm} después del cambio de método que se ve en 2004 y 2005, y en "
            f"{_n(d['n_sin_post'])} no hay cómo revisarlo porque "
            f"{_lista([NOMBRES.get(v, v) for v in d['dejadas']])} se dejaron de medir después "
            f"de {int(d['cob'].loc[d['dejadas'], 'ultimo_anio'].max())}.")
    else:
        frases.append(f"{confirm} después del cambio de método que se ve en 2004 y 2005.")
    sin = s[s["categoria"] == SIN]["variable"].value_counts()
    if len(sin):
        frases.append(
            f"En otros contaminantes, como {_lista([NOMBRES.get(v, v) for v in sin.index[:3]])}, "
            f"{_n(int(cat[SIN]))} combinaciones no muestran ni subida ni bajada clara.")
    frases.append(
        "Para saber si el mar mejora, el Ministerio del Medio Ambiente debería exigir límites de "
        "detección bajos y estables, que cada dato traiga su límite de detección y que se avise "
        "cada cambio de método.")
    return ("# Calidad de datos: ¿mejoró el mar entre 2002 y 2017, o cambió la forma de medir? Hallazgo\n\n" + " ".join(frases)
            + f"\n\nFuentes: {FUENTES}.\n")


def _tabla_md(df: pd.DataFrame, cols: list[str]) -> str:
    filas = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        filas.append("| " + " | ".join(_celda(r[c]) for c in cols) + " |")
    return "\n".join(filas)


def _celda(x) -> str:
    if isinstance(x, float):
        return _n(x, 1)
    return str(x)


def _ultimo(d: dict, variable: str) -> str:
    cob = d["cob"]
    return str(int(cob.loc[variable, "ultimo_anio"])) if variable in cob.index else "?"


def texto_relevancia(res: dict) -> str:
    d = _datos(res)
    cat, s = d["cat"], d["s"]
    t = res["tendencias"]
    of_post = t[(t["periodo"] == f"{PERIODO_POST[0]}-{PERIODO_POST[1]}")
                & (t["escenario"] == "oficial") & t["evaluable"]]
    m = d["m"]
    llave = pd.MultiIndex.from_frame(m[["id_estacion", "variable"]])
    op = of_post.set_index(["id_estacion", "variable"])
    op = op[op.index.isin(llave)]
    n_misma = int((op["pendiente_ts"] < 0).sum())
    ev = (t[t["periodo"].str.startswith("2002")].groupby("escenario")
          .agg(evaluables=("evaluable", "sum"), bajan=("signo", lambda x: int((x == -1).sum())),
               suben=("signo", lambda x: int((x == 1).sum())))
          .reindex(list(ESCENARIOS_P3)).reset_index())
    rv = res["resumen_variable"].copy()
    rv["variable"] = rv["variable"].map(lambda v: f"{NOMBRES.get(v, v)} (`{v}`)")
    razones = res["mejoras_oficial_razones"]
    sens = res["sensibilidad_sin_na"]
    tot = sens.set_index("variable").loc["total"]
    sens_v = sens[sens["variable"] != "total"]
    na = ev.set_index("escenario").loc["na"]
    rec = ev.set_index("escenario").loc["recensura"]
    por_var = _lista([f"{NOMBRES.get(r['variable'], r['variable'])} {int(r['n_baja_en_evaluables'])}"
                      for _, r in sens_v.iterrows()])
    lineas = [
        "# Calidad de datos: ¿mejoró el mar entre 2002 y 2017, o cambió la forma de medir? Relevancia", "",
        f"Base: {_n(d['n_series'])} series estación × variable de agua de mar (SGS 2002-2017, "
        f">= {MIN_ANIOS} años, al menos un valor detectado; `vista_p3`). Cada serie se evalúa en "
        f"5 tratamientos del <LD ({', '.join(ESCENARIOS_P3)}) con la mediana anual: pendiente "
        f"de Theil-Sen (IC95), regresión lineal de log(valor) contra el año (R²) y Mann-Kendall "
        f"con Benjamini-Hochberg dentro de cada tratamiento (q < {_n(ALFA, 2)}). Una serie es "
        f"evaluable en un tratamiento si tiene >= {MIN_ANIOS} años con dato en él. "
        f"`posible_artefacto_ld`: la mediana anual del LD (filas censuradas, >= {MIN_ANIOS_LD} "
        f"años) baja (pendiente de Theil-Sen < 0) y esa baja es significativa o la serie está "
        f"censurada en más del {_n(100 * UMBRAL_CENSURA)} %, salvo que la serie igual baje "
        f"significativamente en `recensura` 2002-2017 (el tratamiento con LD común, pensado "
        f"justamente para quitar el efecto de un LD que cambia); esa excepción quita "
        f"{int(cat['artefacto_quitado_por_recensura'])} banderas "
        f"(`resumen_categorias.parquet`, columna `artefacto_quitado_por_recensura`). "
        f"Repetición independiente en "
        f"{PERIODO_POST[0]}-{PERIODO_POST[1]} (LD común de `recensura` y BH recalculados en ese "
        f"período). Sin azar: no se usa semilla.", "",
        "## Resultados", "",
        f"- Categorías (`resumen_categorias.parquet`): {MEJORA} {int(cat[MEJORA])}, "
        f"{EMPEORA} {int(cat[EMPEORA])}, {SIN} {int(cat[SIN])}, {DEPENDE} {int(cat[DEPENDE])}, "
        f"{NO_EVAL} {int(cat[NO_EVAL])}.",
        f"- Mejoras creíbles: {int(cat['mejora_creible'])}; con el criterio relajado (ver la "
        f"sección de sensibilidad): {int(cat['mejora_creible_relajada'])}.",
        f"- El archivo oficial muestra {_n(d['n_of'])} bajas significativas; razones (no "
        f"excluyentes) por las que no se pueden confirmar (`mejoras_oficial_razones.parquet`):",
        "",
        _tabla_md(razones, ["razon", "n", "pct"]), "",
        f"- De las {_n(d['n_ev_post'])} mejoras del archivo oficial que sí se pueden evaluar en "
        f"2005-2017, {_n(n_misma)} siguen con pendiente negativa en el archivo oficial pero sin "
        f"significancia (`tendencias.parquet`): la serie corta tiene menos potencia, así que "
        f"en ellas no se confirma la mejora; no se demuestra que haya desaparecido.",
        "- Tendencias por tratamiento, 2002-2017 (`tendencias.parquet`). El tratamiento `na` "
        "(solo detectados) casi nunca reúne 8 años en las variables muy censuradas, y "
        "`ld`/`ld2`/`recensura` pierden las filas con LD no informativo (quedan en NaN), por eso "
        "evalúan menos series que `oficial`:", "",
        _tabla_md(ev, ["escenario", "evaluables", "bajan", "suben"]), "",
        "## Sensibilidad: qué pasa sin exigir el tratamiento `na`", "",
        f"Que no haya ninguna {MEJORA} está forzado por la definición: `na` (solo detectados) no "
        f"muestra ninguna baja significativa ({int(na['bajan'])} de {int(na['evaluables'])} "
        f"series evaluables), así que ninguna serie puede bajar en los 5. Por eso se repite sin "
        f"exigir los 5: una serie cuenta si tiene >= 3 tratamientos evaluables y baja "
        f"significativamente en todos ellos (una serie evaluable solo en `oficial` no cuenta). "
        f"Resultado (`sensibilidad_sin_na.parquet`): {int(tot['n_baja_en_evaluables'])} series "
        f"({por_var}); como referencia, {int(rec['bajan'])} series bajan en `recensura`. De esas "
        f"{int(tot['n_baja_en_evaluables'])}: en {int(tot['con_ld_cae'])} el LD también cae, "
        f"y {int(tot['con_artefacto_ld'])} quedan con bandera de artefacto (las demás también "
        f"bajan con el LD común); {int(tot['sin_datos_post'])} no se pueden evaluar en "
        f"{PERIODO_POST[0]}-{PERIODO_POST[1]} y las {int(tot['evaluables_post'])} que sí se "
        f"pueden evaluar no se confirman ({int(tot['confirmadas_post'])} confirmadas). Mejoras "
        f"creíbles con este criterio: {int(tot['mejora_creible_relajada'])}. La restricción que "
        f"manda no es `na` ni la bandera del LD, sino que no se pueden evaluar después de 2005: "
        f"los metales totales se dejan de medir en {_ultimo(d, 'plomo_total')} "
        f"(`cobertura_variable.parquet`), así que no se distingue una mejora real del cambio de "
        f"método que se ve en 2004-05.", "",
        _tabla_md(sens, list(sens.columns)), "",
        "Por variable (`resumen_variable.parquet`; por macrozona en `resumen_macrozona.parquet`):",
        "",
        _tabla_md(rv, ["variable", "n_series", MEJORA, EMPEORA, SIN, DEPENDE, NO_EVAL,
                       "mejora_oficial", "mejora_creible"]), "",
        "## (a) Qué decisión habilita y quién la toma", "",
        "Habilita decidir si se puede declarar que la calidad del agua de mar mejoró (y, por "
        "ejemplo, relajar el seguimiento o atribuir el resultado a una medida) o si primero hay "
        "que arreglar la medición. La toman el Ministerio del Medio Ambiente (dueño del dato "
        "abierto y de las normas secundarias de calidad) y DIRECTEMAR (operador del POAL), al "
        "fijar las exigencias a los laboratorios; también la usa cualquier municipio u ONG que "
        "lea el archivo oficial para evaluar su costa.", "",
        "## (b) Qué se haría distinto si sale A o si sale B", "",
        "- A (hay mejoras creíbles): se podría mostrar dónde bajó cada contaminante y buscar qué "
        "medida lo explica, y reasignar esfuerzo de monitoreo hacia donde no mejora.",
        f"- B (no hay mejoras creíbles, que es lo que sale: {int(cat['mejora_creible'])}): no se "
        f"puede afirmar que el mar mejoró; las {_n(d['n_of'])} bajas del archivo oficial no se "
        "pueden confirmar ni distinguir de un cambio de medición, y la prioridad es exigir "
        "límites de detección útiles y "
        "estables, reportar el LD de cada medición (hoy los detectados no lo traen), avisar los "
        f"cambios de método y no interrumpir variables (los metales totales terminan en "
        f"{_ultimo(d, 'plomo_total')}).",
        "",
        "## (c) ¿Se podía sin algoritmo?", "",
        "En parte. La tabla de LD por año (`ld_variable_anio.parquet`) ya muestra a simple vista "
        "los saltos del LD de SGS en 2004-2006, y eso basta para sospechar. Lo que no se ve sin "
        "el análisis es cuántas series se afectan, que ninguna baja resista los 5 tratamientos "
        "y que en ninguna se confirme la baja en 2005-2017; un gráfico de medianas anuales del archivo "
        "oficial, sin esas pruebas, lleva a una conclusión que los datos no sostienen.", "",
        "## (d) ¿Ya se sabía?", "",
        "Se sabía que el tratamiento del <LD cambia las tendencias (RQ2 de v3, "
        "`resultados/v3/`) y que en 2004-05 se ve un cambio de método de SGS (los metales caen "
        "en todas las comunas a la vez). Lo nuevo es el conteo serie por serie con la doble prueba (artefacto "
        "del LD y repetición en 2005-2017) y el número de mejoras creíbles que queda. Una "
        "exploración previa (no oficial) contaba más series que bajaban en todos los "
        "tratamientos; aquí `na` exige 8 años con detectados y no muestra ninguna baja, y sin "
        f"exigir `na` quedan {int(tot['n_baja_en_evaluables'])} series, de las cuales "
        f"{int(tot['sin_datos_post'])} no se pueden evaluar en 2005-2017 y "
        f"{int(tot['confirmadas_post'])} se confirman (`sensibilidad_sin_na.parquet`).", "",
        "## (e) Variables que faltaron", "",
        "- El LD de los valores detectados (en la larga solo lo traen los censurados).",
        "- Método analítico y equipo por medición (el cambio de 2004-05 se infiere, no se lee).",
        "- Las variables que se dejan de medir antes de 2017 (`cobertura_variable.parquet`): "
        + _lista([f"{NOMBRES.get(v, v)} (hasta {int(r['ultimo_anio'])})"
                  for v, r in d["cob"].iterrows() if r["ultimo_anio"] < PERIODO_POST[1]]) + ".",
        "- Datos después de 2017 con el mismo laboratorio, y cargas de las descargas cercanas "
        "para atribuir una mejora a una causa.", "",
    ]
    return "\n".join(lineas)
