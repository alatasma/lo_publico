-- Historial de un proveedor antes de un expediente, con la lógica de ventana de R011 (solo lectura).
-- Igual que R011 v1 y además: mismo comprador normalizado (conjunto de órganos) y detalle de antecedentes.
SELECT count(DISTINCT h.process_id) AS prior_total,
       count(DISTINCT h.process_id) FILTER (WHERE h.cpv_main IS NOT NULL) AS prior_cpv_known,
       count(DISTINCT h.process_id) FILTER (WHERE h.body_key = %(body_key)s) AS prior_same_body,
       count(DISTINCT h.process_id) FILTER (WHERE h.body_key = ANY(%(buyer_bodies)s)) AS prior_same_buyer_key,
       count(DISTINCT h.process_id) FILTER (WHERE left(h.cpv_main, 2) = left(%(cpv_main)s, 2)) AS prior_same_cpv,
       count(DISTINCT h.body_key) AS prior_distinct_bodies,
       min(h.ref_date) AS oldest_prior,
       coalesce(jsonb_agg(DISTINCT jsonb_build_object('process_id', h.process_id, 'ref_date', h.ref_date,
                'source_id', h.source_id, 'body_key', h.body_key, 'cpv_main', h.cpv_main))
                FILTER (WHERE h.process_id IS NOT NULL), '[]') AS priors
FROM {S}.aw h
WHERE h.supplier_key = %(supplier_key)s
  AND h.process_id <> %(process_id)s
  AND h.ref_date < %(ref_date)s
  AND h.ref_date >= %(ref_date)s::date - INTERVAL '3 years'
  AND h.date_ok
  AND h.ref_date_basis IN ('adjudicacion','formalizacion')
  AND h.supplier_identified;
