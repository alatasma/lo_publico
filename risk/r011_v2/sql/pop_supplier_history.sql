-- Historial de cada (expediente de emergencia, proveedor identificado) con la ventana de R011 (solo lectura).
-- Regla anterior por NIF (PR #10), solo referencia histórica y sensibilidad: el órgano del antecedente declaró el NIF del comprador.
WITH t AS (
  SELECT * FROM unnest(%(process_id)s::text[], %(ref_date)s::date[], %(body_key)s::text[],
                       %(cpv_main)s::text[], %(buyer_nif)s::text[])
         AS t(process_id, ref_date, body_key, cpv_main, buyer_nif)
),
cs AS (
  SELECT DISTINCT t.*, a.supplier_key
  FROM t JOIN {S}.aw a ON a.process_id = t.process_id AND a.supplier_identified
),
bn AS MATERIALIZED (
  SELECT DISTINCT p.body_key,
         regexp_replace(upper(regexp_replace(p.buyer_nif_declared, '[^A-Za-z0-9]', '', 'g')), '^ES(?=[A-Z0-9]{9}$)', '') AS nif
  FROM lp_rel.procurement_process p
  WHERE p.body_key IS NOT NULL AND p.buyer_nif_declared IS NOT NULL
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
LEFT JOIN bn hb ON hb.body_key = h.body_key AND hb.nif = cs.buyer_nif
GROUP BY cs.process_id, cs.supplier_key;
