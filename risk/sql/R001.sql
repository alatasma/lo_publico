-- R001 Licitador único
WITH lots AS (
  SELECT a.process_id, count(*) n, count(a.received_tenders) n_known, count(*) FILTER (WHERE a.received_tenders = 1) n_single
  FROM {S}.in_award a GROUP BY 1),
base AS (SELECT p.process_id, p.source_id, p.contract_type, p.procedure_code, p.year, p.competitive, p.is_minor, l.n, l.n_known, l.n_single
         FROM {S}.proc p LEFT JOIN lots l USING (process_id)),
grp AS (SELECT source_id, contract_type, procedure_code, year, count(*) n_grp,
               avg((n_single > 0)::int) rate_single
        FROM base WHERE competitive AND NOT is_minor AND n > 0 AND n_known = n GROUP BY 1,2,3,4)
INSERT INTO {S}.signal
SELECT b.process_id, 'R001',
  CASE WHEN b.is_minor OR (b.procedure_code IS NOT NULL AND NOT b.competitive) THEN 'no_aplica'
       WHEN b.procedure_code IS NULL OR b.n IS NULL OR b.n_known < b.n THEN 'no_evaluable'
       WHEN b.n_single > 0 THEN 'activada' ELSE 'no_activada' END,
  CASE WHEN NOT b.is_minor AND b.competitive AND b.n_known = b.n AND b.n_single > 0
       THEN round(((b.n_single::float8 / b.n) * (1 - g.rate_single))::numeric, 4)::float8 END,
  CASE WHEN b.is_minor THEN 'No aplica: contrato menor (no exige concurrencia)'
       WHEN NOT b.competitive THEN 'No aplica: procedimiento no competitivo o sin código de procedimiento'
       WHEN b.n IS NULL THEN 'Información insuficiente: sin resultados adjudicados'
       WHEN b.n_known < b.n THEN 'Información insuficiente: falta el número de ofertas en algún resultado'
       WHEN b.n_single > 0 THEN 'Señal estadística detectada: una sola oferta en un procedimiento competitivo'
       ELSE 'Sin señal: más de una oferta en todos los resultados' END,
  CASE WHEN b.n IS NOT NULL THEN jsonb_build_object('resultados_adjudicados', b.n, 'con_n_ofertas', b.n_known, 'con_una_oferta', b.n_single) END,
  CASE WHEN g.n_grp IS NOT NULL THEN jsonb_build_object('grupo', 'fuente × tipo × procedimiento × año', 'procesos_en_grupo', g.n_grp,
       'tasa_oferta_unica_grupo', round(g.rate_single::numeric, 3)) END
FROM base b LEFT JOIN grp g USING (source_id, contract_type, procedure_code, year);
