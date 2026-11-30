"""E5: reglas de valores (escala, censura mal marcada, imposibles, ceros, redundancia).

Orden: corregir_escala → reclasificar_exacto_igual_ld → anular_imposibles → anular_ceros →
marcar_redundantes → marcar_unidad_incierta. Las filas con `excluida` pasan sin tocar y no entran
en grupos ni medianas. Un valor anulado queda como NaN, conserva su fila y lleva su bandera.

- Escala, por (variable, matriz, laboratorio_norm), sobre exactos (> 0) de parámetros con
  `aplicar_regla_escala`; requiere ≥ 10 exactos para tener mediana (en log10). Si
  log10(v) − mediana ≥ 3: ÷1000 cuando |log10(v/1000) − mediana| ≤ 1 (`corregida`), si no NaN
  (`invalida`). Las filas de grupos chicos se cuentan en `escala_sin_mediana`.
- Exacto = LD censurado: para cada LD distinto L de los censurados 'izq' del mismo grupo, si los
  exactos iguales a L son ≥ 20 % de los exactos originales del grupo, pasan a censura 'izq' con
  ld = L (el denominador no cambia al reclasificar otro L). No aplica a la familia
  microbiológica: las tablas NMP dan valores discretos reales que coinciden con el LD.
- Exacto = LD censurado, por año: segunda pasada sobre los exactos que quedan tras la primera, por
  (variable, matriz, laboratorio_norm, anio). Los LD son los del grupo sin año; un exacto igual a
  alguno se reclasifica si esos exactos son ≥ 20 % de los exactos de ese año y además son ≥ 2 ×
  (RAZON_PICO_LD) los exactos del valor más frecuente de ese grupo-año que no sea L ni otro LD del
  grupo (sin otro valor, se cumple). La guarda de pico evita tomar por LD un entero real entre
  varios parejos (cobre_disuelto con 1, 2 y 3 en 45/44/39). Atrapa el LD guardado como valor en
  un solo año (SGS 2002-2003, 2007), que diluido en todo el grupo no llega al 20 %. Las filas de
  la primera pasada no cuentan ni se reclasifican de nuevo; las de años sin fecha (`anio` NaN) no
  entran. Misma exención microbiológica. La primera pasada no usa la guarda de pico.
- Imposibles: valor fuera de [min_fisico, max_fisico] del catálogo.
- Ceros: valor exacto 0 fuera de granulometría.
- Redundancia: fosfato_p y fosforo_total exactos e iguales en la misma muestra
  (id_estacion, fecha, profundidad, matriz) → `redundante` en ambas filas (se conservan las dos).
- Unidad incierta, por (variable, matriz): con las estaciones que tienen exactos (> 0 en la mediana)
  de ANAM y de SGS, se toma por estación la mediana de cada laboratorio; si |mediana entre
  estaciones de log10(med_ANAM / med_SGS)| ≥ log10(10) y hay ≥ 3 estaciones, todas las filas activas
  de ANAM de esa (variable, matriz) quedan con `unidad_incierta`. Con datos reales marca
  cromo_disuelto (≈ 76 veces, 4 estaciones comunes) y arsenico_disuelto (≈ 38 veces, 7 estaciones)
  en Agua de Mar. Solo se marca: la unidad verdadera se desconoce, y la brecha puede venir de que
  los exactos de ANAM son pocos y quedan sobre un LD alto (selección por censura), no de la unidad.
  Se aplica al final, con los valores ya depurados.
"""
import numpy as np
import pandas as pd

from poal.catalogos import Catalogos
from poal.registro import Registro

ETAPA = "E5"
GRUPO = ["variable", "matriz", "laboratorio_norm"]
MUESTRA = ["id_estacion", "fecha", "profundidad", "matriz"]
MIN_EXACTOS_MEDIANA = 10
UMBRAL_LOG_ESCALA = 3.0
TOLERANCIA_LOG_ESCALA = 1.0
FRACCION_LD = 0.20
RAZON_PICO_LD = 2.0
FAMILIA_SIN_CEROS = "granulometria"
FAMILIA_SIN_RECLASIFICAR = "microbiologica"  # NMP: valores discretos legítimos (1.8, 2…)
VARIABLES_REDUNDANTES = ("fosfato_p", "fosforo_total")
LAB_UNIDAD_INCIERTA = "ANAM"
LAB_REFERENCIA = "SGS"
FACTOR_UNIDAD = 10.0
MIN_ESTACIONES_UNIDAD = 3
REGLAS = ["escala_corregida", "escala_invalida", "escala_sin_mediana", "reclasificado_ld",
          "reclasificado_ld_anio", "imposible", "cero_relleno", "redundante", "unidad_incierta"]
_EJ = ["id_fila", "id_estacion", "fecha", "matriz", "variable", "laboratorio_norm", "valor", "ld"]


