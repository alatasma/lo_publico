-- Pares órgano-NIF declarado válido y entidad DIR3 de cada órgano, para toda la release. Solo lectura.
-- Misma normalización que body_nif.sql.
WITH bn AS (
  SELECT DISTINCT p.body_key,
         regexp_replace(upper(regexp_replace(p.buyer_nif_declared, '[^A-Za-z0-9]', '', 'g')), '^ES(?=[A-Z0-9]{9}$)', '') AS nif
  FROM lp_rel.procurement_process p
  WHERE p.body_key IS NOT NULL AND p.buyer_nif_declared IS NOT NULL
)
SELECT bn.body_key, bn.nif, c.entity_key, c.entity_link_basis
FROM bn LEFT JOIN lp_rel.contracting_body c USING (body_key)
WHERE bn.nif ~ '^[A-HJ-NP-SUVW][0-9]{7}[0-9A-J]$';
