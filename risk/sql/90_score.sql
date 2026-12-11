-- Índice compuesto experimental + dimensiones separadas (intensidad / calidad / cobertura). {FAM}: VALUES (familia, indicador)
CREATE TABLE {S}.score AS
WITH fam(family, indicator) AS (VALUES {FAM}),
s AS (SELECT s.*, f.family FROM {S}.signal s JOIN fam f USING (indicator)),
pf AS (SELECT process_id, family,
              bool_or(status IN ('activada','no_activada')) evaluable,
              max(CASE WHEN status = 'activada' THEN intensity WHEN status = 'no_activada' THEN 0 END) fscore
       FROM s GROUP BY 1, 2),
agg AS (SELECT process_id,
               count(*) FILTER (WHERE evaluable) fam_eval, count(*) fam_total,
               sum(fscore) FILTER (WHERE evaluable) fam_sum,
               jsonb_object_agg(family, CASE WHEN evaluable THEN round(fscore::numeric, 4) END) families
        FROM pf GROUP BY 1),
ind AS (SELECT process_id, count(*) FILTER (WHERE status = 'activada') n_act, count(*) FILTER (WHERE status = 'no_activada') n_noact,
               count(*) FILTER (WHERE status = 'no_evaluable') n_noeval,
               count(*) FILTER (WHERE status = 'no_aplica') n_noapply, count(*) n_ind,
               count(*) FILTER (WHERE status = 'no_evaluable' AND reason LIKE 'Información insuficiente%') n_insuf
        FROM {S}.signal g JOIN fam f USING (indicator) GROUP BY g.process_id)
SELECT a.process_id,
       (a.fam_eval >= {MINFAM}) AS calculable,
       CASE WHEN a.fam_eval >= {MINFAM} THEN round((100 * a.fam_sum / a.fam_eval)::numeric, 1) END AS irc,
       a.families, a.fam_eval AS families_evaluable, i.n_act AS signals_activated, i.n_noact AS signals_not_activated,
       i.n_noeval AS signals_not_evaluable, i.n_noapply AS signals_not_applicable,
       round(((i.n_act + i.n_noact)::numeric / nullif(i.n_act + i.n_noact + i.n_noeval, 0)), 3) AS coverage,
       round(((i.n_act + i.n_noact + i.n_noeval)::numeric / i.n_ind), 3) AS applicability,
       round((1 - i.n_insuf::numeric / nullif(i.n_insuf + i.n_act + i.n_noact, 0)), 3) AS data_quality
FROM agg a JOIN ind i USING (process_id);
ALTER TABLE {S}.score ADD PRIMARY KEY (process_id);
