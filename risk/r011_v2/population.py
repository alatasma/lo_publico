"""Population evaluation of R011 v1 vs v2 on one IRC run (read-only).

    LOPUBLICO_PGHOST=<socket dir> .venv/bin/python -m risk.r011_v2.population \
        --schema lp_risk_run_20261211t165637z --output /tmp/r011_v2_population.json

Uses exactly the same classification code as ``evaluate.py`` (``classify.py``
and ``evaluate.Context``/``sector_gaps``); only the feature gathering is
batched. R011 v1 is read from the run's ``signal`` table and, for emergency
processes, independently recomputed from the same features to check that the
stored v1 is reproduced.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from risk.r011_v2 import classify as C
from risk.r011_v2.evaluate import ATTESTATIONS, BACKBONE, ROOT, Context, rows, sector_gaps, sql

V2_STATES = (C.NO_APLICA, C.DATOS_INSUFICIENTES, C.CON_ANTECEDENTES, C.NO_EVALUABLE_COBERTURA,
             C.SIN_ANTECEDENTES_OBSERVADOS, C.SIN_ANTECEDENTES_VERIFICADA)
V1_STATES = ("activada", "no_activada", "no_evaluable", "no_aplica")
# dir3_estricto: regla oficial de R011 v2. nif_entidad_unica: regla de PR #10, solo referencia histórica.
BUYER_RULES = ("dir3_estricto", "nif_entidad_unica")
OFFICIAL_BUYER_RULE = "dir3_estricto"
DIR3_BASIS = C.DIR3_SOURCE_BASIS


def v2_non_emergency(urgency: str | None) -> str:
    """v2 state of a non-emergency process (process_precheck on urgency only)."""
    facts = C.ProcessFacts("x", urgency, False, None, None, None, None)
    return C.process_precheck(facts)[0]


def v1_supplier(h: dict) -> str:
    """Supplier-level R011 v1 outcome (risk/sql/R011.sql, history CTE)."""
    if h["prior_same_body"] == 0 and h["prior_same_cpv"] == 0:
        return "nuevo" if h["prior_total"] == h["prior_cpv_known"] else "historial_cpv_incompleto"
    return "con_historial"


def v1_recompute(p: dict, sups: list[dict]) -> str:
    """Process-level R011 v1 status from the same features (R011.sql CASE)."""
    if p["urgency_code"] is None:
        return "no_evaluable"
    if p["urgency_code"] in ("1", "2"):
        return "no_aplica"
    if p["urgency_code"] != "3":
        return "no_evaluable"
    if (not p["date_ok"] or p["ref_date"] < C.MIN_REF_DATE or p["ref_date_basis"] not in C.AWARD_BASES
            or p["body_key"] is None or p["cpv_main"] is None):
        return "no_evaluable"
    if not sups:
        return "no_evaluable"
    outcomes = [v1_supplier(h) for h in sups]
    if "nuevo" in outcomes:
        return "activada"
    if "historial_cpv_incompleto" in outcomes:
        return "no_evaluable"
    return "no_activada"


def run(schema: str, buyer_rule: str = OFFICIAL_BUYER_RULE, detail: bool = False) -> dict:
    """buyer_rule: 'dir3_estricto' (official R011 v2 rule) or 'nif_entidad_unica'
    (superseded PR #10 rule, historical reference and sensitivity only).

    detail: also keep the facts needed to explain each state (window, coverage
    reasons, buyer bodies, supplier history counts). Used by ``publish.py``;
    the extra keys are not part of ``fingerprint``, so results are identical."""
    if buyer_rule not in BUYER_RULES:
        raise SystemExit(f"regla de comprador no válida: {buyer_rule}")
    sys.path.insert(0, str(ROOT / "pg"))
    from common import connect  # noqa: E402

    attestations = C.load_attestations(ATTESTATIONS)
    with connect() as pg:
        pg.execute("SET TRANSACTION READ ONLY")
        pg.execute("SET LOCAL statement_timeout = 0")
        ro = rows(pg, "SELECT current_setting('transaction_read_only') AS ro")[0]["ro"]
        ctx = Context(pg, schema)

        non_emergency = rows(pg, sql("pop_non_emergency.sql", schema))
        emergency = rows(pg, sql("pop_emergency.sql", schema))

        # Buyer identity (same rule as evaluate.Context.buyer).
        nifs_by_body: dict[str, set[str]] = defaultdict(set)
        bodies_by_nif: dict[str, set[str]] = defaultdict(set)
        entities_by_nif: dict[str, set[str]] = defaultdict(set)
        dir3_by_body: dict[str, str] = {}
        for r in rows(pg, sql("pop_body_nif.sql", schema)):
            nifs_by_body[r["body_key"]].add(r["nif"])
            bodies_by_nif[r["nif"]].add(r["body_key"])
            if r["entity_key"]:
                entities_by_nif[r["nif"]].add(r["entity_key"])
            if r["entity_key"] and r["entity_link_basis"] == DIR3_BASIS:
                dir3_by_body[r["body_key"]] = r["entity_key"]

        def buyer_official(body_key: str) -> dict:
            """Official rule (classify.buyer_key): same NIF and same DIR3 entity linked
            from the source (entity_link_basis = fuente_dir3_unico)."""
            nifs = nifs_by_body.get(body_key, set())
            ent = dir3_by_body.get(body_key)
            key, basis = C.buyer_key(body_key, nifs, ent, DIR3_BASIS if ent else None)
            if basis != "nif_y_dir3_acreditado":
                return {"buyer_key": key, "basis": basis, "nif": None, "bodies": [body_key]}
            nif = next(iter(nifs))
            bodies = sorted(b for b in bodies_by_nif[nif] if dir3_by_body.get(b) == ent)
            return {"buyer_key": key, "basis": basis, "nif": nif, "bodies": bodies}

        def buyer(body_key: str) -> dict:
            if buyer_rule == "dir3_estricto":
                return buyer_official(body_key)
            nifs = nifs_by_body.get(body_key, set())
            ents = entities_by_nif[next(iter(nifs))] if len(nifs) == 1 else set()
            key, basis = C.buyer_key_nif_entidad_unica(body_key, nifs, ents)
            nif = next(iter(nifs)) if basis == "nif_unico_entidad_unica" else None
            bodies = sorted(bodies_by_nif[nif]) if nif else [body_key]
            return {"buyer_key": key, "basis": basis, "nif": nif, "bodies": bodies}

        facts = {}
        for p in emergency:
            f = C.ProcessFacts(p["process_id"], p["urgency_code"], bool(p["date_ok"]), p["ref_date"],
                               p["ref_date_basis"], p["body_key"], p["cpv_main"])
            p["pre"] = C.process_precheck(f)
            facts[p["process_id"]] = f
        evaluable = [p for p in emergency if p["pre"] is None]
        for p in evaluable:
            p["buyer"] = buyer(p["body_key"])

        if buyer_rule == "nif_entidad_unica":
            hist = rows(pg, sql("pop_supplier_history.sql", schema), {
                "process_id": [p["process_id"] for p in evaluable],
                "ref_date": [p["ref_date"] for p in evaluable],
                "body_key": [p["body_key"] for p in evaluable],
                "cpv_main": [p["cpv_main"] for p in evaluable],
                "buyer_nif": [p["buyer"]["nif"] for p in evaluable]})
        else:
            gmap = {(p["buyer"]["buyer_key"], b) for p in evaluable if p["buyer"]["nif"] for b in p["buyer"]["bodies"]}
            hist = rows(pg, sql("pop_supplier_history_groups.sql", schema), {
                "process_id": [p["process_id"] for p in evaluable],
                "ref_date": [p["ref_date"] for p in evaluable],
                "body_key": [p["body_key"] for p in evaluable],
                "cpv_main": [p["cpv_main"] for p in evaluable],
                "group_key": [p["buyer"]["buyer_key"] if p["buyer"]["nif"] else None for p in evaluable],
                "map_group": [g for g, _ in gmap], "map_body": [b for _, b in gmap]})
        sups_by_process: dict[str, list[dict]] = defaultdict(list)
        for h in hist:
            sups_by_process[h["process_id"]].append(h)
        unident = rows(pg, sql("pop_unidentified_suppliers.sql", schema),
                       {"process_ids": [p["process_id"] for p in emergency]})
        unident_by_process: dict[str, list[dict]] = defaultdict(list)
        for u in unident:
            unident_by_process[u["process_id"]].append(u)

        groups = {p["buyer"]["buyer_key"]: p["buyer"]["bodies"] for p in evaluable}
        gk, bk = [], []
        for g, bodies in groups.items():
            for b in bodies:
                gk.append(g)
                bk.append(b)
        channels_by_group: dict[str, list[dict]] = defaultdict(list)
        for r in rows(pg, sql("pop_buyer_channels.sql", schema), {"group_key": gk, "body_key": bk}):
            channels_by_group[r["group_key"]].append(r)

        backbone = ctx.channel(BACKBONE, None) if BACKBONE in ctx.ingestion else None
        results = []
        for p in emergency:
            pid = p["process_id"]
            base = {k: p[k] for k in ("process_id", "source_id", "year", "procedure_code", "contract_type",
                                      "region_code", "body_key", "v1_status")}
            sups = sups_by_process.get(pid, [])
            base["v1_recomputed"] = v1_recompute(p, sups if p["pre"] is None else [])
            if detail:
                base.update(ref_date=p["ref_date"], ref_date_basis=p["ref_date_basis"], cpv_main=p["cpv_main"],
                            urgency_code=p["urgency_code"])
            if p["pre"]:
                base.update(v2_state=p["pre"][0], v2_reasons=[p["pre"][1]], suppliers=[])
                results.append(base)
                continue
            ref = p["ref_date"]
            b = p["buyer"]
            chans = [ctx.channel(c["source_id"], c["first_observed"], c["source_id"] == p["source_id"])
                     for c in channels_by_group.get(b["buyer_key"], [])]
            bcov = C.buyer_coverage(ref, b["buyer_key"], chans, attestations)
            scov = C.sector_coverage(ref, backbone, sector_gaps(ctx, ref)["gaps"], attestations)
            histories, sdetail = [], []
            for h in sups:
                same_buyer = h["prior_same_buyer_key"] if b["nif"] else h["prior_same_body"]
                sh = C.SupplierHistory(h["supplier_key"], True, (h["supplier_key"] or "").startswith("sup:nif:U"), (),
                                       h["prior_total"], h["prior_cpv_known"], h["prior_same_body"],
                                       same_buyer, h["prior_same_cpv"])
                histories.append(sh)
                sdetail.append({"supplier_key": h["supplier_key"], "identified": True,
                                "v1": v1_supplier(h)})
                if detail:
                    sdetail[-1].update(is_ute=sh.is_ute, prior_total=h["prior_total"],
                                       prior_cpv_known=h["prior_cpv_known"], prior_same_body=h["prior_same_body"],
                                       prior_same_buyer=same_buyer, prior_same_cpv=h["prior_same_cpv"])
            for u in unident_by_process.get(pid, []):
                histories.append(C.SupplierHistory(u["supplier_key"], False, bool(u["is_ute"])))
                sdetail.append({"supplier_key": u["supplier_key"], "identified": False, "is_ute": u["is_ute"],
                                "v1": None})
            res = C.classify_process(facts[pid], histories, bcov, scov)
            for d, r in zip(sdetail, res["suppliers"]):
                d["v2"] = r["state"]
                d["v2_reasons"] = r["reasons"]
            base.update(v2_state=res["state"], v2_reasons=res["reasons"], suppliers=sdetail,
                        buyer_key=b["buyer_key"], buyer_basis=b["basis"],
                        buyer_coverage=bcov.level, buyer_coverage_reasons=bcov.reasons,
                        sector_coverage=scov.level)
            if detail:
                base.update(window_start=C.window_start(ref), buyer_bodies=b["bodies"], buyer_nif=b["nif"],
                            sector_coverage_reasons=scov.reasons)
            results.append(base)
    return {"schema": schema, "buyer_rule": buyer_rule, "read_only": ro, "attestations": len(attestations),
            "non_emergency": non_emergency, "emergency": results}


def fingerprint(report: dict) -> str:
    rows_ = sorted((r["process_id"], r["v1_status"], r["v2_state"],
                    tuple(sorted((s["supplier_key"] or "", s.get("v2") or "") for s in r["suppliers"])))
                   for r in report["emergency"])
    ne = sorted(json.dumps([r["source_id"], r["year"], r["procedure_code"], r["contract_type"], r["region_code"],
                            r["urgency_code"], r["v1_status"], r["n"]], default=str)
                for r in report["non_emergency"])
    return hashlib.sha256(json.dumps([rows_, ne], default=str).encode()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--schema", required=True)
    ap.add_argument("--output", type=Path, default=Path("/tmp/r011_v2_population.json"))
    ap.add_argument("--buyer-rule", choices=BUYER_RULES, default=OFFICIAL_BUYER_RULE,
                    help="dir3_estricto: regla oficial. nif_entidad_unica: regla anterior (PR #10), "
                         "solo referencia histórica y sensibilidad")
    a = ap.parse_args()
    report = run(a.schema, a.buyer_rule)
    report["fingerprint"] = fingerprint(report)
    a.output.write_text(json.dumps(report, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    em = report["emergency"]
    print("read_only:", report["read_only"], "| emergencias:", len(em),
          "| no urgentes (filas agregadas):", len(report["non_emergency"]))
    print("v1 recomputado == almacenado:", sum(r["v1_recomputed"] == r["v1_status"] for r in em), "/", len(em))
    print("v2:", Counter(r["v2_state"] for r in em))
    print("huella:", report["fingerprint"])


if __name__ == "__main__":
    main()
