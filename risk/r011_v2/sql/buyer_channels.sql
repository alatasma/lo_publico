-- Canales de adjudicación de un comprador (conjunto de órganos) y primera fecha observada. Solo lectura.
-- Solo cuentan las fuentes que contienen adjudicaciones en la ejecución (se excluyen, p. ej., consultas preliminares).
WITH award_sources AS (
  SELECT DISTINCT a.source_id FROM {S}.aw a WHERE a.body_key = ANY(%(bodies)s)
)
SELECT source_id, min(first_observed) AS first_observed, sum(n) AS processes,
       jsonb_object_agg(year, n ORDER BY year) AS per_year
FROM (SELECT p.source_id, p.year, count(*) AS n, min(p.ref_date) AS first_observed
      FROM {S}.proc p
      WHERE p.body_key = ANY(%(bodies)s) AND p.date_ok
        AND p.source_id IN (SELECT source_id FROM award_sources)
      GROUP BY p.source_id, p.year) y
GROUP BY source_id
ORDER BY source_id;
