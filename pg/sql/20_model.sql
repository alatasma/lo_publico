-- Modelo de la release {S} construido SOLO a partir del espejo {M} (sin datos externos). Ver docs/audit/07-esquema-postgresql.sql
-- y docs/fase3/. Reglas: no se fusionan entidades; los vínculos inciertos se guardan como observaciones/candidatos;
-- los importes llevan semántica explícita y NO se presentan como gasto validado.
CREATE SCHEMA {S};
REVOKE ALL ON SCHEMA {S} FROM PUBLIC;
CREATE SCHEMA IF NOT EXISTS lp_restricted;
REVOKE ALL ON SCHEMA lp_restricted FROM PUBLIC;
SET search_path = {S}, lp_meta;

CREATE TABLE codelist AS SELECT list, version, code, label FROM {M}.codelists;
ALTER TABLE codelist ADD PRIMARY KEY (list, code);

-- ------------------------------------------------------------- última versión de cada entrada (identificadores del comprador)
CREATE TEMP TABLE latest_idx AS
SELECT DISTINCT ON (i.source_id, i.entry_id) i.source_id, i.entry_id, i.buyer_name, i.buyer_nif, i.buyer_dir3, i.buyer_platform_id,
       i.buyer_type_code, i.buyer_postal_zone, i.buyer_city, i.buyer_parents
FROM {M}.idx i WHERE i.kind = 'entry'
ORDER BY i.source_id, i.entry_id, i.updated DESC NULLS LAST, i.raw_sha256, i.member, i.position;
CREATE INDEX ON latest_idx (source_id, entry_id);

-- ------------------------------------------------------------- organismos en dos niveles
-- Entidad pública: nivel DIR3 (o NIF si no hay DIR3) declarado por la fuente. El directorio oficial DIR3 se incorpora en la fase E.
CREATE TABLE public_entity (
  entity_key text PRIMARY KEY, key_basis text NOT NULL CHECK (key_basis IN ('dir3','nif')),
  dir3 text, nif text, name_in_sources text[] NOT NULL, n_processes bigint NOT NULL DEFAULT 0,
  official_dir3_unit text,                 -- fase E: código de unidad del directorio oficial (si casa por código exacto)
  ine_municipality char(5), nuts3 text);
-- Órgano de contratación: nivel ID_PLATAFORMA (PLACSP). Sin ID: nombre normalizado dentro de la fuente.
CREATE TABLE contracting_body (
  body_key text PRIMARY KEY, key_basis text NOT NULL CHECK (key_basis IN ('placsp_platform_id','name_in_source')),
  platform_id text, source_scope text,     -- para name_in_source: fuente en la que el nombre es único
  name_preferred text NOT NULL, names text[] NOT NULL, body_type_code text, postal_zone text,
  entity_key text REFERENCES public_entity,  -- SOLO si la fuente declara una única entidad (DIR3/NIF) para el órgano
  entity_link_basis text CHECK (entity_link_basis IN ('fuente_dir3_unico','fuente_nif_unico')),
  n_processes bigint NOT NULL DEFAULT 0);
CREATE TABLE body_entity_observation (     -- todas las entidades que la fuente asocia a un órgano (sin elegir)
  body_key text NOT NULL REFERENCES contracting_body, entity_key text NOT NULL REFERENCES public_entity, basis text NOT NULL,
  n_processes bigint NOT NULL, PRIMARY KEY (body_key, entity_key, basis));

CREATE TEMP TABLE proc_buyer AS
SELECT p.process_id, p.source_id, p.buyer_org_key, coalesce(li.buyer_name, p.buyer_name_raw) buyer_name,
       nullif(li.buyer_platform_id, '') platform_id, nullif(upper(li.buyer_dir3), '') dir3,
       CASE WHEN li.buyer_nif ~ '^[A-HJ-NP-SUVW][0-9]{7}[0-9A-J]$' THEN upper(li.buyer_nif) END nif,
       li.buyer_type_code, li.buyer_postal_zone,
       upper(regexp_replace(lower(coalesce(li.buyer_name, p.buyer_name_raw)), '\s+', ' ', 'g')) name_norm
