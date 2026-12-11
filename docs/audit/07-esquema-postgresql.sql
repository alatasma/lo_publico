-- LO PÚBLICO — Esquema definitivo propuesto (PostgreSQL 16+, instancia LOCAL; no hay escritura en BD remotas)
-- Fecha: 2026-12-08. Estado: PROPUESTA (no ejecutada). Deriva de los hallazgos de la auditoría de fase 2:
--   * dos niveles de organismo: entidad pública (DIR3/NIF) ⟶ órgano de contratación (ID_PLATAFORMA / nombre en fuente)   [ENT-02]
--   * 'award' = resultado de licitación; se distingue resultado efectivo (con adjudicatario) de desierto/desistido      [CNT-05, CNT-06]
--   * importes con semántica explícita (no sumables cuando se repiten por lote)                                        [SEM-06, SEM-07]
--   * enlaces TED con método y confianza; el UUID de PLACSP no significa lo mismo en todos los feeds                    [TED-01..08]
--   * datos personales separados en un esquema restringido                                                             [PRV-01]
--   * todo registro conserva su procedencia exacta (fichero RAW + miembro + posición + sha256)                          [INT-07]
-- Convenciones: una base de datos por instancia local; un esquema por release de datos (lp_r2026_12_v2, ...);
-- vistas estables en el esquema `lp` apuntando a la release vigente (ver 07-plan-migracion-y-versionado.md).

CREATE SCHEMA IF NOT EXISTS lp_meta;         -- catálogo de fuentes, ficheros RAW, ejecuciones, releases
CREATE SCHEMA IF NOT EXISTS lp_r2026_12_v2;  -- datos de la release (inmutable una vez publicada internamente)
CREATE SCHEMA IF NOT EXISTS lp_restricted;   -- datos personales/seudónimos: acceso solo rol lp_privacy
SET search_path = lp_r2026_12_v2, lp_meta;

-- ------------------------------------------------------------------ metadatos y procedencia
CREATE TABLE lp_meta.source (
  source_id        text PRIMARY KEY,                 -- placsp_licitaciones, junta_menores, ted_es61, ...
  name             text NOT NULL,
  publisher        text NOT NULL,
  landing_url      text NOT NULL,
  license_regime   text NOT NULL,                    -- 'CC-BY-4.0' | 'RD1495/2011 condiciones generales' | 'sin licencia' ...
  reuse_status     text NOT NULL CHECK (reuse_status IN ('permitida','condicionada','pendiente_autorizacion','no_permitida')),
  coverage_note    text
);
CREATE TABLE lp_meta.ingestion_run (
  run_id           text PRIMARY KEY, started_at timestamptz NOT NULL, finished_at timestamptz,
  connector        text NOT NULL, code_version text, argv jsonb, status_counts jsonb
);
CREATE TABLE lp_meta.raw_file (
  raw_sha256       char(64) PRIMARY KEY,
  source_id        text NOT NULL REFERENCES lp_meta.source,
  period           text, local_path text NOT NULL, download_url text NOT NULL,
  etag text, last_modified text, size_bytes bigint NOT NULL, record_count integer,
  validation_status text NOT NULL, run_id text NOT NULL REFERENCES lp_meta.ingestion_run, downloaded_at timestamptz NOT NULL
);
CREATE TABLE lp_meta.release (
  release_id       text PRIMARY KEY,                 -- r2026-12-v2
  derived_version  text NOT NULL,                    -- v2
  created_at       timestamptz NOT NULL,
  code_commit      text,                             -- git commit del conector
  parser_versions  jsonb NOT NULL,                   -- {"codice":"codice-0.4.0","junta_menores":"junta-menores-0.4.0"}
  raw_manifest_sha256 char(64) NOT NULL,             -- hash del inventario RAW usado
  audit_results    jsonb,                            -- resumen audit/out/<v>/results.json
  status           text NOT NULL CHECK (status IN ('candidata','vigente','retirada'))
);

-- ------------------------------------------------------------------ catálogos
CREATE TABLE codelist (list text, version text, code text, label text, PRIMARY KEY (list, code));

