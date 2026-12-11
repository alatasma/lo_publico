"""Data profiling over staging (all Spain index) and processed (Andalucía).

Writes data/metadata/profile/profile.json and docs/generated/profile.md.
Every number in docs/data-quality-report.md comes from this output.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import duckdb

from .paths import METADATA, PROCESSED, ROOT, STAGING

YEAR_EXPR = "y"


def md_table(rows: list[tuple], header: list[str]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join("" if v is None else (f"{v:,.2f}" if isinstance(v, float) else (f"{v:,}" if isinstance(v, int) and not isinstance(v, bool) and abs(v) >= 10000 else str(v))) for v in r) + " |")
    return "\n".join(out)


def run() -> dict[str, Any]:
    con = duckdb.connect()
    idx = str(STAGING / "codice" / "*" / "*" / "*" / "index-*.parquet")
    P = PROCESSED / "andalucia"
    for t in ["processes", "awards", "award_suppliers", "suppliers", "organizations", "entity_identifiers",
              "entry_versions", "contracts", "lots", "documents", "contract_events"]:
        if (P / t).exists():
            con.execute(f"CREATE VIEW {t} AS SELECT * FROM read_parquet('{P / t}/*.parquet', union_by_name=true)")
    con.execute(f"CREATE VIEW idx AS SELECT * FROM read_parquet('{idx}', union_by_name=true)")
    # year of a process: first publication, else first version timestamp, else earliest award date
    con.execute("""CREATE TABLE pyear AS
        WITH aw AS (SELECT process_id, min(year(award_date)) ay FROM awards GROUP BY 1)
        SELECT p.process_id, p.source_id, p.scope_class,
               coalesce(year(p.first_publication_date), year(try_cast(left(p.first_seen_updated,10) AS DATE)),
                        aw.ay, try_cast(left(p.last_updated,4) AS INT)) AS y
        FROM processes p LEFT JOIN aw USING (process_id)""")
    res: dict[str, Any] = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    S: list[str] = [f"# Perfilado automático\n\nGenerado: {res['generated_at']}\n"]

    def q(name: str, sql: str, header: list[str] | None = None, title: str | None = None) -> list[tuple]:
        rel = con.sql(sql)
        rows = rel.fetchall()
        res[name] = {"columns": rel.columns, "rows": [list(map(lambda v: v if isinstance(v, (int, float, str, bool, type(None))) else str(v), r)) for r in rows]}
        S.append(f"\n## {title or name}\n\n" + md_table(rows, header or rel.columns))
        return rows

    q("national_by_source", """
        SELECT source_id, count(*) FILTER (kind='entry') AS entry_versions,
               count(DISTINCT entry_id) FILTER (kind='entry') AS unique_entries,
               count(*) FILTER (kind='deleted') AS tombstones,
               count(DISTINCT entry_id) FILTER (kind='entry' AND (and_hierarchy OR and_buyer_postal OR and_execution_nuts OR coalesce(and_source_platform,false))) AS andalucia_unique,
               min(left(updated,10)) AS min_updated, max(left(updated,10)) AS max_updated
        FROM idx GROUP BY 1 ORDER BY 1""", title="Todo PLACSP (índice nacional) por fuente")
    q("andalucia_flag_combos", """
        SELECT source_id, and_hierarchy, and_buyer_postal, and_execution_nuts, coalesce(and_source_platform,false) AS platform,
               count(DISTINCT entry_id) AS unique_entries
        FROM idx WHERE kind='entry' AND (and_hierarchy OR and_buyer_postal OR and_execution_nuts OR coalesce(and_source_platform,false))
        GROUP BY ALL ORDER BY 1, 6 DESC""", title="Combinaciones de señales Andalucía (entradas únicas)")
    q("processes_by_source_scope", """
        SELECT source_id, scope_class, count(*) n, sum(is_deleted::int) deleted
        FROM processes GROUP BY ALL ORDER BY 1, 3 DESC""", title="Procesos Andalucía por fuente y ámbito")
    q("processes_by_year", f"""
        PIVOT (SELECT source_id, y FROM pyear WHERE scope_class <> 'execution_only')
        ON source_id USING count(*) GROUP BY y ORDER BY y""", title="Procesos (comprador andaluz o plataforma Junta) por año (1.ª publicación; si falta, 1.ª versión o adjudicación)")
    q("null_rates_processes", """
        SELECT source_id, count(*) n,
          round(100*avg((folder_id IS NULL)::int),1) folder_id_null_pct,
          round(100*avg((buyer_org_key LIKE 'org:name:%')::int),1) buyer_name_only_pct,
          round(100*avg((budget_tax_exclusive IS NULL)::int),1) budget_null_pct,
          round(100*avg((cpv_main IS NULL)::int),1) cpv_null_pct,
          round(100*avg((procedure_code IS NULL)::int),1) procedure_null_pct,
          round(100*avg((contract_type_code IS NULL)::int),1) type_null_pct,
          round(100*avg((execution_nuts IS NULL)::int),1) nuts_null_pct,
          round(100*avg((first_publication_date IS NULL)::int),1) pubdate_null_pct
        FROM processes WHERE scope_class <> 'execution_only' GROUP BY 1 ORDER BY 1""", title="Nulos en procesos (%)")
    q("awards_quality", """
        SELECT p.source_id, count(*) awards,
          round(100*avg((a.award_date IS NULL)::int),1) award_date_null_pct,
          round(100*avg((a.awarded_tax_exclusive IS NULL)::int),1) amount_null_pct,
          round(100*avg((a.n_suppliers=0)::int),1) no_supplier_pct,
          round(100*avg((a.contract_issue_date IS NULL)::int),1) no_formalization_date_pct,
          round(100*avg((a.received_tender_quantity IS NULL)::int),1) tenders_null_pct,
          sum((a.award_date > current_date)::int) award_in_future,
          sum((a.award_date < DATE '2000-01-01')::int) award_before_2000,
          sum((a.contract_issue_date < a.award_date)::int) formalized_before_award,
          sum((try_cast(p.first_publication_date AS DATE) > a.award_date)::int) award_before_publication,
          sum((a.awarded_tax_exclusive <= 0)::int) amount_le_zero,
          sum((a.awarded_tax_exclusive > 3*p.budget_tax_exclusive AND p.budget_tax_exclusive > 0)::int) awarded_gt_3x_budget
        FROM awards a JOIN processes p USING (process_id) WHERE p.scope_class <> 'execution_only'
        GROUP BY 1 ORDER BY 1""", title="Calidad de adjudicaciones")
    q("supplier_id_quality", """
        SELECT p.source_id, s.nif_kind, s.key_basis, count(*) n
        FROM award_suppliers s JOIN processes p USING (process_id) WHERE p.scope_class <> 'execution_only'
        GROUP BY ALL ORDER BY 1, 4 DESC""", title="Calidad del identificador de adjudicatario")
    q("buyer_key_basis", """
        SELECT source_id, split_part(buyer_org_key, ':', 2) basis, count(*) n, count(DISTINCT buyer_org_key) orgs
        FROM processes WHERE scope_class <> 'execution_only' GROUP BY ALL ORDER BY 1, 3 DESC""",
      title="Base de la clave de órgano de contratación")
    q("versions", """
        SELECT source_id, count(*) occurrences, count(DISTINCT entry_id) entries,
               sum(is_repeat_of_same_version::int) exact_repeats,
               round(count(*)/count(DISTINCT entry_id),2) occ_per_entry
        FROM entry_versions GROUP BY 1 ORDER BY 1""", title="Versiones y repeticiones (linaje)")
    q("amount_distribution", """
        SELECT p.source_id, count(*) n,
          round(quantile_cont(a.awarded_tax_exclusive, 0.5),0) p50,
          round(quantile_cont(a.awarded_tax_exclusive, 0.9),0) p90,
          round(quantile_cont(a.awarded_tax_exclusive, 0.99),0) p99,
          round(max(a.awarded_tax_exclusive),0) max,
          round(sum(a.awarded_tax_exclusive)/1e6,1) total_meur
        FROM awards a JOIN processes p USING (process_id)
        WHERE p.scope_class <> 'execution_only' AND a.awarded_tax_exclusive IS NOT NULL
        GROUP BY 1 ORDER BY 1""", title="Distribución de importes adjudicados (sin IVA, EUR)")
    q("currencies", "SELECT currency, count(*) FROM processes GROUP BY 1 ORDER BY 2 DESC",
      title="Monedas (procesos)")
    q("procedure_dist", """
        SELECT source_id, procedure_code, count(*) n FROM processes WHERE scope_class <> 'execution_only'
        GROUP BY ALL ORDER BY 1, 3 DESC""", title="Distribución por código de procedimiento (CODICE)")
    q("type_dist", """
        SELECT source_id, contract_type_code, count(*) n FROM processes WHERE scope_class <> 'execution_only'
        GROUP BY ALL ORDER BY 1, 3 DESC""", title="Distribución por tipo de contrato (CODICE)")
    q("top_buyers", """
        SELECT o.org_key, o.names[1] AS name, o.n_processes, array_to_string(o.sources, ',') sources
        FROM organizations o ORDER BY n_processes DESC LIMIT 25""", title="Top 25 órganos por nº de procesos")
    q("top_suppliers", """
        SELECT s.supplier_key, any_value(s.name_raw) name, count(*) awards,
               round(sum(a.awarded_tax_exclusive)/1e6,2) meur
        FROM award_suppliers s JOIN awards a ON a.award_id = s.award_id JOIN processes p ON p.process_id = a.process_id
        WHERE s.key_basis = 'nif' AND p.scope_class <> 'execution_only'
        GROUP BY 1 ORDER BY meur DESC NULLS LAST LIMIT 25""", title="Top 25 adjudicatarios (personas jurídicas) por importe")
    q("overlap_folder_buyer", """
        WITH k AS (SELECT DISTINCT source_id, upper(trim(folder_id)) f, lower(trim(buyer_name_raw)) b
                   FROM processes WHERE folder_id IS NOT NULL AND scope_class <> 'execution_only')
        SELECT a.source_id s1, b.source_id s2, count(*) shared_folder_and_buyer_name
        FROM k a JOIN k b ON a.f=b.f AND a.b=b.b AND a.source_id < b.source_id GROUP BY ALL""",
      title="Solapamiento entre fuentes (mismo nº expediente + mismo nombre de órgano)")
    q("overlap_suppliers", """
        SELECT count(*) suppliers_with_nif, count(*) FILTER (len(sources)>1) in_more_than_one_source
        FROM suppliers WHERE key_basis='nif'""", title="Adjudicatarios con NIF presentes en más de una fuente")
    q("date_range", f"""
        SELECT source_id, min(first_publication_date) min_pub, max(first_publication_date) max_pub,
               min(left(first_seen_updated,10)) min_updated, max(left(last_updated,10)) max_updated
        FROM processes WHERE scope_class <> 'execution_only' GROUP BY 1 ORDER BY 1""", title="Rango de fechas")

    # ------------------------------------------------------------------ cross-source overlap
    q("overlap_junta_xml_vs_agregacion", """
        WITH j AS (SELECT DISTINCT entry_id, y FROM pyear JOIN processes USING (process_id) WHERE processes.source_id='junta_licitaciones'),
             a AS (SELECT DISTINCT entry_id FROM processes WHERE source_id='placsp_agregacion' AND scope_class <> 'execution_only')
        SELECT j.y AS year, count(*) junta_xml_entries, count(a.entry_id) also_in_agregacion,
               round(100*count(a.entry_id)/count(*),1) pct
        FROM j LEFT JOIN a USING (entry_id) GROUP BY 1 ORDER BY 1""",
      title="Solapamiento exacto Junta XML ⇄ PLACSP agregación (mismo entry_id)")
    q("overlap_agregacion_junta_vs_junta_xml", """
        WITH a AS (SELECT DISTINCT p.entry_id, y FROM processes p JOIN pyear USING (process_id)
                   WHERE p.source_id='placsp_agregacion' AND p.scope_class <> 'execution_only'),
             j AS (SELECT DISTINCT entry_id FROM processes WHERE source_id='junta_licitaciones')
        SELECT a.y AS year, count(*) agregacion_junta_entries, count(j.entry_id) also_in_junta_xml
        FROM a LEFT JOIN j USING (entry_id) GROUP BY 1 ORDER BY 1""",
      title="Entradas Junta en agregación y si están en el XML de la Junta (por año)")
    if (P / "ted_notices").exists():
        con.execute(f"CREATE VIEW ted AS SELECT * FROM read_parquet('{P / 'ted_notices'}/*.parquet', union_by_name=true)")
        q("ted_by_year", """
            SELECT year(publication_date) y, count(*) notices,
                   count(*) FILTER (len(buyer_ids)>0) with_buyer_id,
                   count(*) FILTER (len(internal_ids)>0) with_internal_id,
                   count(*) FILTER (len(winner_ids)>0) with_winner_id,
                   count(*) FILTER (list_has_any(place_of_performance, ['ES61','ES611','ES612','ES613','ES614','ES615','ES616','ES617','ES618'])) pop_es61
            FROM ted GROUP BY 1 ORDER BY 1""", title="TED (ES61): anuncios por año y disponibilidad de identificadores")
        q("ted_notice_types", "SELECT notice_type, count(*) n FROM ted GROUP BY 1 ORDER BY 2 DESC LIMIT 15",
          title="TED: tipos de anuncio")
        q("overlap_ted_uuid", """
            WITH t AS (SELECT publication_number, year(publication_date) y, lower(unnest(procedure_ids)) pid FROM ted)
            SELECT p.source_id, count(DISTINCT p.process_id) processes_with_ted_uuid,
                   count(DISTINCT p.process_id) FILTER (t.pid IS NOT NULL) matched_ted_procedure_id,
                   count(DISTINCT t.publication_number) ted_notices_linked
            FROM processes p LEFT JOIN t ON t.pid = p.ted_uuid
            WHERE p.ted_uuid IS NOT NULL GROUP BY 1 ORDER BY 1""",
          title="Cruce exacto TED ⇄ PLACSP: cbc:UUID (schemeName=TED) = procedure-identifier de TED")
        q("overlap_ted_placsp", """
            WITH t AS (SELECT publication_number, year(publication_date) y, buyer_name,
                              upper(regexp_replace(unnest(internal_ids), '\\s', '', 'g')) iid, buyer_ids
                       FROM ted WHERE len(internal_ids) > 0),
                 tb AS (SELECT publication_number, y, iid, lower(trim(buyer_name)) bname,
                               upper(regexp_replace(unnest(buyer_ids), '^ES', '')) bid FROM t),
                 p AS (SELECT DISTINCT p.process_id, upper(regexp_replace(p.folder_id, '\\s', '', 'g')) fid,
                              e.value_normalized oid, lower(trim(p.buyer_name_raw)) pname
                       FROM processes p LEFT JOIN entity_identifiers e ON e.entity_key = p.buyer_org_key
                       WHERE p.folder_id IS NOT NULL),
                 hi AS (SELECT DISTINCT tb.publication_number, tb.y, p.process_id FROM tb JOIN p ON p.fid = tb.iid AND p.oid = tb.bid),
                 me AS (SELECT DISTINCT tb.publication_number, tb.y, p.process_id FROM tb JOIN p ON p.fid = tb.iid AND p.pname = tb.bname
                        WHERE tb.publication_number NOT IN (SELECT publication_number FROM hi))
            SELECT tb.y AS year, count(DISTINCT tb.publication_number) ted_notices_with_internal_id,
                   (SELECT count(DISTINCT publication_number) FROM hi WHERE hi.y = tb.y) high_id_and_folder,
                   (SELECT count(DISTINCT publication_number) FROM me WHERE me.y = tb.y) medium_name_and_folder,
                   (SELECT count(DISTINCT process_id) FROM (SELECT * FROM hi UNION SELECT * FROM me) x WHERE x.y = tb.y) placsp_processes_linked
            FROM tb GROUP BY 1 ORDER BY 1""",
          title="Cruce TED ⇄ procesos (alta: id. órgano [NIF/ID_PLATAFORMA/DIR3] + nº expediente; media: nombre exacto + nº expediente)")
    q("overlap_supplier_nif_sources", """
        SELECT array_to_string(sources, ' + ') combo, count(*) suppliers FROM suppliers
        WHERE key_basis='nif' GROUP BY 1 ORDER BY 2 DESC LIMIT 15""",
      title="Adjudicatarios (CIF válido) por combinación de fuentes en las que aparecen")
    q("junta_menores_by_year", """
        SELECT year(a.award_date) y, count(*) awards, round(sum(a.awarded_tax_exclusive)/1e6,1) meur,
               count(DISTINCT p.buyer_org_key) organos
        FROM awards a JOIN processes p USING (process_id) WHERE p.source_id='junta_menores'
        GROUP BY 1 ORDER BY 1""", title="Junta menores: adjudicaciones por año de adjudicación")
    out = METADATA / "profile" / "profile.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    gen = ROOT / "docs" / "generated" / "profile.md"
    gen.parent.mkdir(parents=True, exist_ok=True)
    gen.write_text("\n".join(S) + "\n")
    return res


if __name__ == "__main__":
    run()
    print("ok")
