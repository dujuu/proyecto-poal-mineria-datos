"""Orquestador: encadena E1-E7, escribe las salidas y el registro de preprocesamiento."""
import hashlib
from datetime import date
from pathlib import Path

import pandas as pd

from poal import (
    e1_parseo,
    e2_enriquecimiento,
    e3_armonizacion,
    e4_duplicados,
    e5_valores,
    e6_censura,
    e7_vistas,
    lectura,
)
from poal.catalogos import cargar_catalogos
from poal.registro import Registro
from poal.rutas import CRUDO, PROCESADOS


def _hash_esperado(entrada: Path) -> str:
    """Lee el sha256 esperado de SHA256SUMS (junto al archivo): `<hash>  <nombre>`."""
    for linea in (entrada.parent / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        partes = linea.split(maxsplit=1)
        if len(partes) == 2 and partes[1].strip().lstrip("*") == entrada.name:
            return partes[0]
    raise ValueError(f"{entrada.name} no figura en SHA256SUMS")


def _sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _markdown(entrada: Path, filas: list[tuple[str, int]], reg: Registro) -> str:
    tabla_etapas = ["| etapa | filas tras la etapa |", "|---|---|"]
    tabla_etapas += [f"| {n} | {k:,} |".replace(",", ".") for n, k in filas]
    return "\n".join(
        [
            "# Registro de preprocesamiento",
            "",
            f"- Fecha de ejecución: {date.today().isoformat()}",
            f"- Archivo de entrada: `{entrada.name}`",
            f"- sha256: `{_sha256(entrada)}`",
            "",
            "## Filas por etapa",
            "",
            *tabla_etapas,
            "",
            "## Reglas aplicadas",
            "",
            reg.a_markdown(),
        ]
    )


def ejecutar(
    entrada: Path = CRUDO, salida: Path = PROCESADOS, docs: Path | None = None
) -> dict[str, pd.DataFrame]:
    lectura.verificar_hash(entrada, _hash_esperado(entrada))
    cat = cargar_catalogos()
    reg = Registro()
    filas: list[tuple[str, int]] = []

    df = lectura.leer_original(entrada)
    filas.append(("lectura", len(df)))
    for nombre, paso in [
        ("E1 parseo", lambda d: e1_parseo.parsear_valores(d, reg)),
        ("E2 enriquecimiento", lambda d: e2_enriquecimiento.enriquecer(d, cat, reg)),
        ("E3 armonización", lambda d: e3_armonizacion.armonizar(d, cat, reg)),
        ("E4 duplicados", lambda d: e4_duplicados.resolver_duplicados(d, reg)),
        ("E5 valores", lambda d: e5_valores.aplicar_reglas_valores(d, cat, reg)),
        ("E6 censura", lambda d: e6_censura.marcar_ld_no_informativo(d, reg)),
    ]:
        df = paso(df)
        filas.append((nombre, len(df)))

    larga = e7_vistas.vista_larga(df)
    ancha = e7_vistas.vista_muestras(df)
    filas.append(("E7 vista larga", len(larga)))
    filas.append(("E7 vista muestras", len(ancha)))
    registro = reg.a_dataframe()

    salida.mkdir(parents=True, exist_ok=True)
    larga.to_csv(salida / "mediciones_limpias.csv", index=False, encoding="utf-8")
    ancha.to_csv(salida / "muestras.csv", index=False, encoding="utf-8")
    registro.to_csv(salida / "registro_preprocesamiento.csv", index=False, encoding="utf-8")
    md = _markdown(entrada, filas, reg)
    (salida / "registro_preprocesamiento.md").write_text(md, encoding="utf-8")
    if docs is not None:
        docs.mkdir(parents=True, exist_ok=True)
        (docs / "registro_preprocesamiento.md").write_text(md, encoding="utf-8")

    return {"larga": larga, "ancha": ancha, "registro": registro}
