-- 0012 — Fase 6, entrega 3b: señales activadas por expediente, con órgano, fecha y tipo, para el análisis por órgano.
-- Derivada SOLO de vistas públicas (mv_risk_signal, mv_risk_summary, mv_process). No recalcula ni modifica el IRC: copia la
-- intensidad almacenada de cada señal activada (≈ 342.000 filas). La agrupación por familias se aplica en la API con la
-- metodología vigente (config/risk-methodology.yaml), no se duplica aquí. Hereda el control de publicación. Sin datos de proveedores.
-- Reversible: DROP MATERIALIZED VIEW lp_public_v2.mv_risk_activation.
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_risk_activation AS
SELECT g.process_id, g.indicator, g.intensity, s.calculable, s.families_evaluable, s.irc,
       s.contracting_body_id, s.reference_date, s.is_minor, p.contract_type
FROM lp_public_v2.mv_risk_signal g
JOIN lp_public_v2.mv_risk_summary s ON s.process_id = g.process_id
JOIN lp_public_v2.mv_process p ON p.id = g.process_id
WHERE g.status = 'activada'
WITH NO DATA;
CREATE UNIQUE INDEX IF NOT EXISTS v2_mv_risk_activation_pk ON lp_public_v2.mv_risk_activation (process_id, indicator);
CREATE INDEX IF NOT EXISTS v2_mv_risk_activation_body ON lp_public_v2.mv_risk_activation (contracting_body_id, reference_date);
GRANT SELECT ON lp_public_v2.mv_risk_activation TO lopublico_app;
