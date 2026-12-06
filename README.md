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
uv run pytest -q
```

Las pruebas marcadas `lento` leen el CSV original completo (32 MB). `uv run pytest -q` corre todas, incluidas las lentas: el marcador sirve para excluirlas con `-m "not lento"`.

## Salidas

En `data/processed/` (no versionado):

- `mediciones_limpias.csv`: vista larga, una fila por medición (incluye `profundidad_m`, `latitud`, `longitud`, `comuna`, `mes_atipico`).
- `muestras.csv`: vista ancha, una fila por estación-fecha en su capa más somera, con `profundidad_muestra` y `es_superficie_0m`. Por variable: `__valor`, `__ld`, `__cens` y las banderas `__ldni` (LD no informativo), `__red` (redundante), `__recl` (reclasificado por LD); además `coord_dudosa`, `id_sitio` y `fecha_aproximada`.
- `registro_preprocesamiento.csv` y `.md`: una fila por regla aplicada, con filas afectadas y ejemplos.

Además `docs/registro_preprocesamiento.md` (versionado) con fecha, hash de entrada, filas por etapa y la tabla de reglas, para pegar en el informe.

El CSV original (CC0) está en `data/raw/` con su `SHA256SUMS`.

## Análisis v3 y aplicación

Parte de `data/processed/mediciones_limpias.csv` (salida del pipeline de arriba) y de la lluvia diaria de CR2. Especificación: [`docs/spec-analisis-v3.md`](docs/spec-analisis-v3.md).

### Entradas

El análisis necesita estos archivos (no los modifica):

- `data/processed/mediciones_limpias.csv`, que genera `uv run python -m poal`.
- El CSV crudo del MMA en `data/raw/calidad-de-aguas_-sedimentos-y-biota.csv`: RQ2 toma de ahí el `valor_criterio` oficial.
- La lluvia diaria del CR2 (`cr2_prDaily_2018_ghcn`, licencia CC0, descargable desde cr2.cl), descomprimida fuera del repo en `../datos_externos/cr2_prdaily_2018/cr2_prDaily_2018_ghcn/`, con el archivo `cr2_prDaily_2018_ghcn.txt` (ruta `CR2` de `src/poal/rutas.py`).

### Preguntas

- **RQ1.** ¿En qué estaciones es crónica la contaminación fecal y cuánto agrega la lluvia?
- **RQ2.** ¿Qué conclusiones del dato abierto cambian según el tratamiento de los valores bajo el límite de detección (< LD)?

### Ejecutar

```bash
uv run python -m poal.analisis.v3     # unos 2 a 3 minutos; escribe resultados/v3/ (versionado)
uv run python -m poal.analisis.v4     # análisis v4 (3 preguntas), ~1 min; escribe resultados/v4/ (eda, p1, p2, p3, meta.json)
uv run streamlit run app/Inicio.py    # app de 7 páginas; solo lee resultados/v4/
```

La app muestra resultados ya calculados y no recalcula nada. Para leer otra carpeta de resultados, `POAL_RESULTADOS=/ruta/a/resultados uv run streamlit run app/Inicio.py`. Las conclusiones de la página 4 salen de `resultados/v3/conclusiones.md`, que escribe el equipo.

Reproducibilidad: la semilla es `20261123` y `resultados/v3/meta.json` guarda versiones y sha256 de las entradas. Dos corridas limpias dan archivos idénticos byte a byte (salvo `fecha` y `duracion_s` de `meta.json`); el ajuste variacional del modelo mixto usa un generador con esa semilla.

`requirements.txt` se genera con `uv export --no-hashes --format requirements-txt > requirements.txt`; el entorno de referencia es el de `uv.lock`.

## Análisis v4 (tres preguntas)

`uv run python -m poal.analisis.v4` escribe `resultados/v4/{eda,p1,p2,vigilancia,p3}/` y `meta.json` (fecha, versiones, sha256 de las entradas, semilla). P1: ¿dónde volver a medir la contaminación fecal? (clasificación, `p1/`), P2: ¿empeora con lluvia? (reglas de asociación, `p2/`), P3: ¿lo que se sigue midiendo desde 2019 detecta la contaminación fecal? y qué dejó de vigilarse (clasificación, `vigilancia/`). La carpeta `p3/` guarda, por historia, el análisis de tendencias que era la P3 anterior; ahora es la advertencia de calidad de datos (¿mejoró el mar o cambió la forma de medir?). `resultados/v4/conclusiones.md` resume las tres respuestas, limitaciones y trabajo futuro. Con `--rapido` se reducen bootstrap y permutaciones (solo para pruebas). Las dos corridas dan tablas idénticas (semilla `20261123`).
