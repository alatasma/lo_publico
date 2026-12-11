-- R006 Concentración temporal (semana ISO del órgano frente a su media semanal del año)
WITH a AS (SELECT process_id, body_key, year, date_trunc('week', ref_date)::date wk FROM {S}.proc
           WHERE date_ok AND body_key IS NOT NULL AND ref_date IS NOT NULL AND NOT coarse AND NOT batch_dated AND ref_date_basis IN ('adjudicacion','formalizacion')),
y AS (SELECT body_key, year, count(*) / 52.0 lam FROM a GROUP BY 1,2),
w AS (SELECT body_key, year, wk, count(*) n FROM a GROUP BY 1,2,3)
INSERT INTO {S}.signal
SELECT p.process_id, 'R006',
  CASE WHEN a.process_id IS NULL THEN 'no_evaluable' WHEN w.n >= 10 AND w.n >= 5 * y.lam THEN 'activada' ELSE 'no_activada' END,
  CASE WHEN w.n >= 10 AND w.n >= 5 * y.lam THEN round(least(1, (w.n / y.lam - 5) / 15 + 0.25)::numeric, 4)::float8 END,
  CASE WHEN p.coarse THEN 'Información insuficiente: el órgano agrupa en la fuente muchas unidades de contratación (más de {MAXBODY} procesos en el año); no es comparable como un único órgano'
       WHEN p.batch_dated THEN 'Información insuficiente: el órgano registra las fechas por lotes en ese año (la mayoría de sus procesos comparten día); la concentración semanal no es medible'
       WHEN p.ref_date_basis NOT IN ('adjudicacion','formalizacion') THEN 'Información insuficiente: solo consta la fecha de anuncio (la publicación por lotes no es un evento de adjudicación)'
       WHEN a.process_id IS NULL THEN 'Información insuficiente: sin fecha plausible o sin órgano'
       WHEN w.n >= 10 AND w.n >= 5 * y.lam THEN 'Concentración inusual: semana con muchas más adjudicaciones que la media del órgano'
       ELSE 'Sin señal' END,
  CASE WHEN a.process_id IS NOT NULL THEN jsonb_build_object('semana', w.wk, 'procesos_semana', w.n, 'media_semanal_anual', round(y.lam, 2),
       'base_fecha', p.ref_date_basis) END,
  jsonb_build_object('grupo', 'el propio órgano en el mismo año', 'minimo_semana', 10, 'multiplo_media', 5)
FROM {S}.proc p LEFT JOIN a USING (process_id) LEFT JOIN y ON y.body_key = a.body_key AND y.year = a.year
LEFT JOIN w ON w.body_key = a.body_key AND w.year = a.year AND w.wk = a.wk;
