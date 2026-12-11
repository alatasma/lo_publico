# Diccionario de datos — Fase 1

> **Actualización fase 2 (2026-12-08):** varios significados de esta página se han corregido en la auditoría
> (`awards` = resultados, no adjudicaciones; importes no sumables cuando se repiten por lote; `first_publication_date`
> mal derivada; DIR3 = entidad, no órgano). Ver `docs/audit/09-diccionario-cambios.md`. Los datos vigentes están en
> `data/derived/v3/` (minimización corregida).


Campos **observados en ficheros reales** descargados el 2026-12-08. "Ruta" usa nombres locales CODICE
(namespaces `cac`, `cbc`, `cac-place-ext`, `cbc-place-ext`). Los códigos se conservan tal cual; las listas de códigos
oficiales están en los `listURI` de cada elemento. **16 listas se descargan y se parsean** a
`data/processed/codelists.parquet` (203 códigos, `python -m connector_es_andalucia.codelists`). Los significados que siguen
están **verificados contra esas listas**.

> **Aviso:** que dos campos se llamen igual no significa que signifiquen lo mismo. Las diferencias concretas están en la
> sección 5.

## 1. PLACSP / Junta XML (formato CODICE en Atom)

Fuentes: `placsp_licitaciones` (643), `placsp_agregacion` (1044), `placsp_menores` (1143), `placsp_encargos` (1383),
`placsp_cpm` (1403) y `junta_licitaciones` (un XML por entrada, mismo esquema que 1044).

