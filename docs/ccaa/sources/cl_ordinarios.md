# Castilla y León — Contratos ordinarios (formalizados) (Junta de Castilla y León)

- **source_id**: `cl_ordinarios` | **Región**: CL | **Publicador**: Junta de Castilla y León
- **Ficha oficial**: https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-ordinarios/
- **Descarga**: 1 URL(s) (`kind: urls`): https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-ordinarios/exports/csv?delimiter=%3B
- **Formato**: CSV, delimitador `;`, codificación `utf-8-sig`

## Licencia
CC BY 4.0 ES — https://creativecommons.org/licenses/by/4.0/deed.es_ES — leída en los metadatos oficiales del dataset en el portal Opendatasoft de la Junta (API catalog/datasets/contratos-ordinarios: license='CC BY 4.0 ES', license_url='https://creativecommons.org/licenses/by/4.0/deed.es_ES')

Clase: **CC-BY-4.0** | `publication_candidate`: **AUTORIZADO**
Atribución: Junta de Castilla y León — Portal de Datos Abiertos (analisis.datosabiertos.jcyl.es). Contratos ordinarios (formalizados). CC BY 4.0.

## Cobertura
Export CSV completo Opendatasoft (9.972 filas, formalizaciones 2019-01 a 2026-10-30). Periodo 'all'. Metadato modified 2026-11-03.

## Semántica de importes
- `amount_semantics`: **con_iva** | `budget_semantics`: **con_iva**
- Notas del YAML: Export CSV completo de Opendatasoft (un único fichero, periodo 'all'). Sin CPV, lugar ni NIF del órgano. NIF de autónomos NO enmascarado en origen (el stage lo seudonimiza). Importes IVA incluido; el presupuesto de licitación también es IVA incluido y no se mapea (no hay campo estándar budget con IVA). Fecha = formalización.

## Mapeo (campo estándar -> columna de origen)
| Estándar | Origen |
|---|---|
| `file_number` | codigo_contrato |
| `title` | titulo |
| `body_name` | organo |
| `contract_type` | tipo_de_contrato |
| `procedure` | procedimiento_de_adjudicacion |
| `url` | enlace_de_publicacion |
| `award_amount_tax_incl` | presupuesto_de_adjudicacion_iva_incluido |
| `formalization_date` | fecha_formalizacion |
| `supplier_name` | identidad_del_adjudicatario |
| `supplier_tax_id` | nif_adjudicatario |
| `n_tenders` | no_ofertas_presentadas |

`process_key`: `['file_number', 'body_name']`

## Calidad (DuckDB sobre el staging)
Filas 9.972. Fecha formalización 100 % (la fuente no trae fecha de adjudicación: award_date 0 %). Importe adjudicación IVA incl. 100 %. NIF 100 %: cif_valid 9.119, dni_valid 810, nie_valid 25, foreign_or_other 16, cif_bad_check 2 (personas físicas seudonimizadas por el stage; los NIF de autónomos NO vienen enmascarados en origen). process_key [file_number, body_name]: 9.969 distintas en 9.972 (3 repetidas = varios adjudicatarios). Muestra contrastada con el CSV (A2026/000205-001, 2.443.108,23 EUR, ENVIRA SOSTENIBLE, 2026-10-30).

## Limitaciones y decisiones
Sin CPV, lugar ni NIF del órgano. codigo_contrato lleva sufijo -00N (lote/adjudicatario), por lo que cada lote cuenta como proceso distinto. Presupuesto de licitación IVA incluido: no se mapea (budget_semantics con_iva sin campo estándar). Procedimiento con valores atípicos ('Suscripción a revistas y bases de datos', ~600 filas).
