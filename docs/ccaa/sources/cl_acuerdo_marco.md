# Castilla y León — Contratos basados en acuerdo marco (Junta de Castilla y León)

- **source_id**: `cl_acuerdo_marco` | **Región**: CL | **Publicador**: Junta de Castilla y León
- **Ficha oficial**: https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-basados-en-acuerdo-marco/
- **Descarga**: 1 URL(s) (`kind: urls`): https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-basados-en-acuerdo-marco/exports/csv?delimiter=%3B
- **Formato**: CSV, delimitador `;`, codificación `utf-8-sig`

## Licencia
CC BY 4.0 ES — https://creativecommons.org/licenses/by/4.0/deed.es_ES — leída en los metadatos oficiales del dataset en el portal Opendatasoft de la Junta (API catalog/datasets/contratos-basados-en-acuerdo-marco: license='CC BY 4.0 ES', license_url='https://creativecommons.org/licenses/by/4.0/deed.es_ES')

Clase: **CC-BY-4.0** | `publication_candidate`: **AUTORIZADO**
Atribución: Junta de Castilla y León — Portal de Datos Abiertos (analisis.datosabiertos.jcyl.es). Contratos basados en acuerdo marco. CC BY 4.0.

## Cobertura
Export CSV completo (2.308 filas; 2018-12-27 a 2026-10-29). Periodo 'all'.

## Semántica de importes
- `amount_semantics`: **con_iva** | `budget_semantics`: **con_iva**
- Notas del YAML: Export CSV completo de Opendatasoft (un único fichero, periodo 'all'). Sin CPV, lugar ni NIF del órgano. NIF de autónomos NO enmascarado en origen (el stage lo seudonimiza). Importes IVA incluido; el presupuesto de licitación también es IVA incluido y no se mapea (no hay campo estándar budget con IVA). no_de_invitaciones_cursadas = invitaciones, no ofertas: no se mapea.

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
| `award_date` | fecha_de_adjudicacion |
| `supplier_name` | identidad_del_adjudicatario |
| `supplier_tax_id` | nif_adjudicatario |

`process_key`: `['file_number', 'body_name']`

## Calidad (DuckDB sobre el staging)
Filas 2.308. Fecha de adjudicación 100 %; importe IVA incl. 100 %; NIF 100 % (cif_valid 2.287, dni_valid 21). process_key [file_number, body_name]: 2.294 distintas (14 repetidas).

## Limitaciones y decisiones
no_de_invitaciones_cursadas = invitaciones, no ofertas: no se mapea a n_tenders. Sin CPV ni lugar.
