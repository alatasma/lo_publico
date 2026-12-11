"""Traducciones manuales a PostgreSQL de consultas de auditoría que usan construcciones propias de DuckDB
(listas con lambdas, PIVOT, hash(), json_extract...). Cada una reproduce la semántica DuckDB:
- list_transform(NULL) = NULL (por eso CASE WHEN ... IS NULL);
- se conserva el orden de los elementos (WITH ORDINALITY).
"""


def _map(col: str, expr: str) -> str:
    return (f"CASE WHEN {col} IS NULL THEN NULL ELSE ARRAY(SELECT {expr} FROM unnest({col}) WITH ORDINALITY AS u(x, o) "
            f"ORDER BY o) END")


PG_OVERRIDES: dict[str, str] = {
    "SETUP-ted_ids": f"""CREATE TEMPORARY TABLE ted_ids AS
        SELECT publication_number, publication_date, notice_type,
               lower(fields_json::jsonb ->> 'notice-identifier') notice_id,
               {_map('procedure_ids', 'lower(x)')} proc_ids,
               {_map('internal_ids', "upper(regexp_replace(x, '\\s', '', 'g'))")} int_ids,
               {_map('buyer_ids', "upper(regexp_replace(x, '^ES', ''))")} b_ids
        FROM ted_stg""",
}


def _anti(left: str, la: str, right: str, ra: str, on: str) -> str:
    return f"SELECT count(*) FROM {left} {la} WHERE NOT EXISTS (SELECT 1 FROM {right} {ra} WHERE {on})"


PG_OVERRIDES["INT-03"] = " UNION ALL ".join([
    f"SELECT 'awards→processes' rel, n FROM ({_anti('awards', 'a', 'processes', 'p', 'p.process_id = a.process_id')}) q(n)",
    f"SELECT 'award_suppliers→awards', n FROM ({_anti('award_suppliers', 's', 'awards', 'a', 'a.award_id = s.award_id')}) q(n)",
    f"SELECT 'contracts→awards', n FROM ({_anti('contracts', 'c', 'awards', 'a', 'a.award_id = c.award_id')}) q(n)",
    f"SELECT 'lots→processes', n FROM ({_anti('lots', 'l', 'processes', 'p', 'p.process_id = l.process_id')}) q(n)",
    f"SELECT 'contract_events→processes', n FROM ({_anti('contract_events', 'e', 'processes', 'p', 'p.process_id = e.process_id')}) q(n)",
    f"SELECT 'documents→processes', n FROM ({_anti('documents', 'd', 'processes', 'p', 'p.process_id = d.process_id')}) q(n)",
    "SELECT 'award_suppliers.supplier_key→suppliers', count(*) FROM award_suppliers s WHERE s.supplier_key IS NOT NULL AND s.supplier_key NOT IN (SELECT supplier_key FROM suppliers)",
    "SELECT 'processes.buyer_org_key→organizations', count(*) FROM processes p WHERE p.buyer_org_key IS NOT NULL AND p.buyer_org_key NOT IN (SELECT org_key FROM organizations)",
    "SELECT 'entity_identifiers→entidades', count(*) FROM entity_identifiers e WHERE e.entity_key NOT IN (SELECT org_key FROM organizations UNION SELECT supplier_key FROM suppliers)",
    f"SELECT 'processes→entry_versions (latest)', n FROM ({_anti('processes', 'p', '(SELECT source_id, entry_id FROM entry_versions WHERE is_latest)', 'v', 'v.source_id = p.source_id AND v.entry_id = p.entry_id')}) q(n)",
])
PG_OVERRIDES["INT-06"] = """SELECT source_id, count(*) entradas_con_latest_distinto_de_1 FROM (
    SELECT source_id, entry_id, sum(is_latest::int) k FROM entry_versions WHERE source_id <> 'junta_menores'
    GROUP BY 1, 2 HAVING sum(is_latest::int) <> 1) q GROUP BY 1"""

# json_extract (DuckDB) devuelve el JSON del subárbol; se compara como texto. En PostgreSQL, el operador -> sobre json (no jsonb)
# devuelve el texto exacto del subárbol, que procede del mismo serializador (json.dumps compacto del conector).
_JX = "(({a}.r)::json -> '{k}')::text"
PG_OVERRIDES["JXC-03"] = """WITH j AS (SELECT entry_id, updated, any_value(record_json) r FROM stg WHERE source_id='junta_licitaciones' GROUP BY 1,2),
     a AS (SELECT entry_id, updated, any_value(record_json) r FROM stg WHERE source_id='placsp_agregacion' GROUP BY 1,2)
SELECT count(*) versiones_comparadas, count(*) FILTER (WHERE j.r = a.r) identicas, count(*) FILTER (WHERE j.r <> a.r) distintas,
""" + ",\n".join(f"count(*) FILTER (WHERE {_JX.format(a='j', k=k)} <> {_JX.format(a='a', k=k)}) difieren_en_{k}"
                 for k in ("results", "project", "buyer", "notices")) + "\nFROM j JOIN a USING (entry_id, updated)"

