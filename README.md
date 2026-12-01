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

Las pruebas marcadas `lento` leen el CSV original completo (32 MB). `uv run pytest -q` corre las mismas: 328 pruebas.

## Salidas

En `data/processed/` (no versionado):

- `mediciones_limpias.csv`: vista larga, una fila por medición (incluye `profundidad_m`, `latitud`, `longitud`, `comuna`, `mes_atipico`).
- `muestras.csv`: vista ancha, una fila por estación-fecha en su capa más somera, con `profundidad_muestra` y `es_superficie_0m`. Por variable: `__valor`, `__ld`, `__cens` y las banderas `__ldni` (LD no informativo), `__red` (redundante), `__recl` (reclasificado por LD); además `coord_dudosa`, `id_sitio` y `fecha_aproximada`.
- `registro_preprocesamiento.csv` y `.md`: una fila por regla aplicada, con filas afectadas y ejemplos.

Además `docs/registro_preprocesamiento.md` (versionado) con fecha, hash de entrada, filas por etapa y la tabla de reglas, para pegar en el informe.

El CSV original (CC0) está en `data/raw/` con su `SHA256SUMS`.

## Análisis v3 y aplicación

Parte de `data/processed/mediciones_limpias.csv` (salida del pipeline de arriba) y de la lluvia diaria de CR2. Especificación: [`docs/spec-analisis-v3.md`](docs/spec-analisis-v3.md).

- **RQ1.** ¿En qué estaciones es crónica la contaminación fecal y cuánto agrega la lluvia?
- **RQ2.** ¿Qué conclusiones del dato abierto cambian según el tratamiento de los valores bajo el límite de detección (< LD)?

```bash
uv run python -m poal.analisis.v3     # unos 2 a 3 minutos; escribe resultados/v3/ (versionado)
uv run streamlit run app/Inicio.py    # app de 5 páginas; solo lee resultados/v3/
```

La app muestra resultados ya calculados y no recalcula nada. Para leer otra carpeta de resultados, `POAL_RESULTADOS=/ruta/a/resultados uv run streamlit run app/Inicio.py`. Las conclusiones de la página 4 salen de `resultados/v3/conclusiones.md`, que escribe el equipo.

Reproducibilidad: la semilla es `20261123` y `resultados/v3/meta.json` guarda versiones y sha256 de las entradas. Dos corridas limpias dan archivos idénticos salvo `rq1/estaciones_modelo.parquet` y `rq1/atributos.json`, que difieren en torno a 1e-7 porque el ajuste variacional del modelo mixto parte de valores iniciales sin semilla (ninguna estación cambia de clasificación).

`requirements.txt` se genera con `uv export --no-hashes --format requirements-txt > requirements.txt`; el entorno de referencia es el de `uv.lock`.
