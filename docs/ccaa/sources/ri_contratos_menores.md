# La Rioja — Contratos menores 2018-2026 (Gobierno de La Rioja)

- **source_id**: `ri_contratos_menores` | **Región**: RI | **Publicador**: Gobierno de La Rioja
- **Ficha oficial**: https://datos.gob.es/catalogo/a17002943-contratos-menores-2026-comunidad-autonoma-de-la-rioja
- **Descarga**: 9 URL(s) (`kind: urls`), una por año (periodo = año); ver YAML
- **Formato**: CSV, delimitador `;`, codificación `cp1252`

## Licencia
Creative Commons Attribution 4.0 (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/ — leída en la ficha oficial del dataset en datos.gob.es (catálogo nacional que recoge los metadatos DCAT publicados por el Gobierno de La Rioja, publicador a17002943): campo Licencia = https://creativecommons.org/licenses/by/4.0/. La página de licencia/soporte del propio portal larioja.org no es accesible (403 Cloudflare) y el portal ias1.larioja.org/opendata es una SPA sin texto de licencia legible por HTTP

Clase: **CC-BY-4.0** | `publication_candidate`: **AUTORIZADO**
Atribución: Gobierno de La Rioja — Dato Abierto (ias1.larioja.org/opendata). Contratos menores. CC BY 4.0.

## Cobertura
Nueve CSV anuales 2018-2026 (357.775 filas, sin solapamiento entre ficheros): 2018 39.866, 2019 37.069, 2020 32.612, 2021 34.880, 2022 37.495, 2023 42.158, 2024 50.383, 2025 50.615, 2026 32.697 (parcial a fecha de descarga).

## Semántica de importes
- `amount_semantics`: **desconocido** | `budget_semantics`: **desconocido**
- Notas del YAML: Un dataset (CSV) por año natural, particiones sin solapamiento. Licencia verificada vía datos.gob.es (ver licence). IMPORTE_EJERCICIO es el importe imputado al ejercicio (puede ser negativo: ajustes); no consta IVA ni si es importe de adjudicación -> desconocido. Sin NIF enmascarado fiable ni órgano con NIF. Nombres de personas físicas presentes (stage seudonimiza el NIF).

## Mapeo (campo estándar -> columna de origen)
| Estándar | Origen |
|---|---|
| `file_number` | COD_CONTRATO |
| `title` | CONCEPTO |
| `body_name` | DEPARTAMENTO |
| `contract_type` | TIPO_EXPEDIENTE |
| `is_minor` | const True |
| `award_date` | FECHA |
| `award_amount_tax_incl` | IMPORTE_EJERCICIO |
| `supplier_name` | TERC_NOMBRE |
| `supplier_tax_id` | TERC_CIF |

`process_key`: `['file_number', 'body_name']`

## Calidad (DuckDB sobre el staging)
Fechas 100 %; importe IMPORTE_EJERCICIO 100 % (mapeado a award_amount_tax_incl pero semántica desconocida: no se publica); NIF 100 % (cif_valid 328.827, masked_by_source 28.683, masked_legal_entity 264, foreign_or_other 1). process_key [file_number, body_name]: 357.520 distintas en 357.775 (255 repetidas). Muestra contrastada (2022: 2019.GG.19.1201469.0000001, GRUPO HIBERUS OSABA, 2020/03/30).

## Limitaciones y decisiones
IMPORTE_EJERCICIO es el importe imputado al ejercicio, con negativos (ajustes/anulaciones): no es el importe de adjudicación, no se publicará. El fichero de un año contiene algunas filas de fechas anteriores. Sin CPV, lugar ni lote. ~8 % de NIF enmascarado por la fuente. Nombres de personas físicas presentes. Licencia verificada vía datos.gob.es.
