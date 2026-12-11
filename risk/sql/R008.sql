-- R008 Uso del negociado sin publicidad respecto a órganos comparables
WITH b AS (SELECT source_id, body_key, year, count(*) n, avg(is_nsp::int) share FROM {S}.proc
           WHERE NOT is_minor AND date_ok AND body_key IS NOT NULL AND procedure_code IS NOT NULL GROUP BY 1,2,3),
q AS (SELECT source_id, year, percentile_cont(0.9) WITHIN GROUP (ORDER BY share) p90, count(*) peers FROM b WHERE n >= 10 GROUP BY 1, 2),
r AS (SELECT b.*, percent_rank() OVER (PARTITION BY b.source_id, b.year ORDER BY b.share) prank, q.p90, q.peers
      FROM b JOIN q USING (source_id, year) WHERE b.n >= 10)
INSERT INTO {S}.signal
SELECT p.process_id, 'R008',
  CASE WHEN p.is_minor THEN 'no_aplica'
       WHEN p.procedure_code IS NULL OR NOT p.date_ok OR p.body_key IS NULL THEN 'no_evaluable'
       WHEN NOT p.is_nsp THEN 'no_aplica'
       WHEN r.body_key IS NULL OR r.peers < 10 THEN 'no_evaluable'
       WHEN r.share >= greatest(r.p90, 0.25) THEN 'activada' ELSE 'no_activada' END,
  CASE WHEN p.is_nsp AND r.peers >= 10 AND r.share >= greatest(r.p90, 0.25) THEN round(r.prank::numeric, 4)::float8 END,
  CASE WHEN p.is_minor OR (p.procedure_code IS NOT NULL AND NOT p.is_nsp) THEN 'No aplica: la regla solo evalúa procedimientos negociados sin publicidad no menores'
       WHEN p.procedure_code IS NULL OR NOT p.date_ok OR p.body_key IS NULL THEN 'Información insuficiente: sin fecha, órgano o procedimiento'
       WHEN r.body_key IS NULL OR r.peers < 10 THEN 'Información insuficiente: el órgano tiene menos de 10 procesos no menores o hay pocos órganos comparables'
       WHEN r.share >= greatest(r.p90, 0.25) THEN 'Patrón que merece revisión: uso del negociado sin publicidad en el 10 % superior de órganos comparables'
       ELSE 'Sin señal' END,
  CASE WHEN r.body_key IS NOT NULL THEN jsonb_build_object('proporcion_nsp_organo', round(r.share::numeric, 3), 'procesos_no_menores_organo', r.n) END,
  CASE WHEN r.body_key IS NOT NULL THEN jsonb_build_object('grupo', 'órganos de la misma fuente y año (≥ 10 procesos)', 'organos_comparables', r.peers,
       'p90_grupo', round(r.p90::numeric, 3), 'percentil_organo', round(r.prank::numeric, 3)) END
FROM {S}.proc p LEFT JOIN r ON r.source_id = p.source_id AND r.body_key = p.body_key AND r.year = p.year;