FROM {M}.processes p LEFT JOIN latest_idx li USING (source_id, entry_id);
-- nota: en junta_menores el comprador solo es un nombre (órgano) en el CSV
ALTER TABLE proc_buyer ADD COLUMN body_key text, ADD COLUMN entity_key text;
UPDATE proc_buyer SET body_key = CASE WHEN platform_id IS NOT NULL THEN 'body:placsp:' || platform_id
       WHEN name_norm IS NOT NULL THEN 'body:name:' || source_id || ':' || left(md5(name_norm), 16) END,
       entity_key = CASE WHEN dir3 IS NOT NULL THEN 'ent:dir3:' || dir3 WHEN nif IS NOT NULL THEN 'ent:nif:' || nif END;

INSERT INTO public_entity (entity_key, key_basis, dir3, nif, name_in_sources, n_processes)
SELECT entity_key, CASE WHEN entity_key LIKE 'ent:dir3:%' THEN 'dir3' ELSE 'nif' END,
       max(dir3) FILTER (WHERE entity_key LIKE 'ent:dir3:%'), CASE WHEN entity_key LIKE 'ent:nif:%' THEN max(nif) END,
       array_agg(DISTINCT buyer_name ORDER BY buyer_name) FILTER (WHERE buyer_name IS NOT NULL), count(*)
FROM proc_buyer WHERE entity_key IS NOT NULL GROUP BY entity_key;
UPDATE public_entity SET name_in_sources = '{}' WHERE name_in_sources IS NULL;

INSERT INTO contracting_body (body_key, key_basis, platform_id, source_scope, name_preferred, names, body_type_code, postal_zone, n_processes)
SELECT body_key, CASE WHEN body_key LIKE 'body:placsp:%' THEN 'placsp_platform_id' ELSE 'name_in_source' END,
       max(platform_id), CASE WHEN body_key LIKE 'body:name:%' THEN max(source_id) END,
       (array_agg(buyer_name ORDER BY buyer_name) FILTER (WHERE buyer_name IS NOT NULL))[1],
       array_agg(DISTINCT buyer_name ORDER BY buyer_name) FILTER (WHERE buyer_name IS NOT NULL),
       mode() WITHIN GROUP (ORDER BY buyer_type_code), mode() WITHIN GROUP (ORDER BY buyer_postal_zone), count(*)
FROM proc_buyer WHERE body_key IS NOT NULL GROUP BY body_key;
-- nombre preferido = el más frecuente (desempate alfabético), no el primero alfabético
UPDATE contracting_body b SET name_preferred = x.buyer_name FROM (
  SELECT DISTINCT ON (body_key) body_key, buyer_name FROM proc_buyer WHERE body_key IS NOT NULL AND buyer_name IS NOT NULL
  GROUP BY body_key, buyer_name ORDER BY body_key, count(*) DESC, buyer_name) x WHERE x.body_key = b.body_key;

INSERT INTO body_entity_observation
SELECT body_key, entity_key, CASE WHEN entity_key LIKE 'ent:dir3:%' THEN 'fuente_dir3' ELSE 'fuente_nif' END, count(*)
FROM proc_buyer WHERE body_key IS NOT NULL AND entity_key IS NOT NULL GROUP BY 1, 2, 3;
UPDATE contracting_body b SET entity_key = o.entity_key,
       entity_link_basis = CASE WHEN o.entity_key LIKE 'ent:dir3:%' THEN 'fuente_dir3_unico' ELSE 'fuente_nif_unico' END
FROM (SELECT body_key, min(entity_key) entity_key FROM body_entity_observation GROUP BY 1 HAVING count(DISTINCT entity_key) = 1) o
WHERE o.body_key = b.body_key;

