"""Build a conservative IRC benchmark manifest from versioned validation tables.

Labels describe the source of a signal, not criminal guilt. Controls are procedures
not reported by the relevant source, never known-clean negatives. Repeated controls
are deduplicated within each pre-registered comparison stratum.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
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
PHASE4 = "docs/risk/validacion/fase4/fase4_positivos_controles.tsv"
PHASE5 = "docs/risk/validacion/fase5/fase5_positivos_controles.tsv"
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


def _score_fields(row: dict[str, str], score_key: str = "irc", calc_key: str = "calculable"):
    raw_score = (row.get(score_key) or "").strip()
    raw_calc = (row.get(calc_key) or "").strip().lower()
    calculable = raw_calc in {"t", "true", "1", "yes", "sí", "si"}
    score = raw_score if raw_score not in {"", "NA", "N/A", "null"} else ""
    if calculable != bool(score):
        return None
    return score, "true" if calculable else "false"


def _activated(row: dict[str, str]) -> str:
    return ",".join(
        f"R{i:03d}" for i in range(1, 11)
        if (row.get(f"R{i:03d}") or "").strip().lower() in {"activada", "activated", "active"}
    )


def _read_tsv(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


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
                overrides = {item["confidence"] for item in reviews if item["confidence"]}
                if len(overrides) > 1:
                    excluded.append({
                        "source": relative, "line": line, "reason": "conflicting_manual_review_confidence",
                        "cohort": cohort, "process_id": pid,
                    })
                    continue
                score_fields = _score_fields(row)
                if score_fields is None:
                    excluded.append({"source": relative, "line": line, "reason": "inconsistent_score_calculable"})
                    continue
                case_id = case_override or (row.get("documento") or "").strip() or (row.get("expediente") or "").strip()
                label, mechanism = source_label(row, kind)
                if "context" in actions:
                    label = "unknown"
                    mechanism = "procedimiento contextual según revisión manual"
                row_confidence = next(iter(overrides)) if overrides else confidence(row_class)
                ref = row.get("referencia_documental") or row.get("ref_muestra") or ""
                evidence = f"{relative}#L{line} — {ref}"
                if reviews:
                    evidence += "; revisión manual: " + " | ".join(item["reference"] for item in reviews)
                records.append({
                    "case_id": case_id, "process_id": pid, "cohort": cohort,
                    "label": label, "mechanism": mechanism,
                    "match_confidence": row_confidence,
                    "irc": score_fields[0], "calculable": score_fields[1],
                    "indicators_activated": (row.get("indicadores_activados") or "").replace(";", ","),
                    "evidence_reference": evidence,
                    "_source": relative, "_line": line, "_dedupe_policy": "exclude",
                })
    return records, source_meta, review_meta, excluded


def read_phase4(root: Path):
    path = root / PHASE4
    raw = path.read_bytes()
    rows = _read_tsv(path)
    meta = {PHASE4: {"sha256": hashlib.sha256(raw).hexdigest(), "rows": len(rows)}}
    excluded, records = [], []
    groups_by_case = defaultdict(set)
    for row in rows:
        if row.get("rol") == "control" and row.get("process_id") and row.get("grupo"):
            groups_by_case[(row.get("hipotesis", ""), row.get("caso", ""))].add(row["grupo"])
    for line, row in enumerate(rows, start=2):
        role = (row.get("rol") or "").strip()
        hyp, case = (row.get("hipotesis") or "").strip(), (row.get("caso") or "").strip()
        pid = (row.get("process_id") or "").strip()
        if role == "sin_controles":
            excluded.append({"source": PHASE4, "line": line, "reason": "preregistered_no_control_available", "case_id": f"F4:{hyp}:{case}"})
            continue
        if role not in {"positivo", "control"}:
            excluded.append({"source": PHASE4, "line": line, "reason": "unknown_phase4_role"})
            continue
        if not pid:
            excluded.append({"source": PHASE4, "line": line, "reason": "no_process_id"})
            continue
        score_fields = _score_fields(row)
        if score_fields is None:
            excluded.append({"source": PHASE4, "line": line, "reason": "inconsistent_score_calculable", "process_id": pid})
            continue
        group = (row.get("grupo") or "").strip()
        strata = sorted(groups_by_case[(hyp, case)]) if role == "positivo" else [group]
        if not strata or (role == "control" and not group):
            excluded.append({"source": PHASE4, "line": line, "reason": "no_control_stratum", "process_id": pid})
            continue
        for stratum in strata:
            cohort = f"F4_{hyp}_{case}_{stratum}"
            case_id = f"F4:{hyp}:{case}"
            if role == "positivo":
                cls = (row.get("clase_correspondencia") or "").strip()
                if not (cls.startswith("exacta") or cls.startswith("muy_probable")):
                    excluded.append({"source": PHASE4, "line": line, "reason": "positive_match_class_not_preregistered", "process_id": pid})
                    continue
                if hyp in {"H3", "H1b"}:
                    label = "competition_decision"
                    mechanism = f"{hyp} {case}: conducta de competencia"
                elif (row.get("hallazgo_especifico") or "").strip().lower() in {"true", "t", "1"}:
                    label = "administrative_finding"
                    mechanism = f"{hyp} {case}: {row.get('categorias', '')}"
                else:
                    label = "unknown"
                    mechanism = f"{hyp} {case}: hallazgo general no específico"
                match = confidence(cls)
                policy = "exclude"
            else:
                label = "control_not_reported"
                level = (row.get("nivel_relajacion") or "").strip()
                mechanism = f"{group} control for {hyp} {case}; relaxation={level or 'none'}"
                match = "exacta"
                policy = "merge"
            ref = (
                f"{PHASE4}#L{line} — role={role}; group={stratum}; "
                f"positive_ref={row.get('positivo_ref', '')}; "
                f"relaxation={row.get('nivel_relajacion', '')}; order={row.get('orden_control', '')}"
            )
            records.append({
                "case_id": case_id, "process_id": pid, "cohort": cohort,
                "label": label, "mechanism": mechanism, "match_confidence": match,
                "irc": score_fields[0], "calculable": score_fields[1],
                "indicators_activated": _activated(row), "evidence_reference": ref,
                "_source": PHASE4, "_line": line, "_dedupe_policy": policy,
            })
    return records, meta, excluded


def read_phase5(root: Path):
    path = root / PHASE5
    raw = path.read_bytes()
    rows = _read_tsv(path)
    meta = {PHASE5: {"sha256": hashlib.sha256(raw).hexdigest(), "rows": len(rows)}}
    excluded, records = [], []
    membership_pattern = re.compile(r"(M1|M2)\[([A-Z]+-\d+)/L(\d+)\]")
    groups_by_chain = defaultdict(set)
    for row in rows:
        roles = (row.get("roles") or "").strip()
        if roles == "F":
            continue
        for membership in membership_pattern.finditer(roles):
            groups_by_chain[membership.group(2)].add(membership.group(1))
    for line, row in enumerate(rows, start=2):
        roles = (row.get("roles") or "").strip()
        pid = (row.get("process_id") or "").strip()
        if not pid:
            excluded.append({"source": PHASE5, "line": line, "reason": "no_process_id"})
            continue
        score_fields = _score_fields(row)
        if score_fields is None:
            excluded.append({"source": PHASE5, "line": line, "reason": "inconsistent_score_calculable", "process_id": pid})
            continue
        if roles == "F":
            chain = (row.get("cadena_F") or "").strip()
            if not chain:
                excluded.append({"source": PHASE5, "line": line, "reason": "positive_without_chain", "process_id": pid})
                continue
            strata = sorted(groups_by_chain[chain])
            if not strata:
                excluded.append({"source": PHASE5, "line": line, "reason": "positive_without_control_stratum", "process_id": pid})
                continue
            memberships = [("F", chain, "", stratum) for stratum in strata]
        else:
            memberships = [
                (m.group(1), m.group(2), m.group(3), m.group(1))
                for m in membership_pattern.finditer(roles)
            ]
        if not memberships:
            excluded.append({"source": PHASE5, "line": line, "reason": "not_positive_or_preregistered_control_role", "process_id": pid})
            continue
        for role, chain, level, stratum in memberships:
            cohort = f"F5_{chain}_{stratum}"
            case_id = f"F5:{chain}"
            if role == "F":
                label = "oversight_indication"
                mechanism = f"CCyL Cuadro 27: posible fraccionamiento indicado en cadena {chain}; comparison={stratum}"
                match = "exacta"
                policy = "exclude"
            else:
                label = "control_not_reported"
                mechanism = f"{role} control for chain {chain}; selection level L{level}"
                match = "exacta"
                policy = "merge"
            ref = f"{PHASE5}#L{line} — roles={roles}; chain={chain}; role={role}; comparison={stratum}"
            records.append({
                "case_id": case_id, "process_id": pid, "cohort": cohort,
                "label": label, "mechanism": mechanism, "match_confidence": match,
                "irc": score_fields[0], "calculable": score_fields[1],
                "indicators_activated": _activated(row), "evidence_reference": ref,
                "_source": PHASE5, "_line": line, "_dedupe_policy": policy,
            })
    return records, meta, excluded


def _deduplicate(records, excluded):
    groups = defaultdict(list)
    for record in records:
        groups[(record["cohort"], record["process_id"])].append(record)
    kept, merged_groups, duplicate_groups = [], 0, 0
    for key, values in groups.items():
        if len(values) == 1:
            kept.append(values[0])
            continue
        if all(row.get("_dedupe_policy") == "merge" for row in values):
            invariant_fields = ("case_id", "label", "irc", "calculable", "match_confidence")
            if any(len({row[field] for row in values}) > 1 for field in invariant_fields):
                for row in values:
                    excluded.append({
                        "source": row["_source"], "line": row["_line"],
                        "reason": "duplicate_control_conflict_pending_reconciliation",
                        "cohort": key[0], "process_id": key[1],
                    })
                duplicate_groups += 1
                continue
            merged = dict(values[0])
            merged["evidence_reference"] = " | ".join(dict.fromkeys(row["evidence_reference"] for row in values))
            merged["indicators_activated"] = ",".join(sorted({
                indicator for row in values
                for indicator in row["indicators_activated"].split(",") if indicator
            }))
            merged["mechanism"] = " | ".join(dict.fromkeys(row["mechanism"] for row in values))
            kept.append(merged)
            merged_groups += 1
        else:
            for row in values:
                excluded.append({
                    "source": row["_source"], "line": row["_line"],
                    "reason": "duplicate_cohort_process_pending_reconciliation",
                    "cohort": key[0], "process_id": key[1],
                })
            duplicate_groups += 1
    kept.sort(key=lambda r: (r["cohort"], r["case_id"], r["process_id"]))
    return kept, merged_groups, duplicate_groups


def build(root: Path, manifest_path: Path, report_path: Path) -> dict:
    records, source_meta, review_meta, excluded = read_sources(root)
    phase4_records, phase4_meta, phase4_excluded = read_phase4(root)
    phase5_records, phase5_meta, phase5_excluded = read_phase5(root)
    records.extend(phase4_records)
    records.extend(phase5_records)
    source_meta.update(phase4_meta)
    source_meta.update(phase5_meta)
    excluded.extend(phase4_excluded)
    excluded.extend(phase5_excluded)
    kept, merged_groups, duplicate_groups = _deduplicate(records, excluded)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows({field: row[field] for field in FIELDS} for row in kept)
    labels = Counter(row["label"] for row in kept)
    cohorts = Counter(row["cohort"] for row in kept)
    report = {
        "schema_version": "irc-candidate-build-2",
        "status": "candidate_manifest_not_gold_standard",
        "inputs": source_meta,
        "manual_reviews": review_meta,
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "candidate_rows": len(kept),
        "candidate_rows_by_cohort": dict(sorted(cohorts.items())),
        "candidate_rows_by_label": dict(sorted(labels.items())),
        "calculable_rows": sum(row["calculable"] == "true" for row in kept),
        "merged_repeated_control_groups": merged_groups,
        "duplicate_process_groups_excluded": duplicate_groups,
        "excluded_rows": len(excluded),
        "exclusions": excluded,
        "limitations": [
            "No Cohort A source table is included in the initial B/C extraction tables.",
            "Control rows are included only from the pre-registered Phase 4 and Phase 5 tables; they mean not reported by that source, not known-clean.",
            "CNMC decisions, administrative findings and oversight indications remain separate labels, not criminal-corruption labels.",
            "Ambiguous match classes remain in the manifest and must be stratified by match_confidence.",
            "Rows rejected by manual review, unmatched classes and unresolved duplicate groups are excluded.",
            "Phase 4 and Phase 5 are specific case studies; they do not validate the IRC generally.",
            "The manifest is a candidate dataset, not a gold standard or a validated benchmark.",
        ],
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a conservative IRC benchmark manifest from versioned validation tables.")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--manifest", type=Path, default=Path("docs/risk/validacion/manifesto_candidatos_irc_2026-12.tsv"))
    parser.add_argument("--report", type=Path, default=Path("docs/risk/validacion/informe_build_candidatos_irc_2026-12.json"))
    args = parser.parse_args()
    result = build(args.root, args.manifest, args.report)
    print(f"{result['candidate_rows']} candidate rows; {result['excluded_rows']} excluded rows")


if __name__ == "__main__":
    main()
