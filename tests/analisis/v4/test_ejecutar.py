import json

import pandas as pd
import pytest

from poal.analisis.v4 import ejecutar as modulo
from poal.analisis.v4 import p2_textos, p3_textos, vistas


ORIGINAL = vistas.cargar_larga_v4


def _correr(salida, monkeypatch):
    original = ORIGINAL

    def subconjunto(*a, **k):
        larga = original(*a, **k)
        return larga.sample(frac=0.7, random_state=0).sort_index().reset_index(drop=True)

    monkeypatch.setattr(vistas, "cargar_larga_v4", subconjunto)
    # Los textos de P2/P3 citan estratos y reglas concretas que un subconjunto puede no tener:
    # aquí solo se comparan las tablas.
    for m in (p2_textos, p3_textos):
        monkeypatch.setattr(m, "texto_hallazgo", lambda *a, **k: "")
        monkeypatch.setattr(m, "texto_relevancia", lambda *a, **k: "")
    modulo.ejecutar(rapido=True, salida=salida)


@pytest.mark.lento
def test_dos_corridas_dan_tablas_identicas(tmp_path, monkeypatch):
    a, b = tmp_path / "a", tmp_path / "b"
    _correr(a, monkeypatch)
    _correr(b, monkeypatch)
    archivos = sorted(p.relative_to(a) for p in a.rglob("*.parquet"))
    assert len(archivos) > 30
    for ruta in archivos:
        pd.testing.assert_frame_equal(pd.read_parquet(a / ruta), pd.read_parquet(b / ruta))
    meta = json.loads((a / "meta.json").read_text(encoding="utf-8"))
    assert meta["rapido"] is True and meta["semilla"] and len(meta["entradas"]) == 3
    assert {"fecha", "versiones", "duracion_s"} <= set(meta)
