-- 0008 — Resumen por territorio con recuentos INTERNOS de fuentes autonómicas incorporadas pero no publicables (solo cifras agregadas).
CREATE MATERIALIZED VIEW IF NOT EXISTS lp_public_v2.mv_region_summary2 AS
WITH pub AS (SELECT source_id FROM lp_public.policy_source WHERE status = 'AUTORIZADO'),
reg AS (SELECT p.region_code, p.source_id, count(*) n FROM lp_rel.procurement_process p
        WHERE p.source_id NOT LIKE 'placsp%' GROUP BY 1, 2)
SELECT c.code, c.name, c.nuts2,
       coalesce((SELECT sum(n) FROM reg WHERE reg.region_code = c.code AND reg.source_id IN (SELECT source_id FROM pub)), 0)::bigint AS published_processes,
       (SELECT array_agg(source_id ORDER BY source_id) FROM reg WHERE reg.region_code = c.code AND reg.source_id IN (SELECT source_id FROM pub)) AS published_sources,
       coalesce((SELECT sum(n) FROM reg WHERE reg.region_code = c.code AND reg.source_id NOT IN (SELECT source_id FROM pub)), 0)::bigint AS internal_regional_processes,
       (SELECT array_agg(source_id ORDER BY source_id) FROM reg WHERE reg.region_code = c.code AND reg.source_id NOT IN (SELECT source_id FROM pub)) AS internal_regional_sources,
       (SELECT sum(entries) FROM lp_ref.placsp_region_summary s WHERE s.ccaa = c.code)::bigint AS internal_placsp_entries
FROM lp_ref.ccaa c WITH NO DATA;
GRANT SELECT ON lp_public_v2.mv_region_summary2 TO lopublico_app;