-- ------------------------------------------------------------- proveedores (personas jurídicas) y personas físicas (restringido)
CREATE TABLE supplier AS
SELECT supplier_key, key_basis, nif, nif_kind, names, sources, n_awards FROM {M}.suppliers WHERE NOT coalesce(natural_person, false);
ALTER TABLE supplier ADD PRIMARY KEY (supplier_key);
CREATE TABLE supplier_name AS
SELECT s.supplier_key, s.name_raw, count(*) n, min(a.award_date) first_date, max(a.award_date) last_date
FROM {M}.award_suppliers s JOIN {M}.awards a USING (award_id) JOIN supplier USING (supplier_key)
WHERE s.name_raw IS NOT NULL GROUP BY 1, 2;
ALTER TABLE supplier_name ADD PRIMARY KEY (supplier_key, name_raw);
CREATE TABLE lp_restricted.natural_person_supplier_{V} AS
SELECT supplier_key person_key, names, nif_kind, sources, n_awards FROM {M}.suppliers WHERE coalesce(natural_person, false);
ALTER TABLE lp_restricted.natural_person_supplier_{V} ADD PRIMARY KEY (person_key);

-- ------------------------------------------------------------- linaje de versiones
CREATE TABLE record_version AS
SELECT source_id, entry_id, updated, period, raw_sha256, member, position, is_latest, is_repeat_of_same_version FROM {M}.entry_versions;
ALTER TABLE record_version ADD PRIMARY KEY (raw_sha256, member, position);
CREATE INDEX ON record_version (source_id, entry_id);

-- ------------------------------------------------------------- procesos
CREATE TEMP TABLE notice_dates AS
SELECT s.source_id, s.entry_id,
       min((d.v)::date) first_notice_any_date,
       min((d.v)::date) FILTER (WHERE n->>'notice_type_code' IN ('DOC_CN','DOC_PIN')) first_call_notice_date
FROM {M}.stg s, jsonb_array_elements(CASE WHEN jsonb_typeof((s.record_json::jsonb)->'notices') = 'array'
                                     THEN (s.record_json::jsonb)->'notices' ELSE '[]' END) n,
     jsonb_array_elements_text(CASE WHEN jsonb_typeof(n->'issue_dates') = 'array' THEN n->'issue_dates' ELSE '[]' END) d(v)
WHERE d.v ~ '^\d{4}-\d{2}-\d{2}$' GROUP BY 1, 2;
CREATE INDEX ON notice_dates (source_id, entry_id);

CREATE TEMP TABLE amount_rep AS
SELECT process_id, count(*) n_pos, count(DISTINCT awarded_tax_exclusive) n_distinct FROM {M}.awards
WHERE awarded_tax_exclusive > 0 GROUP BY 1;

CREATE TABLE procurement_process AS
SELECT p.process_id, p.source_id, p.entry_id, p.folder_id, p.ted_uuid, p.status_code, p.root_kind, p.title,
       pb.body_key, pb.entity_key buyer_entity_key_declared, pb.dir3 buyer_dir3_declared, pb.nif buyer_nif_declared,
       pb.platform_id buyer_platform_id, p.buyer_org_key legacy_org_key,
       p.contract_type_code, p.contract_subtype_code, p.procedure_code, p.urgency_code,
       p.budget_tax_exclusive::numeric(18,2) budget_tax_exclusive, p.budget_total::numeric(18,2) budget_total,
       p.estimated_value::numeric(18,2) estimated_value, p.currency, p.cpv_main, p.cpv_all, p.execution_nuts,
       p.tender_deadline_date,
       p.first_publication_date first_publication_date_latest_version,   -- campo de v3 (TMP-05: no es la primera publicación)
       nd.first_notice_any_date, nd.first_call_notice_date,              -- mínimos sobre TODAS las versiones
       CASE WHEN ar.n_pos > 1 AND ar.n_distinct = 1 THEN false ELSE true END amounts_additive,
       p.n_lots, p.n_awards, p.n_versions, p.first_seen_updated, p.last_updated, p.is_deleted, p.link,
       p.scope_class, p.and_hierarchy, p.and_buyer_postal, p.and_execution_nuts, p.and_source_platform,
       p.prov_raw_sha256, p.prov_member, p.prov_position
