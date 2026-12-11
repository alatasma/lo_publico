"""PRV-02: clasifica los residuos de patrón DNI/NIE válido en v3 por contexto (sin imprimir valores).
 - 'embebido_en_codigo': el patrón forma parte de un valor más largo en un campo de código (p. ej. 2021/ETSAE0226/0001234X)
 - 'valor_completo': el valor entero es un DNI/NIE -> fuga real
 - para JSON: clave donde aparece."""
import json, os, re, collections
from pathlib import Path
import duckdb
ROOT = Path(__file__).resolve().parents[1]; VER = os.environ.get("AUDIT_VERSION", "v3"); B = ROOT / f"data/derived/{VER}"
LET = "TRWAGMYFPDXBNJZSQVHLCKE"
RX = re.compile(r"(?<![A-Z0-9])(\d{8}|[XYZ]\d{7})[\s\-]?([A-Z])(?![A-Z0-9])")
def valid(n, l):
    k = int(str("XYZ".index(n[0])) + n[1:]) if n[0] in "XYZ" else int(n); return LET[k % 23] == l
def hits(v): return [m for m in RX.finditer(v.upper()) if valid(m.group(1), m.group(2))]
con = duckdb.connect(); res = {}
cols = [("processed/andalucia/processes", "folder_id"), ("processed/andalucia/processes", "entry_id"),
        ("processed/andalucia/awards", "contract_id_raw"), ("processed/andalucia/documents", "id"),
        ("staging/junta_menores/*/*", "orig_num_expediente"), ("staging/codice/*/*/*", "folder_id")]
for tbl, col in cols:
    g = f"{B}/{tbl}/*.parquet" if "staging" not in tbl else (f"{B}/{tbl}/rows.parquet" if "junta" in tbl else f"{B}/{tbl}/index-*.parquet")
    c = collections.Counter()
    for (v,) in con.sql(f"SELECT {col} FROM read_parquet('{g}', union_by_name=true) WHERE regexp_matches(upper({col}), '([0-9]{{8}}|[XYZ][0-9]{{7}})[ -]?[A-Z]')").fetchall():
        for m in hits(v):
            c["valor_completo" if m.group(0).strip() == v.strip().upper() else "embebido_en_codigo"] += 1
    res[f"{tbl}.{col}"] = dict(c)
def walk(o, k, c):
    if isinstance(o, dict): [walk(v, kk, c) for kk, v in o.items()]
    elif isinstance(o, list): [walk(v, k, c) for v in o]
    elif isinstance(o, str):
        for m in hits(o): c[(k, "valor_completo" if m.group(0).strip() == o.strip().upper() else "embebido")] += 1
for name, g, col in [("staging.record_json", f"{B}/staging/codice/*/*/*/andalucia-*.parquet", "record_json"),
                     ("staging.ted.fields_json", f"{B}/staging/ted/notices.parquet", "fields_json")]:
    c = collections.Counter()
    for (v,) in con.sql(f"SELECT {col} FROM read_parquet('{g}', union_by_name=true) WHERE regexp_matches(upper({col}), '([0-9]{{8}}|[XYZ][0-9]{{7}})[ -]?[A-Z]')").fetchall():
        walk(json.loads(v), None, c)
    res[name] = {f"{k}|{t}": n for (k, t), n in c.most_common()}
(ROOT / f"audit/out/{VER}/PRV-02.json").write_text(json.dumps(res, ensure_ascii=False, indent=1)); print(json.dumps(res, ensure_ascii=False, indent=1))
