"""Load and summarize a curated IRC benchmark manifest (standard library only)."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

REQUIRED = {
    "case_id", "process_id", "cohort", "label", "mechanism",
    "match_confidence", "irc", "calculable", "indicators_activated",
    "evidence_reference",
}
LABELS = {
    "positive_confirmed", "positive_nonfinal", "administrative_finding",
    "competition_decision", "control_not_reported", "investigation_only",
    "oversight_indication", "unknown",
}
CONFIDENCE = {"exacta", "muy_probable", "posible", "ambigua", "no_localizada", "fuera_de_cobertura"}


@dataclass(frozen=True)
class Record:
    case_id: str
    process_id: str
    cohort: str
    label: str
    mechanism: str
    match_confidence: str
    irc: float | None
    calculable: bool
    indicators_activated: tuple[str, ...]
    evidence_reference: str

    @property
    def alerted(self) -> bool | None:
        return None if self.irc is None else self.irc > 0


def _bool(value: str, field: str, line: int) -> bool:
    normalized = value.strip().lower()
    if normalized in {"true", "t", "1", "yes", "si", "sí"}:
        return True
    if normalized in {"false", "f", "0", "no"}:
        return False
    raise ValueError(f"line {line}: {field} must be an explicit boolean, got {value!r}")


def load_manifest(path: str | Path) -> list[Record]:
    """Read a UTF-8 TSV; reject ambiguous labels, duplicate process rows and invalid scores."""
    records: list[Record] = []
    seen: set[tuple[str, str]] = set()
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        missing = REQUIRED - set(reader.fieldnames or [])
        if missing:
            raise ValueError("manifest missing required columns: " + ", ".join(sorted(missing)))
        for line, row in enumerate(reader, start=2):
            case_id = row["case_id"].strip()
            key = (row["cohort"].strip(), row["process_id"].strip())
            if not case_id or not key[0] or not key[1]:
                raise ValueError(f"line {line}: case_id, cohort and process_id are required")
            evidence_reference = row["evidence_reference"].strip()
            if not evidence_reference:
                raise ValueError(f"line {line}: evidence_reference is required")
            if key in seen:
                raise ValueError(f"line {line}: duplicate cohort/process_id {key!r}")
            seen.add(key)
            label = row["label"].strip()
            confidence = row["match_confidence"].strip()
            if label not in LABELS:
                raise ValueError(f"line {line}: unsupported label {label!r}")
            if confidence not in CONFIDENCE:
                raise ValueError(f"line {line}: unsupported match_confidence {confidence!r}")
            calculable = _bool(row["calculable"], "calculable", line)
            raw_score = row["irc"].strip()
            score = None if raw_score in {"", "NA", "N/A", "null"} else float(raw_score)
            if score is not None and not 0 <= score <= 100:
                raise ValueError(f"line {line}: IRC must be between 0 and 100")
            if calculable != (score is not None):
                raise ValueError(f"line {line}: calculable must agree with presence of IRC")
            active = tuple(x.strip() for x in row["indicators_activated"].split(",") if x.strip())
            records.append(Record(
                case_id=case_id, process_id=key[1], cohort=key[0],
                label=label, mechanism=row["mechanism"].strip(),
                match_confidence=confidence, irc=score, calculable=calculable,
                indicators_activated=active,
                evidence_reference=evidence_reference,
            ))
    if not records:
        raise ValueError("manifest contains no records")
    return records


def grouped_folds(records: Iterable[Record], *, seed: str, folds: int = 3) -> dict[str, int]:
    """Assign connected case groups to folds; shared processes cannot leak across folds."""
    rows = list(records)
    if folds < 2:
        raise ValueError("folds must be >= 2")
    cases = sorted({r.case_id for r in rows})
    parent = {case: case for case in cases}

    def find(case: str) -> str:
        while parent[case] != case:
            parent[case] = parent[parent[case]]
            case = parent[case]
        return case

    def union(left: str, right: str) -> None:
        a, b = find(left), find(right)
        if a != b:
            first, second = sorted((a, b))
            parent[second] = first

    cases_by_process: dict[str, set[str]] = defaultdict(set)
    for record in rows:
        cases_by_process[record.process_id].add(record.case_id)
    for linked_cases in cases_by_process.values():
        ordered = sorted(linked_cases)
        for other in ordered[1:]:
            union(ordered[0], other)

    components: dict[str, list[str]] = defaultdict(list)
    for case in cases:
        components[find(case)].append(case)
    component_keys = sorted(
        components,
        key=lambda root: hashlib.sha256(
            f"{seed}|{'|'.join(sorted(components[root]))}".encode()
        ).hexdigest(),
    )
    if len(component_keys) < folds:
        raise ValueError(
            f"need at least {folds} independent case groups after linking shared process IDs; found {len(component_keys)}"
        )
    component_fold = {root: index % folds for index, root in enumerate(component_keys)}
    return {case: component_fold[find(case)] for case in cases}


def summarize(records: Iterable[Record]) -> dict:
    """Descriptive metrics by cohort, label, match confidence and independent case."""
    rows = list(records)
    output: dict = {"records": len(rows), "cohorts": {}}
    cohorts = sorted({r.cohort for r in rows})
    for cohort in cohorts:
        subset = [r for r in rows if r.cohort == cohort]
        groups: dict[str, list[Record]] = defaultdict(list)
        for record in subset:
            groups[record.label].append(record)
        label_stats = {}
        for label, group in sorted(groups.items()):
            eligible = [r for r in group if r.irc is not None]
            scores = sorted(r.irc for r in eligible if r.irc is not None)
            n_alerted = sum(r.alerted is True for r in eligible)
            by_case: dict[str, list[Record]] = defaultdict(list)
            by_confidence: dict[str, list[Record]] = defaultdict(list)
            indicator_counts: dict[str, int] = defaultdict(int)
            for record in group:
                by_case[record.case_id].append(record)
                by_confidence[record.match_confidence].append(record)
                for indicator in record.indicators_activated:
                    indicator_counts[indicator] += 1
            case_rows = []
            for case_id, case_group in sorted(by_case.items()):
                case_eligible = [r for r in case_group if r.irc is not None]
                case_alerts = sum(r.alerted is True for r in case_eligible)
                case_rows.append({
                    "case_id": case_id,
                    "n": len(case_group),
                    "calculable": len(case_eligible),
                    "irc_positive": case_alerts,
                    "any_alert": case_alerts > 0 if case_eligible else None,
                })
            evaluable_cases = [r for r in case_rows if r["any_alert"] is not None]
            alerted_cases = sum(r["any_alert"] is True for r in evaluable_cases)
            confidence_stats = {}
            for confidence, confidence_group in sorted(by_confidence.items()):
                confidence_eligible = [r for r in confidence_group if r.irc is not None]
                confidence_alerts = sum(r.alerted is True for r in confidence_eligible)
                confidence_stats[confidence] = {
                    "n": len(confidence_group),
                    "calculable": len(confidence_eligible),
                    "irc_positive": confidence_alerts,
                    "alert_rate": confidence_alerts / len(confidence_eligible) if confidence_eligible else None,
                }
            label_stats[label] = {
                "n": len(group),
                "calculable": len(eligible),
                "not_calculable": len(group) - len(eligible),
                "irc_positive": n_alerted,
                "alert_rate": (n_alerted / len(eligible)) if eligible else None,
                "median_irc": _median(scores),
                "case_count": len(by_case),
                "case_level_any_alert_rate": alerted_cases / len(evaluable_cases) if evaluable_cases else None,
                "case_results": case_rows,
                "match_confidence": confidence_stats,
                "indicator_activation_counts": dict(sorted(indicator_counts.items())),
            }
        output["cohorts"][cohort] = {
            "n": len(subset),
            "case_count": len({r.case_id for r in subset}),
            "labels": label_stats,
        }
    return output

def _median(values: list[float]) -> float | None:
    if not values:
        return None
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def write_report(manifest: str | Path, output: str | Path) -> dict:
    records = load_manifest(manifest)
    report = {
        "schema_version": "irc-benchmark-report-1",
        "manifest_sha256": hashlib.sha256(Path(manifest).read_bytes()).hexdigest(),
        "warning": "Descriptive benchmark only. Unreported controls are not known-clean; cohorts are not pooled.",
        "summary": summarize(records),
    }
    Path(output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report
