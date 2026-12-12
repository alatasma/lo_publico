"""Persist and publish R011 v2 for the webapp (diagnostic outside the composite IRC).

Computes R011 v2 for every process of one IRC run with the official buyer rule
(DIR3 estricto) and the same code as the population evaluation
(``population.run``, ``classify.py``), and stores it in a NEW schema
``lp_risk_r011v2_<run_id>``. It never modifies the run schema, R011 v1, the
IRC scores or any existing table.

    # 1) dry run (default): compute and check, no writes
    .venv/bin/python -m risk.r011_v2.publish --schema lp_risk_run_20261211t165637z \\
        --expect-fingerprint e64ec22b8a75dce039e466bbcf72c642fd464251d2b074b90fab8a538ac40d72
    # 2) write the new schema (needs authorization on the production database)
    ... --write
    # 3) point lp_risk.current_r011_v2_* to it and refresh lp_public_v2.mv_risk_r011_v2* (needs migration 0013)
    ... --publish

``--target-host/--target-db`` write to another PostgreSQL database (for
example an isolated test cluster); the source is always read in a READ ONLY
transaction. ``--only-processes FILE`` limits the written rows to the listed
process ids (test targets only).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from risk.r011_v2 import classify as C
from risk.r011_v2.evaluate import ROOT, rows, sql
from risk.r011_v2.population import OFFICIAL_BUYER_RULE, fingerprint, run as population_run

if TYPE_CHECKING:
    import psycopg

TARGET_PREFIX = "lp_risk_r011v2_"
TOP_ANTECEDENTS = 5

# Column lists shared with app/db/migrations/0013_risk_r011_v2.sql (placeholder views must match exactly).
RUN_COLUMNS = [("run_id", "text"), ("run_schema", "text"), ("version", "text"), ("buyer_rule", "text"),
               ("fingerprint", "text"), ("computed_at", "timestamptz"), ("attestations", "int"),
               ("n_processes", "bigint"), ("n_emergency", "bigint")]
PROCESS_COLUMNS = [("process_id", "text"), ("state", "text"), ("reasons", "text[]"), ("v1_status", "text"),
                   ("ref_date", "date"), ("window_start", "date"), ("buyer_basis", "text"),
                   ("buyer_coverage", "text"), ("buyer_coverage_reasons", "text[]"), ("sector_coverage", "text"),
                   ("sector_coverage_reasons", "text[]"), ("n_suppliers", "int"), ("n_identified", "int")]
SUPPLIER_COLUMNS = [("process_id", "text"), ("ord", "int"), ("supplier_key", "text"), ("identified", "boolean"),
                    ("is_ute", "boolean"), ("state", "text"), ("reasons", "text[]"), ("v1_outcome", "text"),
                    ("prior_total", "int"), ("prior_cpv_known", "int"), ("prior_same_body", "int"),
                    ("prior_same_buyer", "int"), ("prior_same_cpv", "int"), ("antecedents_total", "int"),
                    ("antecedents", "jsonb")]
TABLES = {"meta": RUN_COLUMNS, "process": PROCESS_COLUMNS, "supplier": SUPPLIER_COLUMNS}
VIEWS = {"current_r011_v2_run": "meta", "current_r011_v2_process": "process", "current_r011_v2_supplier": "supplier"}
PUBLIC_MVS = ("mv_risk_r011_v2_run", "mv_risk_r011_v2", "mv_risk_r011_v2_supplier")


def target_schema(run_id: str) -> str:
    name = TARGET_PREFIX + run_id.lower()
    if not re.fullmatch(r"lp_risk_r011v2_[0-9a-z]+", name):
        raise SystemExit(f"identificador de ejecución no válido: {run_id}")
    return name


def non_emergency_state(urgency_code: str | None, _cache: dict = {}) -> tuple[str, str]:  # noqa: B006
    """State and reason of a non-emergency process: classify.process_precheck on the urgency code only
    (the same rule as population.v2_non_emergency)."""
    if urgency_code == "3":
        raise ValueError("tramitación 3: es un expediente de emergencia")
    if urgency_code not in _cache:
        pre = C.process_precheck(C.ProcessFacts("x", urgency_code, False, None, None, None, None))
        if pre is None or pre[0] not in (C.NO_APLICA, C.DATOS_INSUFICIENTES):
            raise ValueError(f"tramitación {urgency_code!r}: no es un expediente no urgente")
        _cache[urgency_code] = pre
    return _cache[urgency_code]


def process_row(r: dict) -> tuple:
    """Emergency process (population.run detail record) -> process table row."""
    sups = r.get("suppliers") or []
    return (r["process_id"], r["v2_state"], list(r.get("v2_reasons") or []), r.get("v1_status"),
            r.get("ref_date"), r.get("window_start"), r.get("buyer_basis"),
            r.get("buyer_coverage"), r.get("buyer_coverage_reasons"), r.get("sector_coverage"),
            r.get("sector_coverage_reasons"), len(sups), sum(bool(s.get("identified")) for s in sups))


def supplier_rows(r: dict, antecedents: dict[tuple[str, str], dict]) -> list[tuple]:
    """Supplier rows of one emergency process. Identified suppliers first, in the classification order."""
    out = []
    for i, s in enumerate(r.get("suppliers") or []):
        ant = antecedents.get((r["process_id"], s["supplier_key"])) if s.get("identified") else None
        out.append((r["process_id"], i + 1, s.get("supplier_key"), bool(s.get("identified")), bool(s.get("is_ute")),
                    s.get("v2"), list(s.get("v2_reasons") or []), s.get("v1"),
                    s.get("prior_total"), s.get("prior_cpv_known"), s.get("prior_same_body"),
                    s.get("prior_same_buyer"), s.get("prior_same_cpv"),
                    (ant or {}).get("total", 0) if s.get("identified") else None,
                    json.dumps((ant or {}).get("items", []), default=str) if s.get("identified") else None))
    return out


def antecedent_params(report: dict) -> dict:
    """Arrays for pub_supplier_antecedents.sql from the detail records (official buyer groups)."""
    ev = [r for r in report["emergency"] if r.get("buyer_bodies") is not None]
    gmap = {(r["buyer_key"], b) for r in ev if r.get("buyer_nif") for b in r["buyer_bodies"]}
    return {"process_id": [r["process_id"] for r in ev], "ref_date": [r["ref_date"] for r in ev],
            "body_key": [r["body_key"] for r in ev], "cpv_main": [r["cpv_main"] for r in ev],
            "group_key": [r["buyer_key"] if r.get("buyer_nif") else None for r in ev],
            "map_group": [g for g, _ in gmap], "map_body": [b for _, b in gmap], "top": TOP_ANTECEDENTS}


def ddl(schema: str) -> list[str]:
    stmts = [f"CREATE SCHEMA {schema}"]
    for t, cols in TABLES.items():
        stmts.append(f"CREATE TABLE {schema}.{t} ({', '.join(f'{c} {ty}' for c, ty in cols)})")
    return stmts


def post_ddl(schema: str) -> list[str]:
    return [f"ALTER TABLE {schema}.process ADD PRIMARY KEY (process_id)",
            f"ALTER TABLE {schema}.supplier ADD PRIMARY KEY (process_id, ord)",
            f"COMMENT ON SCHEMA {schema} IS 'R011 v2 (diagnóstico fuera del IRC compuesto). Generado por risk/r011_v2/publish.py; no modificar.'",
            f"ANALYZE {schema}.process", f"ANALYZE {schema}.supplier"]


def view_sql(schema: str) -> list[str]:
    return [f"CREATE OR REPLACE VIEW lp_risk.{v} AS SELECT {', '.join(c for c, _ in TABLES[t])} FROM {schema}.{t}"
            for v, t in VIEWS.items()]


def compute(schema: str) -> tuple[dict, dict, dict]:
    """Read-only: population detail report, antecedents and run metadata."""
    sys.path.insert(0, str(ROOT / "pg"))
    from common import connect  # noqa: E402

    report = population_run(schema, OFFICIAL_BUYER_RULE, detail=True)
    with connect() as pg:
        pg.execute("SET TRANSACTION READ ONLY")
        pg.execute("SET LOCAL statement_timeout = 0")
        run_row = rows(pg, "SELECT run_id, methodology_version FROM lp_risk.run WHERE schema_name = %(s)s AND mode = 'real'",
                       {"s": schema})
        if not run_row:
            raise SystemExit(f"{schema} no es una ejecución real registrada")
        ants = {(a["process_id"], a["supplier_key"]): a
                for a in rows(pg, sql("pub_supplier_antecedents.sql", schema), antecedent_params(report))}
    meta = {"run_id": run_row[0]["run_id"], "run_schema": schema, "version": C.VERSION, "buyer_rule": OFFICIAL_BUYER_RULE,
            "fingerprint": fingerprint(report), "computed_at": datetime.now(timezone.utc),
            "attestations": report["attestations"]}
    return report, ants, meta


def write(schema: str, report: dict, ants: dict, meta: dict, target: psycopg.Connection,
          only: set[str] | None = None) -> dict:
    """Create the R011 v2 schema in ``target`` and fill it. Never replaces an existing schema."""
    sys.path.insert(0, str(ROOT / "pg"))
    from common import connect  # noqa: E402

    tgt = target_schema(meta["run_id"])
    if target.execute("SELECT to_regnamespace(%s)", (tgt,)).fetchone()[0]:
        raise SystemExit(f"{tgt} ya existe: los resultados publicados son inmutables (crear otra ejecución)")
    for s in ddl(tgt):
        target.execute(s)
    counts: Counter = Counter()
    emergency = [r for r in report["emergency"] if only is None or r["process_id"] in only]
    with target.cursor().copy(f"COPY {tgt}.process ({', '.join(c for c, _ in PROCESS_COLUMNS)}) FROM STDIN") as cp:
        for r in emergency:
            cp.write_row(process_row(r))
            counts[r["v2_state"]] += 1
        # Non-emergency processes: streamed from the run (read-only), state from classify.process_precheck.
        with connect() as src:
            src.execute("SET TRANSACTION READ ONLY")
            src.execute("SET LOCAL statement_timeout = 0")
            q = (f"SELECT p.process_id, p.urgency_code, s.status FROM {schema}.proc p "
                 f"LEFT JOIN {schema}.signal s ON s.process_id = p.process_id AND s.indicator = 'R011' "
                 "WHERE p.urgency_code IS DISTINCT FROM '3'" + (" AND p.process_id = ANY(%(only)s)" if only is not None else ""))
            with src.cursor(name="r011_v2_non_emergency") as cur:
                cur.itersize = 50_000
                cur.execute(q, {"only": sorted(only)} if only is not None else None)
                for pid, urgency, v1 in cur:
                    state, reason = non_emergency_state(urgency)
                    cp.write_row((pid, state, [reason], v1) + (None,) * (len(PROCESS_COLUMNS) - 4))
                    counts[state] += 1
    with target.cursor().copy(f"COPY {tgt}.supplier ({', '.join(c for c, _ in SUPPLIER_COLUMNS)}) FROM STDIN") as cp:
        for r in emergency:
            for row in supplier_rows(r, ants):
                cp.write_row(row)
    target.execute(f"INSERT INTO {tgt}.meta VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                   (meta["run_id"], meta["run_schema"], meta["version"], meta["buyer_rule"], meta["fingerprint"],
                    meta["computed_at"], meta["attestations"], sum(counts.values()), len(emergency)))
    for s in post_ddl(tgt):
        target.execute(s)
    return {"schema": tgt, "states": dict(counts)}


def publish(target: psycopg.Connection, run_id: str) -> dict:
    """Point lp_risk.current_r011_v2_* to the run's R011 v2 schema and refresh the public views (migration 0013)."""
    tgt = target_schema(run_id)
    if not target.execute("SELECT to_regnamespace(%s)", (tgt,)).fetchone()[0]:
        raise SystemExit(f"{tgt} no existe: ejecutar antes con --write")
    if not target.execute("SELECT to_regclass('lp_public_v2.mv_risk_r011_v2')").fetchone()[0]:
        raise SystemExit("falta la migración 0013_risk_r011_v2 (app/db/migrate.py)")
    for s in view_sql(tgt):
        target.execute(s)
    target.commit()
    out = {}
    for mv in PUBLIC_MVS:
        target.execute(f"REFRESH MATERIALIZED VIEW lp_public_v2.{mv}")
        target.commit()
        out[mv] = target.execute(f"SELECT count(*) FROM lp_public_v2.{mv}").fetchone()[0]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--schema", required=True)
    ap.add_argument("--expect-fingerprint", help="abortar si la huella de la población no coincide")
    ap.add_argument("--write", action="store_true", help="crear y llenar lp_risk_r011v2_<run_id> en el destino")
    ap.add_argument("--publish", action="store_true", help="apuntar lp_risk.current_r011_v2_* y refrescar la capa pública")
    ap.add_argument("--target-host", help="socket/host del PostgreSQL de destino (por defecto, la base local)")
    ap.add_argument("--target-port", type=int, help="puerto del PostgreSQL de destino")
    ap.add_argument("--target-db", help="base de destino (por defecto, la base local)")
    ap.add_argument("--only-processes", type=Path, help="fichero con un process_id por línea (solo destinos de prueba)")
    a = ap.parse_args()
    if a.only_processes and not a.target_host:
        raise SystemExit("--only-processes solo se admite con un destino de prueba (--target-host)")

    report, ants, meta = compute(a.schema)
    em = report["emergency"]
    print("huella:", meta["fingerprint"], "| regla:", meta["buyer_rule"], "| ejecución:", meta["run_id"])
    print("emergencias:", Counter(r["v2_state"] for r in em))
    print("activaciones v1 -> v2:", Counter(r["v2_state"] for r in em if r["v1_status"] == "activada"))
    if a.expect_fingerprint and meta["fingerprint"] != a.expect_fingerprint:
        raise SystemExit(f"huella distinta de la esperada ({a.expect_fingerprint}): no se escribe nada")
    if not (a.write or a.publish):
        print("simulación: no se ha escrito nada (usar --write / --publish)")
        return

    import psycopg

    sys.path.insert(0, str(ROOT / "pg"))
    from common import connect  # noqa: E402
    target = (psycopg.connect(host=a.target_host, port=a.target_port, dbname=a.target_db or "postgres")
              if a.target_host else connect())
    with target:
        if a.write:
            only = set(a.only_processes.read_text().split()) if a.only_processes else None
            res = write(a.schema, report, ants, meta, target, only)
            target.commit()
            print("escrito", res["schema"], res["states"])
        if a.publish:
            print("publicado", publish(target, meta["run_id"]))


if __name__ == "__main__":
    main()