-- ------------------------------------------------------------------ organismos: entidad ⟶ órgano de contratación
CREATE TABLE public_entity (                        -- Ayuntamiento, Consejería, empresa pública... (nivel DIR3/NIF)
  entity_key       text PRIMARY KEY,                 -- ent:dir3:L01181165 | ent:nif:P1800000J | ent:name:<src>:<hash>
  key_basis        text NOT NULL CHECK (key_basis IN ('dir3','nif','name_in_source')),
  name             text NOT NULL,
  ine_municipality char(5),                          -- CPRO+CMUN cuando aplica
  nuts3            text
);
CREATE TABLE contracting_body (                     -- Alcaldía / Pleno / Junta de Gobierno / Mesa ... (nivel órgano)
  body_key         text PRIMARY KEY,                 -- body:placsp:<ID_PLATAFORMA> | body:name:<src>:<hash>
  entity_key       text REFERENCES public_entity,    -- NULL si no resoluble con confianza suficiente
  name             text NOT NULL,
  body_type_code   text, postal_zone text, parents text[]
);
CREATE TABLE entity_identifier (
  owner_key        text NOT NULL,                    -- entity_key | body_key | supplier_key
  scheme           text NOT NULL,                    -- DIR3 | NIF | ID_PLATAFORMA | TED_BUYER_ID
  value            text NOT NULL,
  validity         text NOT NULL,                    -- cif_valid | cif_bad_check | foreign_or_other ...
  sources          text[] NOT NULL,
  PRIMARY KEY (owner_key, scheme, value)
);
CREATE TABLE entity_link_candidate (                -- propuestas de vínculo; NUNCA se fusiona automáticamente
  candidate_id     bigserial PRIMARY KEY,
  left_key text NOT NULL, right_key text NOT NULL,
  rule             text NOT NULL,                    -- 'mismo_nombre_normalizado→dir3', 'mismo_cif', ...
  confidence       text NOT NULL CHECK (confidence IN ('alta','media','baja')),
  evidence         jsonb NOT NULL,
  review_status    text NOT NULL DEFAULT 'pendiente' CHECK (review_status IN ('pendiente','aceptado','rechazado')),
  reviewed_by text, reviewed_at timestamptz
);

-- ------------------------------------------------------------------ proveedores
CREATE TABLE supplier (                             -- SOLO personas jurídicas / identificadores no personales
  supplier_key     text PRIMARY KEY,                 -- sup:nif:<CIF> | sup:name:<src>:<hash>
  key_basis        text NOT NULL CHECK (key_basis IN ('nif','name_in_source_unresolved')),
  nif              text, nif_validity text,
  name_preferred   text,                             -- denominación más frecuente (no fusiona variantes)
  name_class       text                              -- equivalentes | variantes_ortograficas | candidato_* (ENT-01)
);
CREATE TABLE supplier_name (supplier_key text REFERENCES supplier, name_raw text, n integer, first_date date, last_date date,
                            PRIMARY KEY (supplier_key, name_raw));
CREATE TABLE lp_restricted.natural_person_supplier (  -- personas físicas: clave seudónima HMAC; nombres solo aquí
  person_key       text PRIMARY KEY,                 -- sup:person:<hmac>
  names            text[] NOT NULL,
  nif_kind         text NOT NULL
);

-- ------------------------------------------------------------------ registros y versiones (linaje)
CREATE TABLE record_version (                        -- cada aparición de cada entrada en cada fichero RAW
  source_id text NOT NULL, entry_id text NOT NULL, updated text,
  raw_sha256 char(64) NOT NULL REFERENCES lp_meta.raw_file, member text NOT NULL, position integer NOT NULL,
  is_latest boolean NOT NULL, is_repeat_of_same_version boolean NOT NULL,
  PRIMARY KEY (raw_sha256, member, position)
);
CREATE INDEX ON record_version (source_id, entry_id);

-- ------------------------------------------------------------------ procesos, lotes, resultados, contratos
CREATE TABLE procurement_process (
  process_id       text PRIMARY KEY,                 -- <source_id>:<sha256(entry_id)[:16]>
  source_id        text NOT NULL REFERENCES lp_meta.source,
  entry_id         text NOT NULL,
  folder_id        text,                             -- nº expediente (no único entre órganos)
  ted_uuid         text,                             -- cbc:UUID schemeName=TED (semántica distinta por feed, ver ted_link)
  status_code text, root_kind text, title text,
  body_key         text REFERENCES contracting_body,
  contract_type_code text, contract_subtype_code text, procedure_code text, urgency_code text, over_threshold boolean,
  budget_tax_exclusive numeric(18,2), budget_total numeric(18,2), estimated_value numeric(18,2), currency char(3),
  cpv_main text, cpv_all text[], execution_nuts text,
  tender_deadline_date date,
  first_notice_date date,                            -- MIN de fechas de anuncio DOC_CN/DOC_PIN en TODAS las versiones (corrige TMP-05)
  amounts_additive boolean NOT NULL,                 -- false si el mismo importe se repite en todos los resultados (SEM-06)
  n_versions integer NOT NULL, first_seen_updated text, last_updated text, is_deleted boolean NOT NULL,
  scope_class text NOT NULL CHECK (scope_class IN ('andalusian_buyer','junta_platform','execution_only')),
  and_hierarchy boolean NOT NULL, and_buyer_postal boolean NOT NULL, and_execution_nuts boolean NOT NULL, and_source_platform boolean NOT NULL,
  prov_raw_sha256 char(64) NOT NULL REFERENCES lp_meta.raw_file, prov_member text NOT NULL, prov_position integer NOT NULL,
  UNIQUE (source_id, entry_id)
);
CREATE INDEX ON procurement_process (body_key); CREATE INDEX ON procurement_process (ted_uuid);
CREATE INDEX ON procurement_process (upper(folder_id));
CREATE TABLE lot (process_id text REFERENCES procurement_process, lot_id text, name text,
                  budget_tax_exclusive numeric(18,2), currency char(3), cpv_all text[], execution_nuts text,
                  PRIMARY KEY (process_id, lot_id));
