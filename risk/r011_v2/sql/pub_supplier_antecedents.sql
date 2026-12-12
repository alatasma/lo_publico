-- Antecedentes relevantes de cada (expediente de emergencia evaluable, proveedor identificado), para explicar el estado
-- en la webapp. Misma ventana y mismos filtros que pop_supplier_history_groups.sql (regla oficial DIR3 estricto).
-- Relevante = mismo órgano, mismo grupo de comprador o misma división CPV. Devuelve los %(top)s más recientes y el total.
-- Solo lectura.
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
),
ant AS (
  SELECT DISTINCT ON (cs.process_id, cs.supplier_key, h.process_id)
         cs.process_id, cs.supplier_key, h.process_id AS ant_process_id, h.ref_date AS ant_ref_date,
         h.source_id AS ant_source_id,
         (h.body_key = cs.body_key OR hb.body_key IS NOT NULL) AS same_buyer,
         (left(h.cpv_main, 2) = left(cs.cpv_main, 2)) AS same_cpv
  FROM cs
  JOIN {S}.aw h
    ON h.supplier_key = cs.supplier_key
   AND h.process_id <> cs.process_id
   AND h.ref_date < cs.ref_date
   AND h.ref_date >= cs.ref_date - INTERVAL '3 years'
   AND h.date_ok
   AND h.ref_date_basis IN ('adjudicacion','formalizacion')
   AND h.supplier_identified
  LEFT JOIN gm hb ON hb.body_key = h.body_key AND hb.group_key = cs.group_key
  WHERE h.body_key = cs.body_key OR hb.body_key IS NOT NULL OR left(h.cpv_main, 2) = left(cs.cpv_main, 2)
  ORDER BY cs.process_id, cs.supplier_key, h.process_id
),
ranked AS (
  SELECT ant.*, row_number() OVER w AS rn, count(*) OVER (PARTITION BY process_id, supplier_key) AS total
  FROM ant
  WINDOW w AS (PARTITION BY process_id, supplier_key ORDER BY ant_ref_date DESC, ant_process_id)
)
SELECT process_id, supplier_key, total,
       jsonb_agg(jsonb_build_object('process_id', ant_process_id, 'ref_date', ant_ref_date, 'source_id', ant_source_id,
                                    'same_buyer', same_buyer, 'same_cpv', same_cpv) ORDER BY rn) AS items
FROM ranked
WHERE rn <= %(top)s
GROUP BY process_id, supplier_key, total;
