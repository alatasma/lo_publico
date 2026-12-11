-- 0004 — Capa pública del IRC. Los resultados solo aparecen si la funcionalidad 'irc' está AUTORIZADA o en VISTA_PREVIA_INTERNA
-- en la política (lp_public.policy_feature) y solo para procesos publicables (mv_process). La ejecución de origen es la que apunta
-- lp_risk.current_* (vistas creadas por risk/publish.py; por defecto, la última ejecución real terminada).
CREATE TABLE IF NOT EXISTS lp_public.policy_feature (feature text PRIMARY KEY, status text NOT NULL
  CHECK (status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA','PENDIENTE','NO_PUBLICABLE')), reason text);
GRANT SELECT ON lp_public.policy_feature TO lopublico_app;
CREATE SCHEMA IF NOT EXISTS lp_risk;
DO $$ BEGIN
  IF to_regclass('lp_risk.current_signal') IS NULL THEN
    CREATE VIEW lp_risk.current_signal AS SELECT NULL::text process_id, NULL::text indicator, NULL::text status, NULL::float8 intensity,
      NULL::text reason, NULL::jsonb evidence, NULL::jsonb comparison WHERE false;
    CREATE VIEW lp_risk.current_score AS SELECT NULL::text process_id, NULL::boolean calculable, NULL::numeric irc, NULL::jsonb families,
      NULL::int families_evaluable, NULL::bigint signals_activated, NULL::bigint signals_not_activated, NULL::bigint signals_not_evaluable,
      NULL::numeric coverage, NULL::numeric data_quality WHERE false;
    CREATE VIEW lp_risk.current_run AS SELECT NULL::text run_id, NULL::text methodology_version, NULL::timestamptz finished_at WHERE false;
  END IF;
END $$;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_risk_signal AS
SELECT s.process_id, s.indicator, s.status, s.intensity, s.reason, s.evidence, s.comparison
FROM lp_risk.current_signal s JOIN lp_public.mv_process p ON p.id = s.process_id
WHERE EXISTS (SELECT 1 FROM lp_public.policy_feature f WHERE f.feature = 'irc' AND f.status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA'))
WITH NO DATA;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_risk_score AS
SELECT s.* FROM lp_risk.current_score s JOIN lp_public.mv_process p ON p.id = s.process_id
WHERE EXISTS (SELECT 1 FROM lp_public.policy_feature f WHERE f.feature = 'irc' AND f.status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA'))
WITH NO DATA;
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_risk_run AS
SELECT r.run_id, r.methodology_version, r.finished_at FROM lp_risk.current_run r
WHERE EXISTS (SELECT 1 FROM lp_public.policy_feature f WHERE f.feature = 'irc' AND f.status IN ('AUTORIZADO','VISTA_PREVIA_INTERNA'))
WITH NO DATA;
CREATE INDEX IF NOT EXISTS mv_risk_signal_p ON lp_public.mv_risk_signal (process_id);
CREATE UNIQUE INDEX IF NOT EXISTS mv_risk_score_p ON lp_public.mv_risk_score (process_id);
GRANT SELECT ON lp_public.mv_risk_signal, lp_public.mv_risk_score, lp_public.mv_risk_run TO lopublico_app;