def _activas(df: pd.DataFrame) -> pd.Series:
    return ~df["excluida"].astype(bool)


def _exactas(df: pd.DataFrame) -> pd.Series:
    return _activas(df) & (df["censura"] == "ninguna") & df["valor"].notna()


def _por_parametro(df: pd.DataFrame, cat: Catalogos, col: str) -> pd.Series:
    return df["parametro"].map(cat.parametros.set_index("parametro")[col])


def corregir_escala(df: pd.DataFrame, cat: Catalogos, reg: Registro) -> pd.DataFrame:
    out = df.copy()
    out["escala"] = "ok"
    aplica = _por_parametro(out, cat, "aplicar_regla_escala").fillna(False).astype(bool)
    base = _exactas(out) & aplica & (out["valor"] > 0)

    log = np.log10(out.loc[base, "valor"])
    claves = out.loc[base, GRUPO]
    n = log.groupby([claves[c] for c in GRUPO], dropna=False).transform("size")
    med = log.groupby([claves[c] for c in GRUPO], dropna=False).transform("median")
    con_mediana = n >= MIN_EXACTOS_MEDIANA
    sin_mediana = log.index[~con_mediana]

    alto = con_mediana & (log - med >= UMBRAL_LOG_ESCALA)
    cabe = (log - 3 - med).abs() <= TOLERANCIA_LOG_ESCALA
    idx_corr = log.index[alto & cabe]
    idx_inv = log.index[alto & ~cabe]
    ej_corr, ej_inv = out.loc[idx_corr, _EJ], out.loc[idx_inv, _EJ]

    out.loc[idx_corr, "valor"] = out.loc[idx_corr, "valor"] / 1000
    out.loc[idx_corr, "escala"] = "corregida"
    out.loc[idx_inv, "valor"] = np.nan
    out.loc[idx_inv, "escala"] = "invalida"

    reg.agregar(ETAPA, "escala_corregida", len(idx_corr), ej_corr)
    reg.agregar(ETAPA, "escala_invalida", len(idx_inv), ej_inv)
    reg.agregar(ETAPA, "escala_sin_mediana", len(sin_mediana), out.loc[sin_mediana, _EJ])
    return out


def _clave_ld(x: float) -> float:
    return float(f"{x:.10g}")


def _lds_por_grupo(df: pd.DataFrame) -> pd.Series:
    izq = _activas(df) & (df["censura"] == "izq") & df["ld"].notna()
    return (df.loc[izq].assign(_l=df.loc[izq, "ld"].map(_clave_ld))
            .groupby(GRUPO, dropna=False)["_l"].unique())


def _pico_de_otro_valor(valores: np.ndarray, lds_grupo: np.ndarray) -> int:
    """Exactos del valor más frecuente que no es ningún LD del grupo (0 si no hay otro valor)."""
    es_ld = np.zeros(len(valores), dtype=bool)
    for ld in lds_grupo:
        es_ld |= np.isclose(valores, ld, rtol=1e-9, atol=0)
    resto = pd.Series(valores[~es_ld]).map(_clave_ld)
    return int(resto.value_counts().max()) if len(resto) else 0


def _iguales_a_ld(exactas: pd.DataFrame, lds: pd.Series, por: list[str],
                  con_pico: bool = False) -> pd.Series:
    """LD por índice de los exactos iguales a un LD del grupo y ≥ FRACCION_LD de su `por`.

    Con `con_pico`, además deben ser ≥ RAZON_PICO_LD × el exacto más frecuente que no es un LD.
    """
    hallados = []
    for clave, g in exactas.groupby(por, dropna=False):
        grupo = clave[:len(GRUPO)]
        if grupo not in lds.index:
            continue
        valores = g["valor"].to_numpy()
        pico = _pico_de_otro_valor(valores, lds.loc[grupo]) if con_pico else 0
        tomadas = np.zeros(len(g), dtype=bool)
        for ld in sorted(lds.loc[grupo]):  # cada LD contra los exactos originales de `g`
            iguales = np.isclose(valores, ld, rtol=1e-9, atol=0) & ~tomadas
            n = iguales.sum()
            if n and n >= FRACCION_LD * len(g) and n >= RAZON_PICO_LD * pico:
                tomadas |= iguales
                hallados.append(pd.Series(ld, index=g.index[iguales]))
    return pd.concat(hallados) if hallados else pd.Series(dtype=float)


def _pasar_a_censurados(out: pd.DataFrame, hallados: pd.Series, reg: Registro, regla: str) -> None:
    idx = hallados.index
    out.loc[idx, "ld"] = hallados
    ej = out.loc[idx, _EJ]
    out.loc[idx, ["censura", "operador"]] = ["izq", "<"]
    out.loc[idx, "valor"] = np.nan
    out.loc[idx, "reclasificado_ld"] = True
    reg.agregar(ETAPA, regla, len(idx), ej)