FROM {M}.processes p LEFT JOIN proc_buyer pb USING (process_id)
LEFT JOIN notice_dates nd ON nd.source_id = p.source_id AND nd.entry_id = p.entry_id
LEFT JOIN amount_rep ar USING (process_id);
ALTER TABLE procurement_process ADD PRIMARY KEY (process_id), ADD UNIQUE (source_id, entry_id),
  ADD FOREIGN KEY (body_key) REFERENCES contracting_body, ADD FOREIGN KEY (buyer_entity_key_declared) REFERENCES public_entity,
  ADD CHECK (scope_class IN ('andalusian_buyer','junta_platform','execution_only'));
CREATE INDEX ON procurement_process (body_key); CREATE INDEX ON procurement_process (ted_uuid);
CREATE INDEX ON procurement_process (upper(folder_id));
CREATE INDEX ON procurement_process (buyer_nif_declared);
-- procedencia exacta: el hash RAW debe existir en el catálogo
ALTER TABLE procurement_process ADD CONSTRAINT procurement_process_prov_fk FOREIGN KEY (prov_raw_sha256) REFERENCES lp_meta.raw_file NOT VALID;

CREATE TABLE lot AS SELECT process_id, lot_id, name, budget_tax_exclusive::numeric(18,2) budget_tax_exclusive, currency, cpv_all, execution_nuts
FROM {M}.lots;
ALTER TABLE lot ADD FOREIGN KEY (process_id) REFERENCES procurement_process;
CREATE INDEX ON lot (process_id, lot_id);

-- ------------------------------------------------------------- resultados (antes "awards")
CREATE TABLE tender_result AS
WITH d AS (SELECT a.award_id, count(*) OVER (PARTITION BY a.process_id, a.lot_id, a.result_code, a.awarded_tax_exclusive, a.award_date,
                  a.contract_id_raw, s.supplier_key) k,
                  row_number() OVER (PARTITION BY a.process_id, a.lot_id, a.result_code, a.awarded_tax_exclusive, a.award_date,
                  a.contract_id_raw, s.supplier_key ORDER BY a.award_id) rn
           FROM {M}.awards a LEFT JOIN {M}.award_suppliers s ON s.award_id = a.award_id AND s.position = 0)
SELECT a.award_id result_id, a.process_id, a.lot_id, a.result_code,
       CASE WHEN a.result_code IN ('1','2','8','10') THEN 'adjudicado' WHEN a.result_code IN ('9','11') THEN 'formalizado'
            WHEN a.result_code IN ('3','6','7') THEN 'desierto' WHEN a.result_code = '4' THEN 'desistimiento'
            WHEN a.result_code = '5' THEN 'renuncia'
            WHEN a.result_code IN ('Anulado','Borrador','Evaluación','Suspendido','Publicada - convocat') THEN 'otro'
            WHEN a.n_suppliers > 0 THEN 'adjudicado' ELSE 'desconocido' END result_kind,
       a.award_date, a.contract_issue_date, a.contract_id_raw contract_number,
       a.awarded_tax_exclusive::numeric(18,2) awarded_tax_exclusive, a.awarded_payable::numeric(18,2) awarded_payable, a.currency,
       CASE WHEN a.awarded_tax_exclusive IS NULL OR a.awarded_tax_exclusive <= 0 THEN 'desconocido'
            WHEN ar.n_pos > 1 AND ar.n_distinct = 1 THEN 'total_repetido' ELSE 'resultado' END amount_scope,
       a.received_tender_quantity, a.sme_awarded, a.n_suppliers,
       coalesce(bool_or(d.k > 1 AND d.rn > 1), false) is_exact_duplicate
FROM {M}.awards a LEFT JOIN amount_rep ar USING (process_id) LEFT JOIN d ON d.award_id = a.award_id
GROUP BY a.award_id, a.process_id, a.lot_id, a.result_code, a.n_suppliers, a.award_date, a.contract_issue_date, a.contract_id_raw,
         a.awarded_tax_exclusive, a.awarded_payable, a.currency, ar.n_pos, ar.n_distinct, a.received_tender_quantity, a.sme_awarded;
