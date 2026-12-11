-- 0006 — Importe individual ordenable: importe adjudicado sin IVA SOLO si el proceso tiene un único resultado con importe publicable
-- (amount_scope 'resultado' y no duplicado). Los demás procesos no tienen importe ordenable (NULL), nunca 0. No es un agregado.
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public.mv_process_amount AS
SELECT r.process_id, max(r.awarded_tax_exclusive)::float8 AS award_amount_single
FROM lp_public.mv_result r
GROUP BY r.process_id
HAVING count(*) = 1 AND bool_and(r.amount_publishable) AND max(r.awarded_tax_exclusive) IS NOT NULL
WITH NO DATA;
CREATE UNIQUE INDEX IF NOT EXISTS mv_process_amount_p ON lp_public.mv_process_amount (process_id);
CREATE INDEX IF NOT EXISTS mv_process_amount_v ON lp_public.mv_process_amount (award_amount_single, process_id);
GRANT SELECT ON lp_public.mv_process_amount TO lopublico_app;
