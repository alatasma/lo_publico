# Guía del conector autonómico (connectors/connector-es-ccaa)

Una fuente = un YAML en `connectors/connector-es-ccaa/sources/<REGION>_<nombre>.yaml`. Referencia completa: `NC_registro_contratos.yaml`.
Comandos (desde `connectors/connector-es-ccaa`, con `umask 077`):
```bash
PYTHONPATH=. ../../.venv/bin/python -m connector_es_ccaa.acquire <source_id>   # descarga con procedencia (downloads.jsonl), incremental, no sobrescribe
PYTHONPATH=. ../../.venv/bin/python -m connector_es_ccaa.stage <source_id>     # RAW -> filas estándar (Parquet) con privacidad aplicada
```
`stage` no repite un fichero ya procesado: si cambias el mapeo, borra SOLO `data/derived/ext/ccaa/ccaa-flat-0.1.0/staging/<source_id>/`
(son tus propias salidas). Nunca toques `data/raw/`. NO ejecutes `normalize`, `pg/*` ni la app: los ejecuta el coordinador.

## Campos del YAML
- `source_id` (minúsculas, prefijo de región: `ar_…`), `region` (código: AR, CL, RI, AS, CN, IB, ML, VC, PV, CT, MC), `name`, `publisher`,
  `landing_url`, `licence` (nombre + URL + dónde se leyó), `licence_class` (CC-BY-4.0 | CC0 | otra | no_clara), `attribution` (texto a mostrar),
  `publication_candidate`: AUTORIZADO solo si la licencia es CC BY 4.0/CC0 verificada en la página oficial; si no, PENDIENTE (con motivo en `notes`).
- `amount_semantics`: `sin_iva` | `con_iva` | `ambos` | `desconocido` (verificar en el diccionario de datos o la ficha; si no consta, `desconocido` — los importes no se publicarán).
  `budget_semantics`: igual para el presupuesto.
- `download.kind`:
  - `urls`: `items: [{url, period, filename?}]`
  - `template`: `url` con `{year}`, `years: [2018, current]`, `filename` opcional con `{year}`
  - `ckan`: `base`, `package`, `formats: [csv]`, `resource_name_regex`, `period_regex` (grupo 1 = periodo)
  - `paged_json`: `url` con `{page}` / `{offset}` / `{limit}`, `page_size`, `max_pages`, `empty_below_bytes`
- `parse.format`: `csv` (`csv: {delimiter, encoding, skip_rows}` — si se omiten se detectan), `xlsx` (`xlsx: {sheet, header_row}`), `json`
  (`json: {records_path: "a.b"}`; los objetos anidados se aplanan como `a.b`). ZIP con un único fichero se descomprime solo.
  `fill_down: {trigger, fields}` si el fichero usa filas de continuación (lotes/adjudicatarios sin datos comunes).
- `mapping`: campo estándar -> nombre de columna (o lista de nombres alternativos entre años; sin distinguir mayúsculas/acentos) o
  `{col: X, formats: ["%d/%m/%Y"]}` para fechas, `{col: X, true_values: [...]}` / `{col: X, true_contains: ["menor"]}` para booleanos, `{const: valor}`.
- `process_key`: lista de campos estándar que identifican el expediente (p. ej. `[file_number, body_name]`). Varias filas con la misma clave en el
  mismo periodo = varios resultados/lotes del mismo proceso. Elegir con cuidado: comprobar unicidad razonable.

Campos estándar: `record_id, file_number, title, body_name, body_tax_id, contract_type, procedure, status, cpv, execution_place, province,
lot_id, url, budget_tax_exclusive, estimated_value, award_amount_tax_excl, award_amount_tax_incl, award_date, formalization_date,
publication_date, n_tenders, is_minor, supplier_tax_id, supplier_name`.
- `province`: nombre o código INE de la provincia del contrato (si existe). `contract_type`/`procedure`: literal de la fuente (se normalizan después).
- Varios adjudicatarios/NIF en una celda: separados por `;` o `|`.

## Privacidad (automática en `stage`)
NIF de persona física -> seudónimo HMAC, nunca el NIF. NIF enmascarado por la fuente: se trata como empresa solo si el nombre lleva forma
jurídica. Todo texto se sanea (DNI/NIE enmascarado). Aun así, **no mapees** columnas de contacto (email, teléfono, persona de contacto).

## Control de calidad que debes hacer y documentar
Tras `stage`, con DuckDB sobre `staging/<source_id>/*/*/rows.parquet`: nº de filas por periodo; % de fechas y de importes parseados;
distribución de `nif_kinds`; unicidad de `process_key`; 5 filas de ejemplo revisadas a mano contra el CSV original. Anota todo en
`docs/ccaa/sources/<source_id>.md` (fuente, licencia con cita, cobertura, mapeo, decisiones, calidad, limitaciones).

## Opciones añadidas (2026-12-08)
- `mapping: {campo: {col: [A, B, C], coalesce: true}}`: toma el primer valor no vacío entre varias columnas presentes.
- `parse.require: {campo_estandar: "regex"}`: descarta las filas cuyo campo no casa con la expresión (p. ej. registros partidos por un
  salto de línea sin comillas). Las filas descartadas se cuentan en `_SUMMARY.json` (`dropped_invalid_rows`).
- `parse.null_values: ["_U", "_Z"]`: marcadores de "sin dato" de la fuente, tratados como vacío.
- `parse.null_if: [{fields: [award_date], regex: "^\\d{4}-06-01$", periods: ["2019"]}]`: valores de relleno (p. ej. fechas ficticias)
  que se anulan; se compara contra el valor ya convertido (fechas en ISO `AAAA-MM-DD`).
