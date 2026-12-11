# Aragón — Registro de Contratos desde 2023: contratos menores (Gobierno de Aragón)

- **source_id**: `ar_registro_menores` | **Región**: AR | **Publicador**: Dirección General de Contratación, Patrimonio y Organización (Gobierno de Aragón)
- **Ficha oficial**: https://opendata.aragon.es/datos/catalogo/dataset/registro-de-contratos-de-la-comunidad-autonoma-de-aragon-desde-2023
- **Descarga**: 1 URL(s) (`kind: urls`): https://opendata.aragon.es/GA_OD_Core/download?resource_id=3133&formato=csv
- **Formato**: CSV, delimitador `,`, codificación `utf-8`

## Licencia
Creative Commons Attribution 4.0 (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/ — leída en la ficha oficial del dataset en opendata.aragon.es (campo Licencia: 'Creative Commons Attribution 4.0'; pie del portal: 'Todo el contenido bajo licencia CC BY 4.0') y en package_show (license_id CC-BY-4.0)

Clase: **CC-BY-4.0** | `publication_candidate`: **AUTORIZADO**
Atribución: Gobierno de Aragón — Aragón Open Data. Registro de Contratos de la Comunidad Autónoma de Aragón desde 2023. CC BY 4.0.

## Cobertura
Un CSV acumulado (resource_id 3133): 15.700 filas, adjudicaciones 2022 (11) y 2023-2026.

## Semántica de importes
- `amount_semantics`: **ambos** | `budget_semantics`: **sin_iva**
- Notas del YAML: Un único CSV acumulado (resource_id 3133, sin particionar por año). Columnas IVA explícitas en cabecera (SIN_IVA / CON_IVA). NIF de personas físicas viene enmascarado (***4119**). Todas las filas son contratos menores.

## Mapeo (campo estándar -> columna de origen)
| Estándar | Origen |
|---|---|
| `file_number` | numero_de_expediente |
| `title` | objeto_del_contrato |
| `body_name` | ['organo_contratacion', 'organo_de_contratacion'] |
| `body_tax_id` | ['nif_organo_contratacion', 'nif_organo_de_contratacion'] |
| `contract_type` | tipo_de_contrato |
| `procedure` | ['procedim_adjudicacion', 'procedim_de_adjudicacion'] |
| `status` | estado_del_expediente |
| `cpv` | cpv |
| `estimated_value` | VALOR_ESTIMADO_(SIN_IVA) |
| `budget_tax_exclusive` | PRESUP_BASE_LICIT_(SIN_IVA) |
| `award_amount_tax_excl` | IMPORTE_ADJUDIC_(SIN_IVA) |
| `award_amount_tax_incl` | IMPORTE_ADJUDIC_(CON_IVA) |
| `award_date` | fecha_de_adjudicacion |
| `formalization_date` | fecha_de_formalizacion |
| `publication_date` | fecha_de_licitacion |
| `n_tenders` | ['num_ofertas_recibidas', 'numero_de_ofertas_recibidas'] |
| `supplier_name` | razon_social_adjudicatario |
| `supplier_tax_id` | nif_adjudicatario |
| `is_minor` | const True |

`process_key`: `['file_number', 'body_name']`

## Calidad (DuckDB sobre el staging)
Filas 15.700. Fechas: adjudicación 99,9 %, formalización 11,1 % (la fuente casi no la informa para menores), licitación 0,9 %. Importes: sin IVA 99,9 %, con IVA 99,7 %; presupuesto sin IVA 97,6 %. NIF: cif_valid 13.934, masked_by_source 1.490, foreign_or_other 205, masked_legal_entity 48, cif_bad_check 17. process_key [file_number, body_name]: 15.663 distintas en 15.700 (resto: varios adjudicatarios). Suma adjudicación sin IVA 163 M EUR / con IVA 194 M EUR. Muestra revisada contra el CSV (IACS-2026-MN-00027: 32.580 / 32.580, 01/04/2026).

## Limitaciones y decisiones
Cabeceras distintas del fichero de mayores (organo_de_contratacion, procedim_de_adjudicacion...): se resuelven con nombres alternativos. 'sin IVA = con IVA' en algunos proveedores extranjeros/exentos.
