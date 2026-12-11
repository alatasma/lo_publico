"""Genera docs/audit/evidencias-<v>.md a partir de audit/out/<v>/results.json (SQL + resultado)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; v = sys.argv[1] if len(sys.argv) > 1 else "v3"
d = json.loads((ROOT / f"audit/out/{v}/results.json").read_text())
L = [f"# Evidencias de auditoría — derivados {v}\n", f"Generado: {d['generated_at']} por `AUDIT_VERSION={v} .venv/bin/python -I audit/run_audit.py`.",
     "Resultados completos por comprobación: `audit/out/{v}/<ID>.csv`. Tipo: *estructural* (claves, relaciones, tipos) o *semántica* (significado/plausibilidad).\n".replace("{v}", v),
     "| ID | Área | Tipo | Estado | Comprobación |", "|---|---|---|---|---|"]
for c in d["checks"]:
    L.append(f"| [{c['id']}](#{c['id'].lower()}) | {c['area']} | {c['kind']} | {c['status']} | {c['title']} |")
for c in d["checks"]:
    L += [f"\n## {c['id']}", f"**{c['title']}** — {c['area']} · {c['kind']} · estado: `{c['status']}`", ""]
    if c.get("note"): L += [f"> {c['note']}", ""]
    L += ["```sql", c["sql"], "```", "", "| " + " | ".join(c["columns"]) + " |", "|" + "---|" * len(c["columns"])]
    for r in c["rows_preview"][:30]: L.append("| " + " | ".join(r) + " |")
    if c["n_rows"] > 30: L.append(f"\n… {c['n_rows']} filas en total (ver CSV).")
(ROOT / f"docs/audit/evidencias-{v}.md").write_text("\n".join(L) + "\n", encoding="utf-8"); print("ok", len(d["checks"]))
