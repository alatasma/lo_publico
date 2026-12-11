"""Descarga de fuentes autonómicas con procedencia (data/metadata/downloads.jsonl), incremental (ETag/Last-Modified),
sin sobrescribir RAW. Tipos de 'download': urls | template | ckan | paged_json.

    python -m connector_es_ccaa.acquire [source_id|region ...]
"""
from __future__ import annotations

import json
import re
import sys
import time
import uuid

from connector_es_andalucia.acquire import download_one, make_session, read_downloads, utcnow

from .config import RAW_DIR, load_sources


def targets(s: dict, session) -> list[dict]:
    d = s["download"]
    k = d["kind"]
    if k == "urls":
        return [{"url": u["url"], "period": str(u.get("period", "all")), "filename": u.get("filename")} for u in d["items"]]
    if k == "template":
        y0, y1 = d["years"]
        y1 = utcnow().year if y1 == "current" else int(y1)
        return [{"url": d["url"].format(year=y), "period": str(y), "filename": d.get("filename", "").format(year=y) or None}
                for y in range(int(y0), y1 + 1)]
    if k == "ckan":
        api = d["base"].rstrip("/") + "/api/3/action/package_show?id=" + d["package"]
        r = session.get(api, timeout=60); r.raise_for_status()
        res = r.json()["result"]["resources"]
        rx = re.compile(d.get("resource_name_regex", ".*"), re.I)
        fmt = {f.lower() for f in d.get("formats", ["csv"])}
        out = []
        for x in res:
            name = x.get("name") or x.get("url", "")
            if rx.search(name) and (x.get("format") or "").lower() in fmt:
                m = re.search(d.get("period_regex", r"(20\d\d)"), name + " " + x.get("url", ""))
                out.append({"url": x["url"], "period": m.group(1) if m else "all",
                            "filename": re.sub(r"[^\w.\-]", "_", (name if "." in name[-6:] else name + "." + x["format"].lower()))[:120]})
        return out
    if k == "paged_json":
        return [{"url": d["url"], "period": "pages", "paged": True}]
    raise ValueError(f"tipo de descarga desconocido: {k}")


def acquire(s: dict, session, hist, run_id) -> list[dict]:
    res = []
    for t in targets(s, session):
        if t.get("paged"):
            d = s["download"]; page = d.get("first_page", 1)
            while page <= d.get("max_pages", 100000):
                url = t["url"].format(page=page, offset=(page - 1) * d.get("page_size", 1000), limit=d.get("page_size", 1000))
                r = download_one(session, run_id=run_id, source_id=s["source_id"], source_name=s["name"], landing_url=s["landing_url"],
                                 url=url, raw_dir=RAW_DIR, period=f"page-{page:05d}", license_=s["licence"], history=hist,
                                 filename=f"page-{page:05d}.json", pause=d.get("pause", 1.0))
                res.append(r)
                if r["status"] == "failed" or r.get("size_bytes", 1) < d.get("empty_below_bytes", 50):
                    break
                page += 1
            continue
        r = download_one(session, run_id=run_id, source_id=s["source_id"], source_name=s["name"], landing_url=s["landing_url"],
                         url=t["url"], raw_dir=RAW_DIR, period=t["period"], license_=s["licence"], history=hist,
                         filename=t.get("filename"), pause=s["download"].get("pause", 1.5))
        res.append(r)
        print(s["source_id"], t["period"], r["status"], r.get("size_bytes"), (r.get("errors") or [""])[0][:120], flush=True)
    return res


def main(argv: list[str] | None = None) -> int:
    only = (argv if argv is not None else sys.argv[1:]) or None
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    session, hist = make_session(), read_downloads()
    for s in load_sources(only):
        acquire(s, session, hist, run_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
