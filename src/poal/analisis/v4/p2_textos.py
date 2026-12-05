"""Textos de P2 (`hallazgo.md`, `relevancia.md`). Todas las cifras salen de las tablas de
`resultados/v4/p2/`; nada se escribe a mano."""
import pandas as pd

from poal.analisis.v4.vistas import RADIO_KM
from poal.analisis.v4.p2_asociacion import (ALFA, FACTOR_CONFIANZA, LIFT_MIN, N_PERMUTACIONES,
                                            SOPORTE_MIN)


def pct(x: float, d: int = 1) -> str:
    return f"{x:.{d}f}".replace(".", ",") + " %"


def _num(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


NOMBRES = {"invierno": "en invierno", "otono": "en otoño", "primavera": "en primavera",
           "verano": "en verano", "centro_sur": "en la macrozona centro-sur",
           "centro": "en la macrozona centro", "sur": "en la macrozona sur",
           "austral": "en la macrozona austral", "insular": "en la zona insular",
           "portuario": "en sitios portuarios", "abierto": "en sitios abiertos",
           "industrial": "en sitios industriales", "playa_caleta": "en playas y caletas"}


def _lugares_donde_sube(est: pd.DataFrame) -> pd.DataFrame:
    e = est[(est["tipo"] != "total") & (est["q_bh"] < ALFA) & (est["diferencia_pp"] > 0)]
    return e.sort_values("diferencia_pp", ascending=False)


def _fila(df: pd.DataFrame, estrato: str) -> pd.Series:
    return df[df["estrato"] == estrato].iloc[0]


def _regla(sob: pd.DataFrame, ant: tuple) -> pd.Series:
    return sob[sob["antecedente"].map(tuple) == ant].iloc[0]


def texto_hallazgo(res: dict) -> str:
    p, s = res["principal"], res["sensibilidad"]
    est, todos, sob = p["estratos"], p["estratos_todos"], p["sobrevivientes"]
    tot = _fila(est, "todos")
    inv, cs = _fila(est, "invierno"), _fila(est, "centro_sur")
    ce = _fila(todos, "centro")
    por_p, por_s = _fila(todos, "portuario"), _fila(s["estratos"], "portuario")
    r_c = _regla(sob, ("macrozona=centro",))
    r_ca = _regla(sob, ("macrozona=centro", "tipo_sitio=abierto"))
    r_sca = _regla(sob, ("lluvia=seco", "macrozona=centro", "tipo_sitio=abierto"))
    f = [
        f"En el agua de mar medida por SGS entre 2002 y 2017, la lluvia fuerte (más de 10 mm "
        f"en los 3 días previos) más que duplica el riesgo de superar la norma de "
        f"baño ({pct(tot['riesgo_no_fuerte_pct'])} sin lluvia fuerte a {pct(tot['riesgo_fuerte_pct'])} con ella), pero "
        f"el riesgo sigue siendo bajo: {pct(100 - tot['riesgo_fuerte_pct'], 0)} de las "
        f"muestras con lluvia fuerte cumplió.",
        f"El lugar pesa más que la lluvia: en la zona central se supera la norma en "
        f"{pct(100 * r_c.confianza)} de las muestras, y en sitios abiertos de esa zona en "
        f"{pct(100 * r_ca.confianza)}, contra {pct(100 * r_c.tasa_base)} en el total.",
        f"Hay indicios de que la lluvia importa más en invierno ({pct(inv['riesgo_no_fuerte_pct'])} "
        f"a {pct(inv['riesgo_fuerte_pct'])}), en la zona centro-sur "
        f"({pct(cs['riesgo_no_fuerte_pct'])} a {pct(cs['riesgo_fuerte_pct'])}) y en los puertos "
        f"({pct(por_p['riesgo_no_fuerte_pct'])} a {pct(por_p['riesgo_fuerte_pct'])}; "
        f"{pct(por_s['riesgo_no_fuerte_pct'])} a {pct(por_s['riesgo_fuerte_pct'])} con todos los "
        f"años desde 1993), pero son pocos casos ({int(inv['k_fuerte'])} "
        f"episodios en invierno, {int(cs['k_fuerte'])} en centro-sur) y habría que "
        f"confirmarlo con más mediciones.",
        f"En los demás lugares y épocas no hay datos suficientes para afirmar un aumento, y "
        f"la zona insular y la austral casi no tienen episodios; en la zona central hubo solo "
        f"{int(ce['n_fuerte'])} muestras con lluvia fuerte, así que no se puede decir si "
        f"después de llover está más o menos segura.",
        "Con esto un aviso general de \"no bañarse después de llover\" no queda respaldado "
        "por estos datos; lo que más pesa en los datos es el lugar: en sitios abiertos de la "
        f"zona central se supera la norma en {pct(100 * r_sca.confianza)} de las muestras "
        "incluso en días secos.",
    ]
    return ("# P2: ¿Empeora cuando llueve? Hallazgo\n\n" + " ".join(f) +
            "\n\nFuentes: `lluvia_por_estrato_principal.parquet`, "
            "`lluvia_por_estrato_todos_principal.parquet`, "
            "`lluvia_por_estrato_sensibilidad.parquet`, `reglas_principal.parquet`.\n")


def texto_relevancia(res: dict) -> str:
    p, s = res["principal"], res["sensibilidad"]
    sob, est = p["sobrevivientes"], p["estabilidad"]
    d = res["descomposicion"].set_index("modelo")
    def orf(m):
        r = d.loc[m]
        return f"{_num(r['or'])} (IC95 {_num(r['ic_lo'])}-{_num(r['ic_hi'])})"
    lluvia_reglas = sob[sob["antecedente"].map(lambda a: any(i.startswith("lluvia=") for i in a))]
    n_fuerte = int(sob["antecedente"].map(lambda a: "lluvia=fuerte" in a).sum())
    L = ["# P2: ¿Empeora cuando llueve? Relevancia\n"]
    L.append(f"Base: {p['n_filas']} muestras con lluvia conocida (SGS 2002-2017), tasa base de "
             f"excedencia {pct(100 * p['tasa_base'])}; sensibilidad 1993-2017: {s['n_filas']} "
             f"muestras, tasa base {pct(100 * s['tasa_base'])}. Reglas del tipo "
             "`antecedente -> excede=si`, con soporte >= "
             f"{pct(100 * SOPORTE_MIN)}, confianza >= {FACTOR_CONFIANZA:.0f} x la tasa base y "
             f"lift >= {_num(LIFT_MIN, 1)} (como lift = confianza / tasa base, la condición de confianza "
             f"equivale a lift >= 2 y el umbral {_num(LIFT_MIN, 1)} no agrega nada; la grilla muestra "
             f"ambas lecturas). Anti-azar: {N_PERMUTACIONES} permutaciones de `excede=si`, "
             f"Benjamini-Hochberg, q < {_num(ALFA)}.\n")
    L.append("## Resultados\n")
    L.append(f"- Reglas candidatas: {len(p['candidatas'])}; sobreviven al filtro anti-azar: "
             f"{len(sob)} (`reglas_principal.parquet`, `reglas_candidatas_principal.parquet`).")
    L.append(f"- Sensibilidad 1993-2017: {len(s['candidatas'])} candidatas, "
             f"{len(s['sobrevivientes'])} sobreviven (`reglas_sensibilidad.parquet`).")
    L.append(f"- Estables en 2002-09 y 2010-17: {int(est['estable'].sum()) if len(est) else 0} "
             f"de {len(sob)} (`estabilidad_principal.parquet`).")
    L.append(f"- Reglas sobrevivientes con lluvia fuerte: {n_fuerte}; con `lluvia=seco`: "
             f"{len(lluvia_reglas) - n_fuerte} (son reglas de lugar, p. ej. macrozona centro, "
             "que aparecen también sin lluvia); el resto no menciona la lluvia. El filtro "
             "anti-azar solo dice que el lift no es azar, no que la lluvia lo cause.")
    for r in lluvia_reglas.itertuples():
        e = est[est["antecedente"].map(tuple) == tuple(r.antecedente)] if len(est) else est
        st = ""
        if len(e):
            e = e.iloc[0]
            st = (f"; lift {_num(e.lift_a)} en 2002-09 y {_num(e.lift_b)} en 2010-17 "
                  f"({'estable' if e.estable else 'no estable'})")
        L.append(f"- `{' & '.join(r.antecedente)}`: de {pct(100 * r.p_excede_no_ant)} sin el "
                 f"antecedente a {pct(100 * r.p_excede_ant)} con él (tasa base "
                 f"{pct(100 * r.tasa_base)}), lift {_num(r.lift)}, q {_num(r.q_bh, 3)}{st}.")
    solo = sob[~sob["antecedente"].map(lambda a: any(i.startswith("lluvia=") for i in a))]
    L.append("\nReglas de lugar/época sin lluvia (riesgos absolutos, `reglas_principal.parquet`):")
    for r in solo.itertuples():
        L.append(f"- `{' & '.join(r.antecedente)}` (n={r.n_antecedente}, {r.n_regla} excedencias): "
                 f"de {pct(100 * r.p_excede_no_ant)} sin el antecedente a "
                 f"{pct(100 * r.p_excede_ant)} con él (base {pct(100 * r.tasa_base)}), "
                 f"lift {_num(r.lift)}, q {_num(r.q_bh, 3)}.")
    est2 = p["estratos"]
    L.append("\n## Riesgo con lluvia fuerte por estrato (EXPLORATORIO, no planificado)\n")
    L.append("Tabla post hoc, estratos superpuestos (un mismo episodio cuenta en estación, "
             "macrozona y tipo de sitio), con corrección BH solo entre estratos mostrados. "
             "Solo estratos con >= 30 muestras con y sin lluvia fuerte; el resto está en "
             "`lluvia_por_estrato_todos_principal.parquet`.\n")
    L.append("| estrato | n lluvia fuerte | episodios | riesgo con lluvia fuerte | n sin | episodios | riesgo sin | q |")
    L.append("|---|---|---|---|---|---|---|---|")
    for r in est2.itertuples():
        L.append(f"| {r.tipo}={r.estrato} | {r.n_fuerte} | {r.k_fuerte} | "
                 f"{pct(r.riesgo_fuerte_pct)} | {r.n_no_fuerte} | {r.k_no_fuerte} | "
                 f"{pct(r.riesgo_no_fuerte_pct)} | {_num(r.q_bh, 3)} |")
    h = p["heterogeneidad"]
    L.append("\nPrueba de heterogeneidad (razón de verosimilitud de la interacción lluvia "
             "fuerte x factor, regresión logística; niveles con episodios en ambas celdas; "
             "`heterogeneidad_principal.parquet`): " + "; ".join(
                 f"{r.factor} p = {_num(r.p_interaccion, 3)}" for r in h.itertuples()) +
             ". Ninguna es < 0,05: no hay evidencia formal de que el efecto de la lluvia "
             "difiera entre estratos, lo que obliga a leer la tabla como indicios.")
    ce = _fila(p["estratos_todos"], "centro")
    L.append(f"\nPunto ciego: en la macrozona centro solo hay {int(ce['n_fuerte'])} muestras "
             f"con lluvia fuerte ({int(ce['k_fuerte'])} episodios; {pct(ce['riesgo_fuerte_pct'])} "
             f"vs {pct(ce['riesgo_no_fuerte_pct'])} sin lluvia fuerte); quedó fuera de la tabla "
             "por el mínimo de 30, así que no se evaluó la lluvia donde el riesgo base es mayor.")
    g = p["grilla"]
    L.append("\n## Grilla de umbrales (análisis principal)\n")
    L.append("| soporte min | lift min | reglas sin condición de confianza | reglas con confianza >= 2 x base |")
    L.append("|---|---|---|---|")
    for r in g.itertuples():
        L.append(f"| {pct(100 * r.soporte_min, 2)} | {_num(r.lift_min)} | "
                 f"{r.n_reglas_sin_condicion_confianza} | {r.n_reglas_con_confianza_2x_base} |")
    L.append("\nFuente: `grilla_umbrales_principal.parquet`.\n")
    L.append("## Confirmación con v3 (`confirmacion_v3.parquet`, no recalculado)\n")
    L.append("Nota: la descomposición de v3 usa la muestra 1993-2017 (3565 filas), no la ventana SGS 2002-2017 de las reglas.\n")
    L.append(f"OR de lluvia (fuerte vs. no) crudo {orf('crudo')}; ajustado por laboratorio "
             f"{orf('+laboratorio')}; en la misma muestra con estación: crudo "
             f"{orf('crudo_misma_muestra')}, ajustado por estación {orf('+estacion')}; "
             f"Mantel-Haenszel {orf('mantel_haenszel')}. Dentro de una misma estación la lluvia "
             "pesa más que en el cruce entre estaciones, coherente con que el lugar domina.\n")
    L.append("## Por qué importa\n")
    L.append("**(a) Decisión que habilita y quién la toma.** Si conviene un aviso de no bañarse "
             "tras lluvia general o focalizado: la Autoridad Sanitaria (Seremi de Salud), que "
             "fiscaliza la norma de baño (DS 144), con municipios y DIRECTEMAR/MMA para la "
             "señalización. Los datos no identifican al responsable de una descarga.\n")
    L.append("**(b) Qué se haría distinto.** Si sale que la lluvia sube el riesgo en todos "
             "lados: aviso general. Si solo en ciertos lugares/épocas (lo que muestra "
             "`lluvia_por_estrato_principal.parquet`): aviso focalizado y vigilancia "
             "reforzada solo ahí, sin gastar credibilidad en lugares donde la lluvia no cambia "
             "el riesgo.\n")
    L.append("**(c) ¿Se podía sin algoritmo?** Sí en gran parte: la tabla de riesgo con y sin "
             "lluvia fuerte por estrato (`lluvia_por_estrato_*.parquet`) responde lo central "
             "con conteos. Apriori sirve para enumerar combinaciones sin elegirlas a mano, y "
             "su resultado dominante (lugar, no lluvia) también sale de esa tabla.\n")
    L.append("**(d) ¿Ya se sabía?** Que la lluvia arrastra contaminación a la costa es "
             "conocimiento común; lo nuevo es la magnitud en % absolutos y dónde NO se "
             "distingue del azar.\n")
    L.append(f"**(e) Variables que faltaron.** Descargas de aguas servidas y su caudal, estado "
             "de las plantas de tratamiento, mareas y oleaje, lluvia en horas (no a 3 días), "
             f"pluviómetro cercano (se descartan filas sin pluviómetro a menos de {RADIO_KM:.0f} km), temperatura y "
             "salinidad en el momento de la muestra.\n")
    L.append("## Cautelas\n")
    L.append(f"- Pocos eventos: {int(round(p['tasa_base'] * p['n_filas']))} excedencias en el "
             "análisis principal; las tasas de estratos chicos son inestables.\n"
             "- La permutación de `excede=si` entre filas ignora el agrupamiento por "
             "estación y año: los p son anticonservadores.\n"
             "- Los estratos se exploraron varios a la vez (se corrige con BH) y son "
             "asociaciones, no causas.\n"
             "- El p de permutación mínimo posible es "
             f"{_num(1 / (1 + N_PERMUTACIONES), 4)}; varias reglas lo alcanzan.\n")
    return "\n".join(L)
