"""E/S del contrato de resultados (spec-analisis §9)."""
import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from poal.analisis.config import ESCENARIOS, SEMILLA, ConfigAnalisis

PAQUETES = ("pandas", "numpy", "scikit-learn", "scipy", "mlxtend", "shap", "streamlit")

_METRICAS = ["pr_auc", "roc_auc", "sensibilidad", "especificidad", "brier"]

# Columnas obligatorias por archivo relativo a resultados/. "{esc}" es el escenario.
ESQUEMAS: dict[str, list[str]] = {
    "comun/censura_por_variable.parquet": [
        "variable", "n", "pct_izq", "pct_der", "n_ld_no_informativo", "supera_umbral_binario"],
    "eda/muestras_app.parquet": [
        "id_muestra", "id_estacion", "grupo_validacion", "macrozona", "tipo_sitio",
        "zona_sacrificio", "laboratorio_norm", "fecha", "latitud", "longitud"],
    "eda/calidad.parquet": [
        "variable", "laboratorio_norm", "n", "pct_izq", "pct_der", "ld_mediana",
        "n_ld_distintos", "pct_ld_no_informativo"],
    "eda/cobertura.parquet": ["grupo_validacion", "anio", "variable", "n"],
    "rq1/{esc}/unidades.parquet": [
        "unidad", "grupo_validacion", "periodo", "n_muestras", "zona_sacrificio",
        "macrozona", "pc1", "pc2", "pc3", "cluster_ward", "cluster_kmeans",
        "cluster_hdbscan"],
    "rq1/{esc}/seleccion_k.parquet": [
        "algoritmo", "k", "silhouette", "davies_bouldin", "calinski_harabasz",
        "inercia", "tam_min", "elegido"],
    "rq1/{esc}/estabilidad.parquet": ["algoritmo", "cluster", "jaccard_medio", "clasificacion"],
    "rq1/{esc}/concordancia.parquet": ["algoritmo_a", "algoritmo_b", "ari", "n_unidades"],
    "rq1/{esc}/perfiles.parquet": ["algoritmo", "cluster", "variable", "mediana_z", "fd", "n"],
    "rq2/{esc}/items.parquet": [
        "item", "variable", "tipo", "umbral", "umbral_tipo", "soporte", "conteo"],
    "rq2/{esc}/reglas.parquet": [
        "antecedente", "consecuente", "soporte", "confianza", "lift", "conviccion",
        "conteo", "p", "q", "seleccionada"],
    "rq2/{esc}/barrido.parquet": [
        "soporte_min", "confianza_min", "n_reglas", "n_significativas"],
    "rq3/{esc}/metricas_cv.parquet": ["objetivo", "modelo", "esquema", "repeticion", *_METRICAS],
    "rq3/{esc}/oof.parquet": [
        "id_muestra", "objetivo", "modelo", "esquema", "repeticion", "y", "probabilidad"],
    "rq3/{esc}/curvas.parquet": ["objetivo", "modelo", "esquema", "tipo", "x", "y"],
    "rq3/{esc}/shap.parquet": ["objetivo", "modelo", "variable", "media_abs_shap"],
    "rq3/{esc}/errores.parquet": ["dimension", "grupo", "n", "tasa_fn", "tasa_fp"],
    "rq3/{esc}/aplicacion_post2017.parquet": [
        "id_muestra", "grupo_validacion", "anio", "probabilidad", "di", "dentro_aoa"],
    "rq4/particiones.parquet": [
        "escenario", "replica", "algoritmo", "k", "unidad", "cluster"],
    "rq4/procrustes.parquet": ["escenario", "replica", "disimilitud"],
    "rq4/reglas_jaccard.parquet": [
        "escenario", "replica", "jaccard", "n_reglas", "n_comunes"],
    "rq4/clasificacion.parquet": ["escenario", "replica", "modelo", "esquema", "pr_auc", "optimismo"],
    "rq4/shap_rangos.parquet": ["escenario", "replica", "modelo", "variable", "rango"],
    "rq4/supervivencia.parquet": [
        "conclusion", "rq", "escenarios_ok", "escenarios_total", "sobrevive", "detalle"],
    "arica/series.parquet": ["id_estacion", "fecha", "variable", "valor", "censura", "ld"],
    "arica/pareado.parquet": [
        "estacion_presion", "variable", "n_pares", "n_mas", "n_menos", "n_indeterminados", "p"],
    "arica/contexto.parquet": ["rq", "periodo", "descripcion", "valor"],
}


_CONTEO_V3 = [
    "id_estacion", "cuerpo_agua", "macrozona", "latitud", "longitud", "n_seco", "k_seco",
    "tasa_seco", "ic_lo", "ic_hi", "n_lluvia", "k_lluvia", "tasa_lluvia", "anios",
    "anios_con_exc", "ultimo_anio", "n_recientes", "k_recientes", "cronica"]
_TASA_V3 = ["n", "k", "tasa", "ic_lo", "ic_hi"]

