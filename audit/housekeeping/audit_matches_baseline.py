"""Tras cada bloque: la auditoría v3 recién ejecutada coincide con la línea base previa al borrado (estado y filas de cada CSV)."""
import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
A, B = ROOT / "audit/out/v3_baseline_predelete_20261208", ROOT / "audit/out/v3"
sa = {c["id"]: c["status"] for c in json.load(open(A / "results.json"))["checks"]}
sb = {c["id"]: c["status"] for c in json.load(open(B / "results.json"))["checks"]}
diff = [f.name for f in sorted(A.glob("*.csv")) if sorted(open(f, encoding="utf-8").read().splitlines()) != sorted(open(B / f.name, encoding="utf-8").read().splitlines())]
ok = sa == sb and not diff and len(sa) == 49
print(json.dumps({"checks": len(sb), "statuses_equal": sa == sb, "csv_files": len(list(A.glob('*.csv'))), "csv_differ": diff, "ok": ok}))
sys.exit(0 if ok else 1)
