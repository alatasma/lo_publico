-- Resumen INTERNO de PLACSP por comunidad (solo recuentos agregados; PLACSP sigue PENDIENTE de autorización de redistribución).
-- Regla de asignación: 1) provincia del código postal del comprador; 2) si falta, NUTS2 del lugar de ejecución; 3) 'desconocida'.
DROP TABLE IF EXISTS lp_ref.placsp_region_summary_new;
CREATE TABLE lp_ref.placsp_region_summary_new AS
WITH li AS (SELECT DISTINCT ON (source_id, entry_id) source_id, entry_id, buyer_postal_zone, execution_nuts, left(updated,4) y
            FROM lp_mirror_v3.idx WHERE kind = 'entry' AND source_id LIKE 'placsp%' ORDER BY source_id, entry_id, updated DESC NULLS LAST),
r AS (SELECT li.*, coalesce(pr.ccaa_code, c2.code) AS ccaa,
             CASE WHEN pr.ccaa_code IS NOT NULL THEN 'provincia_comprador' WHEN c2.code IS NOT NULL THEN 'nuts_ejecucion' END AS basis
      FROM li LEFT JOIN lp_ref.province pr ON pr.ine = left(regexp_replace(li.buyer_postal_zone, '\D', '', 'g'), 2)
                                           AND length(regexp_replace(li.buyer_postal_zone, '\D', '', 'g')) = 5
              LEFT JOIN lp_ref.ccaa c2 ON c2.nuts2 = left(li.execution_nuts, 4))
SELECT coalesce(ccaa, '??') ccaa, source_id, basis, count(*) entries, min(y) y_min, max(y) y_max, now() computed_at FROM r GROUP BY 1, 2, 3;
DROP TABLE IF EXISTS lp_ref.placsp_region_summary;
ALTER TABLE lp_ref.placsp_region_summary_new RENAME TO placsp_region_summary;
