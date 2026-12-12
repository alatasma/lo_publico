-- Adjudicatarios de un expediente según la release (todas las posiciones, no solo el primer CIF). Solo lectura.
-- identified = CIF válido (mismo criterio que la ejecución IRC). is_ute = NIF con letra U o nombre con «UTE»/«unión temporal».
SELECT rs.supplier_key, s.nif, s.nif_kind, s.key_basis,
       (s.nif_kind = 'cif_valid') AS identified,
       (coalesce(s.nif, '') ~ '^U[0-9]{7}'
        OR EXISTS (SELECT 1 FROM unnest(s.names) n
                   WHERE n ~* '(^|[^A-Z])(U\.?T\.?E\.?)([^A-Z]|$)|uni[oó]n temporal')) AS is_ute,
       (s.names)[1:3] AS names,
       count(*) AS award_rows
FROM lp_rel.tender_result r
JOIN lp_rel.result_supplier rs USING (result_id)
LEFT JOIN lp_rel.supplier s USING (supplier_key)
WHERE r.process_id = %(process_id)s
  AND r.result_kind IN ('adjudicado','formalizado') AND NOT r.is_exact_duplicate
GROUP BY rs.supplier_key, s.nif, s.nif_kind, s.key_basis, s.names
ORDER BY rs.supplier_key;
