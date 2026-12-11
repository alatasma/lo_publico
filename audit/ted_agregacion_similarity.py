"""TED-07: valida los enlaces UUID de placsp_agregacion (sin NIF de órgano ni formato de expediente comparable)
por similitud de título y de nombre de comprador (Jaccard de tokens normalizados). Solo lectura."""
import csv, json, re, unicodedata
from pathlib import Path
import duckdb
ROOT = Path(__file__).resolve().parents[1]; import os
VER = os.environ.get("AUDIT_VERSION", "v3")
P = (ROOT / "data/processed/andalucia") if VER == "v1" else (ROOT / f"data/derived/{VER}/processed/andalucia")
STOP = set("de la el los las del y en a para por con al o un una su se e s sl sa".split())
def toks(s):
    s = unicodedata.normalize("NFKD", (s or "").lower()); s = "".join(c for c in s if not unicodedata.combining(c))
    return {t for t in re.findall(r"[a-z0-9]+", s) if t not in STOP and len(t) > 2}
def strip_ted(t):
    # TED titles: "España – <CPV label> – <buyer's title>": keep the buyer's part
    parts = re.split(r"\s+[–-]\s+", t or "", maxsplit=2)
    return parts[2] if len(parts) == 3 else (t or "")
def jac(a, b):
    a, b = toks(a), toks(b); return len(a & b) / len(a | b) if a and b else 0.0
con = duckdb.connect()
rows = con.sql(f"""
  WITH t AS (SELECT publication_number, title, buyer_name, lower(json_extract_string(fields_json,'$."notice-identifier"')) nid,
                    list_transform(procedure_ids, lambda x: lower(x)) pids FROM read_parquet('{(ROOT / ('data/staging/ted/notices.parquet' if VER == 'v1' else f'data/derived/{VER}/staging/ted/notices.parquet'))}'))
  SELECT p.source_id, p.process_id, p.title, p.buyer_name_raw, t.publication_number, t.title, t.buyer_name,
         CASE WHEN list_contains(t.pids, p.ted_uuid) THEN 'procedure_id' ELSE 'notice_id' END via
  FROM read_parquet('{P}/processes/*.parquet', union_by_name=true) p
  JOIN t ON list_contains(t.pids, p.ted_uuid) OR t.nid = p.ted_uuid
  WHERE p.ted_uuid IS NOT NULL""").fetchall()
per = {}
for src, pid, pt, pb, pub, tt, tb, via in rows:
    jt, jb = jac(pt, strip_ted(tt)), jac(pb, tb)
    best = per.get(pid)
    if not best or jt > best["title_j"]:
        per[pid] = {"source": src, "via": via, "title_j": jt, "buyer_j": jb, "pub": pub, "ptitle": pt, "ttitle": tt}
def bucket(x):
    return "alta (título≥0.5)" if x["title_j"] >= .5 else ("media (0.2–0.5)" if x["title_j"] >= .2 else "baja (<0.2)")
summ = {}
for x in per.values():
    k = (x["source"], x["via"], bucket(x)); summ[k] = summ.get(k, 0) + 1
out = ROOT / f"audit/out/{VER}/TED-07.csv"
with out.open("w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["source_id", "via", "similitud_titulo", "procesos"])
    for k, v in sorted(summ.items()): w.writerow([*k, v])
low = [x for x in per.values() if x["title_j"] < .2][:15]
(ROOT / "audit/out/TED-07_low_similarity_sample.json").write_text(json.dumps(low, ensure_ascii=False, indent=1))
for k, v in sorted(summ.items()): print(k, v)
