"""Build a conservative candidate manifest from versioned IRC validation tables.

This does not create controls, infer criminal labels, or resolve ambiguous matches.
Rows rejected by manual review and duplicate cohort/process groups are excluded.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

SOURCES = (
    ("docs/risk/validacion/cohorte_b_cnmc_s0013_19.tsv", "B", "cnmc", "CNMC S/0013/19"),
    ("docs/risk/validacion/cohorte_b_cnmc_s_dc_0598_16.tsv", "B", "cnmc", "CNMC S/DC/0598/16"),
    ("docs/risk/validacion/cohorte_b_cnmc_fase3.tsv", "B", "cnmc", ""),
    ("docs/risk/validacion/cohorte_c_ordinarias_fase3.tsv", "C_ordinaria", "fiscalizacion", ""),
    ("docs/risk/validacion/cohorte_c_control_covid2020.tsv", "C_COVID2020", "fiscalizacion", ""),
)
REVIEWS = (
    "docs/risk/validacion/revision_manual_muestra.tsv",
    "docs/risk/validacion/revision_manual_muestra_fase3.tsv",
)
EXCLUDED_CLASSES = (
    "no_localizada", "sin_expediente", "colision_expediente",
    "expediente_no_unico", "fuera_de_cobertura",
)
FIELDS = (
    "case_id", "process_id", "cohort", "label", "mechanism",
    "match_confidence", "irc", "calculable", "indicators_activated",
    "evidence_reference",
)


def confidence(value: str) -> str:
    value = (value or "").strip().lower()
    if value.startswith("exacta"):
        return "exacta"
    if value.startswith("muy_probable"):
        return "muy_probable"
    if value.startswith("posible"):
        return "posible"
    if value.startswith("ambigua"):
        return "ambigua"
    return "ambigua"


def source_label(row: dict[str, str], kind: str) -> tuple[str, str]:
    if kind == "cnmc":
        contextual = (row.get("clase", "") or "").strip().lower().startswith("contexto")
        if contextual:
            return "unknown", "procedimiento contextual; no contado como afectado"
        return "competition_decision", "prácticas anticompetitivas recogidas en resolución CNMC"
    specific = (row.get("hallazgo_especifico", "") or "").strip().lower() in {"true", "t", "1", "sí", "si"}
    if specific:
        return "administrative_finding", row.get("categorias", "hallazgo administrativo específico")
    return "unknown", "hallazgo general de entidad; no atribuido específicamente al procedimiento"


def read_reviews(root: Path):
    review_map = defaultdict(list)
    review_meta = {}
    for relative in REVIEWS:
        path = root / relative
        raw = path.read_bytes()
        review_meta[relative] = {"sha256": hashlib.sha256(raw).hexdigest(), "rows": 0}
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            for line, row in enumerate(reader, start=2):
                review_meta[relative]["rows"] += 1
                pid = (row.get("process_id") or "").strip()
                if not pid:
                    continue
                verdict = (row.get("veredicto_revision") or "").strip()
                normalized = verdict.lower()
                action = "keep"
                override_confidence = None
                if "rechazada" in normalized:
                    action = "reject"
                elif "contexto" in normalized:
                    action = "context"
                elif "rebajada a muy_probable" in normalized or normalized.startswith("muy_probable"):
                    override_confidence = "muy_probable"
                elif "rebajada a posible" in normalized:
                    override_confidence = "posible"
                elif "puede subir a exacta" in normalized:
                    override_confidence = "exacta"
                review_map[pid].append({
                    "action": action,
                    "confidence": override_confidence,
                    "reference": f"{relative}#L{line} ({verdict})",
                })
    return review_map, review_meta


def read_sources(root: Path):
    review_map, review_meta = read_reviews(root)
    records, source_meta, excluded = [], {}, []
    for relative, cohort, kind, case_override in SOURCES:
        path = root / relative
        raw = path.read_bytes()
        source_meta[relative] = {"sha256": hashlib.sha256(raw).hexdigest(), "rows": 0}
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            for line, row in enumerate(reader, start=2):
                source_meta[relative]["rows"] += 1
                pid = (row.get("process_id") or "").strip()
                if not pid:
                    excluded.append({"source": relative, "line": line, "reason": "no_process_id"})
                    continue
                row_class = (row.get("clase") or row.get("clase_automatica") or "").strip().lower()
                excluded_class = next((name for name in EXCLUDED_CLASSES if row_class.startswith(name)), None)
                if excluded_class:
                    excluded.append({
                        "source": relative, "line": line, "reason": f"unmatched_or_out_of_scope_class:{excluded_class}",
                        "cohort": cohort, "process_id": pid,
                    })
                    continue
                reviews = review_map.get(pid, [])
                actions = {item["action"] for item in reviews}
                if "reject" in actions:
                    excluded.append({
                        "source": relative, "line": line, "reason": "rejected_by_manual_review",
                        "cohort": cohort, "process_id": pid,
                    })
                    continue
                if len(actions - {"keep"}) > 1:
                    excluded.append({
                        "source": relative, "line": line, "reason": "conflicting_manual_review",
                        "cohort": cohort, "process_id": pid,
                    })
                    continue
                case_id = case_override or (row.get("documento") or "").strip()
                if not case_id:
                    case_id = (row.get("expediente") or "").strip()
                label, mechanism = source_label(row, kind)
                raw_score = (row.get("irc") or "").strip()
                raw_calc = (row.get("calculable") or "").strip().lower()
                calculable = raw_calc in {"t", "true", "1", "yes", "sí", "si"}
                score = raw_score if raw_score not in {"", "NA", "N/A", "null"} else ""
                if calculable != bool(score):
                    excluded.append({"source": relative, "line": line, "reason": "inconsistent_score_calculable"})
                    continue
                row_confidence = confidence(row_class)
                review_refs = []
                for item in reviews:
                    review_refs.append(item["reference"])
                    if item["action"] == "context":
                        label = "unknown"
                        mechanism = "procedimiento contextual según revisión manual"
                    if item["confidence"]:
                        row_confidence = item["confidence"]
                ref = row.get("referencia_documental") or row.get("ref_muestra") or ""
                evidence = f"{relative}#L{line} — {ref}"
                if review_refs:
                    evidence += "; revisión manual: " + " | ".join(review_refs)
                records.append({
                    "case_id": case_id,
                    "process_id": pid,
                    "cohort": cohort,
                    "label": label,
                    "mechanism": mechanism,
                    "match_confidence": row_confidence,
                    "irc": score,
                    "calculable": "true" if calculable else "false",
                    "indicators_activated": (row.get("indicadores_activados") or "").replace(";", ","),
                    "evidence_reference": evidence,
                    "_source": relative,
                    "_line": line,
                })
    return records, source_meta, review_meta, excluded


def build(root: Path, manifest_path: Path, report_path: Path) -> dict:
    records, source_meta, review_meta, excluded = read_sources(root)
    groups = defaultdict(list)
    for record in records:
        groups[(record["cohort"], record["process_id"])].append(record)
    duplicate_groups = {key: values for key, values in groups.items() if len(values) > 1}
    for key, values in duplicate_groups.items():
        for record in values:
            excluded.append({
                "source": record["_source"], "line": record["_line"],
                "reason": "duplicate_cohort_process_pending_reconciliation",
                "cohort": key[0], "process_id": key[1],
            })
    kept = [values[0] for values in groups.values() if len(values) == 1]
    kept.sort(key=lambda r: (r["cohort"], r["case_id"], r["process_id"]))
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows({field: row[field] for field in FIELDS} for row in kept)
    labels = Counter(row["label"] for row in kept)
    cohorts = Counter(row["cohort"] for row in kept)
    report = {
        "schema_version": "irc-candidate-build-1",
        "status": "candidate_manifest_not_gold_standard",
        "inputs": source_meta,
        "manual_reviews": review_meta,
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "candidate_rows": len(kept),
        "candidate_rows_by_cohort": dict(sorted(cohorts.items())),
        "candidate_rows_by_label": dict(sorted(labels.items())),
        "calculable_rows": sum(row["calculable"] == "true" for row in kept),
        "duplicate_process_groups_excluded": len(duplicate_groups),
        "excluded_rows": len(excluded),
        "exclusions": excluded,
        "limitations": [
            "No Cohort A source table is included in these inputs.",
            "No control rows are generated; unknown and unreported are not clean controls.",
            "CNMC decisions and administrative findings are not criminal-corruption labels.",
            "Ambiguous match classes remain in the manifest and must be stratified by match_confidence.",
            "Rows rejected by manual review, unmatched classes and duplicated cohort/process groups are excluded.",
            "The manifest is a candidate dataset, not a gold standard or a validated benchmark.",
        ],
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a conservative IRC candidate manifest from versioned source TSVs.")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--manifest", type=Path, default=Path("docs/risk/validacion/manifesto_candidatos_irc_2026-12.tsv"))
    parser.add_argument("--report", type=Path, default=Path("docs/risk/validacion/informe_build_candidatos_irc_2026-12.json"))
    args = parser.parse_args()
    result = build(args.root, args.manifest, args.report)
    print(f"{result['candidate_rows']} candidate rows; {result['excluded_rows']} excluded rows")


if __name__ == "__main__":
    main()
