"""Reproducible, incremental acquisition of raw files with full provenance.

Rules (see docs/architecture-decisions.md, ADR-002/003):
- RAW files are never modified or overwritten. Every download lands in
  data/raw/<raw_dir>/<source_id>/<period>/<retrieved_utc>/<filename>.
- Incremental: before downloading, we compare the server ETag/Last-Modified
  with the last *successful* download of the same URL recorded in
  data/metadata/downloads.jsonl. Same validator -> skip (no bytes transferred
  beyond headers). Different validator -> new version stored side by side.
- Every attempt (ok, skipped, failed) is appended to downloads.jsonl and the
  run summary to data/metadata/runs/<run_id>.json.
- TLS is always verified (certifi bundle: it contains the FNMT root CA used by
  the Spanish government servers; the macOS system bundle does not).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import re
import sys
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any

import certifi
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .catalog import DATASETS, STATIC_RESOURCES, select_periods
from .paths import DATA, METADATA, RAW

log = logging.getLogger("acquire")
USER_AGENT = "LO-PUBLICO-open-data-connector/0.1 (+open source research; contact via project repo)"
DOWNLOADS_LOG = METADATA / "downloads.jsonl"
CHUNK = 1 << 20
_DELETED = re.compile(rb"<(?:[A-Za-z_][\w.-]*:)?deleted-entry[\s/>]")


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def make_session() -> requests.Session:
    s = requests.Session()
    s.verify = certifi.where()
    s.headers["User-Agent"] = USER_AGENT
    retry = Retry(total=4, backoff_factor=5, status_forcelist=(429, 500, 502, 503, 504),
                  allowed_methods=("GET",), respect_retry_after_header=True)
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


# --------------------------------------------------------------------------- manifest

def read_downloads() -> list[dict[str, Any]]:
    if not DOWNLOADS_LOG.exists():
        return []
    with DOWNLOADS_LOG.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def last_success(records: list[dict[str, Any]], url: str) -> dict[str, Any] | None:
    ok = [r for r in records if r.get("download_url") == url and r.get("status") == "downloaded"]
    return ok[-1] if ok else None


def append_download(rec: dict[str, Any]) -> None:
    DOWNLOADS_LOG.parent.mkdir(parents=True, exist_ok=True)
    with DOWNLOADS_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------- validation

def validate_zip_atom(path: Path) -> dict[str, Any]:
    """CRC-check the ZIP and count Atom <entry> / <deleted-entry> elements.

    Counting is line based (PLACSP files are pretty-printed, one tag per line),
    which is ~10x faster than a full XML parse; the staging step re-counts with
    a real parser and reports any discrepancy.
    """
    res: dict[str, Any] = {"members": 0, "uncompressed_bytes": 0, "entries": 0, "deleted_entries": 0}
    with zipfile.ZipFile(path) as zf:
        bad = zf.testzip()
        if bad:
            raise ValueError(f"CRC error in member {bad}")
        for info in zf.infolist():
            res["members"] += 1
            res["uncompressed_bytes"] += info.file_size
            if not info.filename.endswith((".atom", ".xml")):
                continue
            with zf.open(info) as fh:
                for line in fh:
                    # tags may share a line with the XML declaration (Junta files)
                    res["entries"] += line.count(b"<entry>") + line.count(b"<entry ")
                    res["deleted_entries"] += len(_DELETED.findall(line))
    return res


def validate(path: Path) -> tuple[str, dict[str, Any], list[str]]:
    errors: list[str] = []
    info: dict[str, Any] = {}
    try:
        if path.suffix == ".zip":
            info = validate_zip_atom(path)
            has_atom = info["entries"] or info["deleted_entries"]
            status = "valid" if has_atom or info["members"] else "valid_empty"
            if not has_atom:
                info["entries"] = None  # not an Atom package; records counted at staging
        elif path.suffix == ".csv":
            with path.open("rb") as fh:
                info = {"physical_lines": sum(1 for _ in fh)}
            status = "valid" if info["physical_lines"] > 1 else "valid_empty"
        elif path.suffix == ".xlsx":
            zipfile.ZipFile(path).testzip()
            status = "valid"
        elif path.suffix == ".pdf":
            status = "valid" if path.read_bytes()[:5] == b"%PDF-" else "invalid"
        else:
            status = "unchecked"
    except Exception as ex:  # noqa: BLE001 - recorded, not hidden
        status = "invalid"
        errors.append(f"{type(ex).__name__}: {ex}")
    return status, info, errors


# --------------------------------------------------------------------------- download

def download_one(session: requests.Session, *, run_id: str, source_id: str, source_name: str,
                 landing_url: str, url: str, raw_dir: str, period: str, license_: str,
                 history: list[dict[str, Any]], force: bool = False, pause: float = 2.0,
                 extra: dict[str, Any] | None = None, allow_html: bool = False,
                 filename: str | None = None) -> dict[str, Any]:
    prev = None if force else last_success(history, url)
    rec: dict[str, Any] = {
        "run_id": run_id, "source_id": source_id, "source_name": source_name,
        "original_url": landing_url, "download_url": url, "period": period,
        "requested_at": utcnow().isoformat(), "license": license_, **(extra or {}),
    }
    headers = {}
    if prev:
        if prev.get("etag"):
            headers["If-None-Match"] = prev["etag"]
        if prev.get("last_modified"):
            headers["If-Modified-Since"] = prev["last_modified"]
    try:
        with session.get(url, headers=headers, stream=True, timeout=(30, 300)) as r:
            rec["http_status"] = r.status_code
            rec["etag"] = r.headers.get("ETag")
            rec["last_modified"] = r.headers.get("Last-Modified")
            rec["content_type"] = r.headers.get("Content-Type")
            same = prev and (r.status_code == 304 or (
                rec["etag"] and rec["etag"] == prev.get("etag")
                and rec["last_modified"] == prev.get("last_modified")))
            if same:
                rec.update(status="skipped_unchanged", previous_path=prev["local_path"],
                           sha256=prev["sha256"])
                log.info("unchanged  %s", url)
                append_download(rec)
                return rec
            r.raise_for_status()
            ctype = (rec["content_type"] or "").lower()
            if "html" in ctype and not allow_html and not url.endswith((".html", ".aspx")):
                # PLACSP answers missing files with a 200 HTML error page.
                raise ValueError(f"expected a file, got HTML ({ctype}) - resource probably missing")
            stamp = utcnow().strftime("%Y%m%dT%H%M%SZ")
            fname = filename or url.rsplit("/", 1)[-1]   # filename: para URLs de servicio (WFS) con consulta larga
            dest = RAW / raw_dir / source_id / period / stamp / fname
            n = 1
            while dest.exists():  # never overwrite an existing raw file
                dest = RAW / raw_dir / source_id / period / f"{stamp}-{n}" / fname
                n += 1
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_suffix(dest.suffix + ".part")
            h = hashlib.sha256()
            size = 0
            t0 = time.time()
            with tmp.open("wb") as fh:
                for chunk in r.iter_content(CHUNK):
                    fh.write(chunk)
                    h.update(chunk)
                    size += len(chunk)
            tmp.rename(dest)
        rec.update(
            status="downloaded", downloaded_at=utcnow().isoformat(),
            local_path=str(dest.relative_to(DATA.parent)), size_bytes=size,
            sha256=h.hexdigest(), seconds=round(time.time() - t0, 1),
            format=dest.suffix.lstrip("."),
        )
        if prev and prev.get("sha256") == rec["sha256"]:
            rec["note"] = "validator changed but content identical to previous version"
        vstatus, vinfo, verrors = validate(dest)
        rec.update(validation_status=vstatus, validation=vinfo, errors=verrors,
                   record_count=vinfo.get("entries"))
        log.info("downloaded %s  %.1f MB  %s  entries=%s", url, size / 1e6, vstatus, vinfo.get("entries"))
    except Exception as ex:  # noqa: BLE001
        rec.update(status="failed", errors=[f"{type(ex).__name__}: {ex}"])
        log.error("FAILED     %s  %s", url, ex)
    append_download(rec)
    time.sleep(pause)
    return rec


def run(source_ids: list[str], periods: list[str] | None, include_static: bool,
        force: bool, dry_run: bool) -> dict[str, Any]:
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    session = make_session()
    history = read_downloads()
    summary: dict[str, Any] = {"run_id": run_id, "started_at": utcnow().isoformat(),
                               "sources": source_ids, "argv": sys.argv[1:], "items": []}
    for sid in source_ids:
        ds = DATASETS[sid]
        landing = session.get(ds.landing_url, timeout=60)
        landing.raise_for_status()
        available = ds.discover_files(landing.text)
        chosen = select_periods(available, utcnow().year)
        if periods:
            chosen = [p for p in chosen if any(p.startswith(x) or x.startswith(p) for x in periods)]
        summary.setdefault("discovered", {})[sid] = {"available": list(available), "selected": chosen}
        log.info("%s: %d files listed on landing page, %d selected", sid, len(available), len(chosen))
        for p in chosen:
            if dry_run:
                summary["items"].append({"source_id": sid, "period": p, "url": available[p], "status": "dry_run"})
                continue
            rec = download_one(session, run_id=run_id, source_id=sid, source_name=ds.source_name,
                               landing_url=ds.landing_url, url=available[p], raw_dir=ds.raw_dir,
                               period=p, license_=ds.license, history=history, force=force)
            history.append(rec)
            summary["items"].append({k: rec.get(k) for k in
                                     ("source_id", "period", "status", "size_bytes", "record_count",
                                      "validation_status", "errors")})
    if include_static and not dry_run:
        for sid, res in STATIC_RESOURCES.items():
            rec = download_one(session, run_id=run_id, source_id=sid, source_name=res["source_name"],
                               landing_url=res["landing_url"], url=res["url"], raw_dir=res["raw_dir"],
                               period="static", license_=res["license"], history=history, force=force)
            history.append(rec)
            summary["items"].append({k: rec.get(k) for k in ("source_id", "period", "status", "size_bytes", "errors")})
    summary["finished_at"] = utcnow().isoformat()
    counts: dict[str, int] = {}
    for it in summary["items"]:
        counts[it["status"]] = counts.get(it["status"], 0) + 1
    summary["status_counts"] = counts
    out = METADATA / "runs" / f"{run_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("run %s finished: %s -> %s", run_id, counts, out)
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Download PLACSP open-data files with provenance.")
    ap.add_argument("--source", action="append", choices=sorted(DATASETS), help="dataset id (repeatable); default all")
    ap.add_argument("--period", action="append", help="limit to periods, e.g. 2024 or 202611 (repeatable)")
    ap.add_argument("--static", action="store_true", help="also fetch single-file resources (órganos XLSX, PDFs)")
    ap.add_argument("--force", action="store_true", help="download even if the server validator is unchanged")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    summary = run(a.source or sorted(DATASETS), a.period, a.static, a.force, a.dry_run)
    return 1 if summary["status_counts"].get("failed") else 0


if __name__ == "__main__":
    raise SystemExit(main())
