-- 0001 — Capa pública de LO PÚBLICO (esquema lp_public). Aditiva: no modifica ni borra objetos de los esquemas existentes.
-- Solo LECTURA sobre lp_r2026_12_v3 / lp_mirror_v3 / lp_meta. Todo lo publicable se filtra por lp_public.policy_source.
CREATE SCHEMA IF NOT EXISTS lp_public;
REVOKE ALL ON SCHEMA lp_public FROM PUBLIC;
CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA lp_public;
CREATE EXTENSION IF NOT EXISTS unaccent WITH SCHEMA lp_public;

-- Política sincronizada desde config/publication-policy.yaml por app/db/migrate.py
CREATE TABLE IF NOT EXISTS lp_public.policy_source (source_id text PRIMARY KEY, status text NOT NULL
  CHECK (status IN ('AUTORIZADO','PENDIENTE','RESTRINGIDO','NO_PUBLICABLE')), license text, attribution text, landing text, reason text);
CREATE TABLE IF NOT EXISTS lp_public.policy_field (entity text, field text, status text NOT NULL, PRIMARY KEY (entity, field));
CREATE TABLE IF NOT EXISTS lp_public.policy_version (version text PRIMARY KEY, sha256 char(64) NOT NULL, synced_at timestamptz NOT NULL DEFAULT now());

-- Enmascarado de DNI/NIE con letra de control válida en cualquier texto público (defensa en profundidad)
CREATE OR REPLACE FUNCTION lp_public.mask_dni(t text) RETURNS text LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $f$
DECLARE m text[]; r text := t; n bigint; L constant text := 'TRWAGMYFPDXBNJZSQVHLCKE'; d text;
BEGIN
  IF t IS NULL OR t !~ '[0-9]{7}' THEN RETURN t; END IF;
  FOR m IN SELECT regexp_matches(t, '(?:^|[^A-Za-z0-9])((\d{8}|[XYZxyz]\d{7})[ -]?([A-Za-z]))(?![A-Za-z0-9])', 'g') LOOP
    d := upper(m[2]);
    n := (CASE WHEN left(d,1) IN ('X','Y','Z') THEN (position(left(d,1) in 'XYZ') - 1)::text || substr(d, 2) ELSE d END)::bigint;
    IF substr(L, (n % 23)::int + 1, 1) = upper(m[3]) THEN r := replace(r, m[1], '[DNI/NIE]'); END IF;
  END LOOP;
  RETURN r;
END $f$;

CREATE OR REPLACE FUNCTION lp_public.province_name(code text) RETURNS text LANGUAGE sql IMMUTABLE AS $f$
  SELECT CASE code WHEN 'ES611' THEN 'Almería' WHEN 'ES612' THEN 'Cádiz' WHEN 'ES613' THEN 'Córdoba' WHEN 'ES614' THEN 'Granada'
                   WHEN 'ES615' THEN 'Huelva' WHEN 'ES616' THEN 'Jaén' WHEN 'ES617' THEN 'Málaga' WHEN 'ES618' THEN 'Sevilla' END $f$;

-- Tipos de contrato: códigos CODICE (junta_licitaciones) y literales de la Junta (menores) a una categoría común
CREATE OR REPLACE FUNCTION lp_public.contract_type(code text) RETURNS text LANGUAGE sql IMMUTABLE AS $f$
  SELECT CASE
    WHEN code IN ('1','Suministros') THEN 'Suministros' WHEN code IN ('2','Servicios') THEN 'Servicios'
    WHEN code IN ('3','Obras') THEN 'Obras' WHEN code IN ('22','Concesión de Servicios') THEN 'Concesión de servicios'
    WHEN code = '21' THEN 'Gestión de servicios públicos' WHEN code IN ('31','32','Concesión de obras') THEN 'Concesión de obras'
    WHEN code IN ('7','Administrativo especial') THEN 'Administrativo especial' WHEN code IN ('8','Privado') THEN 'Privado'
    WHEN code IN ('50','Patrimoniales') THEN 'Patrimonial' WHEN code = 'Arrendamiento' THEN 'Arrendamiento'
    WHEN code = '40' THEN 'Colaboración público-privada' WHEN code IS NULL OR code = '' THEN 'Sin dato' ELSE 'Otros' END $f$;

