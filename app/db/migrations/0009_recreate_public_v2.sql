-- 0009 — Recrea la capa pública v2 (definición idéntica a 0007 + 0008). Motivo: pg/build_ccaa.py recreaba lp_rel.* con
-- DROP ... CASCADE y eliminó las vistas materializadas dependientes (objetos derivados, sin pérdida de datos de origen).
-- Corregido en build_ccaa.py (CREATE OR REPLACE VIEW, sin CASCADE). Todas las sentencias son idempotentes (IF NOT EXISTS).
CREATE SCHEMA IF NOT EXISTS lp_public_v2;
REVOKE ALL ON SCHEMA lp_public_v2 FROM PUBLIC;
GRANT USAGE ON SCHEMA lp_ref TO lopublico_app;
GRANT SELECT ON lp_ref.ccaa, lp_ref.province TO lopublico_app;

CREATE OR REPLACE FUNCTION lp_public_v2.label_or_literal(list text, code text) RETURNS text LANGUAGE sql STABLE AS $f$
  SELECT CASE WHEN code IS NULL OR code = '' THEN 'Sin dato'
              ELSE coalesce((SELECT label FROM lp_rel.codelist c WHERE c.list = $1 AND c.code = $2),
                            CASE WHEN code ~ '^\d+$' THEN 'Sin dato' ELSE initcap(lower(code)) END) END $f$;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_process AS
WITH pub AS (SELECT source_id FROM lp_public.policy_source WHERE status = 'AUTORIZADO'),
r AS (SELECT process_id, count(*) n_results, count(*) FILTER (WHERE result_kind IN ('adjudicado','formalizado')) n_awarded,
             bool_or(contract_issue_date IS NOT NULL OR contract_number IS NOT NULL) has_formalization,
             min(award_date) first_award, min(contract_issue_date) first_formalization
      FROM lp_rel.tender_result GROUP BY 1)
SELECT p.process_id AS id, p.source_id AS source, p.region_code, p.province_ine AS province_code,
       lp_public.mask_dni(p.folder_id) AS file_number, lp_public.mask_dni(p.title) AS title,
       p.body_key AS contracting_body_id, lp_public.mask_dni(b.name_preferred) AS contracting_body_name,
       lp_public.contract_type(p.contract_type_code) AS contract_type,
       CASE WHEN p.procedure_code = 'MENOR' OR coalesce(p.is_minor_flag, false) OR p.procedure_code ILIKE '%menor%' THEN 'Contrato menor'
            ELSE lp_public_v2.label_or_literal('SyndicationTenderingProcessCode', p.procedure_code) END AS procedure,
       lp_public_v2.label_or_literal('SyndicationContractFolderStatusCode', p.status_code) AS status,
       (p.source_id = 'junta_menores' OR p.procedure_code IN ('MENOR','6') OR coalesce(p.is_minor_flag, false) OR p.procedure_code ILIKE '%menor%') AS is_minor,
       coalesce(r.first_award, r.first_formalization, p.first_call_notice_date, p.first_notice_any_date) AS reference_date,
       CASE WHEN r.first_award IS NOT NULL THEN 'adjudicación' WHEN r.first_formalization IS NOT NULL THEN 'formalización'
            WHEN p.first_call_notice_date IS NOT NULL THEN 'anuncio de licitación' WHEN p.first_notice_any_date IS NOT NULL THEN 'primer anuncio'
            ELSE 'sin fecha' END AS reference_date_basis,
       CASE WHEN p.province_ine IS NOT NULL THEN 'provincia' WHEN p.region_code = 'AN' AND p.execution_nuts LIKE 'ES61%' THEN 'Andalucía (sin provincia)'
            WHEN p.execution_nuts IS NULL OR p.execution_nuts = '' THEN 'sin dato' ELSE 'fuera de la comunidad' END AS execution_place_scope,
       p.budget_tax_exclusive,
       CASE WHEN p.link ~ '^https://' THEN p.link END AS original_url,
       coalesce(r.n_results, 0) n_results, coalesce(r.n_awarded, 0) n_awarded, coalesce(r.has_formalization, false) has_formalization,
       p.amounts_additive
