-- Población no urgente (tramitación distinta de 3 o ausente): estado R011 v1 almacenado, agregado por segmento. Solo lectura.
-- En v2 su estado se decide solo por la tramitación (process_precheck), sin consultar historial.
SELECT p.source_id, p.year, p.procedure_code, p.contract_type, p.region_code, p.urgency_code, s.status AS v1_status,
       count(*) AS n
FROM {S}.proc p
JOIN {S}.signal s ON s.process_id = p.process_id AND s.indicator = 'R011'
WHERE p.urgency_code IS DISTINCT FROM '3'
GROUP BY 1, 2, 3, 4, 5, 6, 7;
