-- Entradas del cálculo (instantánea por ejecución, para reproducibilidad). Solo lectura sobre {R} (v0.3: vistas vigentes lp_rel = Andalucía + autonomías + PLACSP nacional).
-- v0.3: normalización de procedimientos de fuentes autonómicas (literales en castellano/catalán) a CODICE SyndicationTenderingProcessCode.
-- Literal ambiguo o sin equivalente (p. ej. «negociado» sin más, «otros», «emergencia») -> NULL (indicadores dependientes: no evaluable).
CREATE FUNCTION {S}.proc_norm(raw text, minor_flag boolean) RETURNS text LANGUAGE sql IMMUTABLE AS $f$
  -- El literal explícito prevalece sobre la marca de «conjunto de menores» de la fuente (hay conjuntos de menores con abiertos,
  -- negociados o basados en acuerdo marco); la marca solo decide cuando el literal no tiene equivalente o falta.
  SELECT CASE
    WHEN raw ~ '^[0-9]+$' THEN raw
    WHEN translate(lower(raw), 'áéíóúàèòïüç', 'aeiouaeoiuc') ~ 'no menor' THEN NULL
    ELSE coalesce((WITH t(x) AS (SELECT translate(lower(raw), 'áéíóúàèòïüç', 'aeiouaeoiuc'))
          SELECT CASE
            WHEN x ~ '(^|\W)menor(\W|$)' THEN '6'
            WHEN x ~ 'sistema dinamic' THEN '12'
            WHEN x ~ 'acuerdo marco|acord marc|basado a\.m' THEN '7'
            WHEN x ~ 'concurs[o]? de pro[jy]ect' THEN '8'
            WHEN x ~ 'asociacion para la innovacion' THEN '10'
            WHEN x ~ 'licitaci(on|o) (con|amb) negociaci' THEN '13'
            WHEN x ~ 'dialogo competitivo|dialeg competitiu' THEN '5'
            WHEN x ~ 'sin publicidad con publicidad' THEN NULL
            WHEN x ~ 'negocia.*(sin publicidad|sense publicitat|sin convocatoria)' THEN '3'
            WHEN x ~ 'negocia.*con publicidad' THEN '4'
            WHEN x ~ 'simplificad|simplificat|supersimplificado' THEN '9'
            WHEN x ~ '^(procedimiento )?(abierto|obert)' THEN '1'
            WHEN x ~ 'restringid|restringit' THEN '2'
            WHEN x ~ 'normas internas|instrucciones|instruccions internes' THEN '100'
          END FROM t), CASE WHEN coalesce(minor_flag, false) THEN '6' END)
  END $f$;

-- v0.3: las vistas lp_rel (uniones con DISTINCT ON) se materializan primero en el esquema de la ejecución, con índices y estadísticas;
-- usarlas directamente en el LATERAL recalculaba la vista de proveedores por cada adjudicación.
CREATE TABLE {S}.src_result AS SELECT result_id, process_id, result_kind, is_exact_duplicate, amount_scope, awarded_tax_exclusive,
       received_tender_quantity, award_date, contract_issue_date FROM {R}.tender_result;
CREATE TABLE {S}.src_cif AS SELECT DISTINCT supplier_key FROM {R}.supplier WHERE nif_kind = 'cif_valid';
ALTER TABLE {S}.src_cif ADD PRIMARY KEY (supplier_key);
CREATE TABLE {S}.src_first_cif AS
SELECT DISTINCT ON (rs.result_id) rs.result_id, rs.supplier_key
FROM {R}.result_supplier rs JOIN {S}.src_cif c USING (supplier_key) ORDER BY rs.result_id, rs.position;
ALTER TABLE {S}.src_first_cif ADD PRIMARY KEY (result_id);
CREATE INDEX ON {S}.src_result (process_id);
ANALYZE {S}.src_result; ANALYZE {S}.src_first_cif;

CREATE TABLE {S}.in_proc AS
WITH r AS (SELECT process_id, min(award_date) a, min(contract_issue_date) f FROM {S}.src_result GROUP BY 1)
SELECT p.process_id, p.source_id, p.body_key, lp_public.contract_type(p.contract_type_code) AS contract_type,
       {S}.proc_norm(p.procedure_code, p.is_minor_flag) AS procedure_code, p.procedure_code AS procedure_raw, p.region_code,
       NULLIF(btrim(p.urgency_code::text), '') AS urgency_code,
       NULLIF(btrim(p.cpv_main::text), '') AS cpv_main,
       (p.source_id IN ('junta_menores','placsp_menores') OR {S}.proc_norm(p.procedure_code, p.is_minor_flag) = '6') AS is_minor,
       coalesce(r.a, r.f, p.first_call_notice_date, p.first_notice_any_date) AS ref_date,
       CASE WHEN r.a IS NOT NULL THEN 'adjudicacion' WHEN r.f IS NOT NULL THEN 'formalizacion'
            WHEN coalesce(p.first_call_notice_date, p.first_notice_any_date) IS NOT NULL THEN 'anuncio' END AS ref_date_basis,
       p.title
FROM {R}.procurement_process p LEFT JOIN r USING (process_id);
ALTER TABLE {S}.in_proc ADD PRIMARY KEY (process_id);

CREATE TABLE {S}.in_award AS
SELECT t.result_id, t.process_id,
       s.supplier_key, (s.supplier_key IS NOT NULL) AS supplier_identified,
       t.awarded_tax_exclusive::float8 AS amount, (t.amount_scope = 'resultado' AND NOT t.is_exact_duplicate) AS amount_ok,
       t.received_tender_quantity AS received_tenders, t.award_date
FROM {S}.src_result t LEFT JOIN {S}.src_first_cif s USING (result_id)
WHERE t.result_kind IN ('adjudicado','formalizado') AND NOT t.is_exact_duplicate;
ALTER TABLE {S}.in_award ADD PRIMARY KEY (result_id);
CREATE INDEX ON {S}.in_award (process_id);
ANALYZE {S}.in_proc; ANALYZE {S}.in_award;
