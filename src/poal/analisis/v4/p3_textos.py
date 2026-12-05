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
FUENTES = ("`series.parquet`, `resumen_categorias.parquet`, `resumen_variable.parquet`, "
           "`mejoras_oficial_razones.parquet`, `ld_variable_anio.parquet`, "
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


def _ejemplo_ld(res: dict, variables: list[str]) -> tuple[str, float, float] | None:
    """Variable (entre `variables`) con la mayor caída de la mediana anual del LD."""
    ld = res["ld_variable_anio"]
    ld = ld[ld["variable"].isin(variables)]
    if ld.empty:
        return None
    g = ld.groupby("variable")["ld_mediana"].agg(["max", "min"])
    g["razon"] = g["max"] / g["min"]
    v = g["razon"].idxmax()
    return v, float(g.loc[v, "max"]), float(g.loc[v, "min"])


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
            f"Entre 2002 y 2017 no encontramos ningún contaminante del agua de mar que haya "
            f"bajado de forma creíble: de {_n(d['n_series'])} combinaciones de lugar y "
            f"contaminante revisadas, ninguna baja resiste todas las pruebas"
            + (", y tampoco hay ninguna que haya subido de forma clara." if int(cat[EMPEORA]) == 0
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
        v, alto, bajo = ej
        txt_ej = (f" (en el {NOMBRES.get(v, v)}, el límite de detección pasó de {_ld(alto)} a "
                  f"{_ld(bajo)}, {_n(alto / bajo)} veces más fino)")
    frases.append(
        f"Quien mire el archivo oficial vería {_n(d['n_of'])} bajas, sobre todo de "
        f"{_lista(nombres_top)}, pero en {_n(d['n_ld'])} de ellas el laboratorio empezó a "
        f"detectar cantidades más pequeñas{txt_ej}, y "
        + ("en ninguna se puede confirmar que siga bajando" if d["n_creible"] == 0 else
           f"solo en {_n(d['n_creible'])} se confirma que siga bajando")
        + " después de que el laboratorio cambió su método en 2004 y 2005.")
    if d["dejadas"]:
        frases.append(
            f"Además, {_lista([NOMBRES.get(v, v) for v in d['dejadas']])} se dejaron de medir "
            f"después de {int(d['cob'].loc[d['dejadas'], 'ultimo_anio'].max())}, así que "
            f"no se puede saber si de verdad mejoraron.")
    sin = s[s["categoria"] == SIN]["variable"].value_counts()
    if len(sin):
        frases.append(
            f"En otros contaminantes, como {_lista([NOMBRES.get(v, v) for v in sin.index[:3]])}, "
            f"{_n(int(cat[SIN]))} combinaciones no muestran ni subida ni bajada clara.")
    frases.append(
        "Para poder saber si el mar mejora, el Ministerio del Medio Ambiente debería exigir "
        "límites de detección más bajos que los niveles que importan y que no cambien de un año "
        "a otro, que cada dato venga con su límite de detección y que se avise cuando cambia "
        "el método o el laboratorio.")
    return ("# P3: ¿Mejoró el mar entre 2002 y 2017? Hallazgo\n\n" + " ".join(frases)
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
    lineas = [
        "# P3: ¿Mejoró el mar entre 2002 y 2017? Relevancia", "",
        f"Base: {_n(d['n_series'])} series estación × variable de agua de mar (SGS 2002-2017, "
        f">= {MIN_ANIOS} años, al menos un valor detectado; `vista_p3`). Cada serie se evalúa en "
        f"5 tratamientos del <LD ({', '.join(ESCENARIOS_P3)}) con la mediana anual: pendiente "
        f"de Theil-Sen (IC95), regresión lineal de log(valor) contra el año (R²) y Mann-Kendall "
        f"con Benjamini-Hochberg dentro de cada tratamiento (q < {_n(ALFA, 2)}). Una serie es "
        f"evaluable en un tratamiento si tiene >= {MIN_ANIOS} años con dato en él. "
        f"`posible_artefacto_ld`: la mediana anual del LD (filas censuradas, >= {MIN_ANIOS_LD} "
        f"años) baja (pendiente de Theil-Sen < 0) y esa baja es significativa o la serie está "
        f"censurada en más del {_n(100 * UMBRAL_CENSURA)} %. Repetición independiente en "
        f"{PERIODO_POST[0]}-{PERIODO_POST[1]} (LD común de `recensura` y BH recalculados en ese "
        f"período). Sin azar: no se usa semilla.", "",
        "## Resultados", "",
        f"- Categorías (`resumen_categorias.parquet`): {MEJORA} {int(cat[MEJORA])}, "
        f"{EMPEORA} {int(cat[EMPEORA])}, {SIN} {int(cat[SIN])}, {DEPENDE} {int(cat[DEPENDE])}, "
        f"{NO_EVAL} {int(cat[NO_EVAL])}.",
        f"- Mejoras creíbles: {int(cat['mejora_creible'])}; con el criterio relajado (bajan todos "
        f"los tratamientos evaluables aunque no sean los 5, sin artefacto del LD y siguen "
        f"bajando en 2005-2017): {int(cat['mejora_creible_relajada'])}.",
        f"- El archivo oficial muestra {_n(d['n_of'])} bajas significativas; razones (no "
        f"excluyentes) por las que no se sostienen (`mejoras_oficial_razones.parquet`):", "",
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
        "puede afirmar que el mar mejoró; el archivo oficial induce a error en "
        f"{_n(d['n_of'])} series, y la prioridad es exigir límites de detección útiles y "
        "estables, reportar el LD de cada medición (hoy los detectados no lo traen), avisar los "
        f"cambios de método y no interrumpir variables (los metales totales terminan en "
        f"{int(d['cob'].loc['plomo_total', 'ultimo_anio']) if 'plomo_total' in d['cob'].index else '?'}).",
        "",
        "## (c) ¿Se podía sin algoritmo?", "",
        "En parte. La tabla de LD por año (`ld_variable_anio.parquet`) ya muestra a simple vista "
        "los saltos del LD de SGS en 2004-2006, y eso basta para sospechar. Lo que no se ve sin "
        "el análisis es cuántas series se afectan, que ninguna baja resista los 5 tratamientos "
        "y que en ninguna se confirme la baja en 2005-2017; un gráfico de medianas anuales del archivo "
        "oficial, sin esas pruebas, lleva justo a la conclusión equivocada.", "",
        "## (d) ¿Ya se sabía?", "",
        "Se sabía que el tratamiento del <LD cambia las tendencias (RQ2 de v3, "
        "`resultados/v3/`) y que SGS cambió de método en 2004-05 (los metales caen en todas las "
        "comunas a la vez). Lo nuevo es el conteo serie por serie con la doble prueba (artefacto "
        "del LD y repetición en 2005-2017) y el número de mejoras creíbles que queda. Una "
        "exploración previa (no oficial) contaba bastantes más series que bajaban en los 5 "
        "tratamientos; la diferencia es que aquí se exige que cada tratamiento tenga 8 años con "
        "dato, lo que en `na` casi nunca ocurre en las variables muy censuradas, y que la baja "
        "siga en 2005-2017.", "",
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
