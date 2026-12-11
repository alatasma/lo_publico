-- R004 Proximidad al umbral del contrato menor (umbral vigente en la fecha). {THR}: VALUES (desde, hasta, base, obras, servicios, suministros)
WITH thr(d0, d1, basis, obras, servicios, suministros) AS (VALUES {THR}),
a AS (SELECT p.process_id, p.source_id, p.contract_type, p.year, p.ref_date, p.is_minor, p.date_ok,
             count(w.result_id) n_aw, bool_and(w.amount_ok) all_ok, sum(w.amount) amount
      FROM {S}.proc p LEFT JOIN {S}.in_award w USING (process_id) GROUP BY 1,2,3,4,5,6,7),
u AS (SELECT a.*, t.basis, CASE a.contract_type WHEN 'Obras' THEN t.obras WHEN 'Servicios' THEN t.servicios
                               WHEN 'Suministros' THEN t.suministros END::float8 AS umbral
      FROM a LEFT JOIN thr t ON a.ref_date BETWEEN t.d0::date AND coalesce(t.d1::date, DATE '2100-01-01')),
grp AS (SELECT source_id, contract_type, year,
               count(*) FILTER (WHERE amount >= 0.95 * umbral AND amount < umbral) n_band,
               count(*) FILTER (WHERE amount >= 0.85 * umbral AND amount < 0.90 * umbral) n_ref, count(*) n
        FROM u WHERE is_minor AND umbral IS NOT NULL AND n_aw = 1 AND all_ok AND amount > 0 GROUP BY 1,2,3)
INSERT INTO {S}.signal
SELECT u.process_id, 'R004',
  CASE WHEN NOT u.is_minor THEN 'no_evaluable'
       WHEN u.umbral IS NULL OR NOT u.date_ok OR u.n_aw <> 1 OR NOT u.all_ok OR u.amount IS NULL OR u.amount <= 0 THEN 'no_evaluable'
       WHEN u.amount >= 0.95 * u.umbral AND u.amount < u.umbral THEN 'activada' ELSE 'no_activada' END,
  CASE WHEN u.is_minor AND u.n_aw = 1 AND u.all_ok AND u.amount >= 0.95 * u.umbral AND u.amount < u.umbral
       THEN round(((u.amount - 0.95 * u.umbral) / (0.05 * u.umbral))::numeric, 4)::float8 END,
  CASE WHEN NOT u.is_minor THEN 'No aplica en v0.1: solo se evalúa el umbral del contrato menor'
       WHEN u.umbral IS NULL AND u.contract_type NOT IN ('Obras','Servicios','Suministros') THEN 'No aplica: tipo de contrato sin umbral de menor definido en la metodología'
       WHEN u.umbral IS NULL OR NOT u.date_ok THEN 'Información insuficiente: fecha no disponible o no plausible'
       WHEN u.n_aw <> 1 THEN 'Información insuficiente: no hay un único resultado adjudicado'
       WHEN NOT u.all_ok OR u.amount IS NULL OR u.amount <= 0 THEN 'Información insuficiente: importe individual no fiable o ausente'
       WHEN u.amount >= 0.95 * u.umbral AND u.amount < u.umbral THEN 'Señal estadística detectada: importe en el 5 % inmediatamente inferior al umbral'
       ELSE 'Sin señal' END,
  CASE WHEN u.umbral IS NOT NULL AND u.amount IS NOT NULL THEN jsonb_build_object('importe_sin_iva', round(u.amount::numeric, 2), 'umbral', u.umbral,
       'base_legal', u.basis, 'proporcion_del_umbral', round((u.amount / u.umbral)::numeric, 4)) END,
  CASE WHEN g.n IS NOT NULL THEN jsonb_build_object('grupo', 'fuente × tipo × año (contratos menores)', 'contratos', g.n,
       'en_banda_95_100', g.n_band, 'en_banda_85_90', g.n_ref,
       'ratio_acumulacion', CASE WHEN g.n_ref > 0 THEN round((g.n_band::numeric / g.n_ref), 2) END) END
FROM u LEFT JOIN grp g USING (source_id, contract_type, year);
