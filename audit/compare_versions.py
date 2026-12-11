"""VER-01: compara los resultados de auditoría entre dos versiones de derivados (mismas consultas)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
a, b = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("v1", "v3")
A = {c["id"]: c for c in json.loads((ROOT / f"audit/out/{a}/results.json").read_text())["checks"]}
B = {c["id"]: c for c in json.loads((ROOT / f"audit/out/{b}/results.json").read_text())["checks"]}
diff = []
for k in sorted(A):
    if k not in B: diff.append({"id": k, "diff": "ausente en " + b}); continue
    ra = sorted((ROOT / f"audit/out/{a}/{k}.csv").read_text(encoding="utf-8").splitlines()[1:])
    rb = sorted((ROOT / f"audit/out/{b}/{k}.csv").read_text(encoding="utf-8").splitlines()[1:])
    if ra != rb or A[k]["status"] != B[k]["status"]:
        sa, sb = set(ra), set(rb)
        diff.append({"id": k, "status": [A[k]["status"], B[k]["status"]],
                     "solo_en_a": sorted(sa - sb)[:8], "solo_en_b": sorted(sb - sa)[:8]})
out = {"a": a, "b": b, "checks": len(A), "identicos": len(A) - len(diff), "distintos": diff}
(ROOT / f"audit/out/VER-01_{a}_vs_{b}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(out["checks"], "comprobaciones;", out["identicos"], "idénticas;", len(diff), "distintas:", [d["id"] for d in diff])
for d in diff: print(d["id"], d.get("status"), "\n  solo", a, ":", d.get("solo_en_a"), "\n  solo", b, ":", d.get("solo_en_b"))
