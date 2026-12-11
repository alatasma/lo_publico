# La Rioja — Contratación pública (contratacion_electronica): licitaciones, adjudicaciones y formalizaciones (Gobierno de La Rioja)

- **source_id**: `ri_contratacion_electronica` | **Región**: RI | **Publicador**: Gobierno de La Rioja
- **Ficha oficial**: https://datos.gob.es/catalogo/a17002943-contratacion-publica1
- **Descarga**: 1 URL(s) (`kind: urls`): https://ias1.larioja.org/opendata/download?r=Y2Q9MTc5fGNmPTAz
- **Formato**: CSV, delimitador `;`, codificación `cp1252`

## Licencia
Creative Commons Attribution 4.0 (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/ — leída en la ficha oficial del dataset en datos.gob.es (catálogo nacional que recoge los metadatos DCAT publicados por el Gobierno de La Rioja, publicador a17002943): campo Licencia = https://creativecommons.org/licenses/by/4.0/. La página de licencia/soporte del propio portal larioja.org no es accesible (403 Cloudflare) y el portal ias1.larioja.org/opendata es una SPA sin texto de licencia legible por HTTP

Clase: **CC-BY-4.0** | `publication_candidate`: **AUTORIZADO**
Atribución: Gobierno de La Rioja — Dato Abierto (ias1.larioja.org/opendata). Contratación Pública. CC BY 4.0.

## Cobertura
Un CSV (127 MB por relleno de espacios) con 12.740 filas leídas: expedientes 2009-2026 (grueso 2014-2026), una fila por adjudicación/lote, incluyendo licitaciones sin adjudicar. Periodo 'all'.

## Semántica de importes
- `amount_semantics`: **desconocido** | `budget_semantics`: **desconocido**
- Notas del YAML: Licencia verificada vía ficha datos.gob.es (ver licence), no en una página propia de larioja.org: revisar si se exige confirmación en origen. CSV latin-1, ';', campos con relleno de espacios y ceros a la izquierda (se normalizan al parsear). Una fila por adjudicación/lote. ~12.700 filas, 127 MB (padding). Unas ~146 filas del fichero están partidas en dos líneas por un salto de línea sin comillas dentro de un campo (ver doc).

## Mapeo (campo estándar -> columna de origen)
| Estándar | Origen |
|---|---|
| `file_number` | CODIGO_EXPEDIENTE |
| `title` | OBJETO_CONTRATO |
| `body_name` | ORGANO_CONTRATACION |
| `contract_type` | TIPO_CONTRATO |
| `procedure` | FORMA_ADJUDICACION |
| `is_minor` | FORMA_ADJUDICACION |
| `status` | ESTADO_LICITACION |
| `cpv` | CPVS |
| `execution_place` | LUGAR_EJECUCION |
| `url` | ENLACE_LICITACION |
| `lot_id` | ADJUDICA_NUMERO_LOTE |
| `budget_tax_exclusive` | PRESUPUESTO_LICITACION |
| `estimated_value` | VALOR_ESTIMADO |
| `award_amount_tax_excl` | ADJUDICA_IMPORTE |
| `award_date` | ADJUDICA_FECHA_RESOLUCION |
| `formalization_date` | ADJUDICA_FECHA_CONTRATO |
| `publication_date` | FECHA_PUBLICA_LICITACION |
| `n_tenders` | ADJUDICA_NUM_LICITADORES |
| `supplier_name` | ADJUDICA_NOMBRE |
| `supplier_tax_id` | ADJUDICA_IDENTIFICADOR |

`process_key`: `['file_number', 'body_name']`

## Calidad (DuckDB sobre el staging)
Filas 12.740. Fechas: adjudicación (ADJUDICA_FECHA_RESOLUCION) 93,9 %, formalización 83,3 %, publicación licitación 74,4 %. Importe adjudicación 82,7 %; presupuesto licitación 97,7 %. NIF adjudicatario 86,2 % (cif_valid 10.350, foreign_or_other 631, nie_valid 7; el resto sin adjudicatario). process_key [file_number, body_name]: 6.675 claves distintas en 12.740 filas (lotes/adjudicatarios). Muestra contrastada con el CSV (12-7-3.04-0100/2016: 4.132.458,80, formalización 2016-11-26, 1 licitador).

## Limitaciones y decisiones
PROBLEMA DE FORMATO: ~146 registros del CSV están partidos en dos líneas por un salto de línea sin comillas dentro de un campo; el parser los lee como una fila truncada + una fila basura (181 filas, 1,4 %, con file_number no válido, p. ej. un fragmento de texto). Filtrarlas en normalize (file_number fuera del patrón NN-N-X.XX-NNNN/AAAA) o añadir soporte de reunión de líneas al framework. Fechas erróneas de origen (adjudicación hasta 2029, formalización año 0018). Importe sin semántica IVA documentada (desconocido): no se publicará. Licencia verificada vía datos.gob.es.
