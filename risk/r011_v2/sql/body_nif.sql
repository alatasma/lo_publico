-- NIF declarado (normalizado) y entidad DIR3 de cada órgano, con los órganos que comparten comprador. Solo lectura.
-- Regla oficial (DIR3 estricto): dos órganos son el mismo comprador solo si declaran el mismo NIF único
-- y la misma entidad DIR3 enlazada desde la fuente (entity_link_basis = 'fuente_dir3_unico').
-- nif_entities / nif_bodies: regla anterior por NIF (PR #10), solo como referencia histórica.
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
nif_dir3_bodies AS (
  SELECT n.nif, c.entity_key, array_agg(DISTINCT n.body_key) AS bodies
  FROM nif_bodies n JOIN lp_rel.contracting_body c USING (body_key)
  WHERE c.entity_link_basis = 'fuente_dir3_unico'
  GROUP BY n.nif, c.entity_key
),
per_body AS (
  SELECT b.body_key, coalesce(array_agg(DISTINCT v.nif) FILTER (WHERE v.nif IS NOT NULL), '{}') AS nifs
  FROM (SELECT unnest(%(bodies)s::text[]) AS body_key) b
  LEFT JOIN valid v USING (body_key)
  GROUP BY b.body_key
)
SELECT pb.body_key, pb.nifs, c.entity_key, c.entity_link_basis,
       coalesce(d.bodies, '{}') AS dir3_bodies,
       coalesce(e.entities, '{}') AS nif_entities,
       coalesce(e.bodies, '{}') AS nif_bodies
FROM per_body pb
LEFT JOIN lp_rel.contracting_body c USING (body_key)
LEFT JOIN nif_entities e ON cardinality(pb.nifs) = 1 AND e.nif = pb.nifs[1]
LEFT JOIN nif_dir3_bodies d ON cardinality(pb.nifs) = 1 AND d.nif = pb.nifs[1]
                           AND d.entity_key = c.entity_key AND c.entity_link_basis = 'fuente_dir3_unico';
