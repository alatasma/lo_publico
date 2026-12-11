"""Acquisition summary from data/metadata/downloads.jsonl -> docs/generated/acquisition.md
(and a full per-file inventory CSV with hashes in data/metadata/raw_inventory.csv)."""
from __future__ import annotations

import csv
import json
from collections import defaultdict

from .acquire import read_downloads
from .paths import DATA, METADATA, ROOT, STAGING


def staging_counts() -> dict[str, int]:
    """raw sha256 -> records counted by the real parser at staging."""
    out: dict[str, int] = {}
    for m in STAGING.glob("**/_SUCCESS.json"):
        d = json.loads(m.read_text())
        if "raw_sha256" in d:
            out[d["raw_sha256"]] = d.get("entries", d.get("records", 0)) or 0
    return out


def run() -> str:
    recs = read_downloads()
    ok = [r for r in recs if r.get("status") == "downloaded"]
    failed = [r for r in recs if r.get("status") == "failed"]
    skipped = [r for r in recs if r.get("status") == "skipped_unchanged"]
    sc = staging_counts()
    by: dict[str, dict] = defaultdict(lambda: {"files": 0, "bytes": 0, "records": 0, "staged": 0, "periods": set(),
                                               "invalid": 0, "unchecked": 0})
    for r in ok:
        b = by[r["source_id"]]
        b["files"] += 1
        b["bytes"] += r.get("size_bytes") or 0
        b["records"] += r.get("record_count") or 0
        b["staged"] += sc.get(r["sha256"], 0)
        b["periods"].add(r.get("period"))
        if r.get("validation_status") == "invalid":
            b["invalid"] += 1
        elif r.get("validation_status") == "unchecked":
            b["unchecked"] += 1
    inv = METADATA / "raw_inventory.csv"
    with inv.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["source_id", "period", "page", "local_path", "size_bytes", "sha256", "record_count",
                     "validation_status", "etag", "last_modified", "downloaded_at", "run_id", "download_url"])
        for r in ok:
            wr.writerow([r["source_id"], r.get("period"), r.get("page"), r["local_path"], r.get("size_bytes"),
                         r["sha256"], r.get("record_count"), r.get("validation_status"), r.get("etag"),
                         r.get("last_modified"), r.get("downloaded_at"), r["run_id"], r["download_url"]])
    lines = ["# Resumen de adquisición (generado)\n",
             f"Descargas correctas: {len(ok)} · sin cambios (omitidas): {len(skipped)} · fallidas: {len(failed)}\n",
             "| source_id | ficheros | MB | registros al adquirir (entradas Atom / anuncios TED) | registros en staging (parser) | periodos | inválidos | sin validar |",
             "|---|---|---|---|---|---|---|---|"]
    for sid, b in sorted(by.items()):
        per = sorted(p for p in b["periods"] if p)
        rng = f"{per[0]} … {per[-1]}" if per else ""
        lines.append(f"| {sid} | {b['files']} | {b['bytes'] / 1e6:,.1f} | {b['records']:,} | "
                     f"{b['staged']:,} | {rng} ({len(per)}) | {b['invalid']} | {b['unchecked']} |")
    tot = sum(b["bytes"] for b in by.values())
    lines.append(f"\n**Total RAW: {tot / 1e9:,.2f} GB** en {len(ok)} ficheros. Inventario completo con SHA-256: "
                 f"`data/metadata/raw_inventory.csv`.\n")
    if failed:
        lines.append("\n## Fallos\n\n| source_id | periodo | URL | error |\n|---|---|---|---|")
        for r in failed:
            lines.append(f"| {r['source_id']} | {r.get('period')} | {r['download_url']} | {'; '.join(r.get('errors') or [])[:200]} |")
    lines.append("\n## Ficheros (excluye páginas TED)\n\n| source_id | periodo | MB | entradas (adquisición) | registros (staging) | sha256 (12) | validación |\n|---|---|---|---|---|---|---|")
    for r in sorted(ok, key=lambda x: (x["source_id"], str(x.get("period")))):
        if r["source_id"].startswith("ted"):
            continue
        lines.append(f"| {r['source_id']} | {r.get('period')} | {(r.get('size_bytes') or 0) / 1e6:,.1f} | "
                     f"{'' if r.get('record_count') is None else format(r['record_count'], ',')} | "
                     f"{format(sc[r['sha256']], ',') if r['sha256'] in sc else ''} | {r['sha256'][:12]} | {r.get('validation_status')} |")
    out = ROOT / "docs" / "generated" / "acquisition.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(out)


if __name__ == "__main__":
    print(run())
