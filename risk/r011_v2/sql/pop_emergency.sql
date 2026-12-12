-- Expedientes de emergencia: hechos del expediente y estado R011 v1 almacenado. Solo lectura.
SELECT p.process_id, p.source_id, p.year, p.procedure_code, p.contract_type, p.region_code, p.urgency_code,
       p.date_ok, p.ref_date, p.ref_date_basis, p.body_key, p.cpv_main,
       s.status AS v1_status, s.evidence AS v1_evidence
FROM {S}.proc p
JOIN {S}.signal s ON s.process_id = p.process_id AND s.indicator = 'R011'
WHERE p.urgency_code = '3';