-- ------------------------------------------------------------------ procesos públicos
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_process AS
WITH pub AS (SELECT source_id FROM lp_public.policy_source WHERE status = 'AUTORIZADO'),
r AS (SELECT process_id, count(*) n_results,
             count(*) FILTER (WHERE result_kind IN ('adjudicado','formalizado')) n_awarded,
             bool_or(contract_issue_date IS NOT NULL OR contract_number IS NOT NULL) has_formalization,
             min(award_date) first_award, min(contract_issue_date) first_formalization
      FROM lp_r2026_12_v3.tender_result GROUP BY 1)
SELECT p.process_id AS id, p.source_id AS source,
       lp_public.mask_dni(p.folder_id) AS file_number, lp_public.mask_dni(p.title) AS title,
       p.body_key AS contracting_body_id, lp_public.mask_dni(b.name_preferred) AS contracting_body_name,
       lp_public.contract_type(p.contract_type_code) AS contract_type,
       CASE WHEN p.procedure_code = 'MENOR' THEN 'Contrato menor'
            ELSE coalesce((SELECT label FROM lp_r2026_12_v3.codelist c WHERE c.list = 'SyndicationTenderingProcessCode' AND c.code = p.procedure_code), 'Sin dato') END AS procedure,
       coalesce((SELECT label FROM lp_r2026_12_v3.codelist c WHERE c.list = 'SyndicationContractFolderStatusCode' AND c.code = p.status_code), p.status_code) AS status,
       (p.source_id = 'junta_menores' OR p.procedure_code = 'MENOR') AS is_minor,
       coalesce(r.first_award, r.first_formalization, p.first_call_notice_date, p.first_notice_any_date) AS reference_date,
       CASE WHEN r.first_award IS NOT NULL THEN 'adjudicación' WHEN r.first_formalization IS NOT NULL THEN 'formalización'
            WHEN p.first_call_notice_date IS NOT NULL THEN 'anuncio de licitación' WHEN p.first_notice_any_date IS NOT NULL THEN 'primer anuncio'
            ELSE 'sin fecha' END AS reference_date_basis,
       CASE WHEN p.execution_nuts ~ '^ES61[1-8]' THEN left(p.execution_nuts, 5) END AS province_code,
       CASE WHEN p.execution_nuts ~ '^ES61[1-8]' THEN 'provincia' WHEN p.execution_nuts LIKE 'ES61%' THEN 'Andalucía (sin provincia)'
            WHEN p.execution_nuts IS NULL OR p.execution_nuts = '' THEN 'sin dato' ELSE 'fuera de Andalucía' END AS execution_place_scope,
       CASE WHEN p.source_id = 'junta_licitaciones' THEN p.budget_tax_exclusive END AS budget_tax_exclusive,
       CASE WHEN p.link LIKE 'https://www.juntadeandalucia.es/%' THEN p.link END AS original_url,
       coalesce(r.n_results, 0) n_results, coalesce(r.n_awarded, 0) n_awarded, coalesce(r.has_formalization, false) has_formalization,
       p.amounts_additive
FROM lp_r2026_12_v3.procurement_process p
JOIN pub ON pub.source_id = p.source_id
LEFT JOIN lp_r2026_12_v3.contracting_body b ON b.body_key = p.body_key
LEFT JOIN r ON r.process_id = p.process_id
WITH NO DATA;

-- ------------------------------------------------------------------ resultados y adjudicatarios públicos
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_result AS
SELECT t.result_id AS id, t.process_id, t.lot_id, t.result_kind, t.award_date, t.contract_issue_date,
       lp_public.mask_dni(t.contract_number) AS contract_number,
       t.awarded_tax_exclusive, t.awarded_payable, t.currency, t.amount_scope,
       (t.amount_scope = 'resultado' AND NOT t.is_exact_duplicate) AS amount_publishable, t.is_exact_duplicate
