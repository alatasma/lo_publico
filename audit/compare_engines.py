"""PG-CMP-01: compara, comprobación a comprobación, la auditoría ejecutada en DuckDB (Parquet) y en PostgreSQL (espejo).

    .venv/bin/python -I audit/compare_engines.py v3  ->  audit/out/PG-CMP-01_<v>.json
Criterio: mismas columnas (nombre y orden) y mismo multiconjunto de filas. Normalización de celdas: números como float con
tolerancia relativa 1e-9 (diferencias de representación decimal/float entre motores), booleanos en minúsculas, NULL = ''.
"""
import csv, json, math, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
v = sys.argv[1] if len(sys.argv) > 1 else "v3"
A, B = ROOT / "audit/out" / v, ROOT / "audit/out" / f"pg_{v}"


def norm(x: str):
    if x in ("", "None", "NULL"):
        return ""
    if x.lower() in ("true", "false"):
        return x.lower()
    try:
        f = float(x)
        if math.isfinite(f):
            return round(f, 9) if abs(f) < 1e6 else float(f"{f:.12g}")
    except ValueError:
        pass
    return x


def load(p: Path):
    with open(p, newline="", encoding="utf-8") as fh:
        r = list(csv.reader(fh))
    return r[0], Counter(tuple(norm(c) for c in row) for row in r[1:])


ra = {c["id"]: c for c in json.load(open(A / "results.json"))["checks"]}
rb = {c["id"]: c for c in json.load(open(B / "results.json"))["checks"]}
out = []
for cid in sorted(ra):
    a, b = ra[cid], rb.get(cid)
    e = {"id": cid, "status_duckdb": a["status"], "status_pg": b and b["status"]}
    if not b or b["status"] == "error":
        e["result"] = "error_pg"
    else:
        ca, ma = load(A / f"{cid}.csv"); cb, mb = load(B / f"{cid}.csv")
        e["cols_equal"] = ca == cb
        e["rows_duckdb"], e["rows_pg"] = sum(ma.values()), sum(mb.values())
        e["only_duckdb"] = [list(k) for k in (ma - mb)][:5]
        e["only_pg"] = [list(k) for k in (mb - ma)][:5]
        same_vals = ma == mb and a["status"] == b["status"] and len(ca) == len(cb)
        if same_vals and ca == cb:
            e["result"] = "identico"
        elif same_vals and all(x == y or x.lower() == y or "(" in x for x, y in zip(ca, cb)):
            # solo cambia el nombre de columna: sin alias (DuckDB "count_star()", PostgreSQL "count") o alias en mayúsculas
            # sin comillas, que PostgreSQL pasa a minúsculas ("gt_1000M" -> "gt_1000m"). Valores idénticos.
            e["result"] = "identico_valores_cabecera"
        else:
            e["result"] = "difiere"
    out.append(e)
summary = Counter(e["result"] for e in out)
json.dump({"version": v, "summary": summary, "checks": out}, open(ROOT / f"audit/out/PG-CMP-01_{v}.json", "w"), indent=1, ensure_ascii=False)
print(dict(summary))
for e in out:
    if e["result"] == "difiere" or e["result"] == "error_pg":
        print(e["id"], e.get("cols_equal"), e.get("rows_duckdb"), e.get("rows_pg"), "\n  duck:", e.get("only_duckdb"), "\n  pg:  ", e.get("only_pg"))
