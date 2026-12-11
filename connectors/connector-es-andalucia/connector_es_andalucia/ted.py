"""TED (Tenders Electronic Daily) Search API v3 acquisition for Andalucía.

API: POST https://api.ted.europa.eu/v3/notices/search (anonymous)
Docs: https://docs.ted.europa.eu/api/latest/index.html
Scope query (ADR-005): notices whose place of performance OR buyer NUTS is in
ES61 (Andalucía), one query per publication year, ITERATION pagination
(max 250 notices/page). Every API page is stored verbatim as RAW JSON.

Data reuse: TED content is published by the Publications Office of the EU;
reuse is governed by Commission Decision 2011/833/EU (reuse authorised with
acknowledgement of source). Verify https://ted.europa.eu/en/legal-notice.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import time
from pathlib import Path
import uuid
from typing import Any

from .acquire import append_download, make_session, utcnow
from .paths import DATA, METADATA, RAW

log = logging.getLogger("ted")
API = "https://api.ted.europa.eu/v3/notices/search"
DOCS = "https://docs.ted.europa.eu/api/latest/index.html"
LICENSE = ("EU Publications Office - Commission Decision 2011/833/EU on reuse of Commission documents "
           "(reuse authorised, acknowledge source). https://ted.europa.eu/en/legal-notice")
SCOPE = "(place-of-performance=ES61* OR buyer-country-sub=ES61*)"
FIELDS = [
    "publication-number", "publication-date", "notice-type", "form-type", "notice-version", "legal-basis",
    "notice-identifier", "change-notice-version-identifier", "modification-previous-notice-identifier",
    "notice-title", "buyer-name", "buyer-city", "buyer-country", "buyer-country-sub", "buyer-legal-type",
    "organisation-identifier-buyer", "place-of-performance", "classification-cpv", "contract-nature",
    "procedure-type", "procedure-identifier", "internal-identifier-proc", "identifier-lot",
    "total-value", "total-value-cur", "result-value-notice", "result-value-cur-notice",
    "contract-identifier", "winner-name", "winner-identifier", "winner-country", "winner-size",
    "winner-selection-status", "tender-value", "tender-value-cur", "received-submissions-type-val",
    "deadline-receipt-tender-date-lot", "dispatch-date", "links",
]
SOURCE_ID = "ted_es61"


def year_query(year: int) -> str:
    return f"{SCOPE} AND publication-date>={year}0101 AND publication-date<={year}1231"


def fetch_year(session, year: int, run_id: str, pause: float = 1.0) -> dict[str, Any]:
    stamp = utcnow().strftime("%Y%m%dT%H%M%SZ")
    out_dir = RAW / "ted" / SOURCE_ID / str(year) / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    body: dict[str, Any] = {"query": year_query(year), "fields": FIELDS, "limit": 250,
                            "paginationMode": "ITERATION", "scope": "ALL"}
    page, n_notices, total = 0, 0, None
    while True:
        page += 1
        t0 = time.time()
        r = session.post(API, json=body, timeout=(30, 120))
        rec: dict[str, Any] = {"run_id": run_id, "source_id": SOURCE_ID, "source_name": "TED API v3 - notices ES61",
                               "original_url": DOCS, "download_url": API, "request_body": body,
                               "period": str(year), "page": page, "requested_at": utcnow().isoformat(),
                               "http_status": r.status_code, "license": LICENSE}
        if r.status_code != 200:
            rec.update(status="failed", errors=[f"HTTP {r.status_code}: {r.text[:500]}"])
            append_download(rec)
            raise RuntimeError(rec["errors"][0])
        content = r.content
        data = json.loads(content)
        dest = out_dir / f"page-{page:04d}.json"
        dest.write_bytes(content)
        notices = data.get("notices") or []
        total = data.get("totalNoticeCount", total)
        n_notices += len(notices)
        rec.update(status="downloaded", downloaded_at=utcnow().isoformat(), format="json",
                   local_path=str(dest.relative_to(DATA.parent)), size_bytes=len(content),
                   sha256=hashlib.sha256(content).hexdigest(), seconds=round(time.time() - t0, 2),
                   record_count=len(notices), validation_status="valid", errors=[],
                   validation={"totalNoticeCount": total})
        append_download(rec)
        token = data.get("iterationNextToken")
        if not notices or not token:
            break
        body = {**body, "iterationNextToken": token}
        time.sleep(pause)
    complete = {"year": year, "query": year_query(year), "pages": page, "notices": n_notices,
                "totalNoticeCount": total, "consistent": total == n_notices, "run_id": run_id,
                "finished_at": utcnow().isoformat()}
    (out_dir / "_COMPLETE.json").write_text(json.dumps(complete, indent=2))
    log.info("TED %s: %d notices in %d pages (API total %s)%s", year, n_notices, page, total,
             "" if total == n_notices else "  MISMATCH")
    return complete


def completed_years() -> set[int]:
    return {int(p.parent.parent.name) for p in (RAW / "ted" / SOURCE_ID).glob("*/*/_COMPLETE.json")
            if json.loads(p.read_text()).get("consistent")}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Download TED notices for Andalucía (NUTS ES61).")
    ap.add_argument("--from-year", type=int, default=2016)
    ap.add_argument("--to-year", type=int, default=dt.date.today().year)
    ap.add_argument("--force", action="store_true", help="re-fetch closed years already complete")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    session = make_session()
    done = completed_years()
    this_year = dt.date.today().year
    results = []
    for y in range(a.from_year, a.to_year + 1):
        if y in done and y < this_year and not a.force:
            log.info("TED %s already complete, skipping", y)
            continue
        results.append(fetch_year(session, y, run_id))
    out = METADATA / "runs" / f"{run_id}.json"
    out.write_text(json.dumps({"run_id": run_id, "connector": "ted", "years": results}, indent=2))
    return 0 if all(r["consistent"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())


# --------------------------------------------------------------------------- staging

def _spa(v: Any) -> str | None:
    """Multilingual dict -> Spanish text if present, else first language."""
    if isinstance(v, dict):
        for lang in ("spa", "SPA", "eng", "ENG"):
            if v.get(lang):
                x = v[lang]
                return "; ".join(x) if isinstance(x, list) else str(x)
        for x in v.values():
            return "; ".join(x) if isinstance(x, list) else str(x)
    if isinstance(v, list):
        return "; ".join(map(str, v))
    return None if v is None else str(v)


def _list(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x) for x in v]
    if isinstance(v, dict):
        out: list[str] = []
        for x in v.values():
            out.extend(map(str, x) if isinstance(x, list) else [str(x)])
        return out
    return [str(v)]


def stage() -> dict[str, Any]:
    """Latest consistent download per year -> data/staging/ted/notices.parquet."""
    from .arrowutil import table as arrow_table
    from .identifiers import classify_nif, is_natural_person_kind, pseudonym, sanitize_text, scrub_record
    import pyarrow.parquet as pq
    from .paths import STAGING

    rows: list[dict[str, Any]] = []
    years: dict[str, str] = {}
    for c in sorted((RAW / "ted" / SOURCE_ID).glob("*/*/_COMPLETE.json")):
        if json.loads(c.read_text()).get("consistent"):
            years[c.parent.parent.name] = str(c.parent)  # later stamp wins (sorted)
    for year, d in sorted(years.items()):
        for page in sorted(Path(d).glob("page-*.json")):
            content = page.read_bytes()
            sha = hashlib.sha256(content).hexdigest()
            for pos, n in enumerate(json.loads(content).get("notices") or []):
                pub = n.get("publication-date") or ""
                rows.append({
                    "source_id": SOURCE_ID, "period": year, "raw_path": str(page.relative_to(DATA.parent)),
                    "raw_sha256": sha, "position": pos,
                    "publication_number": n.get("publication-number"),
                    "publication_date": dt.date.fromisoformat(pub[:10]) if len(pub) >= 10 else None,
                    "notice_type": n.get("notice-type"), "form_type": n.get("form-type"),
                    "procedure_type": n.get("procedure-type"),
                    "title": sanitize_text(_spa(n.get("notice-title"))), "buyer_name": sanitize_text(_spa(n.get("buyer-name"))),
                    "buyer_city": _spa(n.get("buyer-city")),
                    "buyer_ids": [x if not is_natural_person_kind(classify_nif(x)[1]) else "[PERSONA_FISICA]"
                                  for x in _list(n.get("organisation-identifier-buyer"))],
                    "buyer_nuts": _list(n.get("buyer-country-sub")),
                    "place_of_performance": _list(n.get("place-of-performance")),
                    "cpv": _list(n.get("classification-cpv")),
                    "contract_nature": _list(n.get("contract-nature")),
                    "internal_ids": _list(n.get("internal-identifier-proc")),
                    "procedure_ids": _list(n.get("procedure-identifier")),
                    "total_value": float(n["total-value"]) if isinstance(n.get("total-value"), (int, float)) else None,
                    "total_value_cur": (_list(n.get("total-value-cur")) or [None])[0],
                    "winner_names": [sanitize_text(x) for x in _list(n.get("winner-name"))],
                    "winner_ids": [sanitize_text(x) for x in _list(n.get("winner-identifier"))
                                   if not is_natural_person_kind(classify_nif(x)[1])],
                    "winner_id_pseudonyms": [pseudonym(classify_nif(x)[0] or x) for x in _list(n.get("winner-identifier"))
                                             if is_natural_person_kind(classify_nif(x)[1])],
                    "fields_json": json.dumps(scrub_record({k: v for k, v in n.items() if k != "links"}), ensure_ascii=False),
                })
    out = STAGING / "ted"
    out.mkdir(parents=True, exist_ok=True)
    pq.write_table(arrow_table(rows), out / "notices.parquet", compression="zstd")
    summary = {"years": years, "rows": len(rows)}
    (out / "_SUCCESS.json").write_text(json.dumps(summary, indent=2))
    return summary