FROM lp_r2026_12_v3.tender_result t JOIN lp_public.mv_process p ON p.id = t.process_id
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_result_supplier AS
SELECT rs.result_id, rs.position, t.process_id,
       CASE WHEN rs.supplier_key IS NOT NULL THEN rs.supplier_key END AS supplier_id,
       CASE WHEN rs.supplier_key IS NOT NULL THEN lp_public.mask_dni(a.name_raw) END AS name,
       CASE WHEN s.nif_kind = 'cif_valid' THEN s.nif END AS tax_id,
       (rs.person_key IS NOT NULL) AS is_natural_person
FROM lp_r2026_12_v3.result_supplier rs
JOIN lp_r2026_12_v3.tender_result t ON t.result_id = rs.result_id
JOIN lp_public.mv_process p ON p.id = t.process_id
LEFT JOIN lp_mirror_v3.award_suppliers a ON a.award_id = rs.result_id AND a.position = rs.position
LEFT JOIN lp_r2026_12_v3.supplier s ON s.supplier_key = rs.supplier_key
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_supplier AS
SELECT rs.supplier_id AS id, max(rs.tax_id) AS tax_id,
       (array_agg(rs.name ORDER BY rs.name) FILTER (WHERE rs.name IS NOT NULL))[1] AS name_any,
       count(DISTINCT rs.result_id) n_results, count(DISTINCT rs.process_id) n_processes, count(DISTINCT p.contracting_body_id) n_bodies,
       min(p.reference_year) first_year, max(p.reference_year) last_year
FROM lp_public.mv_result_supplier rs JOIN (SELECT id, contracting_body_id, extract(year FROM reference_date)::int reference_year FROM lp_public.mv_process) p
  ON p.id = rs.process_id
WHERE rs.supplier_id IS NOT NULL GROUP BY rs.supplier_id
WITH NO DATA;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_supplier_name AS
SELECT supplier_id, name, count(*) n FROM lp_public.mv_result_supplier WHERE supplier_id IS NOT NULL AND name IS NOT NULL GROUP BY 1, 2
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_body AS
SELECT p.contracting_body_id AS id, b.key_basis, max(p.contracting_body_name) AS name,
       array_agg(DISTINCT p.source) sources, count(*) n_processes,
       min(extract(year FROM p.reference_date))::int first_year, max(extract(year FROM p.reference_date))::int last_year
FROM lp_public.mv_process p LEFT JOIN lp_r2026_12_v3.contracting_body b ON b.body_key = p.contracting_body_id
WHERE p.contracting_body_id IS NOT NULL GROUP BY p.contracting_body_id, b.key_basis
WITH NO DATA;

-- ------------------------------------------------------------------ eventos y procedencia
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_event AS
SELECT e.process_id, e.event_type, e.event_date
FROM lp_r2026_12_v3.process_event e JOIN lp_public.mv_process p ON p.id = e.process_id
WHERE e.event_type IN ('award','formalization','modification') OR e.event_type LIKE 'notice:%'
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_provenance AS
SELECT p.id AS process_id, ps.source_id AS source, ps.license, ps.attribution, ps.landing AS publisher_dataset_url,
       regexp_replace(rf.local_path, '^.*/', '') AS file_name, rf.raw_sha256 AS file_sha256, rf.period AS file_period,
       rf.download_url AS file_download_url, rf.downloaded_at AS acquired_at, pp.n_versions AS record_versions
FROM lp_public.mv_process p
JOIN lp_r2026_12_v3.procurement_process pp ON pp.process_id = p.id
JOIN lp_public.policy_source ps ON ps.source_id = p.source
LEFT JOIN lp_meta.raw_file rf ON rf.raw_sha256 = pp.prov_raw_sha256
WITH NO DATA;

-- ------------------------------------------------------------------ registro de migraciones
CREATE TABLE IF NOT EXISTS lp_public.schema_migration (version text PRIMARY KEY, sha256 char(64) NOT NULL, applied_at timestamptz NOT NULL DEFAULT now());