# Columnas exactas por archivo relativo a resultados/v3/ (spec-analisis-v3).
ESQUEMAS_V3: dict[str, list[str]] = {
    "eda/calidad.parquet": ["laboratorio_norm", "anio", "n", "n_censurado", "pct_censurado"],
    "eda/lluvia_cobertura.parquet": [
        "macrozona", "n", "n_con_pluviometro", "pct_con_pluviometro", "mediana_dist_km"],
    "eda/sesgo_muestreo.parquet": [
        "macrozona", "frac_muestras_con_lluvia", "frac_dias_con_lluvia_climatologia"],
    "rq1/global.parquet": ["grupo", *_TASA_V3, "or", "p"],
    "rq1/dosis.parquet": ["categoria", *_TASA_V3, "z_tendencia", "p_tendencia"],
    "rq1/ventanas.parquet": ["ventana", "or", "ic_lo", "ic_hi", "p", "mejor"],
    "rq1/estaciones_modelo.parquet": [
        "id_estacion", "cuerpo_agua", "n", "k", "n_lluvia", "p_seco", "p_seco_lo",
        "p_seco_hi", "log_or_lluvia", "lor_lo", "lor_hi", "cronica", "por_lluvia",
        "estimable"],
    "rq1/conteo.parquet": _CONTEO_V3,
    "rq1/descomposicion.parquet": ["modelo", "or", "ic_lo", "ic_hi", "p", "n",
                                   "n_estaciones"],
    "rq1/prioridad.parquet": [*_CONTEO_V3, "p_tasa_base", "intervencion", "responsable",
                              "recomendacion_poal"],
    "robustez.parquet": ["variante", "conclusion", "valor", "valor_num", "igual_a_base"],
    "rq2/resumen.parquet": ["analisis", "escenario", "pct_cambia", "n_conclusiones", "nota"],
    "rq2/ejemplos.parquet": ["analisis", "escenario", "variable", "n_mejora", "n_empeora"],
}

# Claves obligatorias de cada JSON de resultados/v3/.
JSON_V3: dict[str, list[str]] = {
    "rq1/contraste.json": ["jaccard", "solo_conteo", "solo_modelo", "n_conteo", "n_modelo"],
    "rq1/atributos.json": ["global", "dosis", "ventanas", "estaciones_modelo", "conteo",
                           "descomposicion", "prioridad"],
    "rq2/atributos.json": ["variables", "ranking", "ranking_indeterminadas", "oficial"],
    "robustez_detalle.json": ["base"],
    "meta.json": ["semilla", "rapido", "versiones", "entradas", "fecha", "duracion_s"],
}


def _ruta(ruta) -> Path:
    return Path(ruta)


def _a_python(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(f"no serializable: {type(o).__name__}")


def guardar_tabla(df: pd.DataFrame, ruta: Path) -> Path:
    ruta = _ruta(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(ruta, index=False)
    return ruta


def leer_tabla(ruta) -> pd.DataFrame:
    return pd.read_parquet(_ruta(ruta))


def guardar_json(obj: dict, ruta: Path) -> Path:
    ruta = _ruta(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=_a_python),
                    encoding="utf-8")
    return ruta


def leer_json(ruta) -> dict:
    return json.loads(_ruta(ruta).read_text(encoding="utf-8"))


def validar_esquema(df: pd.DataFrame, clave: str) -> None:
    if clave not in ESQUEMAS:
        raise ValueError(f"clave de esquema desconocida: {clave}")
    faltan = [c for c in ESQUEMAS[clave] if c not in df.columns]
    if faltan:
        raise ValueError(f"{clave}: faltan columnas {', '.join(faltan)}")


def _sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _version(paquete: str) -> str | None:
    try:
        return metadata.version(paquete)
    except metadata.PackageNotFoundError:
        return None


def escribir_manifiesto(salida: Path, cfg: ConfigAnalisis, entradas: list[Path]) -> dict:
    manifiesto = {
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "semilla": SEMILLA,
        "escenarios": list(ESCENARIOS),
        "config": asdict(cfg),
        "versiones": {p: _version(p) for p in PAQUETES},
        "entradas": {Path(e).name: _sha256(Path(e)) for e in entradas},
    }
    guardar_json(manifiesto, Path(salida) / "manifiesto.json")
    return manifiesto


def validar_v3(salida: Path) -> None:
    """Comprueba que `salida` tenga cada archivo de ESQUEMAS_V3 con exactamente sus columnas
    y cada JSON de JSON_V3 con sus claves; lanza ValueError con todos los problemas juntos."""
    salida = _ruta(salida)
    problemas = []
    for clave, columnas in ESQUEMAS_V3.items():
        ruta = salida / clave
        if not ruta.exists():
            problemas.append(f"{clave}: no existe")
            continue
        reales = pq.read_schema(ruta).names
        faltan = [c for c in columnas if c not in reales]
        sobran = [c for c in reales if c not in columnas]
        if faltan:
            problemas.append(f"{clave}: faltan columnas {', '.join(faltan)}")
        if sobran:
            problemas.append(f"{clave}: columnas no declaradas {', '.join(sobran)}")
    for clave, claves in JSON_V3.items():
        ruta = salida / clave
        if not ruta.exists():
            problemas.append(f"{clave}: no existe")
            continue
        faltan = [c for c in claves if c not in leer_json(ruta)]
        if faltan:
            problemas.append(f"{clave}: faltan claves {', '.join(faltan)}")
    if problemas:
        raise ValueError("resultados v3 inválidos:\n" + "\n".join(problemas))