FROM lp_rel.procurement_process p JOIN pub ON pub.source_id = p.source_id
LEFT JOIN lp_rel.contracting_body b ON b.body_key = p.body_key
LEFT JOIN r ON r.process_id = p.process_id
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_result AS
SELECT t.result_id AS id, t.process_id, t.lot_id, t.result_kind, t.award_date, t.contract_issue_date,
       lp_public.mask_dni(t.contract_number) AS contract_number, t.awarded_tax_exclusive, t.awarded_payable, t.currency, t.amount_scope,
       (t.amount_scope = 'resultado' AND NOT t.is_exact_duplicate) AS amount_publishable, t.is_exact_duplicate
FROM lp_rel.tender_result t JOIN lp_public_v2.mv_process p ON p.id = t.process_id WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_result_supplier AS
SELECT rs.result_id, rs.position, t.process_id,
       CASE WHEN rs.supplier_key IS NOT NULL THEN rs.supplier_key END AS supplier_id,
       CASE WHEN rs.supplier_key IS NOT NULL THEN lp_public.mask_dni(a.name_raw) END AS name,
       CASE WHEN s.nif_kind = 'cif_valid' THEN s.nif END AS tax_id,
       (rs.person_key IS NOT NULL) AS is_natural_person
FROM lp_rel.result_supplier rs JOIN lp_rel.tender_result t ON t.result_id = rs.result_id
JOIN lp_public_v2.mv_process p ON p.id = t.process_id
LEFT JOIN lp_rel.award_suppliers_raw a ON a.award_id = rs.result_id AND a.position = rs.position
LEFT JOIN lp_rel.supplier s ON s.supplier_key = rs.supplier_key WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_supplier AS
SELECT rs.supplier_id AS id, max(rs.tax_id) AS tax_id, count(DISTINCT rs.result_id) n_results, count(DISTINCT rs.process_id) n_processes,
       count(DISTINCT p.contracting_body_id) n_bodies, min(extract(year FROM p.reference_date))::int first_year,
       max(extract(year FROM p.reference_date))::int last_year, array_agg(DISTINCT p.region_code) regions
FROM lp_public_v2.mv_result_supplier rs JOIN lp_public_v2.mv_process p ON p.id = rs.process_id
WHERE rs.supplier_id IS NOT NULL GROUP BY rs.supplier_id WITH NO DATA;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_supplier_name AS
SELECT supplier_id, name, count(*) n FROM lp_public_v2.mv_result_supplier WHERE supplier_id IS NOT NULL AND name IS NOT NULL GROUP BY 1, 2 WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_body AS
SELECT p.contracting_body_id AS id, b.key_basis, max(p.contracting_body_name) AS name, array_agg(DISTINCT p.source) sources,
       max(p.region_code) AS region_code, count(*) n_processes,
       min(extract(year FROM p.reference_date))::int first_year, max(extract(year FROM p.reference_date))::int last_year
FROM lp_public_v2.mv_process p LEFT JOIN lp_rel.contracting_body b ON b.body_key = p.contracting_body_id
WHERE p.contracting_body_id IS NOT NULL GROUP BY p.contracting_body_id, b.key_basis WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_event AS
SELECT e.process_id, e.event_type, e.event_date FROM lp_rel.process_event e JOIN lp_public_v2.mv_process p ON p.id = e.process_id
WHERE e.event_type IN ('award','formalization','modification') OR e.event_type LIKE 'notice:%' WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_provenance AS
SELECT p.id AS process_id, ps.source_id AS source, ps.license, ps.attribution, ps.landing AS publisher_dataset_url,
       regexp_replace(rf.local_path, '^.*/', '') AS file_name, rf.raw_sha256 AS file_sha256, rf.period AS file_period,
       rf.download_url AS file_download_url, rf.downloaded_at AS acquired_at, pp.n_versions AS record_versions
