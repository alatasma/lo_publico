-- Universo de emergencias de una fuente y año, con las mismas variables de entrada que el protocolo v1.
-- Solo lectura. No consulta signal ni score.
SELECT p.process_id, p.source_id, p.year, p.contract_type, p.procedure_code, p.cpv_main, p.body_key,
       p.urgency_code, p.date_ok, p.ref_date, p.ref_date_basis,
       sum(a.amount) FILTER (WHERE a.amount_ok) AS amount,
       coalesce(bool_and(coalesce(a.amount_ok, false)) FILTER (WHERE a.result_id IS NOT NULL), false) AS amount_complete,
       coalesce(array_agg(DISTINCT a.supplier_key) FILTER (WHERE a.supplier_identified), '{}') AS suppliers,
       count(a.result_id) AS n_award_rows
FROM {S}.proc p
LEFT JOIN {S}.aw a USING (process_id)
WHERE p.urgency_code = '3'
  AND p.date_ok AND p.ref_date >= DATE '2015-01-01'
  AND p.ref_date_basis IN ('adjudicacion','formalizacion')
  AND p.cpv_main IS NOT NULL
  AND p.source_id = %(source_id)s AND p.year = %(year)s
GROUP BY p.process_id, p.source_id, p.year, p.contract_type, p.procedure_code, p.cpv_main, p.body_key,
         p.urgency_code, p.date_ok, p.ref_date, p.ref_date_basis;
