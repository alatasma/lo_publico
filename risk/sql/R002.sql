-- R002 Concentración de adjudicatarios (HHI por nº de adjudicaciones; órgano × tipo × año)
WITH s AS (SELECT body_key, contract_type, year, supplier_key, count(*) k FROM {S}.aw
           WHERE supplier_identified AND date_ok AND body_key IS NOT NULL AND NOT coarse GROUP BY 1,2,3,4),
g AS (SELECT body_key, contract_type, year, sum(k) n, count(*) n_sup, sum((k::float8 / t.tot) ^ 2) hhi,
             (array_agg(supplier_key ORDER BY k DESC, supplier_key))[1] top_supplier, max(k)::float8 / max(t.tot) top_share
      FROM s JOIN (SELECT body_key, contract_type, year, sum(k) tot FROM s GROUP BY 1,2,3) t USING (body_key, contract_type, year)
      GROUP BY 1,2,3),
pp AS (SELECT DISTINCT ON (a.process_id) a.process_id, a.supplier_key FROM {S}.in_award a WHERE a.supplier_identified ORDER BY a.process_id, a.result_id)
INSERT INTO {S}.signal
SELECT p.process_id, 'R002',
  CASE WHEN p.coarse THEN 'no_evaluable' WHEN pp.supplier_key IS NULL OR NOT p.date_ok OR p.body_key IS NULL OR g.n IS NULL OR g.n < 20 THEN 'no_evaluable'
       WHEN g.hhi >= 0.25 AND g.top_supplier = pp.supplier_key THEN 'activada' ELSE 'no_activada' END,
  CASE WHEN NOT p.coarse AND g.n >= 20 AND g.hhi >= 0.25 AND g.top_supplier = pp.supplier_key THEN round(((g.hhi - 0.25) / 0.75)::numeric, 4)::float8 END,
  CASE WHEN p.coarse THEN 'Información insuficiente: el órgano agrupa en la fuente muchas unidades de contratación (más de {MAXBODY} procesos en el año); no es comparable como un único órgano'
       WHEN pp.supplier_key IS NULL THEN 'Información insuficiente: adjudicatario sin NIF válido o sin adjudicación'
       WHEN NOT p.date_ok THEN 'Información insuficiente: fecha no plausible'
       WHEN g.n IS NULL OR g.n < 20 THEN 'Información insuficiente: menos de 20 adjudicaciones en el grupo comparable'
       WHEN g.hhi >= 0.25 AND g.top_supplier = pp.supplier_key THEN 'Concentración inusual: el adjudicatario es el principal proveedor de un grupo muy concentrado'
       ELSE 'Sin señal' END,
  CASE WHEN g.n IS NOT NULL THEN jsonb_build_object('hhi', round(g.hhi::numeric, 4), 'adjudicaciones_grupo', g.n, 'proveedores_grupo', g.n_sup,
       'cuota_principal', round(g.top_share::numeric, 3), 'adjudicatario_es_principal', g.top_supplier = pp.supplier_key) END,
  jsonb_build_object('grupo', 'órgano × tipo × año', 'umbral_hhi', 0.25, 'minimo_adjudicaciones', 20)
FROM {S}.proc p LEFT JOIN pp USING (process_id) LEFT JOIN g ON g.body_key = p.body_key AND g.contract_type = p.contract_type AND g.year = p.year;