| Ruta origen | Clave staging (`record_json`) | Columna processed | Tipo | Significado / notas |
|---|---|---|---|---|
| `entry/id` | `entry_id` | `processes.entry_id` | URI | Id. de la entrada en la sindicación. Estable entre versiones del mismo expediente. En 1044 y en el XML de la Junta tiene la forma `…/PlataformasAgregadasSinMenores/<n>` (**mismo id en ambos**). |
| `entry/updated` | `updated` | `last_updated`, `entry_versions.updated` | timestamp+tz | Momento de la versión. Hay una entrada nueva por cada cambio de estado. |
| `entry/link/@href` | `link` | `processes.link` | URL | Ficha pública. En la Junta apunta a `juntadeandalucia.es/temas/contratacion-publica/perfiles-licitaciones/detalle/<id>`. |
| `entry/title`, `summary` | `title`, `summary` | `title` | texto | `summary` repite el id, el órgano y el importe **con formato local** (`5.492.242,10 €`); usar los campos estructurados. |
| `at:deleted-entry/@ref,@when` | `deleted_when` | `processes.is_deleted`, evento `deleted_from_feed` | — | Lápida: la entrada se retira del feed. Se conserva el proceso, marcado. |
| `ContractFolderStatus/UUID[@schemeName="TED"]` | `uuid` | `processes.ted_uuid` | UUID | **Identificador de procedimiento en TED** (`procedure-identifier` eForms). Clave exacta de cruce con TED (98 % de coincidencia en 643). Solo en procedimientos publicados en el DOUE desde eForms. |
| `ContractFolderStatus/ContractFolderID` | `folder_id` | `folder_id` | texto | **Nº de expediente del órgano.** No es único global: se repite entre órganos. |
| `…/ContractFolderStatusCode` | `status_code` | `status_code` | código | Lista oficial `SyndicationContractFolderStatusCode-2.04`: PRE Anuncio previo, PUB En plazo, EV Pendiente de adjudicación, ADJ Adjudicada, RES Resuelta, ANUL Anulada. |
| `PreliminaryMarketConsultationStatus/*` | `root_kind`, `folder_id`, `status_code` | idem | — | Solo en `placsp_cpm` (consultas preliminares). |
| `LocatedContractingParty/Party/PartyIdentification/ID[@schemeName]` | `buyer.ids[]` | `entity_identifiers`, `organizations.org_key` | id | Esquemas observados: `DIR3`, `NIF`, `ID_PLATAFORMA`. **En 1044 y en el XML de la Junta no aparece ninguno.** |
| `…/Party/PartyName/Name` | `buyer.name` | `buyer_name_raw` | texto | Nombre del órgano de contratación. |
| `…/Party/PostalAddress/{CityName,PostalZone,Country/IdentificationCode}` | `buyer.address` | `organizations.postal_zone, city` | texto | Ausente en 1044 y en la Junta. |
| `…/ContractingPartyTypeCode`, `ActivityCode` | `buyer.type_code`, `activity_codes` | `organizations.type_code` | código | Tipo de poder adjudicador / actividad. |
| `…/BuyerProfileURIID` | `buyer.profile_uri` | — | URL | Perfil de contratante. |
| `…/ParentLocatedParty` (recursivo) | `buyer.parents[]` | `organizations.parents` | lista | Jerarquía administrativa, p. ej. `San Fernando < Ayuntamientos < Cádiz < Andalucía < ENTIDADES LOCALES`. En 1044 y la Junta: `Junta de Andalucía`. |
| `…/Party/Contact/*` | **no extraído** | — | — | Datos personales de contacto: solo en RAW (ADR-007). |
| `ProcurementProject/Name` | `project.name` | `title` | texto | Objeto del contrato. |
| `ProcurementProject/TypeCode`, `SubTypeCode` | `project.type_code` | `contract_type_code`, `contract_subtype_code` | código | Lista oficial `ContractCode-2.08`: 1 Suministros, 2 Servicios, 3 Obras, 7 Administrativo especial, 8 Privado, 21 Gestión de Servicios Públicos, 22 Concesión de Servicios, 31 Concesión de Obras Públicas, 32 Concesión de Obras, 40 Colaboración público-privada, 50 Patrimonial. |
| `ProcurementProject/BudgetAmount/EstimatedOverallContractAmount` | `project.estimated_overall_amount` | `estimated_value` | decimal + `currencyID` | Valor estimado (incluye prórrogas y modificaciones previstas). |
| `…/BudgetAmount/TaxExclusiveAmount` | `project.budget_tax_exclusive` | `budget_tax_exclusive` | decimal | Presupuesto base de licitación sin IVA. |
| `…/BudgetAmount/TotalAmount` | `project.budget_total` | `budget_total` | decimal | Presupuesto con IVA. No existe en 1044 ni en la Junta. |
| `…/RequiredCommodityClassification/ItemClassificationCode` | `project.cpv[]` | `cpv_main`, `cpv_all` | CPV 2008 | Varios por expediente. `cpv_main` es el primero publicado (no hay marca explícita de principal). |
| `…/RealizedLocation/CountrySubentityCode` | `project.location.nuts_code` | `execution_nuts` | NUTS | Lugar de ejecución (NUTS-2016 / NUTS-2021). |
| `…/PlannedPeriod/{DurationMeasure@unitCode,StartDate,EndDate}` | `project.duration`, `planned_*` | — (staging) | — | Duración en DAY/MON/ANN. |
| `ProcurementProjectLot/ID`, `ProcurementProject/*` | `lots[]` | `lots.*` | — | Lotes con presupuesto, CPV y NUTS propios. |
| `TenderingProcess/ProcedureCode` | `process.procedure_code` | `procedure_code` | código | Lista oficial `SyndicationTenderingProcessCode-2.07`: 1 Abierto, 2 Restringido, 3 Negociado sin publicidad, 4 Negociado con publicidad, 5 Diálogo competitivo, 6 Contrato menor, 7 Derivado de acuerdo marco, 8 Concurso de proyectos, 9 Abierto simplificado, 10 Asociación para la innovación, 11 Derivado de asociación para la innovación, 12 Basado en sistema dinámico de adquisición, 13 Licitación con negociación, 100 Normas internas, 999 Otros. |
| `TenderingProcess/UrgencyCode`, `SubmissionMethodCode`, `ContractingSystemCode`, `OverThresholdIndicator` | `process.*` | `urgency_code` (+staging) | código | Tramitación, presentación electrónica, sistema (acuerdo marco, SDA…), SARA. |
| `TenderingProcess/TenderSubmissionDeadlinePeriod/EndDate` | `process.tender_deadline_date` | `tender_deadline_date` | fecha | Fin de plazo de ofertas. |
| `TenderingTerms/FundingProgramCode` | `process.funding_program_codes` | — | código | `NO-EU`, `EU`, PRTR… |
| `TenderResult/ResultCode` | `results[].result_code` | `awards.result_code` | código | Lista oficial `TenderResultCode-2.09`: 1 Adjudicado provisionalmente, 2 Adjudicado definitivamente, 3 Desierto, 4 Desistimiento, 5 Renuncia, 6/7 Desierto provisional/definitivo, 8 Adjudicado, 9 Formalizado, 10 Licitador mejor valorado, 11 Encargo formalizado. |
| `TenderResult/AwardDate` | `award_date` | `awards.award_date` | fecha | Fecha de adjudicación. **No aparece en 1044 ni en la Junta** (100 % nulo). |
| `TenderResult/ReceivedTenderQuantity`, `SMEsReceivedTenderQuantity` | idem | `received_tender_quantity` | entero | Nº de ofertas recibidas. |
| `TenderResult/LowerTenderAmount`, `HigherTenderAmount` | idem | — (staging) | decimal | Oferta más baja / más alta. |
| `TenderResult/SMEAwardedIndicator` | `sme_awarded` | `awards.sme_awarded` | bool | Adjudicatario PYME. |
| `TenderResult/WinningParty/PartyIdentification/ID` | `winners[].ids[]` | `award_suppliers.*`, `suppliers.*` | NIF | **NIF del adjudicatario.** Calidad medida en el informe de calidad. DNI/NIE → seudónimo. |
| `TenderResult/WinningParty/PartyName/Name` | `winners[].name` | `award_suppliers.name_raw` | texto | Razón social tal cual se tecleó. |
| `TenderResult/WinningParty/PhysicalLocation/*` | `winners[].nuts_code, address` | `award_suppliers.nuts_code` | — | Localización del adjudicatario (a veces solo `ES`). |
| `TenderResult/AwardedTenderedProject/ProcurementProjectLotID` | `lot_id` | `awards.lot_id` | texto | Lote adjudicado. |
| `…/LegalMonetaryTotal/TaxExclusiveAmount`, `PayableAmount` | `awarded_tax_exclusive`, `awarded_payable` | `awards.awarded_tax_exclusive`, `awarded_payable` | decimal | Importe de adjudicación sin / con IVA. |
| `TenderResult/Contract/{ID,IssueDate}` | `contract_id`, `contract_issue_date` | `contracts.*`, `awards.contract_issue_date` | — | **Formalización**: nº de contrato y fecha. |
| `ContractModification/*` | `modifications[]` | `contract_events` (`modification`) | — | Modificaciones: importe de la modificación, importe y plazo finales. |
| `ValidNoticeInfo/NoticeTypeCode` + `AdditionalPublicationStatus/{PublicationMediaName, …/IssueDate}` | `notices[]` | `contract_events` (`notice:<code>`), `first_publication_date` | — | Anuncios publicados (DOC_CN licitación, DOC_CAN_ADJ adjudicación, DOC_FORM formalización, DOC_PIN previo, DOC_ANUL…) y medio (Perfil, DOUE, BOE, BOJA). |
| `LegalDocumentReference`, `TechnicalDocumentReference`, `AdditionalDocumentReference`, `GeneralDocument` | `documents[]` | `documents.*` | URL + hash | Pliegos administrativos y técnicos y otros documentos. Solo se guarda la URL y el hash; **no se descargan los documentos**. |

