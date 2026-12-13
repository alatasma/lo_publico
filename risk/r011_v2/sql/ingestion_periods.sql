-- Cobertura de ingesta por fuente y año, acreditada por ficheros RAW validados (lp_meta.raw_file).
-- Solo lectura. Un año cuenta como ingerido si hay al menos un fichero 'valid' cuyo periodo es ese año
-- (AAAA), un mes (AAAAMM), un trimestre (AAAAQn) o un bloque que empieza en ese año (AAAA-...).
-- Los ficheros únicos ('all'), páginas de API ('page-*') y estáticos no acreditan periodos.
SELECT source_id,
       CASE WHEN bool_or(period ~ '^[0-9]{4}') THEN 'periodos'
            WHEN bool_or(period ~ '^page-') THEN 'paginas'
            WHEN bool_or(period = 'all') THEN 'fichero_unico'
            ELSE 'sin_registro' END AS period_basis,
       coalesce(array_agg(DISTINCT left(period, 4)::int ORDER BY left(period, 4)::int)
                FILTER (WHERE period ~ '^[0-9]{4}' AND validation_status = 'valid'), '{}') AS ingested_years,
       count(*) AS files,
       count(*) FILTER (WHERE validation_status <> 'valid') AS files_not_valid
FROM lp_meta.raw_file
GROUP BY source_id
ORDER BY source_id;
