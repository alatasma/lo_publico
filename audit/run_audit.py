"""LO PÚBLICO — Fase 2: auditoría reproducible.

    .venv/bin/python -I audit/run_audit.py

Cada comprobación tiene un ID estable (p. ej. INT-03), un tipo (`estructural` = forma,
claves, tipos, relaciones; `semántica` = significado, plausibilidad, coherencia con la
realidad), la consulta SQL exacta y su resultado. Salidas:
  audit/out/<ID>.csv          resultado completo de la consulta
  audit/out/results.json      todas las comprobaciones con estado
  docs/audit/evidence.md      evidencia legible (SQL + resultado resumido)
Los datos se leen en solo lectura; nada se modifica.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

import duckdb

import os
ROOT = Path(__file__).resolve().parents[1]
VER = os.environ.get("AUDIT_VERSION", "v3")
BASE = ROOT / "data" if VER == "v1" else ROOT / "data" / "derived" / VER
P = BASE / "processed" / "andalucia"
S = BASE / "staging"
# Motor: duckdb (Parquet de la versión) o pg (PostgreSQL local, esquema lp_mirror_<v>; AUDIT_ENGINE=pg)
ENGINE = os.environ.get("AUDIT_ENGINE", "duckdb")
OUT = ROOT / "audit" / "out" / (VER if ENGINE == "duckdb" else f"pg_{VER}")
OUT.mkdir(parents=True, exist_ok=True)
TABLES = ["processes", "awards", "award_suppliers", "contracts", "lots", "contract_events", "documents",
          "organizations", "suppliers", "entity_identifiers", "entry_versions", "ted_notices", "validation_errors"]

if ENGINE == "pg":
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "pg")); _sys.path.insert(0, str(ROOT / "audit"))
    from common import connect as _pgconnect  # noqa: E402
    from pgdialect import to_pg  # noqa: E402
    from pg_overrides import PG_OVERRIDES, PG_PIVOTS  # noqa: E402
    pg = _pgconnect(autocommit=True)
    pg.execute(f"SET search_path TO lp_mirror_{VER}, public")
    pg.execute("SET work_mem = '512MB'")
    _have = {r[0] for r in pg.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = %s", (f"lp_mirror_{VER}",)).fetchall()}
    TABLES = [t for t in TABLES if t in _have]

    def run(sql: str, cid: str = "") -> None:
        q = PG_OVERRIDES.get(cid) or to_pg(sql).replace("CREATE TABLE", "CREATE TEMPORARY TABLE")
        pg.execute(q)
else:
    con = duckdb.connect()
    con.execute("SET preserve_insertion_order=false")
    TABLES = [t for t in TABLES if (P / t).exists()]
    for t in TABLES:
        con.execute(f"CREATE VIEW {t} AS SELECT * FROM read_parquet('{P / t}/*.parquet', union_by_name=true)")
    con.execute(f"CREATE VIEW idx AS SELECT * FROM read_parquet('{S}/codice/*/*/*/index-*.parquet', union_by_name=true)")
    con.execute(f"CREATE VIEW stg AS SELECT * FROM read_parquet('{S}/codice/*/*/*/andalucia-*.parquet', union_by_name=true)")
    con.execute(f"CREATE VIEW jm AS SELECT * FROM read_parquet('{S}/junta_menores/*/*/rows.parquet', union_by_name=true)")
    con.execute(f"CREATE VIEW ted_stg AS SELECT * FROM read_parquet('{S}/ted/notices.parquet')")

    def run(sql: str, cid: str = "") -> None:
        con.execute(sql)

CHECKS: list[dict] = []


def check(cid: str, area: str, kind: str, title: str, sql: str, expect=None, note: str = "") -> list[tuple]:
    """expect: callable(rows)->bool for pass/fail, or None for informative."""
    sql_pg = None
    if ENGINE == "pg":
        try:
            if cid in PG_PIVOTS:   # PIVOT: forma larga en PostgreSQL + pivotado en Python (mismas reglas que DuckDB)
                sql_pg = PG_PIVOTS[cid]
                long = pg.execute(sql_pg).fetchall()
                pcols = sorted({c for _, c, _ in long})
                cell = {(y, c): n for y, c, n in long}
                ys = sorted({y for y, _, _ in long}, key=lambda v: (v is None, v))
                cols = ["y", *pcols]
                rows = [(y, *[cell.get((y, c), 0) for c in pcols]) for y in ys]
            else:
                sql_pg = PG_OVERRIDES.get(cid) or to_pg(sql)
                cur = pg.execute(sql_pg)
                cols = [d.name for d in cur.description]
                rows = cur.fetchall()
        except Exception as ex:  # se registra como error de traducción/ejecución, no se oculta
            CHECKS.append({"id": cid, "area": area, "kind": kind, "title": title, "sql": " ".join(sql.split()),
                           "sql_pg": sql_pg, "status": "error", "error": str(ex).splitlines()[0], "n_rows": 0,
                           "columns": [], "rows_preview": [], "note": note})
            print(f"{cid:8} ERROR {str(ex).splitlines()[0][:150]}")
            return []
    else:
        rel = con.sql(sql)
        cols = rel.columns
        rows = rel.fetchall()
    with (OUT / f"{cid}.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        w.writerows(rows)
    status = "info" if expect is None else ("pass" if expect(rows) else "fail")
    CHECKS.append({"id": cid, "area": area, "kind": kind, "title": title, "sql": " ".join(sql.split()),
                   "columns": cols, "rows_preview": [list(map(str, r)) for r in rows[:25]], "n_rows": len(rows),
                   **({"sql_pg": sql_pg} if sql_pg else {}),
                   "status": status, "note": note})
    print(f"{cid:8} {status:5} {title}")
    return rows


zero = lambda rows: all((v or 0) == 0 for r in rows for v in r if not isinstance(v, str))  # noqa: E731
SCOPE = "scope_class <> 'execution_only'"

# ============================================================== 1. Recuentos
check("CNT-01", "recuentos", "estructural", "Filas por tabla del modelo procesado",
      " UNION ALL ".join(f"SELECT '{t}' AS tabla, count(*) AS filas FROM {t}" for t in TABLES))
check("CNT-02", "recuentos", "estructural", "Procesos, adjudicaciones y contratos por fuente y ámbito", f"""
    SELECT p.source_id, p.scope_class, count(DISTINCT p.process_id) procesos,
           count(DISTINCT a.award_id) adjudicaciones, count(DISTINCT c.contract_key) contratos
    FROM processes p LEFT JOIN awards a USING (process_id) LEFT JOIN contracts c ON c.award_id = a.award_id
    GROUP BY ALL ORDER BY 1, 2""")
check("CNT-03", "recuentos", "estructural", "Totales comunicados en fase 1 (1,56 M / 1,74 M / 886 k) vs. medidos", """
    SELECT (SELECT count(*) FROM processes) procesos, (SELECT count(*) FROM awards) adjudicaciones,
           (SELECT count(*) FROM contracts) contratos,
           (SELECT count(*) FROM processes WHERE scope_class <> 'execution_only') procesos_ambito_andaluz""",
      expect=lambda r: r[0][0] == 1563950 and r[0][1] == 1738938 and r[0][2] == 886011)
check("CNT-04", "recuentos", "semántica", "Qué significa 'contrato': contratos con nº o fecha de formalización, por fuente", f"""
    SELECT p.source_id, count(*) contratos, count(c.contract_id_raw) con_numero, count(c.issue_date) con_fecha_formalizacion
    FROM contracts c JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 2 DESC""",
      note="En el modelo, un 'contrato' es una adjudicación con nº de contrato o fecha de formalización; no es un registro de contrato independiente.")
check("CNT-05", "recuentos", "semántica", "Adjudicaciones por código de resultado (¿todas son adjudicaciones efectivas?)", """
    SELECT p.source_id, a.result_code, count(*) n FROM awards a JOIN processes p USING (process_id)
    GROUP BY ALL ORDER BY 1, 3 DESC""",
      note="Códigos CODICE 3/4/5/6/7 = desierto/desistimiento/renuncia: son resultados, no adjudicaciones a un proveedor.")

# ============================================================== 2. Unicidad y duplicados
check("INT-01", "integridad", "estructural", "Unicidad de claves primarias", """
    SELECT 'processes.process_id' k, count(*) - count(DISTINCT process_id) dup FROM processes
    UNION ALL SELECT 'awards.award_id', count(*) - count(DISTINCT award_id) FROM awards
    UNION ALL SELECT 'contracts.contract_key', count(*) - count(DISTINCT contract_key) FROM contracts
    UNION ALL SELECT 'organizations.org_key', count(*) - count(DISTINCT org_key) FROM organizations
    UNION ALL SELECT 'suppliers.supplier_key', count(*) - count(DISTINCT supplier_key) FROM suppliers
    UNION ALL SELECT 'award_suppliers(award_id,position)', count(*) - count(DISTINCT (award_id, position)) FROM award_suppliers
    UNION ALL SELECT 'processes(source_id,entry_id)', count(*) - count(DISTINCT (source_id, entry_id)) FROM processes
    UNION ALL SELECT 'lots(process_id,lot_id)', count(*) - count(DISTINCT (process_id, lot_id)) FROM lots""",
      expect=lambda r: all(x[1] == 0 for x in r if x[0] != "lots(process_id,lot_id)"))
check("INT-02", "integridad", "estructural", "Hash de process_id: colisiones (mismo id, distinto entry_id)", """
    SELECT count(*) FROM (SELECT process_id FROM processes GROUP BY 1 HAVING count(DISTINCT entry_id) > 1)""",
      expect=zero)
check("INT-03", "integridad", "estructural", "Huérfanos: hijos sin padre (integridad referencial)", """
    SELECT 'awards→processes' rel, count(*) n FROM awards a ANTI JOIN processes p USING (process_id)
    UNION ALL SELECT 'award_suppliers→awards', count(*) FROM award_suppliers s ANTI JOIN awards a USING (award_id)
    UNION ALL SELECT 'contracts→awards', count(*) FROM contracts c ANTI JOIN awards a USING (award_id)
    UNION ALL SELECT 'lots→processes', count(*) FROM lots l ANTI JOIN processes p USING (process_id)
    UNION ALL SELECT 'contract_events→processes', count(*) FROM contract_events e ANTI JOIN processes p USING (process_id)
    UNION ALL SELECT 'documents→processes', count(*) FROM documents d ANTI JOIN processes p USING (process_id)
    UNION ALL SELECT 'award_suppliers.supplier_key→suppliers', count(*) FROM award_suppliers s
              WHERE s.supplier_key IS NOT NULL AND s.supplier_key NOT IN (SELECT supplier_key FROM suppliers)
    UNION ALL SELECT 'processes.buyer_org_key→organizations', count(*) FROM processes p
              WHERE p.buyer_org_key IS NOT NULL AND p.buyer_org_key NOT IN (SELECT org_key FROM organizations)
    UNION ALL SELECT 'entity_identifiers→entidades', count(*) FROM entity_identifiers e
              WHERE e.entity_key NOT IN (SELECT org_key FROM organizations UNION SELECT supplier_key FROM suppliers)
    UNION ALL SELECT 'processes→entry_versions (latest)', count(*) FROM processes p ANTI JOIN
              (SELECT source_id, entry_id FROM entry_versions WHERE is_latest) v ON v.source_id=p.source_id AND v.entry_id=p.entry_id""",
      expect=zero)
check("INT-04", "integridad", "estructural", "Padres sin hijos esperados (procesos sin órgano / adjudicaciones sin proveedor clave)", f"""
    SELECT source_id, count(*) procesos, count(*) FILTER (buyer_org_key IS NULL) sin_organo,
           count(*) FILTER (n_awards = 0) sin_adjudicacion
    FROM processes WHERE {SCOPE} GROUP BY 1 ORDER BY 1""")
check("INT-05", "integridad", "estructural", "Contadores denormalizados coherentes (n_awards, n_lots, n_suppliers)", """
    WITH a AS (SELECT process_id, count(*) n FROM awards GROUP BY 1),
         l AS (SELECT process_id, count(*) n FROM lots GROUP BY 1),
         s AS (SELECT award_id, count(*) n FROM award_suppliers GROUP BY 1)
    SELECT (SELECT count(*) FROM processes p LEFT JOIN a USING (process_id) WHERE p.n_awards <> coalesce(a.n,0)) n_awards_mal,
           (SELECT count(*) FROM processes p LEFT JOIN l USING (process_id) WHERE p.n_lots <> coalesce(l.n,0)) n_lots_mal,
           (SELECT count(*) FROM awards x LEFT JOIN s USING (award_id) WHERE x.n_suppliers <> coalesce(s.n,0)) n_suppliers_mal""",
      expect=zero)
check("INT-06", "integridad", "estructural", "Linaje: exactamente una versión 'latest' por entrada CODICE", """
    SELECT source_id, count(*) entradas_con_latest_distinto_de_1 FROM (
       SELECT source_id, entry_id, sum(is_latest::int) k FROM entry_versions
       WHERE source_id <> 'junta_menores' GROUP BY 1, 2 HAVING k <> 1) GROUP BY 1""",
      expect=lambda r: len(r) == 0)
check("INT-07", "integridad", "estructural", "Procedencia: toda fila de processes apunta a un RAW existente con el hash declarado", """
    SELECT count(*) procesos, count(DISTINCT prov_raw_path) ficheros_raw_referenciados,
           count(*) FILTER (prov_raw_sha256 IS NULL OR length(prov_raw_sha256) <> 64) hash_invalido FROM processes""",
      expect=lambda r: r[0][2] == 0)
check("DUP-01", "duplicados", "semántica", "Posibles duplicados dentro de una fuente: mismo órgano + nº expediente + título", f"""
    SELECT source_id, count(*) grupos, sum(k) procesos_implicados FROM (
      SELECT source_id, buyer_org_key, upper(folder_id) f, lower(title) t, count(*) k FROM processes
      WHERE {SCOPE} AND folder_id IS NOT NULL GROUP BY ALL HAVING count(*) > 1) GROUP BY 1 ORDER BY 2 DESC""",
      note="Distintas entry_id con el mismo expediente: republicaciones, lotes publicados como expedientes o errores. No se fusionan.")
check("DUP-02", "duplicados", "semántica", "Mismo expediente publicado en dos feeds (entre fuentes)", f"""
    WITH k AS (SELECT DISTINCT source_id, upper(trim(folder_id)) f, lower(trim(buyer_name_raw)) b FROM processes
               WHERE folder_id IS NOT NULL AND {SCOPE})
    SELECT a.source_id s1, b.source_id s2, count(*) n FROM k a JOIN k b ON a.f=b.f AND a.b=b.b AND a.source_id<b.source_id
    GROUP BY ALL ORDER BY 3 DESC""")
check("DUP-03", "duplicados", "estructural", "Adjudicaciones idénticas repetidas dentro de un proceso", """
    SELECT count(*) grupos, sum(k-1) filas_sobrantes FROM (
      SELECT process_id, lot_id, result_code, awarded_tax_exclusive, award_date, contract_id_raw, count(*) k
      FROM awards GROUP BY ALL HAVING count(*) > 1)""")

# ============================================================== 3. Consistencia temporal
check("TMP-01", "temporal", "semántica", "Fechas fuera de rango plausible (antes de 2000 o en el futuro)", """
    SELECT p.source_id,
      count(*) FILTER (a.award_date < DATE '2000-01-01') adj_antes_2000,
      count(*) FILTER (a.award_date > DATE '2026-12-08') adj_futuro,
      count(*) FILTER (a.contract_issue_date < DATE '2000-01-01') form_antes_2000,
      count(*) FILTER (a.contract_issue_date > DATE '2026-12-08') form_futuro
    FROM awards a JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1""")
check("TMP-02", "temporal", "semántica", "Orden de eventos: formalización < adjudicación; adjudicación < fin de plazo de ofertas", """
    SELECT p.source_id, count(*) adjudicaciones,
      count(*) FILTER (a.contract_issue_date < a.award_date) formalizacion_antes_adjudicacion,
      count(*) FILTER (a.award_date < p.tender_deadline_date) adjudicacion_antes_fin_plazo,
      count(*) FILTER (p.tender_deadline_date < p.first_publication_date) fin_plazo_antes_publicacion
    FROM awards a JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1""")
check("TMP-03", "temporal", "semántica", "Retraso adjudicación → formalización (días) por fuente", """
    SELECT p.source_id, count(*) n, median(datediff('day', a.award_date, a.contract_issue_date)) mediana,
           quantile_cont(datediff('day', a.award_date, a.contract_issue_date), 0.95) p95,
           count(*) FILTER (datediff('day', a.award_date, a.contract_issue_date) > 365) mas_de_1_ano
    FROM awards a JOIN processes p USING (process_id)
    WHERE a.award_date IS NOT NULL AND a.contract_issue_date IS NOT NULL GROUP BY 1 ORDER BY 1""")
check("TMP-04", "temporal", "estructural", "Versiones: last_updated >= first_seen_updated", """
    SELECT count(*) FROM processes WHERE last_updated < first_seen_updated""", expect=zero)

# ============================================================== 4. Semántica de importes / estados
check("SEM-01", "semántica", "semántica", "Importes: nulos, ≤0, con IVA < sin IVA, adjudicado > 3× presupuesto", """
    SELECT p.source_id, count(*) n,
      count(*) FILTER (a.awarded_tax_exclusive IS NULL) nulo,
      count(*) FILTER (a.awarded_tax_exclusive <= 0) le_cero,
      count(*) FILTER (a.awarded_payable < a.awarded_tax_exclusive) con_iva_menor,
      count(*) FILTER (a.awarded_tax_exclusive > 3 * p.budget_tax_exclusive AND p.budget_tax_exclusive > 0) gt_3x_presupuesto,
      count(*) FILTER (a.awarded_tax_exclusive > 1e9) gt_1000M
    FROM awards a JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1""")
check("SEM-02", "semántica", "semántica", "Estado del expediente vs. adjudicaciones (ADJ/RES sin adjudicación; PUB con adjudicación)", """
    SELECT source_id, status_code, count(*) n, count(*) FILTER (n_awards = 0) sin_adjudicacion
    FROM processes WHERE source_id LIKE 'placsp%' OR source_id = 'junta_licitaciones'
    GROUP BY ALL HAVING count(*) > 50 ORDER BY 1, 3 DESC""")
check("SEM-03", "semántica", "semántica", "Contratos menores por encima del umbral legal (sin IVA)", """
    SELECT p.source_id, p.contract_type_code, count(*) n,
           count(*) FILTER (a.awarded_tax_exclusive > 15000) gt_15k, count(*) FILTER (a.awarded_tax_exclusive > 40000) gt_40k
    FROM awards a JOIN processes p USING (process_id) WHERE p.source_id IN ('placsp_menores','junta_menores')
    GROUP BY ALL HAVING count(*) > 1000 ORDER BY 1, 3 DESC""")
check("SEM-04", "semántica", "estructural", "Validación pydantic: filas rechazadas (tabla ausente = 0 rechazos)",
      "SELECT count(*) FROM validation_errors" if (P / "validation_errors").exists() else "SELECT 0 AS rechazos",
      expect=zero, note="normalize.py no escribe la tabla si no hay rechazos; _SUMMARY.json registra validation_errors.")
check("SEM-05", "semántica", "semántica", "Ámbito: procesos por clase y combinación de señales", """
    SELECT source_id, scope_class, and_hierarchy, and_buyer_postal, and_execution_nuts, and_source_platform, count(*) n
    FROM processes GROUP BY ALL ORDER BY 1, 7 DESC""")


check("SEM-06", "semántica", "semántica", "Importe repetido en todas las adjudicaciones de un proceso (no sumable)", """
    WITH g AS (SELECT process_id, count(*) n, count(DISTINCT awarded_tax_exclusive) d, max(awarded_tax_exclusive) mx,
                      sum(awarded_tax_exclusive) s FROM awards WHERE awarded_tax_exclusive > 0 GROUP BY 1 HAVING count(*) > 1)
    SELECT p.source_id, count(*) procesos_multiadjudicacion, count(*) FILTER (d = 1) mismo_importe_en_todas,
           round(sum(s)/1e6) suma_ingenua_meur, round(sum(CASE WHEN d = 1 THEN mx ELSE s END)/1e6) suma_sin_repeticion_meur
    FROM g JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1""",
      note="Ej.: acuerdo marco 2020/660297 (Junta) repite 1.196.061.823,65 € en 90 lotes. Las sumas de importes de la fase 1 NO son válidas.")
check("SEM-07", "semántica", "semántica", "Totales ingenuos de importes comunicados en fase 1 vs. sin repetición de importe por proceso", f"""
    WITH g AS (SELECT a.process_id, count(DISTINCT a.awarded_tax_exclusive) d, count(*) n, max(a.awarded_tax_exclusive) mx,
                      sum(a.awarded_tax_exclusive) s FROM awards a WHERE a.awarded_tax_exclusive > 0 GROUP BY 1)
    SELECT p.source_id, round(sum(g.s)/1e6,1) ingenuo_meur,
           round(sum(CASE WHEN g.n > 1 AND g.d = 1 THEN g.mx ELSE g.s END)/1e6,1) corregido_meur
    FROM g JOIN processes p USING (process_id) WHERE p.{SCOPE} GROUP BY 1 ORDER BY 1""")
check("DUP-04", "duplicados", "semántica", "Adjudicaciones idénticas incluido el proveedor (TenderResult repetido en origen)", """
    WITH x AS (SELECT a.process_id, a.lot_id, a.result_code, a.awarded_tax_exclusive, a.award_date, a.contract_id_raw,
                      s.supplier_key, count(*) k
               FROM awards a LEFT JOIN award_suppliers s USING (award_id) GROUP BY ALL HAVING count(*) > 1)
    SELECT p.source_id, count(*) grupos, sum(k - 1) filas_repetidas FROM x JOIN processes p USING (process_id)
    GROUP BY 1 ORDER BY 3 DESC""")
check("CNT-06", "recuentos", "semántica", "Adjudicaciones efectivas (con adjudicatario) vs. resultados sin adjudicación", """
    SELECT p.source_id,
      count(*) resultados,
      count(*) FILTER (a.result_code IN ('3','4','5','6','7') OR a.result_code IN ('Anulado','Borrador','Evaluación','Suspendido','Publicada - convocat')) sin_adjudicacion,
      count(*) FILTER (a.n_suppliers > 0 AND NOT (a.result_code IN ('3','4','5','6','7','Anulado','Borrador','Evaluación','Suspendido','Publicada - convocat'))) efectivas_con_proveedor
    FROM awards a JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1""")
check("TMP-05", "temporal", "semántica", "first_publication_date: fin de plazo anterior a la 'primera publicación' (defecto de derivación)", """
    SELECT source_id, count(*) n, count(*) FILTER (tender_deadline_date < first_publication_date) plazo_antes_publicacion,
           median(datediff('day', tender_deadline_date, first_publication_date)) mediana_dias
    FROM processes WHERE tender_deadline_date IS NOT NULL AND first_publication_date IS NOT NULL GROUP BY 1 ORDER BY 1""",
      note="first_publication_date se toma de los anuncios de la versión vigente; en agregación/Junta la fecha es la de republicación. Defecto del modelo (L-07).")

# ============================================================== 5. Cobertura
check("COV-01", "cobertura", "semántica", "Cobertura temporal: procesos por fuente y año (año = adjudicación más temprana; si no, 1.ª versión)", f"""
    WITH aw AS (SELECT process_id, min(award_date) d FROM awards GROUP BY 1)
    PIVOT (SELECT p.source_id, coalesce(year(aw.d), year(try_cast(left(p.first_seen_updated,10) AS DATE)),
                                        try_cast(left(p.last_updated,4) AS INT)) y
           FROM processes p LEFT JOIN aw USING (process_id) WHERE p.{SCOPE})
    ON source_id USING count(*) GROUP BY y ORDER BY y""",
      note="Años fuera de 2005–2027 corresponden a fechas erróneas en origen (ver TMP-01).")
check("COV-02", "cobertura", "semántica", "Cobertura temporal de registros RAW (versiones) por fuente y año de 'updated'", """
    PIVOT (SELECT source_id, left(updated,4) y FROM idx WHERE kind='entry'
           AND (and_hierarchy OR and_buyer_postal OR and_execution_nuts OR coalesce(and_source_platform,false)))
    ON source_id USING count(*) GROUP BY y ORDER BY y""")
check("COV-03", "cobertura", "semántica", "Órganos activos por fuente y año", f"""
    WITH aw AS (SELECT process_id, min(award_date) d FROM awards GROUP BY 1)
    PIVOT (SELECT p.source_id, p.buyer_org_key, coalesce(year(aw.d), try_cast(left(p.last_updated,4) AS INT)) y
           FROM processes p LEFT JOIN aw USING (process_id) WHERE p.{SCOPE}
           AND coalesce(year(aw.d), try_cast(left(p.last_updated,4) AS INT)) BETWEEN 2012 AND 2026)
    ON source_id USING count(DISTINCT buyer_org_key) GROUP BY y ORDER BY y""")
check("COV-04", "cobertura", "semántica", "Órganos con huecos: activos en año N-1 y N+1 pero sin procesos en N (PLACSP licitaciones+menores)", f"""
    WITH aw AS (SELECT process_id, min(award_date) d FROM awards GROUP BY 1),
    y AS (SELECT DISTINCT p.buyer_org_key o, coalesce(year(aw.d), try_cast(left(p.last_updated,4) AS INT)) y
          FROM processes p LEFT JOIN aw USING (process_id)
          WHERE p.{SCOPE} AND p.source_id IN ('placsp_licitaciones','placsp_menores'))
    SELECT a.y + 1 AS anio_sin_datos, count(*) organos_con_hueco FROM y a JOIN y c ON a.o = c.o AND c.y = a.y + 2
    WHERE NOT EXISTS (SELECT 1 FROM y b WHERE b.o = a.o AND b.y = a.y + 1) AND a.y BETWEEN 2016 AND 2024
    GROUP BY 1 ORDER BY 1""")
check("COV-05", "cobertura", "semántica", "Cobertura por tipo de contrato (etiqueta oficial CODICE cuando existe)", f"""
    WITH cl AS (SELECT code, label FROM read_parquet('{BASE / "processed/codelists.parquet"}') WHERE list='ContractCode')
    SELECT p.source_id, coalesce(cl.label, p.contract_type_code, '(nulo)') tipo, count(*) n
    FROM processes p LEFT JOIN cl ON cl.code = p.contract_type_code WHERE p.{SCOPE}
    GROUP BY ALL ORDER BY 1, 3 DESC""")
check("COV-06", "cobertura", "semántica", "Cobertura por procedimiento (etiqueta oficial CODICE cuando existe)", f"""
    WITH cl AS (SELECT code, label FROM read_parquet('{BASE / "processed/codelists.parquet"}') WHERE list='SyndicationTenderingProcessCode')
    SELECT p.source_id, coalesce(cl.label, p.procedure_code, '(nulo)') procedimiento, count(*) n
    FROM processes p LEFT JOIN cl ON cl.code = p.procedure_code WHERE p.{SCOPE}
    GROUP BY ALL ORDER BY 1, 3 DESC""")
check("COV-07", "cobertura", "semántica", "Contratos menores: adjudicaciones por año y fuente (año de adjudicación)", f"""
    PIVOT (SELECT p.source_id, year(a.award_date) y FROM awards a JOIN processes p USING (process_id)
           WHERE p.source_id IN ('placsp_menores','junta_menores') AND p.{SCOPE} AND year(a.award_date) BETWEEN 2016 AND 2026)
    ON source_id USING count(*) GROUP BY y ORDER BY y""")
check("COV-08", "cobertura", "semántica", "Cobertura de campos clave (% no nulo) por fuente", f"""
    SELECT p.source_id, count(*) procesos,
      round(100*avg((p.buyer_org_key NOT LIKE 'org:name:%')::int),1) organo_con_id,
      round(100*avg((p.cpv_main IS NOT NULL)::int),1) cpv, round(100*avg((p.execution_nuts IS NOT NULL)::int),1) nuts,
      round(100*avg((p.budget_tax_exclusive IS NOT NULL)::int),1) presupuesto,
      round(100*avg((p.procedure_code IS NOT NULL)::int),1) procedimiento,
      round(100*avg((p.ted_uuid IS NOT NULL)::int),1) uuid_ted
    FROM processes p WHERE p.{SCOPE} GROUP BY 1 ORDER BY 1""")
check("COV-09", "cobertura", "semántica", "Cobertura de campos en adjudicaciones (% no nulo) por fuente", f"""
    SELECT p.source_id, count(*) adjudicaciones,
      round(100*avg((a.award_date IS NOT NULL)::int),1) fecha_adj, round(100*avg((a.contract_issue_date IS NOT NULL)::int),1) fecha_form,
      round(100*avg((a.awarded_tax_exclusive IS NOT NULL)::int),1) importe, round(100*avg((a.n_suppliers > 0)::int),1) con_proveedor,
      round(100*avg((a.received_tender_quantity IS NOT NULL)::int),1) n_ofertas
    FROM awards a JOIN processes p USING (process_id) WHERE p.{SCOPE} GROUP BY 1 ORDER BY 1""")
check("COV-10", "cobertura", "semántica", "Cobertura documental: procesos con referencias a documentos (no descargados)", f"""
    WITH d AS (SELECT process_id, count(*) n, count(*) FILTER (kind='LegalDocumentReference') pca,
                      count(*) FILTER (kind='TechnicalDocumentReference') ppt FROM documents GROUP BY 1)
    SELECT p.source_id, count(*) procesos, count(d.process_id) con_documentos,
           count(*) FILTER (d.pca > 0) con_pliego_administrativo, count(*) FILTER (d.ppt > 0) con_pliego_tecnico,
           coalesce(sum(d.n),0) referencias, 0 AS documentos_descargados
    FROM processes p LEFT JOIN d USING (process_id) WHERE p.{SCOPE} GROUP BY 1 ORDER BY 1""")


# ============================================================== 6. Junta XML ⊂ PLACSP agregación (3 niveles)
check("JXC-01", "cobertura", "estructural", "Nivel 1 — entrada: entry_id de la XML Junta presentes en agregación", """
    WITH j AS (SELECT DISTINCT entry_id FROM idx WHERE source_id='junta_licitaciones' AND kind='entry'),
         a AS (SELECT DISTINCT entry_id FROM idx WHERE source_id='placsp_agregacion' AND kind='entry')
    SELECT (SELECT count(*) FROM j) junta_entries, (SELECT count(*) FROM j SEMI JOIN a USING (entry_id)) en_agregacion""",
      expect=lambda r: r[0][0] == r[0][1])
check("JXC-02", "cobertura", "estructural", "Nivel 2 — versión: pares (entry_id, updated) de la XML Junta presentes en agregación", """
    WITH j AS (SELECT DISTINCT entry_id, updated FROM idx WHERE source_id='junta_licitaciones' AND kind='entry'),
         a AS (SELECT DISTINCT entry_id, updated FROM idx WHERE source_id='placsp_agregacion' AND kind='entry')
    SELECT left(j.updated,4) anio, count(*) versiones_junta, count(a.entry_id) en_agregacion,
           round(100*count(a.entry_id)/count(*),2) pct
    FROM j LEFT JOIN a USING (entry_id, updated) GROUP BY 1 ORDER BY 1""")
check("JXC-03", "cobertura", "semántica", "Nivel 3 — contenido: para la misma versión, ¿el registro parseado es idéntico?", """
    WITH j AS (SELECT entry_id, updated, any_value(record_json) r FROM stg WHERE source_id='junta_licitaciones' GROUP BY 1,2),
         a AS (SELECT entry_id, updated, any_value(record_json) r FROM stg WHERE source_id='placsp_agregacion' GROUP BY 1,2)
    SELECT count(*) versiones_comparadas,
           count(*) FILTER (j.r = a.r) identicas,
           count(*) FILTER (j.r <> a.r) distintas,
           count(*) FILTER (json_extract(j.r,'$.results') <> json_extract(a.r,'$.results')) difieren_en_results,
           count(*) FILTER (json_extract(j.r,'$.project') <> json_extract(a.r,'$.project')) difieren_en_project,
           count(*) FILTER (json_extract(j.r,'$.buyer') <> json_extract(a.r,'$.buyer')) difieren_en_buyer,
           count(*) FILTER (json_extract(j.r,'$.notices') <> json_extract(a.r,'$.notices')) difieren_en_notices
    FROM j JOIN a USING (entry_id, updated)""")
check("JXC-04", "cobertura", "estructural", "Inverso: entradas Junta de agregación (enlace juntadeandalucia.es) ausentes en la XML Junta, por año de updated", """
    WITH a AS (SELECT entry_id, min(left(updated,4)) y FROM idx WHERE source_id='placsp_agregacion' AND kind='entry'
               AND coalesce(and_source_platform,false) GROUP BY 1),
         j AS (SELECT DISTINCT entry_id FROM idx WHERE source_id='junta_licitaciones')
    SELECT a.y anio_primera_version, count(*) entradas_junta_en_agregacion, count(j.entry_id) tambien_en_xml
    FROM a LEFT JOIN j USING (entry_id) GROUP BY 1 ORDER BY 1""")


# ============================================================== 7. TED
run("""CREATE TABLE ted_ids AS
    SELECT publication_number, publication_date, notice_type,
           lower(json_extract_string(fields_json, '$."notice-identifier"')) notice_id,
           list_transform(procedure_ids, lambda x: lower(x)) proc_ids,
           list_transform(internal_ids, lambda x: upper(regexp_replace(x, '\\s', '', 'g'))) int_ids,
           list_transform(buyer_ids, lambda x: upper(regexp_replace(x, '^ES', ''))) b_ids
    FROM ted_stg""", "SETUP-ted_ids")
run("""CREATE TABLE ted_proc AS SELECT DISTINCT unnest(proc_ids) pid FROM ted_ids""", "SETUP-ted_proc")
run("""CREATE TABLE ted_notice AS SELECT DISTINCT notice_id nid FROM ted_ids WHERE notice_id IS NOT NULL""", "SETUP-ted_notice")
check("TED-01", "ted", "estructural", "Denominadores: procesos PLACSP, con UUID TED, con coincidencia (procedure-identifier / notice-identifier)", """
    SELECT p.source_id, p.scope_class, count(*) procesos, count(p.ted_uuid) con_uuid,
           count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc)) match_procedure_id,
           count(*) FILTER (p.ted_uuid NOT IN (SELECT pid FROM ted_proc) AND p.ted_uuid IN (SELECT nid FROM ted_notice)) match_solo_notice_id,
           count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc) OR p.ted_uuid IN (SELECT nid FROM ted_notice)) match_alguno,
           round(100.0*count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc)) / nullif(count(p.ted_uuid),0), 2) pct_sobre_con_uuid,
           round(100.0*count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc)) / count(*), 2) pct_sobre_procesos
    FROM processes p WHERE p.source_id IN ('placsp_licitaciones','placsp_agregacion') GROUP BY ALL ORDER BY 1, 2""")
check("TED-02", "ted", "semántica", "Denominador relevante: procesos SARA (OverThreshold) — solo esos deben ir a TED", """
    SELECT s.source_id, count(DISTINCT s.entry_id) entradas,
           count(DISTINCT s.entry_id) FILTER (json_extract_string(s.record_json,'$.process.over_threshold') = 'true') sara,
           count(DISTINCT s.entry_id) FILTER (json_extract_string(s.record_json,'$.process.over_threshold') = 'true'
                                              AND json_extract_string(s.record_json,'$.uuid') IS NOT NULL) sara_con_uuid,
           count(DISTINCT s.entry_id) FILTER (json_extract_string(s.record_json,'$.process.over_threshold') = 'true'
                                              AND s.updated >= '2024') sara_version_2024_o_posterior,
           count(DISTINCT s.entry_id) FILTER (json_extract_string(s.record_json,'$.process.over_threshold') = 'true'
                                              AND s.updated >= '2024' AND json_extract_string(s.record_json,'$.uuid') IS NOT NULL) sara_2024_con_uuid
    FROM stg s WHERE s.source_id IN ('placsp_licitaciones','placsp_agregacion') GROUP BY 1""",
      note="Cuenta sobre entradas en staging (ámbito Andalucía, cualquier versión).")
check("TED-03", "ted", "semántica", "Cobertura temporal del UUID y de la coincidencia (año de 1.ª versión del proceso)", """
    SELECT p.source_id, left(p.first_seen_updated, 4) anio, count(*) procesos, count(p.ted_uuid) con_uuid,
           count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc)) match_procedure_id
    FROM processes p WHERE p.source_id IN ('placsp_licitaciones','placsp_agregacion') AND p.scope_class <> 'execution_only'
    GROUP BY ALL HAVING count(p.ted_uuid) > 0 ORDER BY 1, 2""")
check("TED-04", "ted", "semántica", "Falsos positivos (UUID coincide): coherencia de nº expediente y de identificador del órgano", """
    WITH pr AS (SELECT p.process_id, p.source_id, p.ted_uuid, upper(regexp_replace(p.folder_id, '\\s', '', 'g')) fid,
                       list(DISTINCT e.value_normalized) oids
                FROM processes p LEFT JOIN entity_identifiers e ON e.entity_key = p.buyer_org_key
                WHERE p.ted_uuid IS NOT NULL GROUP BY 1, 2, 3, 4),
         m AS (SELECT pr.process_id, pr.source_id, bool_or(list_contains(t.int_ids, pr.fid)) folder_ok,
                      bool_or(len(list_intersect(t.b_ids, pr.oids)) > 0) organo_ok,
                      bool_or(len(t.int_ids) > 0) ted_tiene_expediente, bool_or(len(t.b_ids) > 0) ted_tiene_organo
               FROM pr JOIN ted_ids t ON list_contains(t.proc_ids, pr.ted_uuid) OR t.notice_id = pr.ted_uuid GROUP BY 1, 2)
    SELECT source_id, count(*) procesos_enlazados,
           count(*) FILTER (folder_ok AND organo_ok) expediente_y_organo_coinciden,
           count(*) FILTER (folder_ok AND NOT organo_ok) solo_expediente,
           count(*) FILTER (organo_ok AND NOT folder_ok) solo_organo,
           count(*) FILTER (NOT folder_ok AND NOT organo_ok) ninguno_sospechoso,
           count(*) FILTER (NOT folder_ok AND NOT organo_ok AND ted_tiene_expediente AND ted_tiene_organo) ninguno_con_datos_ted
    FROM m GROUP BY 1 ORDER BY 1""",
      note="En agregación el órgano no tiene NIF/ID plataforma (solo nombre o DIR3), por lo que 'organo_ok' es estructuralmente imposible: no es evidencia de falso positivo.")
check("TED-05", "ted", "semántica", "Falsos negativos del UUID: pares alta confianza (órgano + expediente) sin UUID coincidente", """
    WITH pr AS (SELECT DISTINCT p.process_id, p.source_id, p.ted_uuid, upper(regexp_replace(p.folder_id, '\\s', '', 'g')) fid,
                       e.value_normalized oid
                FROM processes p JOIN entity_identifiers e ON e.entity_key = p.buyer_org_key
                WHERE p.folder_id IS NOT NULL AND p.source_id IN ('placsp_licitaciones','placsp_agregacion')),
         t AS (SELECT publication_number, proc_ids, unnest(int_ids) iid, unnest(b_ids) bid FROM ted_ids
               WHERE len(int_ids) > 0 AND len(b_ids) > 0),
         hi AS (SELECT DISTINCT pr.process_id, pr.source_id, pr.ted_uuid, t.publication_number, t.proc_ids
                FROM pr JOIN t ON t.iid = pr.fid AND t.bid = pr.oid)
    , per AS (SELECT process_id, source_id, any_value(ted_uuid) ted_uuid, bool_or(list_contains(proc_ids, ted_uuid)) uuid_en_alguno
              FROM hi GROUP BY 1, 2)
    SELECT source_id, count(*) procesos_regla_alta,
           count(*) FILTER (uuid_en_alguno) tambien_por_uuid,
           count(*) FILTER (ted_uuid IS NULL) falsos_negativos_uuid_sin_uuid,
           count(*) FILTER (ted_uuid IS NOT NULL AND NOT coalesce(uuid_en_alguno, false)) conflicto_uuid_distinto
    FROM per GROUP BY 1""",
      note="'falsos_negativos_uuid_sin_uuid' = enlazables por regla alta pero sin UUID. 'conflicto_uuid_distinto' = la regla alta apunta a un anuncio con otro procedure-identifier.")
check("TED-06", "ted", "semántica", "Anuncios TED ES61 enlazados a algún proceso, por año (cobertura inversa)", """
    WITH lk AS (SELECT DISTINCT t.publication_number FROM ted_ids t, processes p
                WHERE p.ted_uuid IS NOT NULL AND (list_contains(t.proc_ids, p.ted_uuid) OR t.notice_id = p.ted_uuid))
    SELECT year(t.publication_date) anio, count(*) anuncios, count(lk.publication_number) enlazados_por_uuid,
           round(100.0*count(lk.publication_number)/count(*),1) pct
    FROM ted_ids t LEFT JOIN lk USING (publication_number) GROUP BY 1 ORDER BY 1""")

(OUT / "results.json").write_text(json.dumps({"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "version": VER, "engine": ENGINE,
                                               "checks": CHECKS}, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", len(CHECKS), "checks")
