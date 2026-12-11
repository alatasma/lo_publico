-- Localizador de los cuatro casos de cohorte A en lp_rel.
-- Solo lectura. Devuelve todos los candidatos por expediente/código externo;
-- no elige automáticamente si hay colisiones.
BEGIN;
SET TRANSACTION READ ONLY;

WITH known_cases(case_id, external_ref) AS (
  VALUES
    ('VA-01', '25CON/2013'),
    ('VA-02', 'S20142'),
    ('VA-03', 'E/019/20'),
    ('VA-04', '2.20/04110.0055')
),
matches AS (
  SELECT c.case_id, c.external_ref, p.process_id, p.source_id, p.folder_id,
         p.title, p.urgency_code, p.cpv_main, p.first_call_notice_date,
         p.first_notice_any_date, p.link
  FROM known_cases c
  LEFT JOIN lp_rel.procurement_process p
    ON regexp_replace(upper(coalesce(p.folder_id, '')), '[^A-Z0-9]', '', 'g')
       = regexp_replace(upper(c.external_ref), '[^A-Z0-9]', '', 'g')
    OR EXISTS (
      SELECT 1
      FROM lp_rel.tender_result r
      WHERE r.process_id = p.process_id
        AND regexp_replace(upper(coalesce(r.contract_number, '')), '[^A-Z0-9]', '', 'g')
            = regexp_replace(upper(c.external_ref), '[^A-Z0-9]', '', 'g')
    )
)
SELECT m.case_id, m.external_ref, m.process_id, m.source_id, m.folder_id,
       m.title, m.urgency_code, m.cpv_main, m.first_call_notice_date,
       m.first_notice_any_date,
       min(r.award_date) AS award_date, min(r.contract_issue_date) AS contract_issue_date,
       array_agg(DISTINCT r.contract_number) FILTER (WHERE r.contract_number IS NOT NULL) AS contract_numbers,
       m.link
FROM matches m
LEFT JOIN lp_rel.tender_result r
  ON r.process_id = m.process_id
 AND (
   regexp_replace(upper(coalesce(r.contract_number, '')), '[^A-Z0-9]', '', 'g')
   = regexp_replace(upper(m.external_ref), '[^A-Z0-9]', '', 'g')
   OR r.contract_number IS NULL
 )
GROUP BY m.case_id, m.external_ref, m.process_id, m.source_id, m.folder_id,
         m.title, m.urgency_code, m.cpv_main, m.first_call_notice_date,
         m.first_notice_any_date, m.link
ORDER BY m.case_id, m.source_id, m.process_id;

COMMIT;
