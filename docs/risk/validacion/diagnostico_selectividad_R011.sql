-- Auditoría de selectividad de controles R011 (solo lectura).
-- Los process_id se deben obtener del mapeo único de cohorte A; no se presuponen.
-- Ejecutar:
-- psql -X -v ON_ERROR_STOP=1 -v schema_name=ESQUEMA_041 \
--   -v va01_process_id=ID_VA01 -v va02_process_id=ID_VA02 \
--   -v va03_process_id=ID_VA03 -v va04_process_id=ID_VA04 \
--   -f docs/risk/validacion/diagnostico_selectividad_R011.sql
--
-- No consulta score ni señales para seleccionar/contar candidatos.
-- Los recuentos son acumulativos: cada columna añade un filtro al anterior.
-- IMPORTANTE: el esquema actual no contiene un indicador de cobertura temporal de la fuente;
-- por tanto, esta consulta NO puede certificar que la ventana histórica de 3 años esté completa.

SELECT format($query$
WITH known_positive(process_id) AS (
  VALUES (%L::text), (%L::text), (%L::text), (%L::text)
),
positive_targets(case_id, process_id) AS (
  VALUES ('VA-03'::text, %L::text), ('VA-04'::text, %L::text)
),
process_stats AS (
  SELECT p.process_id, p.source_id, p.body_key, p.contract_type,
         p.procedure_code, p.urgency_code, p.cpv_main, p.ref_date,
         p.ref_date_basis, p.year,
         sum(a.amount) FILTER (WHERE a.amount_ok) AS amount,
         coalesce(bool_and(coalesce(a.amount_ok, false))
           FILTER (WHERE a.result_id IS NOT NULL), false) AS amount_complete,
         count(DISTINCT a.supplier_key)
           FILTER (WHERE a.supplier_identified) AS supplier_rows,
         array_agg(DISTINCT a.supplier_key)
           FILTER (WHERE a.supplier_identified) AS suppliers
  FROM %I.proc p
  LEFT JOIN %I.aw a USING (process_id)
  WHERE p.urgency_code = '3'
    AND p.date_ok AND p.ref_date >= DATE '2015-01-01'
    AND p.ref_date_basis IN ('adjudicacion','formalizacion')
    AND p.cpv_main IS NOT NULL
  GROUP BY p.process_id, p.source_id, p.body_key, p.contract_type,
           p.procedure_code, p.urgency_code, p.cpv_main, p.ref_date,
           p.ref_date_basis, p.year
),
positive_attrs AS (
  SELECT t.case_id, ps.*
  FROM positive_targets t
  JOIN process_stats ps USING (process_id)
),
counts AS (
  SELECT p.case_id, p.process_id AS positive_process_id,
         p.source_id AS positive_source_id, p.year AS positive_year,
         p.contract_type AS positive_contract_type,
         p.procedure_code AS positive_procedure_code,
         left(p.cpv_main, 2) AS positive_cpv_division,
         p.amount AS positive_amount,
         p.amount_complete AS positive_amount_complete,
         p.supplier_rows AS positive_supplier_rows,
         count(c.process_id) AS n_emergency_valid_date_cpv,
         count(c.process_id) FILTER (
           WHERE c.source_id = p.source_id AND c.year = p.year
         ) AS n_after_source_year,
         count(c.process_id) FILTER (
           WHERE c.source_id = p.source_id AND c.year = p.year
             AND c.contract_type IS NOT DISTINCT FROM p.contract_type
         ) AS n_after_contract_type,
         count(c.process_id) FILTER (
           WHERE c.source_id = p.source_id AND c.year = p.year
             AND c.contract_type IS NOT DISTINCT FROM p.contract_type
             AND c.procedure_code IS NOT DISTINCT FROM p.procedure_code
         ) AS n_after_procedure,
         count(c.process_id) FILTER (
           WHERE c.source_id = p.source_id AND c.year = p.year
             AND c.contract_type IS NOT DISTINCT FROM p.contract_type
             AND c.procedure_code IS NOT DISTINCT FROM p.procedure_code
             AND left(c.cpv_main, 2) = left(p.cpv_main, 2)
         ) AS n_after_cpv_division,
         count(c.process_id) FILTER (
           WHERE c.source_id = p.source_id AND c.year = p.year
             AND c.contract_type IS NOT DISTINCT FROM p.contract_type
             AND c.procedure_code IS NOT DISTINCT FROM p.procedure_code
             AND left(c.cpv_main, 2) = left(p.cpv_main, 2)
             AND c.body_key IS NOT NULL AND p.body_key IS NOT NULL
             AND c.body_key <> p.body_key
         ) AS n_after_different_buyer,
         count(c.process_id) FILTER (
           WHERE c.source_id = p.source_id AND c.year = p.year
             AND c.contract_type IS NOT DISTINCT FROM p.contract_type
             AND c.procedure_code IS NOT DISTINCT FROM p.procedure_code
             AND left(c.cpv_main, 2) = left(p.cpv_main, 2)
             AND c.body_key IS NOT NULL AND p.body_key IS NOT NULL
             AND c.body_key <> p.body_key
             AND p.amount_complete AND p.amount > 0
             AND c.amount_complete
             AND c.amount BETWEEN p.amount / 3 AND p.amount * 3
         ) AS n_after_amount,
         count(c.process_id) FILTER (
           WHERE c.source_id = p.source_id AND c.year = p.year
             AND c.contract_type IS NOT DISTINCT FROM p.contract_type
             AND c.procedure_code IS NOT DISTINCT FROM p.procedure_code
             AND left(c.cpv_main, 2) = left(p.cpv_main, 2)
             AND c.body_key IS NOT NULL AND p.body_key IS NOT NULL
             AND c.body_key <> p.body_key
             AND p.amount_complete AND p.amount > 0
             AND c.amount_complete
             AND c.amount BETWEEN p.amount / 3 AND p.amount * 3
             AND c.supplier_rows > 0 AND p.supplier_rows > 0
         ) AS n_after_identified_suppliers,
         count(c.process_id) FILTER (
           WHERE c.source_id = p.source_id AND c.year = p.year
             AND c.contract_type IS NOT DISTINCT FROM p.contract_type
             AND c.procedure_code IS NOT DISTINCT FROM p.procedure_code
             AND left(c.cpv_main, 2) = left(p.cpv_main, 2)
             AND c.body_key IS NOT NULL AND p.body_key IS NOT NULL
             AND c.body_key <> p.body_key
             AND p.amount_complete AND p.amount > 0
             AND c.amount_complete
             AND c.amount BETWEEN p.amount / 3 AND p.amount * 3
             AND c.supplier_rows > 0 AND p.supplier_rows > 0
             AND NOT EXISTS (
               SELECT 1 FROM unnest(c.suppliers) cs(supplier_key)
               JOIN unnest(p.suppliers) ps(supplier_key) USING (supplier_key)
             )
         ) AS n_after_disjoint_suppliers
  FROM positive_attrs p
  LEFT JOIN process_stats c
    ON c.process_id <> p.process_id
   AND NOT EXISTS (SELECT 1 FROM known_positive k WHERE k.process_id = c.process_id)
  GROUP BY p.case_id, p.process_id, p.source_id, p.year, p.contract_type,
           p.procedure_code, p.cpv_main, p.amount, p.amount_complete, p.supplier_rows
)
SELECT *,
       false AS history_window_completeness_verifiable_from_run_schema,
       'La ejecución conserva adjudicaciones observadas, pero no acredita desde qué fecha la fuente está completa'
         AS history_coverage_limitation
FROM counts
ORDER BY case_id;
$query$,
      -- Orden de argumentos = orden de aparición de los marcadores en la plantilla:
      -- 4 x %L (known_positive), 2 x %L (positive_targets), 2 x %I (proc, aw).
      :'va01_process_id', :'va02_process_id',
      :'va03_process_id', :'va04_process_id',
      :'va03_process_id', :'va04_process_id',
      :'schema_name', :'schema_name') \gexec
