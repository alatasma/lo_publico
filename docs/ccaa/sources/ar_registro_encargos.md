# Aragón — Registro de Contratos desde 2023: encargos a medios propios (Gobierno de Aragón)

- **source_id**: `ar_registro_encargos` | **Región**: AR | **Publicador**: Dirección General de Contratación, Patrimonio y Organización (Gobierno de Aragón)
- **Ficha oficial**: https://opendata.aragon.es/datos/catalogo/dataset/registro-de-contratos-de-la-comunidad-autonoma-de-aragon-desde-2023
- **Descarga**: 1 URL(s) (`kind: urls`): https://opendata.aragon.es/GA_OD_Core/download?resource_id=3134&formato=csv
- **Formato**: CSV, delimitador `,`, codificación `utf-8`

## Licencia
Creative Commons Attribution 4.0 (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/ — leída en la ficha oficial del dataset en opendata.aragon.es (campo Licencia: 'Creative Commons Attribution 4.0'; pie del portal: 'Todo el contenido bajo licencia CC BY 4.0') y en package_show (license_id CC-BY-4.0)

Clase: **CC-BY-4.0** | `publication_candidate`: **AUTORIZADO**
Atribución: Gobierno de Aragón — Aragón Open Data. Registro de Contratos de la Comunidad Autónoma de Aragón desde 2023. CC BY 4.0.

## Cobertura
Un CSV (resource_id 3134): 479 filas, encargos a medios propios 2020-2026 (mayoría 2023-2026).

## Semántica de importes
- `amount_semantics`: **ambos** | `budget_semantics`: **sin_iva**
- Notas del YAML: Un único CSV acumulado (resource_id 3134, sin particionar por año). Columnas IVA explícitas en cabecera (SIN_IVA / CON_IVA). NIF de personas físicas viene enmascarado (***4119**). Encargos a medios propios (sin procedimiento ni nº de ofertas).

## Mapeo (campo estándar -> columna de origen)
| Estándar | Origen |
|---|---|
| `file_number` | numero_de_expediente |
| `title` | objeto_del_contrato |
| `body_name` | ['organo_contratacion', 'organo_de_contratacion'] |
| `body_tax_id` | ['nif_organo_contratacion', 'nif_organo_de_contratacion'] |
| `contract_type` | tipo_de_contrato |
| `status` | estado_del_expediente |
| `cpv` | cpv |
| `estimated_value` | VALOR_ESTIMADO_(SIN_IVA) |
| `budget_tax_exclusive` | PRESUP_BASE_LICIT_(SIN_IVA) |
| `award_amount_tax_excl` | IMPORTE_ADJUDIC_(SIN_IVA) |
| `award_amount_tax_incl` | IMPORTE_ADJUDIC_(CON_IVA) |
| `award_date` | fecha_de_adjudicacion |
| `formalization_date` | fecha_de_formalizacion |
| `publication_date` | fecha_de_licitacion |
| `supplier_name` | razon_social_adjudicatario |
| `supplier_tax_id` | nif_adjudicatario |

`process_key`: `['file_number', 'body_name']`

## Calidad (DuckDB sobre el staging)
Filas 479; fechas adjudicación 100 %, formalización 54,9 %; importes sin/con IVA 100 %; presupuesto 2,1 %. process_key [file_number, body_name] 479 distintas (únicas). NIF: cif_valid 476, masked_by_source 1, foreign_or_other 1, cif_bad_check 1.

## Limitaciones y decisiones
Sin procedimiento ni nº de ofertas (no aplica); el adjudicatario es una entidad del sector público (medio propio).