ALTER TABLE tender_result ADD PRIMARY KEY (result_id), ADD FOREIGN KEY (process_id) REFERENCES procurement_process,
  ADD CHECK (result_kind IN ('adjudicado','formalizado','desierto','desistimiento','renuncia','otro','desconocido')),
  ADD CHECK (amount_scope IN ('resultado','total_repetido','desconocido'));
CREATE INDEX ON tender_result (process_id);

CREATE TABLE result_supplier AS
SELECT s.award_id result_id, s.position, CASE WHEN NOT coalesce(sp.natural_person, false) THEN s.supplier_key END supplier_key,
       CASE WHEN sp.natural_person THEN s.supplier_key END person_key, s.key_basis, s.nuts_code
FROM {M}.award_suppliers s LEFT JOIN {M}.suppliers sp USING (supplier_key);
ALTER TABLE result_supplier ADD PRIMARY KEY (result_id, position), ADD FOREIGN KEY (result_id) REFERENCES tender_result,
  ADD FOREIGN KEY (supplier_key) REFERENCES supplier;

CREATE VIEW contract AS SELECT c.contract_key, c.award_id result_id, c.process_id, c.contract_id_raw contract_number, c.issue_date
FROM {M}.contracts c;   -- 'contrato' = resultado con nº de contrato o fecha de formalización (CNT-04)

CREATE TABLE process_event AS SELECT process_id, event_type, event_date, detail, ref FROM {M}.contract_events;
ALTER TABLE process_event ADD FOREIGN KEY (process_id) REFERENCES procurement_process;
CREATE INDEX ON process_event (process_id, event_type);
CREATE TABLE document_ref AS SELECT process_id, kind, id doc_id, uri, hash doc_hash, file_name, type_code, false downloaded FROM {M}.documents;
ALTER TABLE document_ref ADD FOREIGN KEY (process_id) REFERENCES procurement_process;
CREATE INDEX ON document_ref (process_id);

CREATE TABLE entity_identifier AS SELECT entity_key owner_key, role, scheme, value, value_normalized, validity, sources
FROM {M}.entity_identifiers WHERE NOT coalesce(natural_person, false);

-- ------------------------------------------------------------- TED
CREATE TABLE ted_notice AS
SELECT publication_number, publication_date, notice_type, form_type, procedure_type, title, buyer_name, buyer_city, buyer_ids, buyer_nuts,
       place_of_performance, cpv, contract_nature, internal_ids, procedure_ids, total_value, total_value_cur, winner_names, winner_ids,
       source_id, raw_sha256 prov_raw_sha256, position prov_position, 'api_v3_es61'::text acquisition
FROM {M}.ted_notices;
ALTER TABLE ted_notice ADD PRIMARY KEY (publication_number);
CREATE TABLE ted_link (
  process_id text NOT NULL REFERENCES procurement_process, publication_number text NOT NULL REFERENCES ted_notice,
  method text NOT NULL CHECK (method IN ('uuid=procedure_id','uuid=notice_id','organo+expediente')),
  confidence text NOT NULL CHECK (confidence IN ('alta','media','baja')), corroboration jsonb,
  PRIMARY KEY (process_id, publication_number, method));
INSERT INTO ted_link
SELECT DISTINCT p.process_id, t.publication_number, 'uuid=procedure_id',
       CASE WHEN p.source_id = 'placsp_licitaciones' THEN 'alta' ELSE 'media' END, NULL::jsonb
FROM procurement_process p JOIN {M}.ted_stg t ON lower(p.ted_uuid) = ANY (ARRAY(SELECT lower(x) FROM unnest(t.procedure_ids) x))
WHERE p.ted_uuid IS NOT NULL;
INSERT INTO ted_link
SELECT DISTINCT p.process_id, t.publication_number, 'uuid=notice_id', 'media', NULL::jsonb
FROM procurement_process p JOIN {M}.ted_stg t ON lower(p.ted_uuid) = lower(t.fields_json::jsonb ->> 'notice-identifier')
WHERE p.ted_uuid IS NOT NULL
ON CONFLICT DO NOTHING;

ANALYZE;
