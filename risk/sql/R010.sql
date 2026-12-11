-- R010 Dependencia del proveedor respecto de un órgano (lado proveedor)
WITH a AS (SELECT DISTINCT ON (process_id) process_id, source_id, body_key, supplier_key, year FROM {S}.aw
           WHERE supplier_identified AND date_ok AND body_key IS NOT NULL ORDER BY process_id, result_id),
s AS (SELECT supplier_key, year, count(*) tot FROM a GROUP BY 1,2),
sb AS (SELECT source_id, supplier_key, year, body_key, count(*) k FROM a GROUP BY 1,2,3,4),
d AS (SELECT sb.*, s.tot, sb.k::float8 / s.tot dep FROM sb JOIN s USING (supplier_key, year)),
mx AS (SELECT supplier_key, year, max(dep) dmax FROM d GROUP BY 1,2),
thr AS (SELECT mx.year, percentile_cont(0.9) WITHIN GROUP (ORDER BY mx.dmax) p90, count(*) n
        FROM mx JOIN s USING (supplier_key, year) WHERE s.tot >= 10 GROUP BY 1)
INSERT INTO {S}.signal
SELECT p.process_id, 'R010',
  CASE WHEN p.coarse OR p.few_bodies OR a.process_id IS NULL OR d.tot < 10 THEN 'no_evaluable'
       WHEN d.dep >= greatest(0.8, t.p90) THEN 'activada' ELSE 'no_activada' END,
  CASE WHEN NOT p.coarse AND NOT p.few_bodies AND d.tot >= 10 AND d.dep >= greatest(0.8, t.p90) THEN round(d.dep::numeric, 4)::float8 END,
  CASE WHEN p.coarse THEN 'Información insuficiente: el órgano agrupa en la fuente muchas unidades de contratación (más de {MAXBODY} procesos en el año); no es comparable como un único órgano'
       WHEN p.few_bodies THEN 'Información insuficiente: la fuente publica menos de {MIN_BODIES} órganos (órgano agregado); la dependencia respecto de un órgano no es comparable'
       WHEN a.process_id IS NULL THEN 'Información insuficiente: adjudicatario sin NIF válido, sin órgano o fecha no plausible'
       WHEN d.tot < 10 THEN 'Información insuficiente: el proveedor tiene menos de 10 adjudicaciones en el año (todas las fuentes)'
       WHEN d.dep >= greatest(0.8, t.p90) THEN 'Concentración inusual: casi todas las adjudicaciones del proveedor proceden de este órgano'
       ELSE 'Sin señal' END,
  CASE WHEN d.tot IS NOT NULL THEN jsonb_build_object('adjudicaciones_proveedor_ano', d.tot, 'de_este_organo', d.k, 'dependencia', round(d.dep::numeric, 3)) END,
  CASE WHEN t.n IS NOT NULL THEN jsonb_build_object('grupo', 'proveedores con ≥ 10 adjudicaciones en el año (todas las fuentes)', 'proveedores', t.n,
       'p90_grupo', round(t.p90::numeric, 3), 'umbral_aplicado', round(greatest(0.8, t.p90)::numeric, 3)) END
FROM {S}.proc p LEFT JOIN a USING (process_id)
LEFT JOIN d ON d.source_id = a.source_id AND d.supplier_key = a.supplier_key AND d.year = a.year AND d.body_key = a.body_key
LEFT JOIN thr t ON t.year = a.year;
