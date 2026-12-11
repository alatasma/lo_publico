-- 0002 — Índices (solo sobre las vistas materializadas de lp_public), cubo estadístico y rol de la aplicación (solo lectura).
CREATE UNIQUE INDEX IF NOT EXISTS mv_process_id ON lp_public.mv_process (id);
CREATE INDEX IF NOT EXISTS mv_process_title_trgm ON lp_public.mv_process USING gin (lower(title) lp_public.gin_trgm_ops);
CREATE INDEX IF NOT EXISTS mv_process_fts ON lp_public.mv_process USING gin (to_tsvector('spanish', coalesce(title,'') || ' ' || coalesce(file_number,'')));
CREATE INDEX IF NOT EXISTS mv_process_file ON lp_public.mv_process (upper(file_number) text_pattern_ops);
CREATE INDEX IF NOT EXISTS mv_process_body ON lp_public.mv_process (contracting_body_id, reference_date DESC);
CREATE INDEX IF NOT EXISTS mv_process_date ON lp_public.mv_process (reference_date DESC, id);
CREATE INDEX IF NOT EXISTS mv_process_filters ON lp_public.mv_process (source, contract_type, procedure, province_code);
CREATE UNIQUE INDEX IF NOT EXISTS mv_result_id ON lp_public.mv_result (id);
CREATE INDEX IF NOT EXISTS mv_result_process ON lp_public.mv_result (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS mv_rs_pk ON lp_public.mv_result_supplier (result_id, position);
CREATE INDEX IF NOT EXISTS mv_rs_supplier ON lp_public.mv_result_supplier (supplier_id, process_id);
CREATE INDEX IF NOT EXISTS mv_rs_process ON lp_public.mv_result_supplier (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS mv_supplier_id ON lp_public.mv_supplier (id);
CREATE INDEX IF NOT EXISTS mv_supplier_tax ON lp_public.mv_supplier (tax_id);
CREATE INDEX IF NOT EXISTS mv_supplier_name_trgm ON lp_public.mv_supplier_name USING gin (lower(name) lp_public.gin_trgm_ops);
CREATE INDEX IF NOT EXISTS mv_supplier_name_sup ON lp_public.mv_supplier_name (supplier_id);
CREATE UNIQUE INDEX IF NOT EXISTS mv_body_id ON lp_public.mv_body (id);
CREATE INDEX IF NOT EXISTS mv_body_name_trgm ON lp_public.mv_body USING gin (lower(name) lp_public.gin_trgm_ops);
CREATE INDEX IF NOT EXISTS mv_event_process ON lp_public.mv_event (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS mv_prov_process ON lp_public.mv_provenance (process_id);

-- Cubo de recuentos (no monetario). Cada fila: combinación de dimensiones y recuentos con definición explícita.
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_cube AS
SELECT extract(year FROM reference_date)::int AS year, source, is_minor, contract_type, procedure, status,
       coalesce(province_code, 'SIN') AS province_code, execution_place_scope,
       count(*) AS n_processes, sum(n_results) AS n_results, sum(n_awarded) AS n_awarded_results,
       count(*) FILTER (WHERE has_formalization) AS n_processes_formalized, count(DISTINCT contracting_body_id) AS n_bodies
FROM lp_public.mv_process GROUP BY 1,2,3,4,5,6,7,8
WITH NO DATA;

-- Rol de la aplicación: sin superusuario, solo lectura, solo el esquema lp_public, límite de tiempo por consulta.
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lopublico_app') THEN
    CREATE ROLE lopublico_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION CONNECTION LIMIT 20;
  END IF;
END $$;
ALTER ROLE lopublico_app SET default_transaction_read_only = on;
ALTER ROLE lopublico_app SET statement_timeout = '8s';
ALTER ROLE lopublico_app SET search_path = lp_public;
ALTER ROLE lopublico_app SET work_mem = '64MB';
REVOKE ALL ON DATABASE lopublico_v3 FROM PUBLIC;
GRANT CONNECT ON DATABASE lopublico_v3 TO lopublico_app;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA lp_public TO lopublico_app;
GRANT SELECT ON lp_public.mv_process, lp_public.mv_result, lp_public.mv_result_supplier, lp_public.mv_supplier, lp_public.mv_supplier_name,
                lp_public.mv_body, lp_public.mv_event, lp_public.mv_provenance, lp_public.mv_cube, lp_public.policy_source,
                lp_public.policy_field, lp_public.policy_version TO lopublico_app;
GRANT EXECUTE ON FUNCTION lp_public.similarity(text, text), lp_public.word_similarity(text, text) TO lopublico_app;
