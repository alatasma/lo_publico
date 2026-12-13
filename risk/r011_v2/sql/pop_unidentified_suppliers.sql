-- Adjudicatarios sin CIF válido de los expedientes de emergencia (release), como en process_suppliers.sql. Solo lectura.
SELECT r.process_id, rs.supplier_key,
       (coalesce(s.nif, '') ~ '^U[0-9]{7}'
        OR EXISTS (SELECT 1 FROM unnest(s.names) n
                   WHERE n ~* '(^|[^A-Z])(U\.?T\.?E\.?)([^A-Z]|$)|uni[oó]n temporal')) AS is_ute
FROM lp_rel.tender_result r
JOIN lp_rel.result_supplier rs USING (result_id)
LEFT JOIN lp_rel.supplier s USING (supplier_key)
WHERE r.process_id = ANY(%(process_ids)s)
  AND r.result_kind IN ('adjudicado','formalizado') AND NOT r.is_exact_duplicate
  AND s.nif_kind IS DISTINCT FROM 'cif_valid'
GROUP BY r.process_id, rs.supplier_key, s.nif, s.names;
