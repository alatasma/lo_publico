"""TED-09: tamaño de los paquetes XML mensuales 2016-01..2023-12 (Range bytes=0-0, sin descargar)."""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "connectors/connector-es-andalucia"))
from connector_es_andalucia.acquire import make_session  # noqa: E402
s = make_session(); out = []
for y in range(2016, 2024):
    for m in range(1, 13):
        u = f"https://ted.europa.eu/packages/monthly/{y}-{m:02d}"
        try:
            r = s.get(u, headers={"Range": "bytes=0-0"}, timeout=60, stream=True)
            cr = r.headers.get("Content-Range", ""); tot = int(cr.split("/")[-1]) if "/" in cr else None
            out.append({"month": f"{y}-{m:02d}", "http": r.status_code, "bytes": tot,
                        "filename": re.findall(r'filename="?([^";]+)', r.headers.get("Content-Disposition", "")) or None})
            r.close()
        except Exception as e:  # noqa: BLE001
            out.append({"month": f"{y}-{m:02d}", "error": str(e)})
        time.sleep(1)
tot = sum(x.get("bytes") or 0 for x in out)
by = {}
for x in out: by[x["month"][:4]] = by.get(x["month"][:4], 0) + (x.get("bytes") or 0)
res = {"months": len(out), "ok": sum(1 for x in out if x.get("bytes")), "total_GB": round(tot / 1e9, 2),
       "by_year_GB": {k: round(v / 1e9, 2) for k, v in by.items()}, "detail": out}
Path(__file__).resolve().parents[1].joinpath("audit/out/TED-09.json").write_text(json.dumps(res, indent=1))
print({k: v for k, v in res.items() if k != "detail"})
