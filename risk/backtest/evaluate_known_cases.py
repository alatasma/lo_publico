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


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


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


def evaluate(mapping_path: Path) -> dict:
    from psycopg import sql

    sys.path.insert(0, str(ROOT / "pg"))
    from common import connect  # noqa: E402

    registry = read_tsv(REGISTRY)
    mapping_rows = read_tsv(mapping_path)
    resolved = resolve_mapping(mapping_rows, [row["case_id"] for row in registry])
    cases = []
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
        for case in registry:
            item = {
                "case_id": case["case_id"],
                "external_procedure_reference": case["external_procedure_reference"],
                "case_type": case["case_type"],
                "judicial_status": case["judicial_status"],
                "match_confidence": case["match_confidence"],
                "irc_0_3": float(case["irc_0_3"]) if case["irc_0_3"] else None,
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
            score = pg.execute(score_query, (process_id,)).fetchone()
            if not score:
                item["execution_status"] = "process_not_in_run"
                cases.append(item)
                continue
            calculable, irc, families_evaluable, families, coverage, applicability, data_quality = score
            item["execution_status"] = "scored"
            item["score"] = {
                "calculable": calculable,
                "irc": float(irc) if irc is not None else None,
                "families_evaluable": families_evaluable,
                "families": families,
                "coverage": float(coverage) if coverage is not None else None,
                "applicability": float(applicability) if applicability is not None else None,
                "data_quality": float(data_quality) if data_quality is not None else None,
            }
            signals = pg.execute(signal_query, (process_id,)).fetchall()
            item["signals"] = [
                {
                    "indicator": indicator, "status": status,
                    "intensity": float(intensity) if intensity is not None else None,
                    "reason": reason, "evidence": evidence, "comparison": comparison,
                }
                for indicator, status, intensity, reason, evidence, comparison in signals
            ]
            r011 = next((signal for signal in item["signals"] if signal["indicator"] == "R011"), None)
            item["r011"] = r011
            cases.append(item)
    return {
        "schema_version": "irc-known-case-replay-1",
        "status": "diagnostic_not_validation",
        "run_id": run_id,
        "methodology_version": methodology_version,
        "finished_at": finished_at.isoformat() if finished_at else None,
        "methodology_sha256": methodology_sha.strip(),
        "code_sha256": code_sha.strip(),
        "candidate_rule": "R011",
        "candidate_rule_in_composite": False,
        "cases": cases,
        "limitations": [
            "The replay is only valid if each external reference maps to exactly one internal process_id.",
            "R011 is diagnostic-only and does not contribute to the IRC score.",
            "The four known positives do not constitute a representative sample.",
            "No matched-control performance metric is computed by this script.",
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