FROM lp_public_v2.mv_process p JOIN lp_rel.procurement_process pp ON pp.process_id = p.id
JOIN lp_public.policy_source ps ON ps.source_id = p.source LEFT JOIN lp_meta.raw_file rf ON rf.raw_sha256 = pp.prov_raw_sha256 WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_cube AS
SELECT region_code, extract(year FROM reference_date)::int AS year, source, is_minor, contract_type, procedure, status,
       coalesce(province_code, 'SIN') AS province_code, execution_place_scope,
       count(*) AS n_processes, sum(n_results) AS n_results, sum(n_awarded) AS n_awarded_results,
       count(*) FILTER (WHERE has_formalization) AS n_processes_formalized, count(DISTINCT contracting_body_id) AS n_bodies
FROM lp_public_v2.mv_process GROUP BY 1,2,3,4,5,6,7,8,9 WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_process_extra AS
SELECT p.id AS process_id, pp.cpv_main, left(pp.cpv_main, 2) AS cpv_division,
       (p.reference_date BETWEEN DATE '2000-01-01' AND current_date + 366) AS reference_date_plausible
FROM lp_public_v2.mv_process p JOIN lp_rel.procurement_process pp ON pp.process_id = p.id WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_process_amount AS
SELECT r.process_id, max(r.awarded_tax_exclusive)::float8 AS award_amount_single FROM lp_public_v2.mv_result r GROUP BY r.process_id
HAVING count(*) = 1 AND bool_and(r.amount_publishable) AND max(r.awarded_tax_exclusive) IS NOT NULL WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_risk_signal AS
SELECT s.process_id, s.indicator, s.status, s.intensity, s.reason, s.evidence, s.comparison
FROM lp_risk.current_signal s JOIN lp_public_v2.mv_process p ON p.id = s.process_id
WHERE EXISTS (SELECT 1 FROM lp_public.policy_feature f WHERE f.feature = 'irc' AND f.status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA')) WITH NO DATA;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_risk_score AS
SELECT s.* FROM lp_risk.current_score s JOIN lp_public_v2.mv_process p ON p.id = s.process_id
WHERE EXISTS (SELECT 1 FROM lp_public.policy_feature f WHERE f.feature = 'irc' AND f.status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA')) WITH NO DATA;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_risk_run AS
SELECT r.run_id, r.methodology_version, r.finished_at FROM lp_risk.current_run r
WHERE EXISTS (SELECT 1 FROM lp_public.policy_feature f WHERE f.feature = 'irc' AND f.status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA')) WITH NO DATA;

-- Resumen por territorio (incluye recuentos internos agregados de PLACSP: solo números, no datos)
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_region_summary AS
SELECT c.code, c.name, c.nuts2,
       (SELECT count(*) FROM lp_public_v2.mv_process p WHERE p.region_code = c.code) AS published_processes,
       (SELECT array_agg(DISTINCT p.source) FROM lp_public_v2.mv_process p WHERE p.region_code = c.code) AS published_sources,
       (SELECT sum(entries) FROM lp_ref.placsp_region_summary s WHERE s.ccaa = c.code) AS internal_placsp_entries
FROM lp_ref.ccaa c WITH NO DATA;

-- Índices
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_process_id ON lp_public_v2.mv_process (id);
CREATE INDEX IF NOT EXISTS v2_mv_process_title_trgm ON lp_public_v2.mv_process USING gin (lower(title) lp_public.gin_trgm_ops);
CREATE INDEX IF NOT EXISTS v2_mv_process_fts ON lp_public_v2.mv_process USING gin (to_tsvector('spanish', coalesce(title,'') || ' ' || coalesce(file_number,'')));
CREATE INDEX IF NOT EXISTS v2_mv_process_file ON lp_public_v2.mv_process (upper(file_number) text_pattern_ops);
CREATE INDEX IF NOT EXISTS v2_mv_process_body ON lp_public_v2.mv_process (contracting_body_id, reference_date DESC);
CREATE INDEX IF NOT EXISTS v2_mv_process_date ON lp_public_v2.mv_process (reference_date DESC, id);
CREATE INDEX IF NOT EXISTS v2_mv_process_region ON lp_public_v2.mv_process (region_code, reference_date DESC);
CREATE INDEX IF NOT EXISTS v2_mv_process_filters ON lp_public_v2.mv_process (source, contract_type, procedure, province_code);
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_result_id ON lp_public_v2.mv_result (id);
CREATE INDEX IF NOT EXISTS v2_mv_result_process ON lp_public_v2.mv_result (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_rs_pk ON lp_public_v2.mv_result_supplier (result_id, position);
CREATE INDEX IF NOT EXISTS v2_mv_rs_supplier ON lp_public_v2.mv_result_supplier (supplier_id, process_id);
CREATE INDEX IF NOT EXISTS v2_mv_rs_process ON lp_public_v2.mv_result_supplier (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_supplier_id ON lp_public_v2.mv_supplier (id);
CREATE INDEX IF NOT EXISTS v2_mv_supplier_tax ON lp_public_v2.mv_supplier (tax_id);
CREATE INDEX IF NOT EXISTS v2_mv_supplier_name_trgm ON lp_public_v2.mv_supplier_name USING gin (lower(name) lp_public.gin_trgm_ops);
CREATE INDEX IF NOT EXISTS v2_mv_supplier_name_sup ON lp_public_v2.mv_supplier_name (supplier_id);
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_body_id ON lp_public_v2.mv_body (id);
CREATE INDEX IF NOT EXISTS v2_mv_body_name_trgm ON lp_public_v2.mv_body USING gin (lower(name) lp_public.gin_trgm_ops);
CREATE INDEX IF NOT EXISTS v2_mv_event_process ON lp_public_v2.mv_event (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_prov_process ON lp_public_v2.mv_provenance (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_process_extra_id ON lp_public_v2.mv_process_extra (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_process_amount_p ON lp_public_v2.mv_process_amount (process_id);
CREATE INDEX IF NOT EXISTS v2_mv_risk_signal_p ON lp_public_v2.mv_risk_signal (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_risk_score_p ON lp_public_v2.mv_risk_score (process_id);
CREATE INDEX IF NOT EXISTS v2_mv_risk_score_irc ON lp_public_v2.mv_risk_score (irc, process_id) WHERE calculable;

GRANT USAGE ON SCHEMA lp_public_v2 TO lopublico_app;
GRANT SELECT ON ALL TABLES IN SCHEMA lp_public_v2 TO lopublico_app;
GRANT EXECUTE ON FUNCTION lp_public_v2.label_or_literal(text, text) TO lopublico_app;
ALTER ROLE lopublico_app SET search_path = lp_public_v2, lp_public;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_region_summary2 AS
WITH pub AS (SELECT source_id FROM lp_public.policy_source WHERE status = 'AUTORIZADO'),
reg AS (SELECT p.region_code, p.source_id, count(*) n FROM lp_rel.procurement_process p
        WHERE p.source_id NOT LIKE 'placsp%' GROUP BY 1, 2)
SELECT c.code, c.name, c.nuts2,
       coalesce((SELECT sum(n) FROM reg WHERE reg.region_code = c.code AND reg.source_id IN (SELECT source_id FROM pub)), 0)::bigint AS published_processes,
       (SELECT array_agg(source_id ORDER BY source_id) FROM reg WHERE reg.region_code = c.code AND reg.source_id IN (SELECT source_id FROM pub)) AS published_sources,
       coalesce((SELECT sum(n) FROM reg WHERE reg.region_code = c.code AND reg.source_id NOT IN (SELECT source_id FROM pub)), 0)::bigint AS internal_regional_processes,
       (SELECT array_agg(source_id ORDER BY source_id) FROM reg WHERE reg.region_code = c.code AND reg.source_id NOT IN (SELECT source_id FROM pub)) AS internal_regional_sources,
       (SELECT sum(entries) FROM lp_ref.placsp_region_summary s WHERE s.ccaa = c.code)::bigint AS internal_placsp_entries
FROM lp_ref.ccaa c WITH NO DATA;
GRANT SELECT ON lp_public_v2.mv_region_summary2 TO lopublico_app;
