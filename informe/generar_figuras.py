"""Figuras del artículo (informe final v4), generadas desde las tablas de `resultados/v4/`.

Uso, desde `proyecto_poal/`:

    uv run python informe/generar_figuras.py

Escribe PNG en `informe/figuras/`. Cada figura lee solo tablas ya calculadas, salvo la de
curvas ROC y PR de P1 (`fig3_p1_roc_pr.png`): esas curvas necesitan las probabilidades fila a
fila, que no se guardan, así que se vuelven a ajustar los mismos modelos con la misma semilla
y las mismas funciones de `poal.analisis.v4.p1_clasificacion`; antes de dibujar se comprueba
que el PR-AUC y el ROC-AUC recalculados coinciden con `resultados/v4/p1/metricas.parquet`
(si no coinciden, el script se detiene).

Paleta sobria: grises y un azul de acento; nada de arcoíris. Etiquetas en español y pensadas
para lectores no expertos.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RES = RAIZ / "resultados" / "v4"
SALIDA = Path(__file__).resolve().parent / "figuras"

AZUL = "#1f4e79"
AZUL_CLARO = "#8fb3d9"
GRIS = "#6e6e6e"
GRIS_CLARO = "#bdbdbd"
NEGRO = "#222222"
NARANJO = "#c0504d"  # solo para marcar una referencia (el azar o la tasa base)

NOMBRE_MODELO = {"regla_simple": "Regla simple (historial)", "logistica": "Regresión logística",
                 "bosque": "Bosque aleatorio", "arbol": "Árbol de decisión"}
ESTILO_MODELO = {"regla_simple": dict(color=NEGRO, lw=2.6, marker="o"),
                 "logistica": dict(color=AZUL, lw=2.0, marker="s"),
                 "bosque": dict(color=GRIS, lw=1.6, marker="^", ls="--"),
                 "arbol": dict(color=GRIS_CLARO, lw=1.6, marker="v", ls="-.")}
NOMBRE_ESTRATO = {"todos": "Todas las muestras", "invierno": "Invierno", "otono": "Otoño",
                  "primavera": "Primavera", "verano": "Verano", "austral": "Zona austral",
                  "centro_sur": "Zona centro-sur", "insular": "Zona insular", "sur": "Zona sur",
                  "centro": "Zona central", "norte": "Zona norte", "abierto": "Sitio abierto",
                  "portuario": "Sitio portuario", "emisario": "Emisario"}
NOMBRE_VARIABLE = {
    "aceites_grasas": "Aceites y grasas", "cadmio_disuelto": "Cadmio disuelto",
    "cadmio_total": "Cadmio total", "cobre_disuelto": "Cobre disuelto",
    "cobre_total": "Cobre total", "coliformes_fecales": "Coliformes fecales",
    "cromo_total": "Cromo total", "fosfato_p": "Fosfato", "fosforo_total": "Fósforo total",
    "haps_total": "Hidrocarburos (HAP)", "n_amonio": "Amonio", "n_nitrato": "Nitrato",
    "nitrogeno_kjeldahl": "Nitrógeno orgánico", "oxigeno_disuelto": "Oxígeno disuelto",
    "plomo_disuelto": "Plomo disuelto", "plomo_total": "Plomo total",
    "solidos_suspendidos": "Sólidos en suspensión", "zinc_total": "Zinc total"}


def _estilo() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 11,
        "axes.labelsize": 10, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8,
        "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 200,
        "savefig.bbox": "tight"})


def _leer(rel: str) -> pd.DataFrame:
    return pd.read_parquet(RES / rel)


def _guardar(fig, nombre: str) -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA / nombre)
    plt.close(fig)
    print("escrita", SALIDA / nombre)


def _pct(x: float, dec: int = 1) -> str:
    return f"{x:.{dec}f}".replace(".", ",") + " %"


# --------------------------------------------------------------------------- P1


def fig_p1_captura() -> None:
    """Episodios cubiertos al volver a medir en los k puntos de mayor riesgo, contra el azar.
    Fuentes: p1/captura.parquet y p1/transferencia_captura.parquet."""
    paneles = [("p1/captura.parquet", "Prueba principal\n(aprende 2002-2009, comprueba 2010-2017)"),
               ("p1/transferencia_captura.parquet",
                "Segunda prueba, leer con cautela\n(aprende 1993-2001, comprueba 2002-2017)")]
    fig, ejes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for ax, (rel, titulo) in zip(ejes, paneles):
        c = _leer(rel)
        for m in ["arbol", "bosque", "logistica", "regla_simple"]:
            d = c[c["modelo"] == m].sort_values("k")
            ax.plot(d["k"], d["pct_capturado"], label=NOMBRE_MODELO[m], **ESTILO_MODELO[m])
        az = c[c["modelo"] == "regla_simple"].sort_values("k")
        ax.plot(az["k"], az["pct_azar"], color=NARANJO, lw=1.6, ls=":", marker=".",
                label="Puntos elegidos al azar")
        tot = int(c["excedencias_totales"].iloc[0])
        n = int(c["n_estaciones"].iloc[0])
        ax.set_title(titulo)
        ax.set_xlabel(f"Número de puntos donde se vuelve a medir (de {n})")
        ax.set_xticks([5, 10, 20, 30])
        ax.text(0.02, 0.97, f"{tot} episodios sobre la norma en la prueba",
                transform=ax.transAxes, va="top", fontsize=9, color=GRIS)
    ejes[0].set_ylabel("% de episodios sobre la norma cubiertos")
    ejes[0].set_ylim(0, 70)
    # leyenda bajo ambos paneles, para no tapar la línea del azar
    manejadores, etiquetas = ejes[1].get_legend_handles_labels()
    fig.legend(manejadores, etiquetas, loc="lower center", ncol=3, fontsize=9,
               bbox_to_anchor=(0.5, -0.15))
    _guardar(fig, "fig1_p1_captura.png")


def fig_p1_prauc() -> None:
    """Diferencia de PR-AUC de cada modelo contra la regla simple, con IC95 por bootstrap de
    estaciones. Fuentes: p1/metricas.parquet y p1/transferencia.parquet."""
    fig, ax = plt.subplots(figsize=(8, 3.6))
    modelos = ["arbol", "bosque", "logistica"]
    y = np.arange(len(modelos))
    for desp, rel, color, etiqueta in [(0.17, "p1/metricas.parquet", AZUL,
                                        "Prueba principal (2010-2017)"),
                                       (-0.17, "p1/transferencia.parquet", GRIS,
                                        "Segunda prueba (2002-2017), con cautela")]:
        t = _leer(rel).set_index("modelo").loc[modelos]
        ax.errorbar(t["dif_pr_auc"], y + desp,
                    xerr=[t["dif_pr_auc"] - t["ic95_inf"], t["ic95_sup"] - t["dif_pr_auc"]],
                    fmt="o", color=color, ecolor=color, capsize=4, lw=1.8, label=etiqueta)
    ax.axvline(0, color=NARANJO, lw=1.4, ls="--")
    ax.text(0.001, len(modelos) - 0.45, "igual que la regla simple", color=NARANJO, fontsize=8.5)
    ax.set_yticks(y, [NOMBRE_MODELO[m] for m in modelos])
    ax.set_ylim(-0.6, len(modelos) - 0.3)
    ax.set_xlabel("Ventaja sobre la regla simple en PR-AUC (punto) e intervalo de 95 %\n"
                  "(si el intervalo cruza la línea punteada, la ventaja no es segura)")
    ax.legend(loc="lower right", fontsize=8.5)
    _guardar(fig, "fig2_p1_ventaja_prauc.png")


def fig_p1_roc_pr() -> None:
    """Curvas ROC y PR de la prueba principal. Recalcula las probabilidades con las funciones
    de P1 y verifica que coinciden con p1/metricas.parquet antes de dibujar."""
    from sklearn.metrics import (average_precision_score, precision_recall_curve,
                                 roc_auc_score, roc_curve)

    from poal.analisis.v3.lluvia import cargar_cr2
    from poal.analisis.v4 import p1_clasificacion as p1c
    from poal.analisis.v4.vistas import cargar_larga_v4, vista_p1

    pr, estaciones = cargar_cr2()
    p1 = vista_p1(cargar_larga_v4(), pr, estaciones)
    tr, te = p1c.particion(p1, p1c.TRAIN_PRINCIPAL, p1c.TEST_PRINCIPAL)
    h_tr, h_te = p1c.historial_suavizado(tr, te)
    x_tr, x_te = p1c.atributos(tr, h_tr), p1c.atributos(te, h_te)
    y_tr, y_te = tr["excede"].astype(int), te["excede"].astype(int)
    hiper, _ = p1c.elegir_arbol(x_tr, y_tr, tr["grupo_validacion"])
    modelos = {"arbol": p1c.nuevo_arbol(hiper["max_depth"], hiper["min_samples_leaf"]),
               "logistica": p1c.nueva_logistica(), "bosque": p1c.nuevo_bosque()}
    probs = {"regla_simple": x_te["historial"].to_numpy()}
    for n, m in modelos.items():
        m.fit(x_tr, y_tr)
        probs[n] = m.predict_proba(x_te)[:, 1]

    met = _leer("p1/metricas.parquet").set_index("modelo")
    for n, p in probs.items():
        ap, roc = average_precision_score(y_te, p), roc_auc_score(y_te, p)
        if not (np.isclose(ap, met.loc[n, "pr_auc"], atol=1e-9)
                and np.isclose(roc, met.loc[n, "roc_auc"], atol=1e-9)):
            raise SystemExit(f"Las curvas de {n} no reproducen metricas.parquet: no se dibujan")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.3))
    for n in ["arbol", "bosque", "logistica", "regla_simple"]:
        est = {k: v for k, v in ESTILO_MODELO[n].items() if k != "marker"}
        fpr, tpr, _ = roc_curve(y_te, probs[n])
        a1.plot(fpr, tpr, label=f"{NOMBRE_MODELO[n]} ({met.loc[n, 'roc_auc']:.2f})".replace(".", ","),
                **est)
        prec, rec, _ = precision_recall_curve(y_te, probs[n])
        a2.plot(rec, prec, label=f"{NOMBRE_MODELO[n]} ({met.loc[n, 'pr_auc']:.3f})".replace(".", ","),
                drawstyle="steps-post", **est)
    a1.plot([0, 1], [0, 1], color=NARANJO, ls=":", lw=1.4, label="Azar (0,50)")
    prev = float(met["prevalencia_prueba"].iloc[0])
    a2.axhline(prev, color=NARANJO, ls=":", lw=1.4,
               label=f"Azar = prevalencia ({prev:.3f})".replace(".", ","))
    a1.set_title("Curva ROC (área entre paréntesis)")
    a1.set_xlabel("Fracción de muestras limpias marcadas por error")
    a1.set_ylabel("Fracción de episodios detectados")
    a2.set_title("Curva precisión-exhaustividad (PR-AUC)")
    a2.set_xlabel("Fracción de episodios detectados (exhaustividad)")
    a2.set_ylabel("De lo marcado, fracción que sí pasó la norma")
    a2.set_ylim(0, 0.6)
    a1.legend(fontsize=8, loc="lower right")
    a2.legend(fontsize=8, loc="upper right")
    fig.suptitle("P1, prueba principal: 1.785 muestras de 2010-2017, 38 sobre la norma",
                 fontsize=10.5, y=1.01)
    _guardar(fig, "fig3_p1_roc_pr.png")


# --------------------------------------------------------------------------- P2


def fig_p2_lluvia() -> None:
    """Riesgo absoluto de pasar la norma con y sin lluvia fuerte, total y por estrato
    (exploratorio). Fuente: p2/lluvia_por_estrato_principal.parquet."""
    t = _leer("p2/lluvia_por_estrato_principal.parquet").iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, 5.4))
    y = np.arange(len(t))
    h = 0.38
    ax.barh(y + h / 2, t["riesgo_no_fuerte_pct"], h, color=GRIS_CLARO,
            label="Sin lluvia fuerte en los 3 días previos")
    ax.barh(y - h / 2, t["riesgo_fuerte_pct"], h, color=AZUL,
            label="Con lluvia fuerte (más de 10 mm en 3 días)")
    for i, f in t.iterrows():
        ax.text(f["riesgo_fuerte_pct"] + 0.3, i - h / 2,
                f"{_pct(f['riesgo_fuerte_pct'])}  ({int(f['k_fuerte'])} de {int(f['n_fuerte'])})",
                va="center", fontsize=8, color=AZUL)
        ax.text(f["riesgo_no_fuerte_pct"] + 0.3, i + h / 2,
                f"{_pct(f['riesgo_no_fuerte_pct'])}  ({int(f['k_no_fuerte'])} de {int(f['n_no_fuerte'])})",
                va="center", fontsize=8, color=GRIS)
    ax.set_yticks(y, [NOMBRE_ESTRATO.get(e, e) for e in t["estrato"]])
    total = len(t) - 1
    ax.get_yticklabels()[total].set_fontweight("bold")
    ax.axhline(total - 0.5, color=GRIS, lw=0.8)
    ax.text(24.7, total - 0.75, "debajo: estratos EXPLORATORIOS\n(pocos casos, sin evidencia\n"
            "formal de diferencias)", fontsize=8, color=NARANJO, va="top", ha="right")
    ax.set_xlim(0, 25)
    ax.set_xlabel("% de muestras sobre la norma de baño (riesgo absoluto)")
    ax.legend(loc="lower right", fontsize=8.5)
    ax.set_title("La lluvia fuerte sube el riesgo, pero casi todas las muestras siguen bajo la norma\n"
                 "(zona central: solo 13 muestras con lluvia fuerte, no evaluada)", fontsize=10)
    _guardar(fig, "fig5_p2_lluvia_estratos.png")


def fig_p2_lugar() -> None:
    """Riesgo absoluto por lugar y época contra la lluvia fuerte y la tasa base.
    Fuente: p2/reglas_principal.parquet."""
    r = _leer("p2/reglas_principal.parquet").set_index("antecedente")
    filas = [("lluvia=fuerte", "Con lluvia fuerte (cualquier lugar)", AZUL_CLARO),
             ("macrozona=centro", "Zona central (todas las muestras)", AZUL),
             ("macrozona=centro & tipo_sitio=abierto", "Zona central, sitio abierto", AZUL),
             ("estacion_anio=primavera & macrozona=centro & tipo_sitio=abierto",
              "Zona central, sitio abierto, primavera", AZUL)]
    base = 100 * float(r["tasa_base"].iloc[0])
    fig, ax = plt.subplots(figsize=(8.5, 3.4))
    for i, (ant, etiqueta, color) in enumerate(filas[::-1]):
        v = 100 * r.loc[ant, "p_excede_ant"]
        ax.barh(i, v, color=color, height=0.6)
        ax.text(v + 0.4, i, f"{_pct(v)}  ({int(r.loc[ant, 'n_regla'])} de "
                f"{int(r.loc[ant, 'n_antecedente'])} muestras)", va="center", fontsize=8.5)
    ax.axvline(base, color=NARANJO, ls="--", lw=1.4)
    ax.text(base + 0.3, len(filas) - 0.45, f"promedio de todas las muestras: {_pct(base)}",
            color=NARANJO, fontsize=8.5)
    ax.set_yticks(range(len(filas)), [f[1] for f in filas[::-1]])
    ax.set_xlim(0, 40)
    ax.set_ylim(-0.5, len(filas) - 0.2)
    ax.set_xlabel("% de muestras sobre la norma de baño (SGS 2002-2017)")
    ax.set_title("El lugar pesa más que la lluvia", fontsize=10.5)
    _guardar(fig, "fig4_p2_lugar_vs_lluvia.png")


# --------------------------------------------------------------------------- P3


def fig_p3_categorias() -> None:
    """Series por variable según el resultado en los 5 tratamientos del <LD, con las bajas
    del archivo oficial. Fuente: p3/resumen_variable.parquet."""
    t = _leer("p3/resumen_variable.parquet").copy()
    t["nombre"] = t["variable"].map(NOMBRE_VARIABLE).fillna(t["variable"])
    t = t.sort_values("n_series")
    cats = [("sin tendencia", "Sin tendencia clara en los 5 tratamientos", GRIS),
            ("depende del tratamiento", "El resultado depende del tratamiento del <LD", AZUL),
            ("no evaluable en todos", "Sin datos suficientes en algún tratamiento", GRIS_CLARO)]
    fig, ax = plt.subplots(figsize=(9, 6))
    y = np.arange(len(t))
    izq = np.zeros(len(t))
    for col, etiqueta, color in cats:
        ax.barh(y, t[col], left=izq, color=color, label=etiqueta, height=0.7)
        izq += t[col].to_numpy()
    ax.scatter(t["mejora_oficial"], y, marker="D", color=NARANJO, s=22, zorder=3,
               label="Bajas que muestra el archivo oficial (ninguna se confirma)")
    ax.set_yticks(y, t["nombre"])
    ax.set_xlabel("Número de series (punto de muestreo × contaminante), SGS 2002-2017")
    ax.set_title("Ninguna serie mejora ni empeora en los 5 tratamientos del <LD "
                 "(1.463 series)", fontsize=10.5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.1), ncol=2, fontsize=8.5)
    _guardar(fig, "fig6_p3_categorias.png")


def fig_p3_razones() -> None:
    """Por qué no se confirman las 373 bajas del archivo oficial (razones no excluyentes).
    Fuente: p3/mejoras_oficial_razones.parquet."""
    t = _leer("p3/mejoras_oficial_razones.parquet")
    t["razon"] = t["razon"].str.strip()
    etiquetas = {
        "no baja en los 5 tratamientos": "No baja en los 5 tratamientos del <LD",
        "cambia de signo según el tratamiento": "   ...el resultado cambia según el tratamiento",
        "sin datos suficientes en algún tratamiento": "   ...sin datos suficientes en alguno",
        "el límite de detección bajó en la serie": "El límite de detección del laboratorio bajó",
        "y no baja con el LD común (posible artefacto del LD)":
            "   ...y con un límite común deja de bajar",
        "no sigue bajando en 2005-2017": "No se confirma después del cambio de método (2005-2017)",
        "sin datos suficientes en 2005-2017": "   ...porque se dejó de medir (sin datos)",
        "evaluable en 2005-2017 y sin baja significativa": "   ...medida, pero sin baja clara",
        "mejora creíble": "Mejoras creíbles"}
    t = t[t["razon"].isin(etiquetas)].iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, 4.4))
    colores = [NARANJO if r == "mejora creíble" else
               (GRIS_CLARO if etiquetas[r].startswith("   ") else AZUL) for r in t["razon"]]
    ax.barh(range(len(t)), t["n"], color=colores, height=0.65)
    for i, f in t.iterrows():
        ax.text(f["n"] + 4, i, f"{int(f['n'])} ({_pct(f['pct'], 0)})", va="center", fontsize=8.5)
    ax.set_yticks(range(len(t)), [etiquetas[r] for r in t["razon"]])
    ax.set_xlim(0, 450)
    ax.set_xlabel("Número de bajas del archivo oficial (de 373); una baja puede tener varias razones")
    ax.set_title("Las 373 \"mejoras\" del archivo oficial no se pueden confirmar", fontsize=10.5)
    _guardar(fig, "fig7_p3_razones_mejoras.png")


def fig_p3_ld() -> None:
    """Mediana anual del límite de detección de tres metales totales (escala logarítmica).
    Fuente: p3/ld_variable_anio.parquet."""
    t = _leer("p3/ld_variable_anio.parquet")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for v, color, mk, ls, lw, ms in [("cadmio_total", GRIS_CLARO, "^", "-", 3.5, 9),
                                     ("plomo_total", GRIS, "s", "--", 2.2, 7),
                                     ("cromo_total", AZUL, "o", "-", 1.4, 4)]:
        d = t[t["variable"] == v].sort_values("anio")
        ax.plot(d["anio"], d["ld_mediana"], color=color, marker=mk, lw=lw, ls=ls, ms=ms,
                label=NOMBRE_VARIABLE[v])
    ax.set_yscale("log")
    ax.set_yticks([0.05, 0.5, 5, 50], ["0,05", "0,5", "5", "50"])
    ax.axvspan(2004, 2005, color=NARANJO, alpha=0.12)
    ax.text(2004.1, 0.08, "cambio de\nmétodo", color=NARANJO, fontsize=8.5)
    ax.set_xlabel("Año (SGS; sin datos de estos metales después de 2011)")
    ax.set_ylabel("Límite de detección (µg/L)")
    ax.set_title("El \"piso\" que el laboratorio puede medir bajó hasta 1.000 veces", fontsize=10.5)
    ax.legend(fontsize=8.5)
    _guardar(fig, "fig8_p3_limite_deteccion.png")


def fig_p3_vigilancia() -> None:
    """P3 nueva: lo que se sigue midiendo no detecta la contaminación fecal, y el recorte de
    2019 dejó sin medir los puntos que más pasaban la norma."""
    met = _leer("vigilancia/metricas.parquet").set_index("modelo")
    res = _leer("vigilancia/recorte_resumen.parquet").set_index("grupo")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.9), gridspec_kw=dict(width_ratios=[1.5, 1]))
    orden = [("regla_simple", "Historial del punto"),
             ("arbol_vigentes_historial", "Árbol: nutrientes + historial"),
             ("arbol_vigentes", "Árbol: solo nutrientes")]
    y = np.arange(len(orden))
    vals = [met.loc[m, "roc_auc"] for m, _ in orden]
    a1.barh(y, vals, color=[NEGRO, GRIS_CLARO, AZUL], height=0.55)
    for yi, v in zip(y, vals):
        a1.text(v + 0.01, yi, f"{v:.2f}".replace(".", ","), va="center", fontsize=9)
    a1.axvline(0.5, color=NARANJO, ls="--", lw=1.2)
    a1.text(0.51, 2.42, "azar", color=NARANJO, ha="left", va="center", fontsize=8.5)
    a1.set_yticks(y, [e for _, e in orden])
    a1.invert_yaxis()
    a1.set_xlim(0, 1)
    a1.set_xlabel("ROC-AUC en 2010-2017 (0,5 = azar)")
    a1.set_title("¿Lo que se sigue midiendo detecta coliformes?", fontsize=10)
    grupos = [("sigue", "Siguen\nmidiéndose"), ("eliminada", "Dejaron de\nmedirse en 2019")]
    pct = [res.loc[g, "pct_excedencia"] for g, _ in grupos]
    a2.bar([e for _, e in grupos], pct, color=[GRIS_CLARO, AZUL], width=0.55)
    for i, (g, _) in enumerate(grupos):
        a2.text(i, pct[i] + 0.08, f"{_pct(pct[i])}\n({int(res.loc[g, 'estaciones'])} puntos)",
                ha="center", fontsize=9)
    a2.set_ylim(0, max(pct) * 1.45)
    a2.set_ylabel("% de muestras sobre la norma\n(2002-2017)")
    a2.set_title("¿Qué se dejó de medir?", fontsize=10)
    _guardar(fig, "fig6_p3_vigilancia.png")


def main() -> None:
    _estilo()
    fig_p1_captura()
    fig_p1_prauc()
    fig_p1_roc_pr()
    fig_p2_lluvia()
    fig_p2_lugar()
    fig_p3_vigilancia()
    fig_p3_categorias()
    fig_p3_razones()
    fig_p3_ld()


if __name__ == "__main__":
    main()
