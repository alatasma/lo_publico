-- R003 Repetición de adjudicatarios (adjudicaciones previas en 365 días, mismo órgano × proveedor × tipo)
WITH a AS (SELECT DISTINCT ON (process_id) process_id, source_id, body_key, supplier_key, contract_type, ref_date, year
           FROM {S}.aw WHERE supplier_identified AND date_ok AND body_key IS NOT NULL AND NOT coarse ORDER BY process_id, result_id),
k AS (SELECT a.*, count(*) OVER (PARTITION BY body_key, supplier_key, contract_type ORDER BY ref_date
                       RANGE BETWEEN INTERVAL '365 days' PRECEDING AND INTERVAL '1 day' PRECEDING) prior
      FROM a),
thr AS (SELECT source_id, contract_type, year, percentile_cont(0.99) WITHIN GROUP (ORDER BY prior) p99, count(*) n FROM k GROUP BY 1,2,3)
INSERT INTO {S}.signal
SELECT p.process_id, 'R003',
  CASE WHEN p.coarse OR k.process_id IS NULL THEN 'no_evaluable' WHEN k.prior >= greatest(10, t.p99) THEN 'activada' ELSE 'no_activada' END,
  CASE WHEN k.prior >= greatest(10, t.p99) THEN round(least(1, k.prior / (2 * greatest(10, t.p99)))::numeric, 4)::float8 END,
  CASE WHEN p.coarse THEN 'Información insuficiente: el órgano agrupa en la fuente muchas unidades de contratación (más de {MAXBODY} procesos en el año); no es comparable como un único órgano'
       WHEN k.process_id IS NULL THEN 'Información insuficiente: adjudicatario sin NIF válido, sin órgano o fecha no plausible'
       WHEN k.prior >= greatest(10, t.p99) THEN 'Patrón que merece revisión: adjudicaciones recurrentes al mismo proveedor'
       ELSE 'Sin señal' END,
  CASE WHEN k.process_id IS NOT NULL THEN jsonb_build_object('adjudicaciones_previas_365d', k.prior) END,
  CASE WHEN t.n IS NOT NULL THEN jsonb_build_object('grupo', 'fuente × tipo × año', 'p99_grupo', round(t.p99::numeric, 1),
       'umbral_aplicado', round(greatest(10, t.p99)::numeric, 1), 'procesos_grupo', t.n) END
FROM {S}.proc p LEFT JOIN k USING (process_id) LEFT JOIN thr t ON t.source_id = k.source_id AND t.contract_type = k.contract_type AND t.year = k.year;
