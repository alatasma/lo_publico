-- NIF declarado (normalizado) por órgano y número de entidades DIR3 que comparten ese NIF. Solo lectura.
-- Un NIF solo sustituye al body_key si el órgano declara exactamente uno y el NIF corresponde a una sola entidad DIR3.
WITH body_nif AS (
  SELECT DISTINCT p.body_key,
         regexp_replace(upper(regexp_replace(p.buyer_nif_declared, '[^A-Za-z0-9]', '', 'g')), '^ES(?=[A-Z0-9]{9}$)', '') AS nif
  FROM lp_rel.procurement_process p
  WHERE p.body_key = ANY(%(bodies)s)
),
valid AS (SELECT * FROM body_nif WHERE nif ~ '^[A-HJ-NP-SUVW][0-9]{7}[0-9A-J]$'),
nif_bodies AS (
  SELECT DISTINCT p.body_key,
         regexp_replace(upper(regexp_replace(p.buyer_nif_declared, '[^A-Za-z0-9]', '', 'g')), '^ES(?=[A-Z0-9]{9}$)', '') AS nif
  FROM lp_rel.procurement_process p
  WHERE regexp_replace(upper(regexp_replace(p.buyer_nif_declared, '[^A-Za-z0-9]', '', 'g')), '^ES(?=[A-Z0-9]{9}$)', '')
        IN (SELECT nif FROM valid)
),
nif_entities AS (
  SELECT n.nif, array_agg(DISTINCT c.entity_key) FILTER (WHERE c.entity_key IS NOT NULL) AS entities,
         array_agg(DISTINCT n.body_key) AS bodies
  FROM nif_bodies n LEFT JOIN lp_rel.contracting_body c USING (body_key)
  GROUP BY n.nif
),
per_body AS (
  SELECT b.body_key, coalesce(array_agg(DISTINCT v.nif) FILTER (WHERE v.nif IS NOT NULL), '{}') AS nifs
  FROM (SELECT unnest(%(bodies)s::text[]) AS body_key) b
  LEFT JOIN valid v USING (body_key)
  GROUP BY b.body_key
)
SELECT pb.body_key, pb.nifs,
       coalesce(e.entities, '{}') AS nif_entities,
       coalesce(e.bodies, '{}') AS nif_bodies
FROM per_body pb
LEFT JOIN nif_entities e ON cardinality(pb.nifs) = 1 AND e.nif = pb.nifs[1];
