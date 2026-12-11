-- 0003 — CPV principal (solo para procesos publicables; la fuente junta_menores no lo informa) e indicador de fecha plausible.
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_process_extra AS
SELECT p.id AS process_id, pp.cpv_main, left(pp.cpv_main, 2) AS cpv_division,
       (p.reference_date BETWEEN DATE '2000-01-01' AND current_date + 366) AS reference_date_plausible
FROM lp_public.mv_process p JOIN lp_r2026_12_v3.procurement_process pp ON pp.process_id = p.id
WITH NO DATA;
CREATE UNIQUE INDEX IF NOT EXISTS mv_process_extra_id ON lp_public.mv_process_extra (process_id);
CREATE INDEX IF NOT EXISTS mv_process_extra_cpv ON lp_public.mv_process_extra (cpv_division);
GRANT SELECT ON lp_public.mv_process_extra TO lopublico_app;
