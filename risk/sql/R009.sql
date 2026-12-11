-- R009 Fragmentación potencial (contratos menores relacionados: órgano × proveedor × tipo, ±45 días, objeto similar)
WITH thr(d0, d1, basis, obras, servicios, suministros) AS (VALUES {THR}),
m AS (SELECT DISTINCT ON (w.process_id) w.process_id, w.body_key, w.supplier_key, w.contract_type, w.ref_date, w.amount, w.title,
             CASE w.contract_type WHEN 'Obras' THEN t.obras WHEN 'Servicios' THEN t.servicios WHEN 'Suministros' THEN t.suministros END::float8 umbral
      FROM {S}.aw w JOIN thr t ON w.ref_date BETWEEN t.d0::date AND coalesce(t.d1::date, DATE '2100-01-01')
      WHERE NOT w.coarse AND w.is_minor AND w.supplier_identified AND w.amount_ok AND w.amount > 0 AND w.date_ok AND w.body_key IS NOT NULL
        AND w.contract_type IN ('Obras','Servicios','Suministros')
      ORDER BY w.process_id, w.result_id),
rel AS (SELECT a.process_id, count(b.process_id) n_rel, sum(b.amount) sum_rel,
               (array_agg(b.process_id ORDER BY b.ref_date, b.process_id))[1:10] rel_ids
        FROM m a JOIN m b ON b.body_key = a.body_key AND b.supplier_key = a.supplier_key AND b.contract_type = a.contract_type
             AND b.process_id <> a.process_id AND b.ref_date BETWEEN a.ref_date - 45 AND a.ref_date + 45
             AND lp_public.similarity(lower(coalesce(a.title,'')), lower(coalesce(b.title,''))) >= 0.4
        GROUP BY 1)
INSERT INTO {S}.signal
SELECT p.process_id, 'R009',
  CASE WHEN NOT p.is_minor THEN 'no_aplica' WHEN m.process_id IS NULL THEN 'no_evaluable'
       WHEN coalesce(r.n_rel, 0) >= 2 AND m.amount + r.sum_rel >= m.umbral AND m.amount < m.umbral THEN 'activada' ELSE 'no_activada' END,
  CASE WHEN coalesce(r.n_rel, 0) >= 2 AND m.amount + r.sum_rel >= m.umbral AND m.amount < m.umbral
       THEN round(least(1, (m.amount + r.sum_rel) / (2 * m.umbral))::numeric, 4)::float8 END,
  CASE WHEN m.process_id IS NULL AND NOT p.is_minor THEN 'No aplica: no es un contrato menor'
       WHEN p.coarse THEN 'Información insuficiente: el órgano agrupa en la fuente muchas unidades de contratación (más de {MAXBODY} procesos en el año); no es comparable como un único órgano'
       WHEN m.process_id IS NULL THEN 'Información insuficiente: falta importe fiable, proveedor con NIF válido, fecha, órgano o tipo con umbral'
       WHEN coalesce(r.n_rel, 0) >= 2 AND m.amount + r.sum_rel >= m.umbral AND m.amount < m.umbral
         THEN 'Patrón que merece revisión: contratos menores potencialmente relacionados cuya suma supera el umbral (no implica fraccionamiento ilegal)'
       ELSE 'Sin señal' END,
  CASE WHEN m.process_id IS NOT NULL THEN jsonb_build_object('contratos_relacionados', coalesce(r.n_rel, 0),
       'suma_grupo_sin_iva', round((m.amount + coalesce(r.sum_rel, 0))::numeric, 2), 'umbral', m.umbral, 'ids_relacionados', r.rel_ids) END,
  jsonb_build_object('criterio', 'mismo órgano, proveedor y tipo; ±45 días; similitud de objeto ≥ 0,4 (trigramas)')
FROM {S}.proc p LEFT JOIN m USING (process_id) LEFT JOIN rel r USING (process_id);
