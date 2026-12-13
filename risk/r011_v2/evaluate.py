"""R011 v1 vs v2 evaluation on the known cases and their controls (read-only).

    LOPUBLICO_PGHOST=<socket dir> .venv/bin/python -m risk.r011_v2.evaluate \
        --schema lp_risk_run_20261211t165637z --mapping /tmp/cohorte_a_mapping.tsv \
        --output /tmp/r011_v2_eval.json

The session is READ ONLY. Nothing is written to the run schema, the release
or lp_meta. R011 v1 results are read from the run's ``signal`` table as they
are; R011 v2 is computed in memory and reported separately.

Order of operations (protocol v2):
1. Resolve the four known cases (unique process_id or stop).
2. Select controls per positive from input variables only (v1 and v2).
3. Only then read R011 v1 status and compute R011 v2 for positives and controls.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from risk.backtest.evaluate_known_cases import REGISTRY, read_tsv, resolve_mapping, select_matched_controls
from risk.r011_v2 import classify as C
from risk.r011_v2 import controls as K

ROOT = Path(__file__).resolve().parents[2]
SQL = Path(__file__).resolve().parent / "sql"
SCHEMA_RE = re.compile(r"^lp_risk_run_[0-9a-z]+$")
BACKBONE = "placsp_licitaciones"
ATTESTATIONS = ROOT / "config/r011_v2_coverage_attestations.tsv"


def sql(name: str, schema: str) -> str:
    if not SCHEMA_RE.match(schema):
        raise SystemExit(f"Esquema no válido: {schema}")
    return (SQL / name).read_text(encoding="utf-8").replace("{S}", schema)


def rows(pg, query: str, params: dict | None = None) -> list[dict]:
    cur = pg.execute(query, params or {})
    cols = [d.name for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


class Context:
    def __init__(self, pg, schema: str):
        self.pg, self.schema = pg, schema
        self.ingestion = {r["source_id"]: r for r in rows(pg, sql("ingestion_periods.sql", schema))}
        self._body_nif: dict[str, dict] = {}
        self.gap_cache: dict[tuple, dict] = {}
        self.award_sources = [r["source_id"] for r in rows(pg, f"SELECT DISTINCT source_id FROM {schema}.aw")]

    def channel(self, source_id: str, first_observed, is_process_source=False) -> C.Channel:
        ing = self.ingestion.get(source_id)
        return C.Channel(
            source_id=source_id,
            ingested_years=frozenset(ing["ingested_years"]) if ing else frozenset(),
            period_basis=ing["period_basis"] if ing else "sin_registro",
            buyer_first_observed=first_observed,
            is_process_source=is_process_source,
        )

    def body_nif(self, bodies: list[str]) -> dict[str, dict]:
        missing = [b for b in bodies if b and b not in self._body_nif]
        if missing:
            for r in rows(self.pg, sql("body_nif.sql", self.schema), {"bodies": missing}):
                self._body_nif[r["body_key"]] = r
        return {b: self._body_nif.get(b) for b in bodies if b}

    def buyer(self, body_key: str) -> dict:
        """Official buyer rule (DIR3 estricto, ``classify.buyer_key``)."""
        info = self.body_nif([body_key]).get(body_key) or {
            "nifs": [], "entity_key": None, "entity_link_basis": None, "dir3_bodies": [], "nif_entities": []}
        key, basis = C.buyer_key(body_key, set(info["nifs"]), info["entity_key"], info["entity_link_basis"])
        bodies = sorted(set(info["dir3_bodies"]) | {body_key}) if basis == "nif_y_dir3_acreditado" else [body_key]
        return {"buyer_key": key, "basis": basis, "bodies": bodies, "nifs": info["nifs"],
                "dir3_entity": info["entity_key"], "entity_link_basis": info["entity_link_basis"],
                "nif_entities_regla_anterior": info["nif_entities"]}


def process_facts(pg, schema: str, process_id: str) -> dict | None:
    r = rows(pg, f"SELECT * FROM {schema}.proc WHERE process_id = %(p)s", {"p": process_id})
    return r[0] if r else None


def sector_gaps(ctx: "Context", ref_date: date) -> dict:
    """Sources of the run whose usable sector history does not cover each window year.

    ``sin_historial_sectorial_utilizable``: no award with valid award date,
    identified supplier and CPV in that year. ``historial_sectorial_parcial``:
    usable awards are under half of the source's awards that year. Descriptive
    only; never used to upgrade coverage.
    """
    years = C.window_years(ref_date)
    if tuple(years) in ctx.gap_cache:
        return ctx.gap_cache[tuple(years)]
    matrix = rows(ctx.pg, sql("history_usable_by_source_year.sql", ctx.schema), {"y0": years[0], "y1": years[-1]})
    by_source: dict[str, dict[int, dict]] = {s: {} for s in ctx.award_sources}
    for r in matrix:
        by_source.setdefault(r["source_id"], {})[r["year"]] = r
    gaps = []
    for source, per_year in sorted(by_source.items()):
        missing = [y for y in years if not (per_year.get(y) or {}).get("usable_sector")]
        partial = [y for y in years if y not in missing
                   and per_year[y]["usable_sector"] < 0.5 * per_year[y]["awards"]]
        if missing:
            gaps.append(f"{source}:sin_historial_sectorial_utilizable:{missing}")
        if partial:
            gaps.append(f"{source}:historial_sectorial_parcial:{partial}")
    ctx.gap_cache[tuple(years)] = result = {"years": years, "gaps": gaps,
            "usable_sector_by_source_year": {
                s: {str(y): {"awards": v["awards"], "usable_sector": v["usable_sector"]} for y, v in d.items()}
                for s, d in by_source.items()}}
    return result


def evaluate_v2(ctx: Context, process_id: str, attestations=()) -> dict:
    pg, schema = ctx.pg, ctx.schema
    p = process_facts(pg, schema, process_id)
    if p is None:
        return {"process_id": process_id, "state": "process_not_in_run"}
    facts = C.ProcessFacts(process_id, p["urgency_code"], bool(p["date_ok"]), p["ref_date"],
                           p["ref_date_basis"], p["body_key"], p["cpv_main"])
    pre = C.process_precheck(facts)
    if pre:
        return {"process_id": process_id, "state": pre[0], "reasons": [pre[1]]}
    ref = p["ref_date"]
    buyer = ctx.buyer(p["body_key"])
    channels_rows = rows(pg, sql("buyer_channels.sql", schema), {"bodies": buyer["bodies"]})
    channels = [ctx.channel(r["source_id"], r["first_observed"], r["source_id"] == p["source_id"])
                for r in channels_rows]
    buyer_cov = C.buyer_coverage(ref, buyer["buyer_key"], channels, attestations)
    gaps = sector_gaps(ctx, ref)
    backbone = ctx.channel(BACKBONE, None) if BACKBONE in ctx.ingestion else None
    sector_cov = C.sector_coverage(ref, backbone, gaps["gaps"], attestations)

    release_suppliers = rows(pg, sql("process_suppliers.sql", schema), {"process_id": process_id})
    run_suppliers = [r["supplier_key"] for r in rows(
        pg, f"SELECT DISTINCT supplier_key FROM {schema}.aw WHERE process_id = %(p)s AND supplier_identified",
        {"p": process_id})]
    histories, details = [], []
    for key in run_suppliers:
        h = rows(pg, sql("supplier_history.sql", schema), {
            "supplier_key": key, "process_id": process_id, "ref_date": ref,
            "body_key": p["body_key"], "buyer_bodies": buyer["bodies"], "cpv_main": p["cpv_main"]})[0]
        is_ute = bool(re.match(r"^sup:nif:U", key or ""))
        hist = C.SupplierHistory(key, True, is_ute, (), h["prior_total"], h["prior_cpv_known"],
                                 h["prior_same_body"], h["prior_same_buyer_key"], h["prior_same_cpv"])
        histories.append(hist)
        details.append({"supplier_key": key, **{k: v for k, v in h.items()}})
    for r in release_suppliers:
        if not r["identified"]:
            histories.append(C.SupplierHistory(r["supplier_key"], False, bool(r["is_ute"])))
            details.append({"supplier_key": r["supplier_key"], "identified": False, "is_ute": r["is_ute"],
                            "names": r["names"], "nif_kind": r["nif_kind"]})
    result = C.classify_process(facts, histories, buyer_cov, sector_cov)
    result.update({
        "ref_date": ref, "window_start": C.window_start(ref), "window_years": C.window_years(ref),
        "buyer": buyer, "buyer_channels": channels_rows, "supplier_details": details,
        "sector_gaps_count": len(gaps["gaps"]), "sector_gaps": gaps["gaps"],
        "usable_sector_by_source_year": gaps["usable_sector_by_source_year"],
    })
    return result


def read_v1(pg, schema: str, process_id: str) -> dict | None:
    r = rows(pg, f"SELECT status, intensity, reason, evidence FROM {schema}.signal "
                 "WHERE process_id = %(p)s AND indicator = 'R011'", {"p": process_id})
    return r[0] if r else None


def candidate(row: dict, buyer_key: str | None) -> K.Candidate:
    return K.Candidate(
        process_id=row["process_id"], source_id=row["source_id"], year=row["year"],
        contract_type=row["contract_type"], procedure_code=row["procedure_code"], cpv_main=row["cpv_main"],
        body_key=row["body_key"], buyer_key=buyer_key,
        amount=float(row["amount"]) if row["amount"] is not None else None,
        amount_complete=bool(row["amount_complete"]), suppliers=frozenset(row["suppliers"] or []),
        n_award_rows=row["n_award_rows"], urgency_code=row["urgency_code"], date_ok=bool(row["date_ok"]),
        ref_date_basis=row["ref_date_basis"], ref_year_ok=row["ref_date"] >= C.MIN_REF_DATE)


def run(schema: str, mapping: Path) -> dict:
    sys.path.insert(0, str(ROOT / "pg"))
    from common import connect  # noqa: E402

    registry = read_tsv(REGISTRY)
    resolved = resolve_mapping(read_tsv(mapping), [r["case_id"] for r in registry])
    if any(v["mapping_status"] != "mapped" for v in resolved.values()):
        raise SystemExit(f"Casos sin enlace único: { {k: v['mapping_status'] for k, v in resolved.items()} }")
    known_ids = {v["process_id"] for v in resolved.values()}
    targets = [(r["case_id"], resolved[r["case_id"]]["process_id"]) for r in registry
               if r["r011_target"].lower() == "true"]

    with connect() as pg:
        pg.execute("SET TRANSACTION READ ONLY")
        pg.execute("SET LOCAL statement_timeout = 0")
        run_row = rows(pg, "SELECT run_id, methodology_version, finished_at FROM lp_risk.run "
                           "WHERE schema_name = %(s)s AND mode = 'real'", {"s": schema})
        if not run_row:
            raise SystemExit(f"{schema} no es una ejecución real registrada")
        ctx = Context(pg, schema)
        attestations = C.load_attestations(ATTESTATIONS)

        # Step 2: control selection (input variables only).
        v1_controls = select_matched_controls(pg, schema, sorted(known_ids), targets)
        selections = {}
        for case_id, pid in targets:
            pos_row = rows(pg, sql("universe.sql", schema) + "", {
                "source_id": process_facts(pg, schema, pid)["source_id"],
                "year": process_facts(pg, schema, pid)["year"]})
            universe = {r["process_id"]: r for r in pos_row}
            bodies = sorted({r["body_key"] for r in universe.values() if r["body_key"]})
            ctx.body_nif(bodies)
            bkey = {b: ctx.buyer(b)["buyer_key"] for b in bodies}
            cands = [candidate(r, bkey.get(r["body_key"])) for r in universe.values()]
            pos = next(c for c in cands if c.process_id == pid)
            sel = K.select(case_id, pos, cands, known_ids)
            sel["positive"] = K.describe(pos, pos, 0) | {"amount": pos.amount}
            sel["v1_reference_controls"] = [r[1] for r in v1_controls if r[0] == case_id]
            selections[case_id] = sel

        # Step 3: R011 v1 (as stored) and v2 (computed) for positives and selected controls.
        cases = []
        for case_id, pid in targets:
            cases.append({"case_id": case_id, "process_id": pid,
                          "r011_v1": read_v1(pg, schema, pid), "r011_v2": evaluate_v2(ctx, pid, attestations)})
            for ctrl in selections[case_id]["controls"]:
                v1 = read_v1(pg, schema, ctrl["process_id"])
                v2 = evaluate_v2(ctx, ctrl["process_id"], attestations)
                ctrl["r011_v1_status"] = v1["status"] if v1 else None
                ctrl["r011_v2_state"] = v2["state"]
                ctrl["r011_v2_reasons"] = v2.get("reasons")
                ctrl["r011_v2_buyer_coverage"] = v2.get("buyer_coverage")
                ctrl["buyer_first_observed"] = min(
                    (ch["first_observed"] for ch in v2.get("buyer_channels", []) if ch["first_observed"]),
                    default=None)
                ctrl["supplier_details"] = v2.get("supplier_details")
        non_targets = [{"case_id": r["case_id"], "process_id": resolved[r["case_id"]]["process_id"],
                        "r011_v1": read_v1(pg, schema, resolved[r["case_id"]]["process_id"]),
                        "r011_v2": evaluate_v2(ctx, resolved[r["case_id"]]["process_id"])}
                       for r in registry if r["r011_target"].lower() != "true"]
    return {
        "version": C.VERSION, "status": "diagnostic_not_validation", "schema": schema,
        "run": run_row[0], "in_composite": False, "attestations": [a.__dict__ for a in attestations],
        "ingestion_periods": list(ctx.ingestion.values()),
        "cases": cases, "non_target_cases": non_targets, "controls": selections,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--schema", required=True)
    ap.add_argument("--mapping", type=Path, required=True)
    ap.add_argument("--output", type=Path, default=Path("/tmp/r011_v2_eval.json"))
    a = ap.parse_args()
    report = run(a.schema, a.mapping)
    a.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    for c in report["cases"]:
        print(c["case_id"], "v1:", (c["r011_v1"] or {}).get("status"), "| v2:", c["r011_v2"]["state"])
    for case_id, s in report["controls"].items():
        print(case_id, "controles por nivel:", s["counts_by_level"], "nivel elegido:", s["selected_level"])
    print("informe:", a.output)


if __name__ == "__main__":
    main()
