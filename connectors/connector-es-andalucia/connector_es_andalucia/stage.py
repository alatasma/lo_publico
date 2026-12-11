"""RAW (CODICE Atom/XML in ZIP: PLACSP feeds and Junta 'licitaciones publicadas') -> STAGING (Parquet).

For every valid downloaded file in data/metadata/downloads.jsonl we write:

  data/staging/codice/<source_id>/<period>/<sha12>/
      index-NNNN.parquet      one row per Atom entry/tombstone, ALL of Spain
                              (light columns: ids, buyer, flags, amounts as text)
      andalucia-NNNN.parquet  full parsed record (JSON) for entries in the
                              Andalucía scope (any of the three flags)
      _SUCCESS.json           counts + parser version (re-runs skip the file)

Every row keeps (raw_path, raw_sha256, member, position): the exact original
XML can always be recovered with `locate.py`.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import pyarrow as pa  # noqa: F401
from .arrowutil import table as arrow_table
import pyarrow.parquet as pq

from .acquire import read_downloads
from .codice import iter_zip
from .identifiers import scrub_record
from .paths import DATA, NATIONAL, RECORD_PREFIX, STAGING

PARSER_VERSION = "codice-0.4.1"
SCOPE_FLAGS = ("and_hierarchy", "and_buyer_postal", "and_execution_nuts", "and_source_platform")
BATCH = 100_000
log = logging.getLogger("stage")


def _first_id(ids: list[dict[str, Any]], scheme: str) -> str | None:
    for i in ids or []:
        if i.get("scheme") == scheme:
            return i.get("id")
    return None


def index_row(base: dict[str, Any], member: str, pos: int, kind: str, r: dict[str, Any]) -> dict[str, Any]:
    buyer = r.get("buyer") or {}
    addr = buyer.get("address") or {}
    proj = r.get("project") or {}
    loc = proj.get("location") or {}
    parents = [p.get("name") or "" for p in buyer.get("parents", [])]
    results = r.get("results") or []
    return {
        **base, "member": member, "position": pos, "kind": kind,
        "entry_id": r.get("entry_id"), "updated": r.get("updated"), "deleted_when": r.get("deleted_when"),
        "folder_id": r.get("folder_id"), "status_code": r.get("status_code"),
        "buyer_name": buyer.get("name"),
        "buyer_nif": _first_id(buyer.get("ids"), "NIF"),
        "buyer_dir3": _first_id(buyer.get("ids"), "DIR3"),
        "buyer_platform_id": _first_id(buyer.get("ids"), "ID_PLATAFORMA"),
        "buyer_type_code": buyer.get("type_code"),
        "buyer_postal_zone": addr.get("postal_zone"), "buyer_city": addr.get("city"),
        "buyer_parents": " < ".join(parents) if parents else None,
        "project_type_code": proj.get("type_code"),
        "procedure_code": (r.get("process") or {}).get("procedure_code"),
        "budget_tax_exclusive": (proj.get("budget_tax_exclusive") or {}).get("raw"),
        "execution_nuts": loc.get("nuts_code"),
        "n_lots": len(r.get("lots") or []), "n_results": len(results),
        "n_winners": sum(len(x.get("winners") or []) for x in results),
        "and_hierarchy": r.get("and_hierarchy", False),
        "and_buyer_postal": r.get("and_buyer_postal", False),
        "and_execution_nuts": r.get("and_execution_nuts", False),
        "and_source_platform": r.get("and_source_platform", False),
    }


def stage_file(rec: dict[str, Any], force: bool = False) -> dict[str, Any]:
    raw_path = DATA.parent / rec["local_path"]
    out_dir = STAGING / "codice" / rec["source_id"] / rec["period"] / rec["sha256"][:12]
    marker = out_dir / "_SUCCESS.json"
    if marker.exists() and not force:
        prev = json.loads(marker.read_text())
        if prev.get("parser_version") == PARSER_VERSION:
            return {"skipped": True, **prev}
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.parquet"):
        old.unlink()
    base = {"source_id": rec["source_id"], "period": rec["period"],
            "raw_path": rec["local_path"], "raw_sha256": rec["sha256"], "run_id": rec["run_id"]}
    idx: list[dict[str, Any]] = []
    andl: list[dict[str, Any]] = []
    parts = {"index": 0, RECORD_PREFIX: 0}
    counts = {"entries": 0, "deleted": 0, "andalucia": 0, "parse_warnings": 0}
    t0 = time.time()

    def flush(kind: str, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        pq.write_table(arrow_table(rows), out_dir / f"{kind}-{parts[kind]:04d}.parquet",
                       compression="zstd")
        parts[kind] += 1
        rows.clear()

    for member, pos, kind, r, _xml in iter_zip(raw_path):
        if kind == "deleted":
            counts["deleted"] += 1
        else:
            counts["entries"] += 1
            if r.get("parse_warning"):
                counts["parse_warnings"] += 1
        # minimisation (ADR-007): party ids -> keyed pseudonyms; DNI/NIE masked in free text and in
        # codes that are wholly a DNI/NIE. Applied before anything is written outside RAW.
        r = scrub_record(r)
        row = index_row(base, member, pos, kind, r)
        idx.append(row)
        if kind == "entry" and (NATIONAL or any(r.get(k) for k in SCOPE_FLAGS)):
            counts["andalucia"] += 1
            andl.append({**base, "member": member, "position": pos, "entry_id": r.get("entry_id"),
                         "updated": r.get("updated"), "record_json": json.dumps(r, ensure_ascii=False)})
        if len(idx) >= BATCH:
            flush("index", idx)
        if len(andl) >= BATCH // 4:
            flush(RECORD_PREFIX, andl)
    flush("index", idx)
    flush(RECORD_PREFIX, andl)
    summary = {"source_id": rec["source_id"], "period": rec["period"], "raw_path": rec["local_path"],
               "raw_sha256": rec["sha256"], "parser_version": PARSER_VERSION,
               "seconds": round(time.time() - t0, 1), "acquire_line_count_entries": rec.get("record_count"),
               **counts}
    if rec.get("record_count") is not None and rec["record_count"] != counts["entries"]:
        summary["count_mismatch"] = True
    marker.write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def latest_valid_downloads(sources: list[str] | None) -> list[dict[str, Any]]:
    """Every distinct valid raw file (all versions are staged; dedup happens later)."""
    seen: dict[str, dict[str, Any]] = {}
    for r in read_downloads():
        if r.get("status") != "downloaded" or r.get("validation_status") not in ("valid", "valid_empty"):
            continue
        if not r.get("local_path", "").endswith(".zip"):
            continue
        if sources and r["source_id"] not in sources:
            continue
        seen[r["sha256"]] = r
    return sorted(seen.values(), key=lambda r: r.get("size_bytes", 0))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Parse raw PLACSP ZIPs into staging Parquet.")
    ap.add_argument("--source", action="append")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    todo = latest_valid_downloads(a.source)
    log.info("%d raw files to stage with %d workers", len(todo), a.workers)
    failures = 0
    with ProcessPoolExecutor(a.workers) as ex:
        futs = {ex.submit(stage_file, r, a.force): r for r in todo}
        for f in as_completed(futs):
            r = futs[f]
            try:
                s = f.result()
                log.info("%s %s %s entries=%s deleted=%s andalucia=%s %ss%s", "skip" if s.get("skipped") else "done",
                         r["source_id"], r["period"], s["entries"], s["deleted"], s["andalucia"], s["seconds"],
                         " COUNT_MISMATCH" if s.get("count_mismatch") else "")
            except Exception as e:  # noqa: BLE001
                failures += 1
                log.exception("FAILED %s %s: %s", r["source_id"], r["period"], e)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
