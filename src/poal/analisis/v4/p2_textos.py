"""Textos de P2 (`hallazgo.md`, `relevancia.md`). Todas las cifras salen de las tablas de
`resultados/v4/p2/`; nada se escribe a mano."""
import pandas as pd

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


def texto_hallazgo(res: dict) -> str:
    est = res["principal"]["estratos"]
    tot = est[est["tipo"] == "total"].iloc[0]
    sube = _lugares_donde_sube(est)
    no_sube = est[(est["tipo"] != "total") & ~est["estrato"].isin(sube["estrato"])]
    f = [f"En las mediciones de agua de mar de SGS (2002-2017), cuando llovió fuerte "
         f"(más de 10 mm en los 3 días previos) {pct(tot['riesgo_fuerte_pct'])} de las muestras "
         f"superó la norma de baño, contra {pct(tot['riesgo_no_fuerte_pct'])} sin lluvia fuerte; "
         f"es más del doble, pero aun así {pct(100 - tot['riesgo_fuerte_pct'], 0)} de las "
         f"muestras con lluvia fuerte cumplió."]
    if len(sube):
        trozos = [f"{NOMBRES[r.estrato]} sube de {pct(r.riesgo_no_fuerte_pct)} a "
                  f"{pct(r.riesgo_fuerte_pct)}" for r in sube.itertuples()]
        f.append("El aumento no es parejo: " + "; ".join(trozos) + ".")
    if len(no_sube):
        f.append("En el resto de las épocas y lugares con datos suficientes "
                 f"({', '.join(NOMBRES[e].replace('en ', '', 1) for e in no_sube['estrato'])}) "
                 "la lluvia no cambia el riesgo de forma que se distinga del azar.")
    f.append("Por eso un aviso general de \"no bañarse después de llover\" no queda respaldado "
             "por estos datos; lo que sí se sostiene es un aviso reforzado en esos lugares y "
             "épocas." if len(sube) else
             "Estos datos no respaldan un aviso de \"no bañarse después de llover\" para ningún "
             "lugar o época en particular.")
    return ("# P2: ¿Empeora cuando llueve? Hallazgo\n\n" + " ".join(f) +
            "\n\nFuentes: `lluvia_por_estrato_principal.parquet`, `reglas_principal.parquet`.\n")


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
    g = p["grilla"]
    L.append("\n## Grilla de umbrales (análisis principal)\n")
    L.append("| soporte min | lift min | reglas sin condición de confianza | reglas con confianza >= 2 x base |")
    L.append("|---|---|---|---|")
    for r in g.itertuples():
        L.append(f"| {pct(100 * r.soporte_min, 2)} | {_num(r.lift_min)} | "
                 f"{r.n_reglas_sin_condicion_confianza} | {r.n_reglas_con_confianza_2x_base} |")
    L.append("\nFuente: `grilla_umbrales_principal.parquet`.\n")
    L.append("## Confirmación con v3 (`confirmacion_v3.parquet`, no recalculado)\n")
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
    L.append("**(e) Variables que faltaron.** Descargas de aguas servidas y su caudal, estado "
             "de las plantas de tratamiento, mareas y oleaje, lluvia en horas (no a 3 días), "
             "pluviómetro cercano (se descartan filas a más de 30 km), temperatura y "
             "salinidad en el momento de la muestra.\n")
    L.append("## Cautelas\n")
    L.append("- Pocos eventos: pocas reglas tienen decenas de excedencias; las tasas de "
             "estratos chicos son inestables.\n"
             "- Los estratos se exploraron varios a la vez (se corrige con BH) y son "
             "asociaciones, no causas.\n"
             "- El p de permutación mínimo posible es "
             f"{_num(1 / (1 + N_PERMUTACIONES), 4)}; varias reglas lo alcanzan.\n")
    return "\n".join(L)
