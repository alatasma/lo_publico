-- 0005 — Índices para filtrar y agregar el IRC (solo sobre la vista materializada pública).
CREATE INDEX IF NOT EXISTS mv_risk_score_irc ON lp_public.mv_risk_score (irc, process_id) WHERE calculable;
CREATE INDEX IF NOT EXISTS mv_risk_score_calc ON lp_public.mv_risk_score (calculable);
