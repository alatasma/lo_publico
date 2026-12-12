-- Adjudicaciones utilizables como historial de R011 por fuente y año (solo lectura).
-- Utilizable = fecha válida de adjudicación/formalización y proveedor identificado; sectorial = además con CPV.
SELECT source_id, year,
       count(*) AS awards,
       count(*) FILTER (WHERE date_ok AND ref_date_basis IN ('adjudicacion','formalizacion') AND supplier_identified) AS usable_buyer,
       count(*) FILTER (WHERE date_ok AND ref_date_basis IN ('adjudicacion','formalizacion') AND supplier_identified
                          AND cpv_main IS NOT NULL) AS usable_sector
FROM {S}.aw
WHERE year BETWEEN %(y0)s AND %(y1)s
GROUP BY source_id, year
ORDER BY source_id, year;
