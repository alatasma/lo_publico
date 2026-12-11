# Aragón — Registro de Contratos desde 2023: contratos mayores (Gobierno de Aragón)

- **source_id**: `ar_registro_mayores` | **Región**: AR | **Publicador**: Dirección General de Contratación, Patrimonio y Organización (Gobierno de Aragón)
- **Ficha oficial**: https://opendata.aragon.es/datos/catalogo/dataset/registro-de-contratos-de-la-comunidad-autonoma-de-aragon-desde-2023
- **Descarga**: 1 URL(s) (`kind: urls`): https://opendata.aragon.es/GA_OD_Core/download?resource_id=3132&formato=csv
- **Formato**: CSV, delimitador `,`, codificación `utf-8`

## Licencia
Creative Commons Attribution 4.0 (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/ — leída en la ficha oficial del dataset en opendata.aragon.es (campo Licencia: 'Creative Commons Attribution 4.0'; pie del portal: 'Todo el contenido bajo licencia CC BY 4.0') y en package_show (license_id CC-BY-4.0)

Clase: **CC-BY-4.0** | `publication_candidate`: **AUTORIZADO**
Atribución: Gobierno de Aragón — Aragón Open Data. Registro de Contratos de la Comunidad Autónoma de Aragón desde 2023. CC BY 4.0.

## Cobertura
Un CSV acumulado (resource_id 3132) con 10.537 filas; adjudicaciones 2023-2026 (por trimestre) más ~60 filas históricas 2009-2022 mezcladas. Periodo 'all'. Descargado y staged 2026-12-08.

## Semántica de importes
- `amount_semantics`: **ambos** | `budget_semantics`: **sin_iva**
- Notas del YAML: Un único CSV acumulado (resource_id 3132, sin particionar por año). Columnas IVA explícitas en cabecera (SIN_IVA / CON_IVA). NIF de personas físicas viene enmascarado (***4119**). Varias filas por expediente = lotes/adjudicatarios.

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
| `lot_id` | numero_de_lote |

`process_key`: `['file_number', 'body_name']`

## Calidad (DuckDB sobre el staging)
Filas 10.537. Fechas parseadas: adjudicación 99,7 %, formalización 99,5 %, licitación (publication_date) 97,9 %. Importes: sin IVA 99,8 %, con IVA 99,9 %; presupuesto sin IVA 99,8 %. NIF adjudicatario presente 99,9 % (cif_valid 10.229, masked_by_source 188, masked_legal_entity 50, foreign_or_other 33, cif_bad_check 26). process_key [file_number, body_name]: 10.460 claves distintas en 10.537 filas (las repetidas son lotes/varios adjudicatarios, 0 claves nulas). Suma adjudicación sin IVA 2.302 M EUR / con IVA 2.697 M EUR; sin importes negativos. Fila 1 revisada contra el CSV (PEJ-2026-20039, 2.915 / 3.527,15, 14/04/2026: coincide).

## Limitaciones y decisiones
Una fecha de adjudicación con año 0202 (error de la fuente). Hay expedientes anteriores a 2023 en el fichero. Duplicidad con PLACSP posible. Cobertura limitada a la Administración de la CA y su sector público.
