# poal

Pipeline de limpieza de datos de calidad de aguas, sedimentos y biota (POAL, MMA Chile).
Especificación: `docs/spec-tratamiento-datos.md`.

## Instalar

```bash
uv sync
```

## Ejecutar

```bash
uv run python -m poal
```

Verifica el sha256 del CSV original (`data/raw/SHA256SUMS`), aplica las etapas E1-E7 y escribe las salidas.

## Pruebas

```bash
uv run pytest -m "lento or not lento"
```

Las pruebas marcadas `lento` leen el CSV original completo (32 MB).

## Salidas

En `data/processed/` (no versionado):

- `mediciones_limpias.csv`: vista larga, una fila por medición (incluye `profundidad_m`, `latitud`, `longitud`, `comuna`, `mes_atipico`).
- `muestras.csv`: vista ancha, una fila por estación-fecha en su capa más somera, con `profundidad_muestra` y `es_superficie_0m`. Por variable: `__valor`, `__ld`, `__cens` y las banderas `__ldni` (LD no informativo), `__red` (redundante), `__recl` (reclasificado por LD); además `coord_dudosa`, `id_sitio` y `fecha_aproximada`.
- `registro_preprocesamiento.csv` y `.md`: una fila por regla aplicada, con filas afectadas y ejemplos.

Además `docs/registro_preprocesamiento.md` (versionado) con fecha, hash de entrada, filas por etapa y la tabla de reglas, para pegar en el informe.

El CSV original (CC0) está en `data/raw/` con su `SHA256SUMS`.
