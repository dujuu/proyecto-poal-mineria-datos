"""RQ2: qué conclusiones del dato abierto cambian según cómo se trata el < LD."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import estilo
import lectura
from estilo import entero, porcentaje

REFERENCIA = "recensura"
DIAGNOSTICO = "oficial_sin_ldni"
UMBRAL_MAYORIA = 50.0
ESCENARIOS = {"oficial": "Oficial", "ld": "LD", "ld2": "LD/2", "ldraiz2": "LD/√2",
              "na": "Solo detectados", "binario": "Binario"}
COLUMNAS_EJEMPLOS = {**ESCENARIOS, DIAGNOSTICO: "Oficial sin ldni (diagnóstico)",
                     REFERENCIA: "Referencia (re-censura)"}
ORDEN_COLUMNAS = ["oficial", DIAGNOSTICO, "ld", "ld2", "ldraiz2", "na", "binario", REFERENCIA]
COLORES = {"oficial": estilo.ACENTO, "ld": estilo.SERIE[0], "ld2": estilo.SERIE[5],
           "ldraiz2": estilo.SERIE[2], "na": estilo.NEUTRO, "binario": estilo.SERIE[3]}
# Variables cuyas mejoras `rq2/relevancia.md` atribuye a deriva del LD (cálculo aparte de los
# parquet de RQ2). Las cifras de `ejemplos` no las separan de otras: HAPs total tiene el mismo
# patrón que Hg disuelto (77 y 113 con los rellenos, 0 con la referencia).
DERIVA_DEL_LD = ("mercurio_disuelto", "aceites_grasas", "fosforo_total", "fosfato_p")
ANALISIS = ("tendencias", "correlaciones", "ranking")
METRICAS = {"tendencias": "Tendencias que cambian con el archivo oficial",
            "correlaciones": "Correlaciones que cambian con el archivo oficial",
            "ranking": "Ranking top 10 que cambia con el archivo oficial"}
PLURAL = {"tendencias": "tendencias", "correlaciones": "correlaciones",
          "ranking": "bahías del top 10"}
SUELTO = {"tendencias": "tendencias", "correlaciones": "correlaciones",
          "ranking": "el ranking de bahías"}
VARIABLES = {"aceites_grasas": "Aceites y grasas", "cadmio_disuelto": "Cd disuelto",
             "cadmio_total": "Cd total", "cobre_disuelto": "Cu disuelto",
             "cobre_total": "Cu total", "cromo_total": "Cr total", "fosfato_p": "Fosfato",
             "fosforo_total": "Fósforo total", "haps_total": "HAPs",
             "mercurio_disuelto": "Hg disuelto", "mercurio_total": "Hg total",
             "n_amonio": "Amonio", "nitrogeno_kjeldahl": "NTK", "plomo_disuelto": "Pb disuelto",
             "plomo_total": "Pb total", "solidos_suspendidos": "Sólidos suspendidos",
             "zinc_total": "Zn total"}
TRATAMIENTOS = pd.DataFrame({
    "Tratamiento": ["Oficial", "LD", "LD/2", "LD/√2", "Solo detectados", "Binario",
                    "Referencia (re-censura)", "Todos menos Oficial"],
    "Qué hace con un valor «< LD»": [
        "Usa `valor_criterio` tal como lo publica el MMA, sin apartar las filas con LD no "
        "informativo (ldni).",
        "Lo reemplaza por el LD.", "Lo reemplaza por la mitad del LD.",
        "Lo reemplaza por el LD dividido por √2.", "Lo descarta: solo cuentan los detectados.",
        "Detectado (1) o no detectado (0).",
        "Lleva cada variable a un LD común (percentil 95 de sus LD censurados): lo que queda "
        "bajo ese LD pasa a LD común/2 y lo censurado con un LD mayor se descarta.",
        "Antes de aplicar su regla anulan (NaN) las filas con LD no informativo (ldni); solo "
        "el Oficial las conserva."]})

estilo.configurar("Tratamiento del LD (RQ2)")
st.title("RQ2. ¿Qué conclusiones del dato abierto cambian según cómo se trate el < LD?")
estilo.requerir("rq2/resumen", "rq2/ejemplos", "rq2/atributos")

resumen = lectura.leer("rq2/resumen")
ejemplos = lectura.leer("rq2/ejemplos")
atributos = lectura.leer_json("rq2/atributos")
por = resumen.set_index(["analisis", "escenario"])

indeterminadas = sorted({v for lista in atributos["ranking_indeterminadas"].values()
                         for v in lista})
comparadas = [v for v in atributos["ranking"] if v not in indeterminadas]


def _nombre(variable: str) -> str:
    return VARIABLES.get(variable, variable.replace("_", " ").capitalize())


def _enumerar(items: list[str], conjuncion: str = "y") -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} {conjuncion} {items[-1]}"


def _de(variables: list[str]) -> str:
    return f" de {_enumerar([_nombre(v) for v in variables])}" if variables else ""


def _hay(analisis: str, escenario: str) -> bool:
    return bool(por.loc[(analisis, escenario), "n_conclusiones"] > 0)


def _pct(analisis: str, escenario: str) -> float:
    return float(por.loc[(analisis, escenario), "pct_cambia"])


def _etiqueta_analisis(analisis: str) -> str:
    if analisis != "ranking":
        return analisis.capitalize()
    cuales = f" ({_enumerar([_nombre(v) for v in comparadas])})" if comparadas else ""
    return f"Ranking top 10 de bahías{cuales}"


def _significativas(escenario: str) -> int:
    filas = ejemplos[ejemplos["escenario"] == escenario]
    return int(filas["n_mejora"].sum() + filas["n_empeora"].sum())


def _en_comun(escenario: str) -> int:
    """Tendencias significativas que comparten la referencia y `escenario`:
    |R ∩ O| = |R| + |O| − |R ∪ O|, con |R ∪ O| = `n_conclusiones` del resumen."""
    union = int(por.loc[("tendencias", escenario), "n_conclusiones"])
    return _significativas(REFERENCIA) + _significativas(escenario) - union


def _resumen() -> None:
    con = [a for a in ANALISIS if _hay(a, "oficial")]
    sin = [PLURAL[a] for a in ANALISIS if not _hay(a, "oficial")]
    lineas = []
    if con:
        piezas = [f"el {porcentaje(_pct(a, 'oficial'))} de las {PLURAL[a]}" for a in con]
        lineas.append(f"- **Con el archivo oficial** cambian {_enumerar(piezas)} respecto de la "
                      "referencia.")
    if sin:
        lineas.append(f"- No hay {_enumerar(sin, 'ni')} que comparar.")
    if _hay("tendencias", "oficial"):
        s_ref, s_of = _significativas(REFERENCIA), _significativas("oficial")
        comun = _en_comun("oficial")
        cola = (" El porcentaje viene sobre todo de tendencias que el archivo oficial agrega."
                if s_of - comun > s_ref - comun else "")
        lineas.append(f"- Con el archivo oficial aparecen {entero(s_of)} tendencias "
                      f"significativas: {entero(comun)} coinciden con las {entero(s_ref)} de la "
                      f"referencia, {entero(s_of - comun)} salen solo con el archivo oficial y "
                      f"{entero(s_ref - comun)} solo con la referencia.{cola}")
    lineas += _frases_na() + _frases_ranking() + _frases_indeterminadas()
    st.markdown("\n".join(lineas))


def _frases_na() -> list[str]:
    if not _hay("tendencias", "na"):
        return []
    s_ref, s_na = _significativas(REFERENCIA), _significativas("na")
    if s_na * 10 >= s_ref:
        return []
    return [f"- Con solo detectados quedan {entero(s_na)} tendencias significativas frente a "
            f"{entero(s_ref)} de la referencia: su {porcentaje(_pct('tendencias', 'na'))} refleja "
            "pérdida de datos, no un efecto del tratamiento sobre las conclusiones."]


def _frases_ranking() -> list[str]:
    ranking = [e for e in ESCENARIOS if _hay("ranking", e)]
    iguales = [ESCENARIOS[e] for e in ranking if _pct("ranking", e) == 0]
    distintos = [f"{ESCENARIOS[e]} ({porcentaje(_pct('ranking', e))})" for e in ranking
                 if _pct("ranking", e) > 0]
    partes = []
    if iguales:
        partes.append(f"coincide con la referencia con {_enumerar(iguales)} "
                      f"({porcentaje(0)} de cambio)")
    if distintos:
        partes.append(f"cambia con {_enumerar(distintos)}")
    return [f"- El top 10 de bahías{_de(comparadas)} {' y '.join(partes)}."] if partes else []


def _frases_indeterminadas() -> list[str]:
    if not indeterminadas:
        return []
    nombres = _enumerar([_nombre(v) for v in indeterminadas])
    queda = (f" El ranking compara solo {_enumerar([_nombre(v) for v in comparadas])}."
             if comparadas else "")
    return [f"- El ranking de {nombres} queda **indeterminado** con la referencia: el corte del "
            "top 10 empata en demasiadas bahías. Por eso sale de la comparación en todos los "
            f"tratamientos.{queda}"]


def _barras(r: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    etiquetas = [_etiqueta_analisis(a) for a in ANALISIS]
    for escenario, nombre in ESCENARIOS.items():
        d = r[r["escenario"] == escenario].set_index("analisis").reindex(list(ANALISIS))
        vacio = d["n_conclusiones"] == 0
        fig.add_bar(
            name=nombre, x=etiquetas, y=d["pct_cambia"], marker_color=COLORES[escenario],
            text=["sin datos" if v else porcentaje(p) for v, p in zip(vacio, d["pct_cambia"])],
            textposition="outside", cliponaxis=False, textfont_size=11,
            customdata=d[["n_conclusiones"]],
            hovertemplate="<b>%{fullData.name}</b> · %{x}<br>%{y:.1f} % de las conclusiones "
                          "cambian<br>Conclusiones en alguno de los dos lados: "
                          "%{customdata[0]:,}<extra></extra>")
    fig.update_layout(barmode="group")
    fig.update_yaxes(range=[0, 118], title="% de conclusiones que cambian respecto de la "
                                           "referencia")
    return fig


def _veredicto() -> str:
    fuertes = [a for a in ANALISIS if _hay(a, "oficial") and _pct(a, "oficial") > UMBRAL_MAYORIA]
    parciales = [a for a in ANALISIS
                 if _hay(a, "oficial") and 0 < _pct(a, "oficial") <= UMBRAL_MAYORIA]
    iguales = [a for a in ANALISIS if _hay(a, "oficial") and _pct(a, "oficial") == 0]
    frases = []
    if fuertes:
        frases.append(f"Con el archivo oficial no se deben afirmar "
                      f"{_enumerar([SUELTO[a] for a in fuertes], 'ni')} tal como salen de "
                      "`valor_criterio`: más de la mitad de esas conclusiones depende del "
                      "tratamiento del < LD.")
    if parciales:
        pcts = _enumerar([f"{SUELTO[a]}: {porcentaje(_pct(a, 'oficial'))}" for a in parciales])
        frases.append(f"Cambia menos de la mitad en {pcts}; sirve para orientar, no como "
                      "resultado exacto.")
    if iguales:
        frases.append(f"Con el archivo oficial no cambian "
                      f"{_enumerar([SUELTO[a] for a in iguales], 'ni')}: se pueden usar tal "
                      "cual desde `valor_criterio`.")
    return " ".join(frases) or "No hay conclusiones que comparar."


def _tabla_tendencias() -> pd.DataFrame:
    s_ref = _significativas(REFERENCIA)
    filas = {"Referencia (re-censura)": [entero(s_ref), "—", "—", "—", "—"]}
    for escenario, nombre in ESCENARIOS.items():
        fila = por.loc[("tendencias", escenario)]
        s, comun = _significativas(escenario), _en_comun(escenario)
        filas[nombre] = [entero(s), entero(comun), entero(s - comun), entero(s_ref - comun),
                         porcentaje(fila["pct_cambia"]) if fila["n_conclusiones"] else "—"]
    return pd.DataFrame.from_dict(
        filas, orient="index", columns=["Tendencias significativas", "En común con la referencia",
                                        "Solo en el escenario", "Solo en la referencia",
                                        "% que cambia"]).rename_axis("Escenario")


def _mejoras(columna: str) -> pd.DataFrame:
    d = ejemplos[ejemplos["analisis"] == "tendencias"]
    return (d.pivot_table(index="variable", columns="escenario", values=columna, aggfunc="sum")
            .reindex(columns=ORDEN_COLUMNAS).fillna(0).astype(int))


def _celda(mejora: int, empeora: int) -> str:
    return f"{entero(mejora)} (+{entero(empeora)} empeoran)" if empeora else entero(mejora)


def _tabla_ejemplos(mejora: pd.DataFrame, empeora: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    activas = (mejora + empeora).gt(0).any(axis=1)
    orden = sorted(mejora.index[activas], key=lambda v: (-mejora.loc[v, "oficial"], _nombre(v)))
    celdas = pd.DataFrame(
        [[_celda(mejora.loc[v, c], empeora.loc[v, c]) for c in ORDEN_COLUMNAS] for v in orden]
        + [[_celda(mejora[c].sum(), empeora[c].sum()) for c in ORDEN_COLUMNAS]],
        index=[_nombre(v) for v in orden] + ["Total"],
        columns=[COLUMNAS_EJEMPLOS[c] for c in ORDEN_COLUMNAS]).rename_axis("Variable")
    return celdas, [_nombre(v) for v in mejora.index[~activas]]


def _marcar_exceso(celdas: pd.DataFrame, mejora: pd.DataFrame) -> pd.DataFrame:
    """Naranja en las celdas con más mejoras que la referencia."""
    estilos = pd.DataFrame("", index=celdas.index, columns=celdas.columns)
    for variable in mejora.index:
        if _nombre(variable) not in celdas.index:
            continue
        for c in ORDEN_COLUMNAS[:-1]:
            if mejora.loc[variable, c] > mejora.loc[variable, REFERENCIA]:
                estilos.loc[_nombre(variable), COLUMNAS_EJEMPLOS[c]] = (
                    f"background-color: {estilo.NARANJA}; color: {estilo.TEXTO}")
    return estilos


def _lista(variables: list[str], cuenta: pd.Series) -> str:
    return ", ".join(f"{_nombre(v)} ({entero(cuenta[v])})" for v in variables)


def _grupos(mejora: pd.DataFrame) -> dict[str, list[str]]:
    resto = [c for c in ORDEN_COLUMNAS if c not in ("oficial", DIAGNOSTICO)]
    ref = mejora[REFERENCIA]
    solo = (mejora["oficial"] > 0) & (mejora[resto].max(axis=1) == 0)
    relleno = (ref == 0) & (mejora["ld2"] > 0)
    documentada = mejora.index.isin(DERIVA_DEL_LD)
    exceso = (ref > 0) & (mejora["oficial"] > ref)
    return {"desaparecen": list(mejora.index[solo & (mejora[DIAGNOSTICO] <= ref)]),
            "persisten": list(mejora.index[solo & (mejora[DIAGNOSTICO] > ref)]),
            "relleno": list(mejora.index[relleno & documentada]),
            "sin_causa": list(mejora.index[relleno & ~documentada]),
            "referencia": list(mejora.index[ref > 0]),
            "exceso": sorted(mejora.index[exceso],
                             key=lambda v: (ref[v] - mejora.loc[v, "oficial"], _nombre(v)))}


def _deriva(grupos: dict[str, list[str]]) -> list[str]:
    """Variables con mejora que depende del tratamiento y cuya causa respalda el criterio de
    relevancia: las que desaparecen sin ldni o salen con LD/2 y están en `DERIVA_DEL_LD`."""
    return [v for v in grupos["desaparecen"] if v in DERIVA_DEL_LD] + grupos["relleno"]


def _lectura_de_la_tabla(grupos: dict[str, list[str]], mejora: pd.DataFrame) -> list[str]:
    lineas = []
    if grupos["desaparecen"] or grupos["persisten"]:
        lineas.append("- **Solo salen con el archivo oficial.**")
        if grupos["desaparecen"]:
            lineas.append(
                "  - Las que desaparecen al quitar las filas de LD no informativo: "
                f"{_lista(grupos['desaparecen'], mejora['oficial'])}. Son filas que el "
                "pipeline marca y el archivo oficial no distingue.")
        if grupos["persisten"]:
            lineas.append(
                f"  - Las que persisten sin esas filas: "
                f"{_lista(grupos['persisten'], mejora['oficial'])}. Ni siquiera el LD/2 "
                "consistente las produce, así que probablemente `valor_criterio` mezcla LD y "
                "LD/2 en los censurados. Esto no demuestra la causa: confirmarla exige las "
                "fichas de los censurados sin «<».")
    if grupos["relleno"]:
        lineas.append(
            "- **Salen al rellenar el < LD con LD/2 y no con la referencia:** "
            f"{_lista(grupos['relleno'], mejora['ld2'])}. El criterio de relevancia las atribuye "
            "a una deriva del LD (el LD cambió entre años y la re-censura a un LD común lo "
            "corrige); esta tabla sola no lo prueba.")
    if grupos["sin_causa"]:
        lineas.append(
            "- **Salen al rellenar el < LD con LD/2 y no con la referencia, sin causa "
            f"documentada:** {_lista(grupos['sin_causa'], mejora['ld2'])}. Los archivos no "
            "distinguen si es deriva del LD o una serie que la referencia descarta, así que no "
            "se atribuye.")
    if grupos["referencia"]:
        lineas.append(
            "- **Salen también con la referencia** (entre paréntesis, las estaciones que da): "
            f"{_lista(grupos['referencia'], mejora[REFERENCIA])}. Este análisis no las valida "
            "ni las descarta: pueden tener otra causa, como un cambio de método (ver el "
            "criterio de relevancia).")
    if grupos["exceso"]:
        diferencia = (mejora["oficial"] - mejora[REFERENCIA])[grupos["exceso"]]
        lista = ", ".join(f"{_nombre(v)} (+{entero(diferencia[v])})" for v in grupos["exceso"])
        lineas.append(f"- **El archivo oficial da más estaciones que la referencia en:** {lista}. "
                      f"{_suma_del_exceso(int(diferencia.sum()))}Este análisis no atribuye esa "
                      "diferencia a una causa.")
    return lineas


def _suma_del_exceso(suma: int) -> str:
    """Compara la diferencia con las tendencias que solo salen con el oficial; solo es exacto
    si la referencia no tiene tendencias que el oficial no tenga."""
    solo_oficial = _significativas("oficial") - _en_comun("oficial")
    if _significativas(REFERENCIA) != _en_comun("oficial"):
        return ""
    return (f"Esa diferencia suma {entero(suma)} de las {entero(solo_oficial)} tendencias que "
            "salen solo con el archivo oficial. ")


def _utilidad(grupos: dict[str, list[str]], mejora: pd.DataFrame) -> str:
    deriva = _deriva(grupos)
    partes = []
    if deriva or grupos["persisten"]:
        partes.append("Una «mejora» que sale con el archivo oficial y no con la referencia es, "
                      "con estas cifras, más probablemente un efecto del tratamiento del < LD "
                      "que un cambio en el mar.")
    if deriva:
        nombres = _enumerar([_nombre(v) for v in deriva])
        partes.append(f"A DIRECTEMAR le da cifras para decidir si exige un LD y un método fijos "
                      f"por variable ({nombres}).")
    if grupos["persisten"]:
        nombres = _enumerar([_nombre(v) for v in grupos["persisten"]])
        partes.append("Al MMA le da un motivo concreto, todavía por confirmar, para revisar cómo "
                      f"publica los censurados en `valor_criterio` ({nombres}).")
    if deriva or grupos["persisten"]:
        partes.append("A quien usa el dato abierto le dice qué mejoras no afirmar mientras no "
                      "salgan también con la referencia.")
    if grupos["sin_causa"]:
        partes.append("Las que salen con LD/2 y no con la referencia, pero no tienen causa "
                      "documentada, no se usan para esa decisión.")
    if grupos["referencia"]:
        partes.append("Las que salen también con la referencia no se pueden atribuir al "
                      "tratamiento del < LD con estas cifras, y esta página tampoco las valida.")
    return " ".join(partes) or "No hay mejoras que comparar entre tratamientos."


st.markdown(
    "El archivo oficial del MMA trae `valor_criterio`, que ya reemplazó cada valor bajo el límite "
    "de detección (< LD) por otro valor. Aquí se repiten tres análisis (tendencias por estación, "
    "correlaciones entre variables y ranking de bahías) con distintos tratamientos del < LD y se "
    "mide qué porcentaje de las conclusiones cambia respecto de una **referencia**: la "
    "re-censura a un LD común por variable (`recensura`), que usa un único valor bajo un LD "
    "común, que no cambia con los años. La referencia no es la verdad: es el tratamiento que "
    "menos depende de que el LD cambie, y sirve para comparar.")
st.caption("Ventana: agua de mar, laboratorio SGS, 2002–2017 (las correlaciones, el panel "
           f"2007–2011). Variables con censura suficiente ({len(atributos['variables'])}): "
           f"{', '.join(_nombre(v) for v in atributos['variables'])}.")
with st.expander("Qué hace cada tratamiento con un valor «< LD»"):
    st.table(TRATAMIENTOS.set_index("Tratamiento"))

st.header("Lo que muestran los datos")
for columna, analisis in zip(st.columns(len(ANALISIS)), ANALISIS):
    if _hay(analisis, "oficial"):
        columna.metric(METRICAS[analisis], porcentaje(_pct(analisis, "oficial")),
                       help="Conclusiones que difieren de la referencia, sobre las que "
                            "aparecen en alguno de los dos tratamientos.")
    else:
        columna.metric(METRICAS[analisis], "—", help="No hay conclusiones que comparar.")
_resumen()

st.header("1. Cuánto cambian las conclusiones")
estilo.mostrar(_barras(resumen), altura=460)
estilo.significado(
    "Cada barra es el porcentaje de conclusiones que difieren de las de la referencia cuando el "
    "< LD se trata de otra forma: 100 · conclusiones distintas / conclusiones que aparecen en "
    f"alguno de los dos tratamientos. {_veredicto()} Que una conclusión cambie no dice cuál es "
    "la correcta: la referencia usa un único valor bajo un LD común, pero no es la verdad. "
    "Sirve a quien usa el dato abierto para saber qué análisis no dar por buenos con "
    "`valor_criterio`.")
exc = resumen[resumen["analisis"] == "rq1_exc"]
if not exc.empty:
    st.markdown(
        f"**RQ1, excedencias de coliformes ({entero(exc['n_conclusiones'].iloc[0])} fechas-"
        "estación).** RQ1 clasifica cada fecha contra el umbral de 1.000 NMP/100 ml con el "
        "valor, el LD y la marca de censura, sin imputar nada, así que ningún tratamiento del "
        f"< LD la mueve. Su 0 % es «{exc['nota'].iloc[0]}»: no es un control que se haya puesto "
        "a prueba, por eso no figura entre las barras.")
st.subheader("De dónde sale el porcentaje de las tendencias")
st.table(_tabla_tendencias())
st.caption("Tendencias significativas: Mann-Kendall sobre la mediana anual de cada estación "
           "(al menos 8 años con dato) con q < 0,05 tras corregir por FDR, en cualquier "
           "dirección. «Solo en el escenario» son las que el tratamiento agrega y «Solo en la "
           "referencia», las que pierde.")

st.header("2. Qué mejoras ve quien usa el archivo oficial")
mejora, empeora = _mejoras("n_mejora"), _mejoras("n_empeora")
celdas, sin_tendencias = _tabla_ejemplos(mejora, empeora)
st.table(celdas.style.apply(lambda _: _marcar_exceso(celdas, mejora), axis=None)
         .set_properties(**{"white-space": "nowrap"})
         .set_table_styles([{"selector": "th", "props": "white-space: nowrap"}]))
st.caption("Estaciones con tendencia significativa a la baja («mejora») por variable y "
           "tratamiento. Naranja: más estaciones que con la referencia. «Oficial sin ldni» es "
           "un diagnóstico, no un tratamiento: el archivo oficial sin las filas que el pipeline "
           "marca con LD no informativo (ldni)."
           + (f" Sin tendencias significativas con ningún tratamiento: "
              f"{', '.join(sin_tendencias)}." if sin_tendencias else ""))
grupos = _grupos(mejora)
lectura_tabla = _lectura_de_la_tabla(grupos, mejora)
if lectura_tabla:
    st.markdown("\n".join(lectura_tabla))
estilo.significado(_utilidad(grupos, mejora))
st.info("**Límites.** Que una mejora salga con el archivo oficial y no con la referencia indica "
        "que depende del tratamiento del < LD, pero no demuestra por qué. Las causas se leen de "
        "qué tratamiento las produce. Los resultados valen para el laboratorio SGS entre 2002 y "
        "2017.")

estilo.criterio_de_relevancia("rq2/relevancia")
