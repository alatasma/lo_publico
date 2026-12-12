-- 0013 — R011 v2 (novedad de proveedor en emergencia con cobertura histórica explícita) en la capa pública.
-- Diagnóstico independiente: NO interviene en la fórmula, los componentes ni los scores del IRC. No modifica ninguna vista,
-- tabla ni ejecución existente: solo crea objetos nuevos.
-- Origen: lp_risk.current_r011_v2_* (vistas que apunta risk/r011_v2/publish.py --publish al esquema lp_risk_r011v2_<run_id>).
-- Hasta entonces son vistas vacías con las mismas columnas. Mismo control de publicación que el IRC (funcionalidad 'irc') y
-- solo para procesos publicables (mv_process). Sin nombres ni NIF de proveedores: la API los toma de las vistas públicas.
-- Reversible: DROP MATERIALIZED VIEW lp_public_v2.mv_risk_r011_v2, lp_public_v2.mv_risk_r011_v2_supplier,
-- lp_public_v2.mv_risk_r011_v2_run; DROP VIEW lp_risk.current_r011_v2_process, lp_risk.current_r011_v2_supplier, lp_risk.current_r011_v2_run.
CREATE SCHEMA IF NOT EXISTS lp_risk;
DO $$ BEGIN
  IF to_regclass('lp_risk.current_r011_v2_run') IS NULL THEN
    CREATE VIEW lp_risk.current_r011_v2_run AS SELECT NULL::text run_id, NULL::text run_schema, NULL::text version,
      NULL::text buyer_rule, NULL::text fingerprint, NULL::timestamptz computed_at, NULL::int attestations,
      NULL::bigint n_processes, NULL::bigint n_emergency WHERE false;
  END IF;
  IF to_regclass('lp_risk.current_r011_v2_process') IS NULL THEN
    CREATE VIEW lp_risk.current_r011_v2_process AS SELECT NULL::text process_id, NULL::text state, NULL::text[] reasons,
      NULL::text v1_status, NULL::date ref_date, NULL::date window_start, NULL::text buyer_basis, NULL::text buyer_coverage,
      NULL::text[] buyer_coverage_reasons, NULL::text sector_coverage, NULL::text[] sector_coverage_reasons,
      NULL::int n_suppliers, NULL::int n_identified WHERE false;
  END IF;
  IF to_regclass('lp_risk.current_r011_v2_supplier') IS NULL THEN
    CREATE VIEW lp_risk.current_r011_v2_supplier AS SELECT NULL::text process_id, NULL::int ord, NULL::text supplier_key,
      NULL::boolean identified, NULL::boolean is_ute, NULL::text state, NULL::text[] reasons, NULL::text v1_outcome,
      NULL::int prior_total, NULL::int prior_cpv_known, NULL::int prior_same_body, NULL::int prior_same_buyer,
      NULL::int prior_same_cpv, NULL::int antecedents_total, NULL::jsonb antecedents WHERE false;
  END IF;
END $$;

CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_risk_r011_v2_run AS
SELECT r.* FROM lp_risk.current_r011_v2_run r
WHERE EXISTS (SELECT 1 FROM lp_public.policy_feature f WHERE f.feature = 'irc' AND f.status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA')) WITH NO DATA;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_risk_r011_v2 AS
SELECT r.* FROM lp_risk.current_r011_v2_process r JOIN lp_public_v2.mv_process p ON p.id = r.process_id
WHERE EXISTS (SELECT 1 FROM lp_public.policy_feature f WHERE f.feature = 'irc' AND f.status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA')) WITH NO DATA;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_risk_r011_v2_supplier AS
SELECT r.* FROM lp_risk.current_r011_v2_supplier r JOIN lp_public_v2.mv_process p ON p.id = r.process_id
WHERE EXISTS (SELECT 1 FROM lp_public.policy_feature f WHERE f.feature = 'irc' AND f.status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA')) WITH NO DATA;

CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_risk_r011_v2_p ON lp_public_v2.mv_risk_r011_v2 (process_id);
CREATE INDEX IF NOT EXISTS v2_mv_risk_r011_v2_state ON lp_public_v2.mv_risk_r011_v2 (state);
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_risk_r011_v2_supplier_p ON lp_public_v2.mv_risk_r011_v2_supplier (process_id, ord);
GRANT SELECT ON lp_public_v2.mv_risk_r011_v2_run, lp_public_v2.mv_risk_r011_v2, lp_public_v2.mv_risk_r011_v2_supplier TO lopublico_app;
