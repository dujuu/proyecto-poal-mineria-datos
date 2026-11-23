# poal

Pipeline de limpieza de datos de calidad de aguas, sedimentos y biota (POAL, MMA Chile).
Especificación: `docs/spec-tratamiento-datos.md`.

```bash
uv sync
uv run pytest -m "lento or not lento"
```

El CSV original (CC0) está en `data/raw/` con su `SHA256SUMS`.
