# pv_contratos_api — País Vasco, API de Contrataciones (recurso `contracts`), contratos NO menores 2023-2025

- **Fuente**: `https://api.euskadi.eus/procurements/contracts` (Open Data Euskadi / KontratazioA, Gobierno Vasco). Descriptor OpenAPI: `https://opendata.euskadi.eus/contenidos/recurso_tecnico/data_apirest/es_def/adjuntos/procurements.json`.
  **Solo el recurso `contracts`; nunca `companies`** (expone NIF/DNI completos).
- **Parámetros reales de la API** (del OpenAPI, no los `_page/_pageSize` de las notas de descubrimiento, que se ignoran): `currentPage`, `itemsOfPage` (**máx. 50**; con `_pageSize` siempre devuelve 10), `award-date.gt/.lt`,
  `minor-contract=true|false`, `orderBy=awardDate`, `orderType=ASC|DESC`. Una página fuera de rango devuelve HTTP 400 ("out of range for page N").
- **Alcance (> 300 peticiones)**: el recurso tiene 739.073 contratos (~95.000/año: ~85.000 menores y ~9.400 no menores) = ~1.900 peticiones/año. Se limita a contratos **no menores** con `award-date` 2023-01-01..2025-12-31:
  27.693 filas, 554 páginas de 50 (62 MB), pausa 1 s. Los contratos menores (el grueso, ~1.700 peticiones/año; no pasan al feed agregado de PLACSP) quedan fuera. Descarga hecha el 2026-12-08, sin errores.
- **Licencia**: la API no declara licencia (el descriptor OpenAPI no tiene `license`). Aviso legal de Open Data Euskadi (https://www.euskadi.eus/gobierno-vasco/-/informacion-legal-opendata/):
  "estará sujeta a la licencia Creative Commons que aparece en su página principal. Según el tipo de datos facilitados para su descarga, la persona usuaria se acogerá en cada caso a la licencia claramente establecida para cada conjunto de datos.
  Esta licencia podrá ser de dos tipos: Licencia de reconocimiento de autoría (establecida en una licencia Creative Commons Reconocimiento 4.0) o licencia libre y gratuita de reutilización de la información pública."
  Condiciones: no alterar el contenido, no desnaturalizar el sentido, citar la fuente. No se encontró una página oficial que fije CC BY 4.0 para esta API (el dato de datos.gob.es no se pudo verificar). **=> PENDIENTE.**
- **Semántica**: `awardAmount` (con IVA) y `awardAmountWithoutVAT` (sin IVA) según el OpenAPI => `amount_semantics: ambos`. No hay presupuesto/valor estimado => `budget_semantics: desconocido`.
  El OpenAPI describe `awardDate` como "Date of formalization of the contract" (probable error de la doc.); también hay `companySignatureDate` y `administrationSignatureDate`. Se mapea award_date=`awardDate`, formalization_date=`companySignatureDate`.

## Estructura y mapeo
Respuesta `{totalItems, totalPages, currentPage, itemsOfPage, items:[...]}`; `parse.json.records_path: items`; los objetos anidados se aplanan (`contractType.name`).
record_id y file_number = `id` (código del expediente + sufijo `_0000N` de lote/adjudicatario) · title `object` · contract_type `contractType.name` · procedure `contractProcedureType.name` · status `contractProcedureStatus.name`
(Formalizado / En ejecución, Modificación contrato, ...) · cpv `CPV` · url `mainEntityOfPage` · is_minor `minorContract` · award_amount_tax_excl/incl · supplier_tax_id `CIF` · supplier_name `socialReason`.
**No mapeados** por no existir en el recurso: nombre del órgano y nº de expediente "limpio" (solo enlaces `_links.contractingAuthority/contractingNotice` con id numérico; haría falta un join con `contracting-authorities`).
`process_key: [file_number]` (= `id` completo, único por fila; las filas de un mismo expediente con varios lotes/adjudicatarios no se agrupan porque el framework no puede quitar el sufijo `_0000N`).

## Calidad (27.693 filas)
- award_date 100 % (2023: 8.669 · 2024: 9.679 · 2025: 9.344 · 2026: 1 por el límite `lt` inclusivo); formalization_date 97,9 %; importes sin IVA 98,1 %, con IVA 98,3 %; cpv 100 %; url 99,7 %; is_minor 0 % (filtrado). 0 fechas fuera de rango.
  (Sin el filtro de fecha, el primer registro de la API tiene `awardDate` 2926-09-24 y otros 2031: la fuente tiene años erróneos; el filtro los excluye.)
- Importes: mín. 0; máx. 2.357.531.666 € (revisar); 304 filas con importe con IVA < sin IVA; 193 con formalización anterior a la adjudicación (datos de origen).
- `nif_kinds`: cif_valid 26.110 · foreign_or_other 1.508 · cif_bad_check 54 · dni_valid 16 · nie_valid 5. 0 filas sin adjudicatario.
- Unicidad: `id` único (27.693 = 27.693). 20.547 expedientes distintos tras quitar el sufijo `_0000N`; 2.257 de ellos con varias filas (lotes/adjudicatarios).
- Revisión manual: registro 7 de la página 7 (`2022$02152277_00004`, 2023-01-20, 76.342,5 € sin IVA / 83.976,75 con IVA, CPV 15100000-9) coincide con el JSON RAW.

## Problemas conocidos
- **Privacidad**: la fuente enmascara el NIF de autónomos (`XXXXX112F`), pero `stage` lo clasifica como `foreign_or_other` y lo deja en `nif_list_public`, y `socialReason` publica el nombre completo ("LUIS MANUEL QUERO MILLÁN .").
  Ver informe: el framework no trata `X`-enmascarado como `masked_by_source` ni pseudonimiza ese nombre. No publicar hasta resolverlo.
- Faltan órgano contratante y expediente; no hay presupuesto de licitación. Solo no menores 2023-2025.
- El estado `Modificación contrato` aparece como filas propias (p. ej. 3.676 filas "Abierto"+"Modificación contrato"): no son adjudicaciones nuevas.
