# Castilla y León — Contratos menores (Junta de Castilla y León)

- **source_id**: `cl_menores` | **Región**: CL | **Publicador**: Junta de Castilla y León
- **Ficha oficial**: https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-menores/
- **Descarga**: 1 URL(s) (`kind: urls`): https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-menores/exports/csv?delimiter=%3B
- **Formato**: CSV, delimitador `;`, codificación `utf-8-sig`

## Licencia
CC BY 4.0 ES — https://creativecommons.org/licenses/by/4.0/deed.es_ES — leída en los metadatos oficiales del dataset en el portal Opendatasoft de la Junta (API catalog/datasets/contratos-menores: license='CC BY 4.0 ES', license_url='https://creativecommons.org/licenses/by/4.0/deed.es_ES')

Clase: **CC-BY-4.0** | `publication_candidate`: **AUTORIZADO**
Atribución: Junta de Castilla y León — Portal de Datos Abiertos (analisis.datosabiertos.jcyl.es). Contratos menores. CC BY 4.0.

## Cobertura
Export CSV completo (131.256 filas, 47 MB; 2019-01-02 a 2026-11-03). Periodo 'all'.

## Semántica de importes
- `amount_semantics`: **con_iva** | `budget_semantics`: **con_iva**
- Notas del YAML: Export CSV completo de Opendatasoft (un único fichero, periodo 'all'). Sin CPV, lugar ni NIF del órgano. NIF de autónomos NO enmascarado en origen (el stage lo seudonimiza). Importes IVA incluido; el presupuesto de licitación también es IVA incluido y no se mapea (no hay campo estándar budget con IVA). Fecha = aprobación del gasto (usada como fecha de adjudicación); no_peticion_de_ofertas es nº de ofertas solicitadas, no recibidas: no se mapea. Fichero grande (~47 MB).

## Mapeo (campo estándar -> columna de origen)
| Estándar | Origen |
|---|---|
| `file_number` | codigo_expediente |
| `title` | titulo |
| `body_name` | organo |
| `contract_type` | tipo_de_contrato |
| `procedure` | procedimiento_de_adjudicacion |
| `url` | enlace_de_publicacion |
| `award_amount_tax_incl` | presupuesto_de_adjudicacion_iva_incluido |
| `award_date` | fecha_aprobacion_de_gasto |
| `supplier_name` | identidad_del_adjudicatario |
| `supplier_tax_id` | nif_adjudicatario |
| `is_minor` | const True |

`process_key`: `['file_number', 'body_name']`

## Calidad (DuckDB sobre el staging)
Filas 131.256 (por año de aprobación del gasto: 2019 12.807, 2020 13.289, 2021 17.436, 2022 18.307, 2023 19.075, 2024 19.789, 2025 17.072, 2026 13.480, 1 sin fecha). Fecha (aprobación del gasto -> award_date) 99,999 %. Importe adjudicación IVA incl. 100 %. NIF 99,95 %: cif_valid 102.255, dni_valid 27.914, nie_valid 279, foreign_or_other 734, cif_bad_check 3. process_key [file_number, body_name]: 131.197 distintas en 131.256 (59 repetidas). Muestra contrastada (B2026/005408, 17.103,83 EUR, 2026-10-30).

## Limitaciones y decisiones
~21 % de los adjudicatarios son personas físicas (NIF seudonimizado). La fecha es la de aprobación del gasto, no una fecha de adjudicación formal. Un registro con procedimiento anómalo ('Subproyecto 1. PRTR...').