CREATE TABLE tender_result (                         -- antes 'awards': TODOS los resultados
  result_id        text PRIMARY KEY,
  process_id       text NOT NULL REFERENCES procurement_process,
  lot_id           text,
  result_code      text,
  result_kind      text NOT NULL CHECK (result_kind IN ('adjudicado','formalizado','desierto','desistimiento','renuncia','otro','desconocido')),
  award_date       date, contract_issue_date date, contract_number text,
  awarded_tax_exclusive numeric(18,2), awarded_payable numeric(18,2), currency char(3),
  amount_scope     text NOT NULL CHECK (amount_scope IN ('resultado','total_repetido','desconocido')),
  received_tender_quantity integer, sme_awarded boolean,
  is_exact_duplicate boolean NOT NULL DEFAULT false   -- TenderResult repetido en origen (DUP-04); se conserva y se marca
);
CREATE INDEX ON tender_result (process_id);
CREATE TABLE result_supplier (result_id text REFERENCES tender_result, position smallint,
                              supplier_key text REFERENCES supplier,           -- persona jurídica
                              person_key text,                                  -- FK lógica a lp_restricted (sin FK física entre esquemas con distintos permisos)
                              key_basis text NOT NULL, nuts_code text,
                              PRIMARY KEY (result_id, position),
                              CHECK (supplier_key IS NOT NULL OR person_key IS NOT NULL OR key_basis = 'none'));
CREATE VIEW contract AS                               -- 'contrato' = resultado con evidencia de formalización
  SELECT result_id, process_id, contract_number, contract_issue_date FROM tender_result
  WHERE contract_issue_date IS NOT NULL OR contract_number IS NOT NULL;
CREATE TABLE contract_modification (process_id text REFERENCES procurement_process, modification_id text, contract_number text,
                                    modification_amount numeric(18,2), final_amount numeric(18,2), note text,
                                    PRIMARY KEY (process_id, modification_id));
CREATE TABLE process_event (process_id text REFERENCES procurement_process, event_type text NOT NULL, event_date date,
                            detail text, ref text);
CREATE INDEX ON process_event (process_id, event_type);
CREATE TABLE document_ref (process_id text REFERENCES procurement_process, kind text, doc_id text, uri text,
                           doc_hash text, file_name text, type_code text, downloaded boolean NOT NULL DEFAULT false);

-- ------------------------------------------------------------------ TED
CREATE TABLE ted_notice (publication_number text PRIMARY KEY, publication_date date, notice_type text, form_type text,
                         notice_id text, procedure_ids text[], internal_ids text[], buyer_ids text[], buyer_name text,
                         place_of_performance text[], cpv text[], total_value numeric(18,2), total_value_cur char(3),
                         winner_ids text[], prov_raw_sha256 char(64) NOT NULL, prov_position integer NOT NULL);
CREATE TABLE ted_link (                               -- enlace proceso ⟷ anuncio; nunca une registros
  process_id text REFERENCES procurement_process, publication_number text REFERENCES ted_notice,
  method     text NOT NULL CHECK (method IN ('uuid=procedure_id','uuid=notice_id','organo+expediente','nombre+expediente')),
  confidence text NOT NULL CHECK (confidence IN ('alta','media','baja')),
  corroboration jsonb,                                 -- {folder_ok, organo_ok, title_jaccard}
  PRIMARY KEY (process_id, publication_number, method)
);

-- ------------------------------------------------------------------ permisos (instancia local)
-- CREATE ROLE lp_reader NOLOGIN; GRANT USAGE ON SCHEMA lp_r2026_12_v2, lp_meta TO lp_reader; GRANT SELECT ON ALL TABLES ...;
-- CREATE ROLE lp_privacy NOLOGIN; GRANT USAGE ON SCHEMA lp_restricted TO lp_privacy;  -- nadie más
-- REVOKE ALL ON SCHEMA lp_restricted FROM PUBLIC;
