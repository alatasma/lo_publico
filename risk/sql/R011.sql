-- R011 Candidato diagnóstico: novedad de proveedor en contratación de emergencia.
-- NO forma parte del IRC compuesto: requiere validación externa y revisión de falsos positivos.
-- Solo mira adjudicaciones observadas antes de la fecha del procedimiento (ventana de 3 años).
WITH current_supplier AS (
  SELECT DISTINCT ON (w.process_id, w.supplier_key)
         w.process_id, w.supplier_key, w.body_key, w.cpv_main,
         left(w.cpv_main, 2) AS cpv_division, w.ref_date
  FROM {S}.aw w JOIN {S}.proc p ON p.process_id = w.process_id AND p.urgency_code = '3'
  WHERE w.supplier_identified AND w.body_key IS NOT NULL AND w.cpv_main IS NOT NULL
    AND w.date_ok AND w.ref_date_basis IN ('adjudicacion','formalizacion')
  ORDER BY w.process_id, w.supplier_key, w.ref_date, w.result_id
),
history AS (
  SELECT c.process_id, c.supplier_key,
         count(DISTINCT h.process_id) AS prior_total,
         count(DISTINCT h.process_id) FILTER (WHERE h.cpv_main IS NOT NULL) AS prior_cpv_known,
         count(DISTINCT h.process_id) FILTER (WHERE h.body_key = c.body_key) AS prior_same_buyer,
         count(DISTINCT h.process_id) FILTER (WHERE left(h.cpv_main, 2) = c.cpv_division) AS prior_same_cpv
  FROM current_supplier c
  LEFT JOIN {S}.aw h
    ON h.supplier_key = c.supplier_key
   AND h.process_id <> c.process_id
   AND h.ref_date < c.ref_date
   AND h.ref_date >= c.ref_date - INTERVAL '3 years'
   AND h.date_ok
   AND h.ref_date_basis IN ('adjudicacion','formalizacion')
   AND h.supplier_identified
  GROUP BY c.process_id, c.supplier_key
),
process_signal AS (
  SELECT process_id, count(*) AS identified_suppliers,
         count(*) FILTER (WHERE prior_same_buyer = 0 AND prior_same_cpv = 0
                            AND prior_total = prior_cpv_known) AS new_suppliers,
         count(*) FILTER (WHERE prior_same_buyer = 0 AND prior_same_cpv = 0
                            AND prior_total > prior_cpv_known) AS unresolved_suppliers
  FROM history GROUP BY process_id
),
peer AS (
  SELECT p.source_id, p.year, left(p.cpv_main, 2) AS cpv_division,
         count(*) FILTER (WHERE coalesce(s.identified_suppliers, 0) > 0
                            AND coalesce(s.unresolved_suppliers, 0) = 0) AS evaluable_emergency_processes,
         count(*) FILTER (WHERE s.new_suppliers > 0
                            AND coalesce(s.unresolved_suppliers, 0) = 0) AS processes_with_new_supplier
  FROM {S}.proc p
  LEFT JOIN process_signal s USING (process_id)
  WHERE p.urgency_code = '3'
    AND p.date_ok AND p.ref_date >= DATE '2015-01-01'
    AND p.ref_date_basis IN ('adjudicacion','formalizacion')
    AND p.cpv_main IS NOT NULL
  GROUP BY p.source_id, p.year, left(p.cpv_main, 2)
)
INSERT INTO {S}.signal
SELECT p.process_id, 'R011',
  CASE
    WHEN p.urgency_code IS NULL THEN 'no_evaluable'
    WHEN p.urgency_code IN ('1','2') THEN 'no_aplica'
    WHEN p.urgency_code <> '3' THEN 'no_evaluable'
    WHEN NOT p.date_ok OR p.ref_date < DATE '2015-01-01'
      OR p.ref_date_basis NOT IN ('adjudicacion','formalizacion')
      OR p.body_key IS NULL OR p.cpv_main IS NULL THEN 'no_evaluable'
    WHEN coalesce(s.identified_suppliers, 0) = 0 THEN 'no_evaluable'
    WHEN s.new_suppliers > 0 THEN 'activada'
    WHEN s.unresolved_suppliers > 0 THEN 'no_evaluable'
    ELSE 'no_activada'
  END,
  CASE WHEN p.urgency_code = '3' AND p.date_ok AND p.ref_date >= DATE '2015-01-01'
             AND p.ref_date_basis IN ('adjudicacion','formalizacion')
             AND p.body_key IS NOT NULL AND p.cpv_main IS NOT NULL
             AND s.identified_suppliers > 0 AND s.new_suppliers > 0
       THEN round((s.new_suppliers::numeric / s.identified_suppliers), 4)::float8 END,
  CASE
    WHEN p.urgency_code IS NULL THEN 'Información insuficiente: no consta el tipo de tramitación'
    WHEN p.urgency_code IN ('1','2') THEN 'No aplica: la regla solo evalúa expedientes de emergencia'
    WHEN p.urgency_code <> '3' THEN 'Información insuficiente: código de tramitación no reconocido'
    WHEN NOT p.date_ok OR p.ref_date < DATE '2015-01-01'
      OR p.ref_date_basis NOT IN ('adjudicacion','formalizacion')
      OR p.body_key IS NULL OR p.cpv_main IS NULL THEN 'Información insuficiente: falta una ventana histórica completa, fecha de adjudicación/formalización, órgano o CPV'
    WHEN coalesce(s.identified_suppliers, 0) = 0 THEN 'Información insuficiente: no hay adjudicatario identificado por CIF válido'
    WHEN s.new_suppliers > 0 THEN 'Patrón que merece revisión: al menos un proveedor no tiene adjudicaciones observadas del comprador ni de la división CPV en los 3 años anteriores'
    WHEN s.unresolved_suppliers > 0 THEN 'Información insuficiente: parte del historial previo del proveedor carece de CPV y no permite evaluar su trayectoria sectorial'
    ELSE 'Sin señal: los proveedores identificados tienen trayectoria observada en el comprador o en la división CPV'
  END,
  CASE WHEN s.identified_suppliers IS NOT NULL THEN
    jsonb_build_object('proveedores_identificados', s.identified_suppliers,
                       'proveedores_sin_historial_observado_3a', s.new_suppliers,
                       'proveedores_con_historial_cpv_incompleto', s.unresolved_suppliers,
                       'ventana_anios', 3, 'division_cpv', left(p.cpv_main, 2),
                       'urgency_code', p.urgency_code) END,
  CASE WHEN q.evaluable_emergency_processes > 0 THEN
    jsonb_build_object('grupo', 'fuente × año × división CPV (tramitación de emergencia)',
                       'expedientes_emergencia_evaluables', q.evaluable_emergency_processes,
                       'expedientes_con_proveedor_nuevo', q.processes_with_new_supplier,
                       'proporcion_grupo', round((q.processes_with_new_supplier::numeric / q.evaluable_emergency_processes), 3)) END
FROM {S}.proc p
LEFT JOIN process_signal s USING (process_id)
LEFT JOIN peer q ON q.source_id = p.source_id AND q.year = p.year
               AND q.cpv_division = left(p.cpv_main, 2);