def reclasificar_exacto_igual_ld(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    out = df.copy()
    out["reclasificado_ld"] = False
    lds = _lds_por_grupo(out)
    sin_micro = out["familia"] != FAMILIA_SIN_RECLASIFICAR

    exactas = _exactas(out) & sin_micro
    _pasar_a_censurados(out, _iguales_a_ld(out.loc[exactas], lds, GRUPO), reg, "reclasificado_ld")

    exactas = _exactas(out) & sin_micro & out["anio"].notna()
    hallados = _iguales_a_ld(out.loc[exactas], lds, GRUPO + ["anio"], con_pico=True)
    _pasar_a_censurados(out, hallados, reg, "reclasificado_ld_anio")
    return out


def anular_imposibles(df: pd.DataFrame, cat: Catalogos, reg: Registro) -> pd.DataFrame:
    out = df.copy()
    mn = pd.to_numeric(_por_parametro(out, cat, "min_fisico"), errors="coerce")
    mx = pd.to_numeric(_por_parametro(out, cat, "max_fisico"), errors="coerce")
    v = out["valor"]
    fuera = _activas(out) & v.notna() & ((mn.notna() & (v < mn)) | (mx.notna() & (v > mx)))
    ej = out.loc[fuera, _EJ]
    out["imposible"] = fuera.astype(bool)
    out.loc[fuera, "valor"] = np.nan
    reg.agregar(ETAPA, "imposible", int(fuera.sum()), ej)
    return out


def anular_ceros(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    out = df.copy()
    cero = _exactas(out) & (out["valor"] == 0) & (out["familia"] != FAMILIA_SIN_CEROS)
    ej = out.loc[cero, _EJ]
    out["cero_relleno"] = cero.astype(bool)
    out.loc[cero, "valor"] = np.nan
    reg.agregar(ETAPA, "cero_relleno", int(cero.sum()), ej)
    return out


def marcar_redundantes(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    out = df.copy()
    out["redundante"] = False
    a, b = VARIABLES_REDUNDANTES
    base = _exactas(out)
    llaves = out[MUESTRA].astype(str)  # NaN/vacíos comparables como texto
    izq = llaves[base & (out["variable"] == a)].assign(_i=lambda x: x.index)
    der = llaves[base & (out["variable"] == b)].assign(_j=lambda x: x.index)
    pares = izq.merge(der, on=MUESTRA)
    if len(pares):
        iguales = np.isclose(out.loc[pares["_i"], "valor"].to_numpy(),
                             out.loc[pares["_j"], "valor"].to_numpy(), rtol=1e-6, atol=0)
        idx = pd.Index(pares["_i"][iguales]).append(pd.Index(pares["_j"][iguales])).unique()
        out.loc[idx, "redundante"] = True
    marcadas = out.index[out["redundante"]]
    reg.agregar(ETAPA, "redundante", len(marcadas), out.loc[marcadas, _EJ])
    return out


def marcar_unidad_incierta(df: pd.DataFrame, reg: Registro, lab: str = LAB_UNIDAD_INCIERTA,
                           ref: str = LAB_REFERENCIA, factor: float = FACTOR_UNIDAD,
                           min_estaciones: int = MIN_ESTACIONES_UNIDAD) -> pd.DataFrame:
    out = df.copy()
    out["unidad_incierta"] = False
    exactas = out.loc[_exactas(out) & out["laboratorio_norm"].isin([lab, ref])]
    por_estacion = (exactas.groupby(["variable", "matriz", "id_estacion", "laboratorio_norm"])["valor"]
                    .median().unstack("laboratorio_norm").reindex(columns=[lab, ref]).dropna())
    por_estacion = por_estacion[(por_estacion > 0).all(axis=1)]
    log_razon = np.log10(por_estacion[lab] / por_estacion[ref])
    grupos = log_razon.groupby(level=["variable", "matriz"]).agg(["median", "size"])
    inciertos = grupos.index[(grupos["size"] >= min_estaciones)
                             & (grupos["median"].abs() >= np.log10(factor))]
    en_grupo = pd.MultiIndex.from_frame(out[["variable", "matriz"]]).isin(inciertos)
    marcadas = _activas(out) & (out["laboratorio_norm"] == lab) & en_grupo
    out.loc[marcadas, "unidad_incierta"] = True
    reg.agregar(ETAPA, "unidad_incierta", int(marcadas.sum()), out.loc[marcadas, _EJ])
    return out


def aplicar_reglas_valores(df: pd.DataFrame, cat: Catalogos, reg: Registro) -> pd.DataFrame:
    out = corregir_escala(df, cat, reg)
    out = reclasificar_exacto_igual_ld(out, reg)
    out = anular_imposibles(out, cat, reg)
    out = anular_ceros(out, reg)
    out = marcar_redundantes(out, reg)
    return marcar_unidad_incierta(out, reg)
