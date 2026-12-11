# connector-es-andalucia

Conector territorial de LO PÚBLICO para la contratación pública andaluza. Es un único paquete Python
(`connector_es_andalucia`) con un módulo para cada etapa:

| Módulo | Qué hace | Salida |
|---|---|---|
| `catalog.py` | Catálogo de conjuntos PLACSP. Descubre los ficheros leyendo las páginas oficiales de Hacienda. | — |
| `acquire.py` | Descarga PLACSP de forma incremental (ETag/Last-Modified) con verificación TLS. Nunca sobrescribe. Valida cada ZIP (CRC + recuento de entradas). | `data/raw/placsp/…`, `data/metadata/downloads.jsonl`, `runs/*.json` |
| `junta.py` | Portal CKAN de la Junta: "Contratación menor" (CSV) y "Licitaciones publicadas" (XML), con reescritura del host interno. | `data/raw/junta-andalucia/…` |
| `ted.py` | TED Search API v3, NUTS ES61, por año, paginación ITERATION. Guarda cada página tal cual y luego hace el staging. | `data/raw/ted/…`, `data/staging/ted/` |
| `codelists.py` | Listas de códigos CODICE (Genericode). | `data/processed/codelists.parquet` |
| `codice.py` | Parser en streaming del formato Atom/CODICE y las 4 señales de ámbito Andalucía. | — |
| `stage.py` | RAW CODICE → Parquet: índice nacional + registros de Andalucía (JSON), en paralelo e idempotente. | `data/staging/codice/…` |
| `junta_csv.py` | RAW CSV de menores de la Junta → Parquet, con las columnas originales y las tipadas. | `data/staging/junta_menores/…` |
| `normalize.py` | STAGING → modelo común validado con pydantic. | `data/processed/andalucia/<tabla>/` |
| `profile.py` | Perfilado y calidad con DuckDB. | `data/metadata/profile/profile.json`, `docs/generated/profile.md` |
| `report.py` | Resumen de adquisición e inventario con SHA-256. | `docs/generated/acquisition.md`, `data/metadata/raw_inventory.csv` |
| `locate.py` | Devuelve el XML original exacto de cualquier proceso. | stdout |

```bash
cd connectors/connector-es-andalucia
../../.venv/bin/python -m connector_es_andalucia.acquire --source placsp_licitaciones --period 2026   # solo 2026
../../.venv/bin/python -m connector_es_andalucia.acquire --dry-run                                   # qué descargaría
../../.venv/bin/python -m connector_es_andalucia.stage --workers 8
../../.venv/bin/python -m connector_es_andalucia.normalize
../../.venv/bin/python -m connector_es_andalucia.locate --process-id placsp_licitaciones:<hash>
../../.venv/bin/python -m pytest -q tests
```

Volver a ejecutar cualquier etapa es seguro:
- la adquisición omite lo que no ha cambiado;
- el staging omite los ficheros ya procesados con la misma versión del parser;
- la normalización reconstruye `processed/` completo de forma atómica (escribe en `.tmp` y renombra al final).

Para añadir otra comunidad autónoma basta con crear otro conector que escriba en las mismas capas. `codice.py`, `stage.py`
y `normalize.py` son genéricos para cualquier fuente CODICE. Lo único andaluz es `andalucia_flags()`, que dentro del
conector `es-<ccaa>` se cambiaría por el filtro territorial de esa comunidad.
