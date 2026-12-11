-- 0010 — Fase 6, entrega 2: resumen por expediente para explorar el IRC (tabla ordenable, filtros y estadísticas).
-- Derivada SOLO de vistas públicas ya existentes (mv_risk_score, mv_risk_signal, mv_process). No recalcula ni modifica el IRC:
-- copia la puntuación almacenada y lista qué indicadores dieron señal y cuáles no fueron evaluables por falta de datos.
-- Hereda el control de publicación: si 'irc' no está AUTORIZADO ni en VISTA_PREVIA_INTERNA, mv_risk_score está vacía y esta también.
-- Sin datos de proveedores. Reversible: DROP MATERIALIZED VIEW lp_public_v2.mv_risk_summary.
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_risk_summary AS
SELECT r.process_id,
       r.calculable,
       r.irc,
       r.families_evaluable,
       r.signals_activated::int     AS n_activated,
       r.signals_not_activated::int AS n_not_activated,
       r.signals_not_evaluable::int AS n_not_evaluable,
       r.data_quality,
       coalesce(s.activated, '{}')      AS activated,
       coalesce(s.ne_data, '{}')        AS not_evaluable_data,
       coalesce(s.ne_not_applicable, '{}') AS not_applicable,
       p.region_code, p.contracting_body_id, p.is_minor, p.reference_date
FROM lp_public_v2.mv_risk_score r
JOIN lp_public_v2.mv_process p ON p.id = r.process_id
LEFT JOIN (SELECT process_id,
                  array_agg(indicator ORDER BY indicator) FILTER (WHERE status = 'activada') AS activated,
                  array_agg(indicator ORDER BY indicator) FILTER (WHERE status = 'no_evaluable' AND reason LIKE 'Información insuficiente%') AS ne_data,
                  array_agg(indicator ORDER BY indicator) FILTER (WHERE status = 'no_evaluable' AND reason LIKE 'No aplica%') AS ne_not_applicable
           FROM lp_public_v2.mv_risk_signal GROUP BY process_id) s ON s.process_id = r.process_id
WITH NO DATA;
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_risk_summary_p ON lp_public_v2.mv_risk_summary (process_id);
CREATE INDEX IF NOT EXISTS v2_mv_risk_summary_irc ON lp_public_v2.mv_risk_summary (irc DESC NULLS LAST, process_id);
CREATE INDEX IF NOT EXISTS v2_mv_risk_summary_nact ON lp_public_v2.mv_risk_summary (n_activated DESC, irc DESC NULLS LAST, process_id);
CREATE INDEX IF NOT EXISTS v2_mv_risk_summary_act ON lp_public_v2.mv_risk_summary USING gin (activated);
CREATE INDEX IF NOT EXISTS v2_mv_risk_summary_ned ON lp_public_v2.mv_risk_summary USING gin (not_evaluable_data);
CREATE INDEX IF NOT EXISTS v2_mv_risk_summary_body ON lp_public_v2.mv_risk_summary (contracting_body_id, irc DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS v2_mv_risk_summary_region ON lp_public_v2.mv_risk_summary (region_code, irc DESC NULLS LAST);
GRANT SELECT ON lp_public_v2.mv_risk_summary TO lopublico_app;
