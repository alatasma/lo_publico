-- Variante de pop_supplier_history.sql con grupos de comprador explícitos (análisis de sensibilidad). Solo lectura.
-- prior_same_buyer_key: el órgano del antecedente pertenece al mismo grupo que el órgano del expediente.
WITH t AS (
  SELECT * FROM unnest(%(process_id)s::text[], %(ref_date)s::date[], %(body_key)s::text[],
                       %(cpv_main)s::text[], %(group_key)s::text[])
         AS t(process_id, ref_date, body_key, cpv_main, group_key)
),
gm AS MATERIALIZED (
  SELECT DISTINCT * FROM unnest(%(map_group)s::text[], %(map_body)s::text[]) AS gm(group_key, body_key)
),
cs AS (
  SELECT DISTINCT t.*, a.supplier_key
  FROM t JOIN {S}.aw a ON a.process_id = t.process_id AND a.supplier_identified
)
SELECT cs.process_id, cs.supplier_key,
       count(DISTINCT h.process_id) AS prior_total,
       count(DISTINCT h.process_id) FILTER (WHERE h.cpv_main IS NOT NULL) AS prior_cpv_known,
       count(DISTINCT h.process_id) FILTER (WHERE h.body_key = cs.body_key) AS prior_same_body,
       count(DISTINCT h.process_id) FILTER (WHERE hb.body_key IS NOT NULL) AS prior_same_buyer_key,
       count(DISTINCT h.process_id) FILTER (WHERE left(h.cpv_main, 2) = left(cs.cpv_main, 2)) AS prior_same_cpv
FROM cs
LEFT JOIN {S}.aw h
  ON h.supplier_key = cs.supplier_key
 AND h.process_id <> cs.process_id
 AND h.ref_date < cs.ref_date
 AND h.ref_date >= cs.ref_date - INTERVAL '3 years'
 AND h.date_ok
 AND h.ref_date_basis IN ('adjudicacion','formalizacion')
 AND h.supplier_identified
LEFT JOIN gm hb ON hb.body_key = h.body_key AND hb.group_key = cs.group_key
GROUP BY cs.process_id, cs.supplier_key;
