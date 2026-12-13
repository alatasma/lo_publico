-- Cobertura por fuente y año a nivel de expediente (solo lectura).
-- disponible: expediente en la ejecución; fecha_valida: date_ok; base_adjudicacion: fecha de adjudicación/formalización;
-- con_proveedor: al menos una adjudicación con CIF válido; con_cpv: cpv_main con división numérica;
-- util_comprador: utilizable como antecedente del mismo comprador (fecha válida, base de adjudicación, proveedor identificado);
-- util_sector: además con CPV (antecedente sectorial).
WITH a AS (
  SELECT process_id, bool_or(supplier_identified) AS ident
  FROM {S}.aw GROUP BY process_id
)
SELECT p.source_id, p.year,
       count(*) AS disponibles,
       count(*) FILTER (WHERE p.date_ok) AS fecha_valida,
       count(*) FILTER (WHERE p.date_ok AND p.ref_date_basis IN ('adjudicacion','formalizacion')) AS base_adjudicacion,
       count(*) FILTER (WHERE a.ident) AS con_proveedor,
       count(*) FILTER (WHERE p.cpv_main ~ '^[0-9]{2}') AS con_cpv,
       count(*) FILTER (WHERE p.date_ok AND p.ref_date_basis IN ('adjudicacion','formalizacion') AND a.ident) AS util_comprador,
       count(*) FILTER (WHERE p.date_ok AND p.ref_date_basis IN ('adjudicacion','formalizacion') AND a.ident
                          AND p.cpv_main ~ '^[0-9]{2}') AS util_sector,
       count(*) FILTER (WHERE p.urgency_code = '3') AS emergencias
FROM {S}.proc p LEFT JOIN a USING (process_id)
WHERE p.year BETWEEN 2012 AND 2026
GROUP BY p.source_id, p.year
ORDER BY p.source_id, p.year;