Señales de ámbito calculadas: `and_hierarchy`, `and_buyer_postal`, `and_execution_nuts`, `and_source_platform` → `scope_class`
(ADR-005).

## 2. Junta de Andalucía — "Contratación menor publicada en la Plataforma de Contratación" (CSV)

Fuente `junta_menores`, 2018–2026. CSV con `|` y latin-1. En staging se guarda cada columna original como `orig_<columna>`.

| Columna | Processed | Tipo observado | Notas |
|---|---|---|---|
| ID_EXPEDIENTE | `processes.entry_id` | entero (texto) | Id. interno de la plataforma de la Junta. |
| ORGANO_CONTRATACION | `buyer_name_raw`, `organizations` (clave por nombre) | texto | **Sin DIR3 ni NIF del órgano.** |
| NUM_EXPEDIENTE | `folder_id` | texto | Nº de expediente del órgano. |
| TITULO, DESCRIPCION | `title` (+staging) | texto | DESCRIPCION truncada a ~255 caracteres en origen. |
| TIPO_CONTRATO | `contract_type_code` | texto | Literal (`Servicios`, `Suministros`, `Obras`…), **no** el código CODICE. |
| PROCEDIMIENTO_ADJUDICACION | `procedure_code` | texto | Siempre `MENOR`. |
| DURACION_CONTRATO, DURACION_MEDIDA | staging | texto | D/M/A. |
| LUGAR_EJECUCION_CODIGO / _DENOMINACION | `execution_nuts` | NUTS | Vacío en 2018. |
| VALOR_ESTIMADO | `estimated_value` | decimal | `.` o `,` como separador decimal según el año. |
| IMPORTE_ADJUDICACION_SIN_IVA / _CON_IVA | `awards.awarded_tax_exclusive` / `awarded_payable` | decimal | |
| FINANCIACION_EUROPEA, FINANCIADO_POR, TASA_COFINANCIACION | staging | texto | |
| NUM_LICITADORES_PRESENTADOS | `awards.received_tender_quantity` | entero | |
| NIF_ADJUDICATARIO | `award_suppliers.nif_public` / seudónimo | NIF | DNI/NIE no se copian en claro (ADR-007). |
| ADJUDICATARIO_DENOMINACION | `award_suppliers.name_raw` | texto | |
| FECHA_ADJUDICACION | `awards.award_date` | fecha | ISO con zona (2018) o `dd/mm/aaaa` (2026). |
| FECHA_FORMALIZACION | `awards.contract_issue_date`, `contracts.issue_date` | fecha | |
| ESTADO | `status_code`, `awards.result_code` | texto | `Resuelta`/`Resuelto`… (varía entre años). |

