-- Derivados comunes (sobre {S}.in_proc / {S}.in_award; idéntico para datos reales y sintéticos)
CREATE TABLE {S}.proc AS
SELECT p.*, extract(year FROM p.ref_date)::int AS year,
       (extract(year FROM p.ref_date) BETWEEN {Y0} AND {Y1}) AS date_ok,
       coalesce(p.procedure_code = ANY ({COMP}), false) AS competitive, coalesce(p.procedure_code = '{NSP}', false) AS is_nsp
FROM {S}.in_proc p;
ALTER TABLE {S}.proc ADD PRIMARY KEY (process_id);
CREATE INDEX ON {S}.proc (body_key, year);
ANALYZE {S}.proc;
-- v0.3: fechas de relleno (p. ej. 06/01/2024 en Asturias, 30/12 en los menores de La Rioja): una fecha con >= {PH_MIN} procesos y más de
-- {PH_MULT} veces la media diaria de la fuente en ese año no es un evento de adjudicación -> fecha no plausible
CREATE TABLE {S}.placeholder_date AS
WITH c AS (SELECT source_id, year, ref_date, count(*) n FROM {S}.proc WHERE date_ok GROUP BY 1, 2, 3),
     m AS (SELECT source_id, year, sum(n) / 365.0 mean FROM c GROUP BY 1, 2)
SELECT c.source_id, c.ref_date, c.n, m.mean FROM c JOIN m USING (source_id, year) WHERE c.n >= {PH_MIN} AND c.n > {PH_MULT} * m.mean;
UPDATE {S}.proc p SET date_ok = false FROM {S}.placeholder_date d WHERE d.source_id = p.source_id AND d.ref_date = p.ref_date;
-- órganos que en la fuente agrupan muchas unidades de contratación (> {MAXBODY} procesos en un año): no comparables como 'mismo órgano'
CREATE TABLE {S}.coarse AS SELECT source_id, body_key, year, count(*) n FROM {S}.proc
  WHERE date_ok AND body_key IS NOT NULL GROUP BY 1, 2, 3 HAVING count(*) > {MAXBODY};
ALTER TABLE {S}.proc ADD COLUMN coarse boolean NOT NULL DEFAULT false;
UPDATE {S}.proc p SET coarse = true FROM {S}.coarse c WHERE c.source_id = p.source_id AND c.body_key = p.body_key AND c.year = p.year;
-- v0.3: órgano-año con fechas registradas por lotes (>= {BATCH_SHARE} de sus procesos en días con >= {BATCH_DAY} procesos del órgano):
-- la concentración semanal (R006) no es medible
ALTER TABLE {S}.proc ADD COLUMN batch_dated boolean NOT NULL DEFAULT false;
WITH d AS (SELECT source_id, body_key, year, ref_date, count(*) n FROM {S}.proc WHERE date_ok AND body_key IS NOT NULL GROUP BY 1, 2, 3, 4),
     b AS (SELECT source_id, body_key, year FROM d GROUP BY 1, 2, 3
           HAVING sum(n) FILTER (WHERE n >= {BATCH_DAY})::float8 / sum(n) >= {BATCH_SHARE})
UPDATE {S}.proc p SET batch_dated = true FROM b WHERE b.source_id = p.source_id AND b.body_key = p.body_key AND b.year = p.year;
-- v0.3: fuentes que publican menos de {MIN_BODIES} órganos (p. ej. una ciudad autónoma como un único órgano agregado): la dependencia
-- del proveedor respecto de "un órgano" (R010) es estructural y no comparable
ALTER TABLE {S}.proc ADD COLUMN few_bodies boolean NOT NULL DEFAULT false;
UPDATE {S}.proc p SET few_bodies = true FROM (SELECT source_id FROM {S}.proc GROUP BY 1 HAVING count(DISTINCT body_key) < {MIN_BODIES}) f
WHERE f.source_id = p.source_id;
ANALYZE {S}.proc;
-- adjudicación con proveedor identificado y fecha válida: base de R002, R003, R006, R010
CREATE TABLE {S}.aw AS
SELECT a.*, p.source_id, p.body_key, p.contract_type, p.ref_date, p.ref_date_basis, p.year, p.date_ok, p.is_minor, p.title, p.urgency_code, p.cpv_main, p.coarse, p.batch_dated, p.few_bodies
FROM {S}.in_award a JOIN {S}.proc p USING (process_id);
CREATE INDEX ON {S}.aw (body_key, supplier_key, contract_type, ref_date);
CREATE INDEX ON {S}.aw (supplier_key, ref_date) WHERE supplier_identified AND date_ok;
CREATE TABLE {S}.signal (process_id text NOT NULL, indicator text NOT NULL,
  status text NOT NULL CHECK (status IN ('activada','no_activada','no_aplica','no_evaluable')),
  intensity float8 CHECK (intensity IS NULL OR intensity BETWEEN 0 AND 1), reason text, evidence jsonb, comparison jsonb,
  PRIMARY KEY (process_id, indicator));