_OT = "((s.record_json)::json #>> '{process,over_threshold}') = 'true'"
_UU = "((s.record_json)::json ->> 'uuid') IS NOT NULL"
PG_OVERRIDES["TED-02"] = f"""SELECT s.source_id, count(DISTINCT s.entry_id) entradas,
  count(DISTINCT s.entry_id) FILTER (WHERE {_OT}) sara,
  count(DISTINCT s.entry_id) FILTER (WHERE {_OT} AND {_UU}) sara_con_uuid,
  count(DISTINCT s.entry_id) FILTER (WHERE {_OT} AND s.updated >= '2024') sara_version_2024_o_posterior,
  count(DISTINCT s.entry_id) FILTER (WHERE {_OT} AND s.updated >= '2024' AND {_UU}) sara_2024_con_uuid
FROM stg s WHERE s.source_id IN ('placsp_licitaciones','placsp_agregacion') GROUP BY 1"""

# TED-04: list(DISTINCT x) -> array_agg(DISTINCT x) (DuckDB list() descarta NULL: FILTER); list_intersect -> &&;
# len(lista) -> cardinality. bool_or sobre NULL se comporta igual en ambos motores.
PG_OVERRIDES["TED-04"] = """WITH pr AS (SELECT p.process_id, p.source_id, p.ted_uuid, upper(regexp_replace(p.folder_id, '\\s', '', 'g')) fid,
                   array_agg(DISTINCT e.value_normalized) FILTER (WHERE e.value_normalized IS NOT NULL) oids
            FROM processes p LEFT JOIN entity_identifiers e ON e.entity_key = p.buyer_org_key
            WHERE p.ted_uuid IS NOT NULL GROUP BY 1, 2, 3, 4),
     m AS (SELECT pr.process_id, pr.source_id, bool_or(pr.fid = ANY (t.int_ids)) folder_ok,
                  bool_or(cardinality(ARRAY(SELECT unnest(t.b_ids) INTERSECT SELECT unnest(pr.oids))) > 0) organo_ok,
                  bool_or(cardinality(t.int_ids) > 0) ted_tiene_expediente, bool_or(cardinality(t.b_ids) > 0) ted_tiene_organo
           FROM pr JOIN ted_ids t ON pr.ted_uuid = ANY (t.proc_ids) OR t.notice_id = pr.ted_uuid GROUP BY 1, 2)
SELECT source_id, count(*) procesos_enlazados, count(*) FILTER (WHERE folder_ok AND organo_ok) expediente_y_organo_coinciden,
       count(*) FILTER (WHERE folder_ok AND NOT organo_ok) solo_expediente, count(*) FILTER (WHERE organo_ok AND NOT folder_ok) solo_organo,
       count(*) FILTER (WHERE NOT folder_ok AND NOT organo_ok) ninguno_sospechoso,
       count(*) FILTER (WHERE NOT folder_ok AND NOT organo_ok AND ted_tiene_expediente AND ted_tiene_organo) ninguno_con_datos_ted
FROM m GROUP BY 1 ORDER BY 1"""

# PIVOT de DuckDB (columnas dinámicas, una por source_id ordenadas; combinaciones ausentes = 0): en PostgreSQL se obtiene
# la forma larga (y, source_id, n) y run_audit.py la pivota en Python con las mismas reglas.
_Y1 = ("coalesce(CAST(EXTRACT(year FROM aw.d) AS int), CAST(EXTRACT(year FROM lp_audit.try_date(left(p.first_seen_updated,10))) AS int), "
       "lp_audit.try_int(left(p.last_updated,4)))")
_Y3 = "coalesce(CAST(EXTRACT(year FROM aw.d) AS int), lp_audit.try_int(left(p.last_updated,4)))"
PG_PIVOTS: dict[str, str] = {
    "COV-01": f"""WITH aw AS (SELECT process_id, min(award_date) d FROM awards GROUP BY 1)
        SELECT {_Y1} y, p.source_id, count(*) n FROM processes p LEFT JOIN aw USING (process_id)
        WHERE p.scope_class <> 'execution_only' GROUP BY 1, 2""",
    "COV-02": """SELECT left(updated,4) y, source_id, count(*) n FROM idx WHERE kind='entry'
        AND (and_hierarchy OR and_buyer_postal OR and_execution_nuts OR coalesce(and_source_platform,false)) GROUP BY 1, 2""",
    "COV-03": f"""WITH aw AS (SELECT process_id, min(award_date) d FROM awards GROUP BY 1)
        SELECT {_Y3} y, p.source_id, count(DISTINCT p.buyer_org_key) n FROM processes p LEFT JOIN aw USING (process_id)
        WHERE p.scope_class <> 'execution_only' AND {_Y3} BETWEEN 2012 AND 2026 GROUP BY 1, 2""",
    "COV-07": """SELECT CAST(EXTRACT(year FROM a.award_date) AS int) y, p.source_id, count(*) n FROM awards a JOIN processes p USING (process_id)
        WHERE p.source_id IN ('placsp_menores','junta_menores') AND p.scope_class <> 'execution_only'
          AND EXTRACT(year FROM a.award_date) BETWEEN 2016 AND 2026 GROUP BY 1, 2""",
}
