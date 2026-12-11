-- 0011 — Fase 6, entrega 3: orden predeterminado del explorador "IRC con cobertura suficiente primero".
-- Solo un índice sobre la vista derivada mv_risk_summary (0010). No cambia datos ni puntuaciones. Reversible: DROP INDEX.
-- Cobertura suficiente = índice calculable con ≥ 3 familias evaluables y calidad de datos ≥ 0,5 (el mismo criterio que la API usa
-- para "fiabilidad media" frente a "baja").
CREATE INDEX IF NOT EXISTS v2_mv_risk_summary_cov ON lp_public_v2.mv_risk_summary
  ((calculable AND families_evaluable >= 3 AND data_quality >= 0.5) DESC, irc DESC NULLS LAST, families_evaluable DESC, process_id);
