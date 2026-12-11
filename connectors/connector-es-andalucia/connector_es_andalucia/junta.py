"""Junta de Andalucía open-data portal (CKAN) acquisition.

Portal: https://www.juntadeandalucia.es/datosabiertos/portal.html
API:    https://www.juntadeandalucia.es/datosabiertos/portal/api/3/action/
Licence stated in every dataset's metadata: CC BY 4.0.

Gotcha (verified 2026-12-08): resource URLs in the CKAN metadata point to the
internal host gdc-pdpopendata-ckan.paas.junta-andalucia.es, which does not
resolve from the Internet. The same path under
https://www.juntadeandalucia.es/datosabiertos/portal/ works. We rewrite the
host and record both URLs in the download log.
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import uuid
from typing import Any

from .acquire import download_one, make_session, read_downloads, utcnow
from .paths import METADATA

log = logging.getLogger("junta")
API = "https://www.juntadeandalucia.es/datosabiertos/portal/api/3/action"
PUBLIC_BASE = "https://www.juntadeandalucia.es/datosabiertos/portal"
INTERNAL_HOST = re.compile(r"^https?://gdc-pdpopendata-ckan\.paas\.junta-andalucia\.es(/datosabiertos/portal)?", re.I)

# (source_id, CKAN search, package-name regex, preferred resource format)
FAMILIES = [
    ("junta_menores", "contratacion-menor-plataforma-de-contratacion-andalucia",
     re.compile(r"^contratacion-menor-plataforma-de-contratacion-andalucia-(\d{4})$"), "CSV"),
    ("junta_licitaciones", "licitaciones publicadas",
     re.compile(r"^licitaciones-publicadas-(?:en-el-ano-)?(\d{4})$"), "XML"),
]


def public_url(url: str) -> str:
    return INTERNAL_HOST.sub(PUBLIC_BASE, url)


def discover(session) -> list[dict[str, Any]]:
    items = []
    for sid, query, rx, fmt in FAMILIES:
        r = session.get(f"{API}/package_search", params={"q": query, "rows": 200}, timeout=60)
        r.raise_for_status()
        for pkg in r.json()["result"]["results"]:
            m = rx.match(pkg["name"])
            if not m:
                continue
            res = [x for x in pkg.get("resources", []) if (x.get("format") or "").upper() == fmt]
            for x in res:
                items.append({
                    "source_id": sid, "period": m.group(1), "package": pkg["name"], "package_id": pkg["id"],
                    "landing_url": f"{PUBLIC_BASE}/dataset/{pkg['name']}",
                    "metadata_url": x.get("url"), "url": public_url(x["url"]),
                    "license": f"{pkg.get('license_title') or pkg.get('license_id')} (CKAN license_id={pkg.get('license_id')})",
                    "source_name": f"Junta de Andalucía - {pkg.get('title')}",
                    "metadata_modified": pkg.get("metadata_modified"),
                    "resource_last_modified": x.get("last_modified") or x.get("created"),
                    "declared_size": x.get("size"),
                    "frequency": next((e["value"] for e in pkg.get("extras", []) if "frequency" in e.get("key", "").lower()), None),
                })
    return sorted(items, key=lambda i: (i["source_id"], i["period"]))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Download Junta de Andalucía procurement datasets (CKAN).")
    ap.add_argument("--source", action="append", choices=[f[0] for f in FAMILIES])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    session = make_session()
    history = read_downloads()
    items = [i for i in discover(session) if not a.source or i["source_id"] in a.source]
    summary: dict[str, Any] = {"run_id": run_id, "started_at": utcnow().isoformat(), "connector": "junta_ckan",
                               "discovered": items, "items": []}
    for it in items:
        if a.dry_run:
            continue
        rec = download_one(session, run_id=run_id, source_id=it["source_id"], source_name=it["source_name"],
                           landing_url=it["landing_url"], url=it["url"], raw_dir="junta-andalucia",
                           period=it["period"], license_=it["license"], history=history,
                           extra={"package": it["package"], "package_id": it["package_id"],
                                  "metadata_url": it["metadata_url"], "metadata_modified": it["metadata_modified"],
                                  "source_published_or_updated": it["resource_last_modified"],
                                  "declared_size": it["declared_size"], "frequency": it["frequency"]})
        history.append(rec)
        summary["items"].append({k: rec.get(k) for k in ("source_id", "period", "status", "size_bytes",
                                                         "validation_status", "errors")})
    summary["finished_at"] = utcnow().isoformat()
    out = METADATA / "runs" / f"{run_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("run %s: %d items -> %s", run_id, len(items), out)
    return 1 if any(i["status"] == "failed" for i in summary["items"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
