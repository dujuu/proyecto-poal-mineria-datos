"""E/S del contrato de resultados (spec-analisis §9)."""
import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import numpy as np
import pandas as pd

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
