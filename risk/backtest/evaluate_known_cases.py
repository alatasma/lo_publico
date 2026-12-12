"""Read-only replay of the manually curated cohort A against an IRC 0.4.1 run.

The mapping TSV must come from docs/risk/validacion/cohorte_a_lookup.sql.
Ambiguous or unmatched external references are never guessed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[2]

REGISTRY = ROOT / "docs/risk/validacion/cohorte_a_registro_manual.tsv"
REQUIRED_METHODOLOGY = "irc-0.4.1-experimental"
CONTROL_SEED = "irc-r011-emergency-control-v1"
MAX_CONTROLS_PER_POSITIVE = 20


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


IRC_0_3_METHODOLOGY = "irc-0.3.0-experimental"
REGISTRY_COLUMNS = (
    "case_id", "case_type", "judicial_status", "resolution_reference",
    "external_procedure_reference", "buyer", "mechanism", "match_confidence",
    "irc_methodology_version", "irc", "calculable", "r011_target", "r011_status",
    "evidence_reference", "notes",
)


def registry_irc_0_3(case: dict[str, str]) -> float | None:
    """IRC 0.3 value recorded in the manual registry.

    The registry stores the score in ``irc`` together with
    ``irc_methodology_version``; there is no ``irc_0_3`` column. The value is
    returned only when the recorded methodology is 0.3, so a future registry
    row scored with another methodology is never mislabelled as 0.3.
    """
    value = (case.get("irc") or "").strip()
    if not value or (case.get("irc_methodology_version") or "").strip() != IRC_0_3_METHODOLOGY:
        return None
    return float(value)


def check_registry_columns(rows: list[dict[str, str]]) -> None:
    if not rows:
        raise SystemExit("El registro manual de cohorte A está vacío.")
    missing = [c for c in REGISTRY_COLUMNS if c not in rows[0]]
    if missing:
        raise SystemExit(f"Faltan columnas en el registro manual: {', '.join(missing)}")


def resolve_mapping(rows: Iterable[dict[str, str]], case_ids: Iterable[str]) -> dict[str, dict]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[(row.get("case_id") or "").strip()].append(row)
    resolved = {}
    for case_id in case_ids:
        candidates = grouped.get(case_id, [])
        process_ids = sorted({
            (row.get("process_id") or "").strip()
            for row in candidates
            if (row.get("process_id") or "").strip() not in {"", "\\N", "NULL"}
        })
        if not process_ids:
            resolved[case_id] = {"mapping_status": "unmatched", "process_id": None, "candidates": candidates}
        elif len(process_ids) > 1:
            resolved[case_id] = {"mapping_status": "ambiguous", "process_id": None, "candidate_process_ids": process_ids}
        else:
            resolved[case_id] = {
                "mapping_status": "mapped",
                "process_id": process_ids[0],
                "candidate": next(row for row in candidates if (row.get("process_id") or "").strip() == process_ids[0]),
            }
    return resolved


def current_code_sha() -> str:
    digest = hashlib.sha256()
    for path in sorted([*(ROOT / "risk/sql").glob("*.sql"), ROOT / "risk/run.py"]):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()



def select_matched_controls(pg, schema_name: str, known_ids: list[str],
                            positive_targets: list[tuple[str, str]],
                            seed: str = CONTROL_SEED,
                            max_per_positive: int = MAX_CONTROLS_PER_POSITIVE) -> list[tuple]:
    """Select matched controls using input fields only; never reads scores or signals."""
    from psycopg import sql

    if not known_ids or not positive_targets:
        return []
    known_values = sql.SQL(",").join(sql.SQL("(%s::text)") for _ in known_ids)
    target_values = sql.SQL(",").join(sql.SQL("(%s::text,%s::text)") for _ in positive_targets)
    query = sql.SQL(
        """
        WITH known_positive(process_id) AS (VALUES {known_values}),
        positive_targets(case_id, process_id) AS (VALUES {target_values}),
        process_stats AS (
          SELECT p.process_id, p.source_id, p.body_key, p.contract_type,
                 p.procedure_code, p.urgency_code, p.cpv_main, p.ref_date,
                 p.ref_date_basis, p.year,
                 sum(a.amount) FILTER (WHERE a.amount_ok) AS amount,
                 coalesce(bool_and(coalesce(a.amount_ok, false)) FILTER (WHERE a.result_id IS NOT NULL), false) AS amount_complete,
                 count(DISTINCT a.supplier_key) FILTER (WHERE a.supplier_identified) AS supplier_rows,
                 array_agg(DISTINCT a.supplier_key) FILTER (WHERE a.supplier_identified) AS suppliers
          FROM {schema}.proc p
          LEFT JOIN {schema}.aw a USING (process_id)
          WHERE p.urgency_code = '3'
            AND p.date_ok AND p.ref_date >= DATE '2015-01-01'
            AND p.ref_date_basis IN ('adjudicacion','formalizacion')
            AND p.cpv_main IS NOT NULL
          GROUP BY p.process_id, p.source_id, p.body_key, p.contract_type,
                   p.procedure_code, p.urgency_code, p.cpv_main, p.ref_date,
                   p.ref_date_basis, p.year
        ),
        positive_attrs AS (
          SELECT t.case_id, ps.*
          FROM positive_targets t
          JOIN process_stats ps USING (process_id)
          WHERE ps.amount_complete AND ps.amount > 0 AND ps.supplier_rows > 0
        ),
        ranked_controls AS (
          SELECT p.case_id, c.process_id, c.source_id, c.ref_date, c.amount,
                 c.cpv_main,
                 row_number() OVER (
                   PARTITION BY p.case_id
                   ORDER BY md5(concat_ws('|', c.process_id, %s::text, p.case_id))
                 ) AS rn
          FROM positive_attrs p
          JOIN process_stats c
            ON c.process_id <> p.process_id
           AND c.source_id = p.source_id
           AND c.year = p.year
           AND c.contract_type IS NOT DISTINCT FROM p.contract_type
           AND c.procedure_code IS NOT DISTINCT FROM p.procedure_code
           AND left(c.cpv_main, 2) = left(p.cpv_main, 2)
           AND c.body_key IS NOT NULL AND p.body_key IS NOT NULL
           AND c.body_key <> p.body_key
           AND c.amount_complete AND c.supplier_rows > 0
           AND c.amount BETWEEN p.amount / 3 AND p.amount * 3
           AND NOT EXISTS (SELECT 1 FROM known_positive k WHERE k.process_id = c.process_id)
           AND NOT EXISTS (
             SELECT 1
             FROM unnest(c.suppliers) AS cs(supplier_key)
             JOIN unnest(p.suppliers) AS ps(supplier_key) USING (supplier_key)
           )
        )
        SELECT case_id, process_id, source_id, ref_date, amount, cpv_main
        FROM ranked_controls
        WHERE rn <= %s::int
        ORDER BY case_id, rn
        """
    ).format(
        schema=sql.Identifier(schema_name),
        known_values=known_values,
        target_values=target_values,
    )
    params = (
        known_ids
        + [value for pair in positive_targets for value in pair]
        + [seed, max_per_positive]
    )
    return pg.execute(query, params).fetchall()


def evaluate(mapping_path: Path) -> dict:
    from psycopg import sql

    sys.path.insert(0, str(ROOT / "pg"))
    from common import connect  # noqa: E402

    registry = read_tsv(REGISTRY)
    check_registry_columns(registry)
    mapping_rows = read_tsv(mapping_path)
    resolved = resolve_mapping(mapping_rows, [row["case_id"] for row in registry])
    cases = []
    controls = []
    control_summary = {}
    control_selection_status = "skipped_until_all_known_cases_are_uniquely_mapped"
    control_seed = "irc-r011-emergency-control-v1"

    with connect() as pg:
        pg.execute("SET TRANSACTION READ ONLY")
        run = pg.execute(
            """SELECT run_id, schema_name, methodology_version, methodology_sha256,
                      code_sha256, finished_at
               FROM lp_risk.run
               WHERE mode='real' AND finished_at IS NOT NULL
               ORDER BY finished_at DESC LIMIT 1"""
        ).fetchone()
        if not run:
            raise SystemExit("No hay una ejecución real terminada de IRC.")
        run_id, schema_name, methodology_version, methodology_sha, code_sha, finished_at = run
        if methodology_version != REQUIRED_METHODOLOGY:
            raise SystemExit(
                f"La última ejecución es {methodology_version}; se requiere {REQUIRED_METHODOLOGY}. "
                "No se mezclan resultados de versiones metodológicas distintas."
            )
        current_methodology_sha = hashlib.sha256((ROOT / "config/risk-methodology.yaml").read_bytes()).hexdigest()
        if methodology_sha.strip() != current_methodology_sha:
            raise SystemExit("La ejecución no corresponde al YAML metodológico actual; recalcular antes de evaluar.")
        if code_sha.strip() != current_code_sha():
            raise SystemExit("La ejecución no corresponde al SQL/código actual; recalcular antes de evaluar.")

        score_query = sql.SQL(
            """SELECT calculable, irc, families_evaluable, families,
                      coverage, applicability, data_quality
               FROM {}.score WHERE process_id = %s"""
        ).format(sql.Identifier(schema_name))
        signal_query = sql.SQL(
            """SELECT indicator, status, intensity, reason, evidence, comparison
               FROM {}.signal WHERE process_id = %s ORDER BY indicator"""
        ).format(sql.Identifier(schema_name))

        def fetch_process(process_id: str) -> dict:
            score = pg.execute(score_query, (process_id,)).fetchone()
            if not score:
                return {"execution_status": "process_not_in_run"}
            calculable, irc, families_evaluable, families, coverage, applicability, data_quality = score
            signals = pg.execute(signal_query, (process_id,)).fetchall()
            signal_rows = [
                {
                    "indicator": indicator, "status": status,
                    "intensity": float(intensity) if intensity is not None else None,
                    "reason": reason, "evidence": evidence, "comparison": comparison,
                }
                for indicator, status, intensity, reason, evidence, comparison in signals
            ]
            return {
                "execution_status": "scored",
                "score": {
                    "calculable": calculable,
                    "irc": float(irc) if irc is not None else None,
                    "families_evaluable": families_evaluable,
                    "families": families,
                    "coverage": float(coverage) if coverage is not None else None,
                    "applicability": float(applicability) if applicability is not None else None,
                    "data_quality": float(data_quality) if data_quality is not None else None,
                },
                "signals": signal_rows,
                "r011": next((signal for signal in signal_rows if signal["indicator"] == "R011"), None),
            }

        for case in registry:
            item = {
                "case_id": case["case_id"],
                "external_procedure_reference": case["external_procedure_reference"],
                "case_type": case["case_type"],
                "judicial_status": case["judicial_status"],
                "match_confidence": case["match_confidence"],
                "irc_0_3": registry_irc_0_3(case),
                "r011_target": case["r011_target"].lower() == "true",
            }
            link = resolved[case["case_id"]]
            item["mapping_status"] = link["mapping_status"]
            if link["mapping_status"] != "mapped":
                item["candidate_process_ids"] = link.get("candidate_process_ids", [])
                cases.append(item)
                continue
            process_id = link["process_id"]
            item["process_id"] = process_id
            item["mapping_source"] = link["candidate"].get("source_id")
            item.update(fetch_process(process_id))
            cases.append(item)

        # R011-specific controls are selected without consulting IRC scores or signal statuses.
        known_ids = sorted({
            link["process_id"] for link in resolved.values()
            if link["mapping_status"] == "mapped"
        })
        positive_targets = [
            (row["case_id"], resolved[row["case_id"]]["process_id"])
            for row in registry
            if row["r011_target"].lower() == "true"
            and resolved[row["case_id"]]["mapping_status"] == "mapped"
        ]
        all_known_cases_mapped = all(
            resolved[row["case_id"]]["mapping_status"] == "mapped" for row in registry
        )
        if all_known_cases_mapped and known_ids and positive_targets:
            control_selection_status = "completed"
            selected_controls = select_matched_controls(
                pg, schema_name, known_ids, positive_targets, seed=control_seed
            )
            for case_id, process_id, source_id, ref_date, amount, cpv_main in selected_controls:
                item = {
                    "matched_to_case": case_id,
                    "process_id": process_id,
                    "source_id": source_id,
                    "ref_date": ref_date.isoformat() if ref_date else None,
                    "amount": float(amount) if amount is not None else None,
                    "cpv_main": cpv_main,
                    "label": "control_not_reported",
                }
                item.update(fetch_process(process_id))
                controls.append(item)

        for positive_case, _ in positive_targets:
            selected = [c for c in controls if c["matched_to_case"] == positive_case]
            statuses = [c["r011"]["status"] if c.get("r011") else "missing" for c in selected]
            control_summary[positive_case] = {
                "n_selected": len(selected),
                "unique_processes": len({c["process_id"] for c in selected}),
                "r011_status_counts": {status: statuses.count(status) for status in sorted(set(statuses))},
                "irc_calculable": sum(bool(c.get("score", {}).get("calculable")) for c in selected),
                "irc_positive": sum(
                    bool(c.get("score", {}).get("calculable"))
                    and (c.get("score", {}).get("irc") or 0) > 0 for c in selected
                ),
            }

    control_occurrences = defaultdict(set)
    for control in controls:
        control_occurrences[control["process_id"]].add(control["matched_to_case"])
    shared_controls = [
        {"process_id": process_id, "matched_cases": sorted(case_ids)}
        for process_id, case_ids in sorted(control_occurrences.items()) if len(case_ids) > 1
    ]
    return {
        "schema_version": "irc-known-case-replay-2",
        "status": "diagnostic_not_validation",
        "run_id": run_id,
        "methodology_version": methodology_version,
        "finished_at": finished_at.isoformat() if finished_at else None,
        "methodology_sha256": methodology_sha.strip(),
        "code_sha256": code_sha.strip(),
        "candidate_rule": "R011",
        "candidate_rule_in_composite": False,
        "cases": cases,
        "r011_control_selection_status": control_selection_status,
        "r011_control_protocol": {
            "seed": control_seed,
            "max_per_positive": MAX_CONTROLS_PER_POSITIVE,
            "matching": [
                "urgency_code=3",
                "same source_id, year, contract_type, procedure_code (NULL-safe), CPV division",
                "different contracting authority",
                "different supplier set",
                "amount between one third and three times the positive",
                "complete three-year history window and award/formalization date",
            ],
            "selection_uses_irc_or_R011_status": False,
            "controls_are_known_clean": False,
        },
        "controls": controls,
        "control_summary_by_positive": control_summary,
        "shared_controls": shared_controls,
        "limitations": [
            "The replay is only valid if each external reference maps to exactly one internal process_id.",
            "R011 is diagnostic-only and does not contribute to the IRC score.",
            "The four known positives do not constitute a representative sample.",
            "Controls are not known-clean; they are not reported as positives in the documented case registry.",
            "Controls may be shared across positive comparisons; shared IDs are reported and are not independent observations.",
            "No pooled precision, sensitivity or AUC is calculated.",
            "A positive R011 signal is a reason for review, not proof of wrongdoing.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay known cohort A cases against a real IRC 0.4.1 run.")
    parser.add_argument("--mapping", type=Path, required=True, help="TSV output of cohorte_a_lookup.sql")
    parser.add_argument("--output", type=Path, default=Path("/tmp/cohorte_a_irc_04_1.json"))
    args = parser.parse_args()
    report = evaluate(args.mapping)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"{len(report['cases'])} known cases; "
          f"{sum(c['mapping_status'] == 'mapped' for c in report['cases'])} uniquely mapped; "
          f"report: {args.output}")


if __name__ == "__main__":
    main()
