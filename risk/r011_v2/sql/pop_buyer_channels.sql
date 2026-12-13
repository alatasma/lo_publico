-- Canales de cada grupo de comprador (grupo -> órganos), como buyer_channels.sql. Solo lectura.
WITH g AS (
  SELECT * FROM unnest(%(group_key)s::text[], %(body_key)s::text[]) AS g(group_key, body_key)
),
award_sources AS (
  SELECT DISTINCT g.group_key, a.source_id FROM g JOIN {S}.aw a ON a.body_key = g.body_key
)
SELECT g.group_key, p.source_id, min(p.ref_date) AS first_observed
FROM g JOIN {S}.proc p ON p.body_key = g.body_key AND p.date_ok
JOIN award_sources s ON s.group_key = g.group_key AND s.source_id = p.source_id
GROUP BY g.group_key, p.source_id;