## 3. TED API v3 (`ted_es61`) → `ted_notices`

| Campo API | Columna | Notas |
|---|---|---|
| publication-number, publication-date, notice-type, form-type, procedure-type | idem | `notice-type` (p. ej. `cn-standard`, `can-standard`, `pin-only`, `corr`). |
| notice-title, buyer-name, buyer-city | `title`, `buyer_name`, `buyer_city` | Multilingüe: se toma `spa` si existe. |
| organisation-identifier-buyer | `buyer_ids` | Normalmente NIF del poder adjudicador; **solo en anuncios eForms (desde nov. 2023)**. |
| buyer-country-sub, place-of-performance | `buyer_nuts`, `place_of_performance` | Base del filtro ES61. |
| classification-cpv, contract-nature | `cpv`, `contract_nature` | |
| internal-identifier-proc, procedure-identifier | `internal_ids`, `procedure_ids` | `procedure_ids` (UUID) = `processes.ted_uuid` (cruce exacto). `internal_ids` = nº de expediente (cruce junto con el id. del órgano). Solo eForms. |
| total-value(+cur) | `total_value`, `total_value_cur` | |
| winner-name, winner-identifier | `winner_names`, `winner_ids` | Solo eForms. |
| (resto de campos pedidos) | staging `fields_json` | Copia íntegra de cada anuncio en STAGING. |

## 4. Tablas processed (resumen de claves)

| Tabla | Clave | Relación |
|---|---|---|
| processes | `process_id` = `<source_id>:<sha256(entry_id)[:16]>` | → organizations.org_key |
| entry_versions | (source_id, entry_id, updated, raw_sha256, member, position) | → processes por (source_id, entry_id) |
| lots | (process_id, lot_id) | |
| awards | `award_id` = `<process_id>:a<n>` | → processes |
| award_suppliers | (award_id, position) | → suppliers.supplier_key |
| contracts | `contract_key` | → awards |
| contract_events | (process_id, event_type, event_date, ref) | |
| documents | (process_id, kind, id) | |
| organizations | `org_key` | |
| suppliers | `supplier_key` | |
| entity_identifiers | (entity_key, scheme, value_normalized) | |
| ted_notices | publication_number | cruce con processes en el perfilado |

## 5. Correspondencias entre fuentes (y trampas)

| Concepto | PLACSP 643/1143/1383 | PLACSP 1044 (agregación) | Junta XML | Junta CSV menores | TED |
|---|---|---|---|---|---|
| Id. de registro | `entry/id` (…/licitacionesPerfilContratante/n) | `entry/id` (…/PlataformasAgregadasSinMenores/n) | **mismo id que 1044** | ID_EXPEDIENTE (otro espacio de ids) | publication-number |
| Nº expediente | ContractFolderID | ContractFolderID | ContractFolderID | NUM_EXPEDIENTE | internal-identifier-proc (eForms) |
| Órgano: identificador | DIR3 + NIF + ID_PLATAFORMA | **ninguno** | **ninguno** | **ninguno** | organisation-identifier-buyer (eForms) |
| Tipo de contrato | código CODICE | código CODICE | código CODICE | **literal** | contract-nature (eForms) |
| Fecha de adjudicación | AwardDate | **no publicada** | **no publicada** | FECHA_ADJUDICACION | — |
| Formalización | Contract/IssueDate | **no publicada** | **no publicada** | FECHA_FORMALIZACION | — |
| Importe adjudicado | LegalMonetaryTotal | LegalMonetaryTotal | LegalMonetaryTotal | IMPORTE_ADJUDICACION_* | tender-value / result-value |
| Adjudicatario | WinningParty NIF+nombre | WinningParty NIF+nombre | idem | NIF + denominación | winner-identifier (eForms) |

- `status_code` RES significa "resuelta" en PLACSP. En la Junta, `ESTADO = Resuelta` en menores es un literal distinto
  aunque se lea igual.
- Un "importe" puede ser presupuesto (`budget_*`), valor estimado o importe adjudicado. Nunca deben sumarse entre sí.
- `first_publication_date` sale de los anuncios incluidos en la versión **más reciente** de la entrada. Si un anuncio
  desaparece en versiones posteriores, la fecha puede ser más tardía que la real.
