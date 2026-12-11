# Diccionario de datos — actualización de la fase 2

Complementa `docs/data-dictionary.md` (fase 1) con lo que ha cambiado o se ha descubierto en la auditoría, y con la correspondencia
hacia el esquema propuesto (`07-esquema-postgresql.sql`).

## 1. Cambios en los datos derivados (v1 → v3)

| Elemento | v1 | v3 | Motivo |
|---|---|---|---|
| Ubicación | `data/staging`, `data/processed` | `data/derived/v3/{staging,processed}` | Versionado (ADR nuevo, `07-plan…`) |
| Texto libre (títulos, nombres, ficheros, lotes, descripciones, `summary`) | tal cual | DNI/NIE con letra válida → `[DNI/NIE]` | PRV-01 |
| Códigos (`folder_id`, `contract_id`, `id`, `internal-identifier-proc`…) | tal cual | se enmascaran solo si el valor **completo** es un DNI/NIE | Evitar romper cruces (PRV-02) |
| `ids` de partes (comprador y adjudicatarios) | NIF de persona física solo en winners | Cualquier parte: persona física → `{"id": null, "kind", "pseudonym"}` | 2 órganos tenían NIF de persona física |
| `ted_notices.winner_ids` | incluía DNI/NIE | solo identificadores no personales (saneados) | PRV-01 |
| `ted_notices.winner_id_pseudonyms` | — | nuevo: seudónimos HMAC de adjudicatarios persona física | — |
| `processes.ted_uuid` | — (añadido al final de la fase 1) | `cbc:UUID[@schemeName="TED"]` en minúsculas | TED |
| `index.buyer_nif` (staging) | podía contener NIF de persona física | nulo si es persona física | PRV-01 |
| Versiones de parser | codice-0.3.0 / junta-menores-0.3.0 | codice-0.4.1 / junta-menores-0.4.1 | — |

## 2. Significado corregido de campos existentes

| Campo | Lo que se decía | Lo que significa realmente | Evidencia |
|---|---|---|---|
| `awards` (tabla) | adjudicaciones | **resultados de licitación**, incluidos desierto (3), desistimiento (4), renuncia (5) y los literales de la Junta ("Anulado", "Borrador"…) | CNT-05 |
| `contracts` (tabla) | contratos | resultados con nº de contrato **o** fecha de formalización. En Junta menores solo fecha | CNT-04 |
| `awards.awarded_tax_exclusive` | importe adjudicado | importe del resultado; **puede ser el total del acuerdo repetido en cada lote** | SEM-06 |
| `processes.first_publication_date` | primera publicación | mínima fecha de anuncio **en la versión vigente**. En agregación y en la Junta suele ser una republicación posterior al fin de plazo | TMP-05 |
| `processes.ted_uuid` | id. de procedimiento TED | en placsp_licitaciones = `procedure-identifier`. En agregación, mayoritariamente = `notice-identifier` | TED-01 |
| `organizations.org_key` con base DIR3 | órgano de contratación | **entidad** (Ayuntamiento, Diputación…). Agrupa varios órganos (Alcaldía, Pleno, JGL) | ENT-02 |
| `suppliers` con base `nif` | proveedor | CIF con dígito de control válido. **Puede agrupar empresas distintas** si el NIF se tecleó mal en origen | ENT-01 |

## 3. Correspondencia con el esquema propuesto

| Actual (Parquet) | Propuesto (PostgreSQL local) |
|---|---|
| processes | `procurement_process` (+ `amounts_additive`, `first_notice_date`, `body_key`) |
| awards | `tender_result` (+ `result_kind`, `amount_scope`, `is_exact_duplicate`) |
| award_suppliers | `result_supplier` (persona jurídica → `supplier_key`; persona física → `person_key` en `lp_restricted`) |
| contracts | vista `contract` |
| organizations | `public_entity` + `contracting_body` |
| suppliers | `supplier` + `supplier_name` + `lp_restricted.natural_person_supplier` |
| entity_identifiers | `entity_identifier` |
| — | `entity_link_candidate` (candidatos ENT-03, revisión humana) |
| contract_events (modification) | `contract_modification` + `process_event` |
| documents | `document_ref` (+ `downloaded`) |
| entry_versions | `record_version` |
| ted_notices | `ted_notice` + `ted_link` (método y confianza) |
| codelists.parquet | `codelist` |
| downloads.jsonl / runs | `lp_meta.raw_file` / `lp_meta.ingestion_run` / `lp_meta.release` |
