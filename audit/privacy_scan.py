"""PRV-*: búsqueda de DNI/NIE fuera de RAW. Nunca imprime ni guarda valores: solo recuentos y hashes.

Patrón candidato: \\b(\\d{8}[A-Z]|[XYZ]\\d{7}[A-Z])\\b (también con guion/espacio antes de la letra);
se cuentan como DNI/NIE solo los que tienen letra de control válida (mod 23), para evitar falsos positivos.
Ámbito: data/staging, data/processed (todas las columnas texto/listas/JSON), data/metadata (jsonl/json/csv/logs),
docs/, audit/out/, scripts y conectores (incluye fixtures de tests), y el índice de Git.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

import duckdb

import os
ROOT = Path(__file__).resolve().parents[1]
VER = os.environ.get("AUDIT_VERSION", "v3")
BASE = ROOT / "data" if VER == "v1" else ROOT / "data" / "derived" / VER
OUT = ROOT / "audit/out" / VER
OUT.mkdir(parents=True, exist_ok=True)
LET = "TRWAGMYFPDXBNJZSQVHLCKE"
RX = re.compile(r"(?<![A-Z0-9])(\d{8}|[XYZ]\d{7})[\s\-]?([A-Z])(?![A-Z0-9])")
SQL_RX = r"([0-9]{8}|[XYZ][0-9]{7})[ -]?[A-Z]"


def valid(num: str, letter: str) -> bool:
    n = int(("XYZ".index(num[0]).__str__() + num[1:]) if num[0] in "XYZ" else num)
    return LET[n % 23] == letter


def count_text(text: str) -> int:
    return sum(1 for m in RX.finditer(text.upper()) if valid(m.group(1), m.group(2)))


def scan_parquet(con, glob: str) -> list[dict]:
    res = []
    rel = con.sql(f"SELECT * FROM read_parquet('{glob}', union_by_name=true) LIMIT 0")
    for col, typ in zip(rel.columns, rel.types):
        t = str(typ)
        if not ("VARCHAR" in t or "[]" in t):
            continue
        expr = f'"{col}"' if t == "VARCHAR" else f'CAST("{col}" AS VARCHAR)'
        rows = con.sql(f"""SELECT {expr} v FROM read_parquet('{glob}', union_by_name=true)
                           WHERE regexp_matches(upper({expr}), '{SQL_RX}')""").fetchall()
        hits = 0
        hashes = set()
        for (v,) in rows:
            for m in RX.finditer(v.upper()):
                if valid(m.group(1), m.group(2)):
                    hits += 1
                    hashes.add(hashlib.sha256((m.group(1) + m.group(2)).encode()).hexdigest()[:10])
        if rows:
            res.append({"glob": glob.replace(str(ROOT) + "/", ""), "column": col, "rows_with_pattern": len(rows),
                        "valid_dni_nie_occurrences": hits, "distinct_values": len(hashes)})
    return res


def main() -> None:
    con = duckdb.connect()
    findings: list[dict] = []
    layers = {
        "staging/codice index": BASE / "staging/codice/*/*/*/index-*.parquet",
        "staging/codice andalucia": BASE / "staging/codice/*/*/*/andalucia-*.parquet",
        "staging/junta_menores": BASE / "staging/junta_menores/*/*/rows.parquet",
        "staging/ted": BASE / "staging/ted/notices.parquet",
    }
    for t in sorted(p.name for p in (BASE / "processed/andalucia").iterdir() if p.is_dir()):
        layers[f"processed/{t}"] = BASE / f"processed/andalucia/{t}/*.parquet"
    layers["processed/codelists"] = BASE / "processed/codelists.parquet"
    for name, g in layers.items():
        for f in scan_parquet(con, str(g)):
            f["layer"] = name
            findings.append(f)
    files = Counter()
    file_hits = []
    for base in ["data/metadata", "docs", "audit/out", "scripts", "connectors", "README.md"]:
        p = ROOT / base
        paths = [p] if p.is_file() else [x for x in p.rglob("*") if x.is_file()]
        for x in paths:
            if x.suffix in (".parquet", ".pyc", ".pem", ".crt") or ".pseudonym_key" in x.name or x.stat().st_size > 200e6:
                continue
            try:
                n = count_text(x.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                continue
            files[base] += 1
            if n:
                file_hits.append({"file": str(x.relative_to(ROOT)), "valid_dni_nie_occurrences": n})
    tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True).stdout.split()
    res = {"parquet_findings": findings, "text_file_hits": file_hits, "text_files_scanned": dict(files),
           "git_tracked_files": len(tracked)}
    (OUT / "PRV-01.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({"parquet_columns_with_valid_dni": [(f["layer"], f["column"], f["valid_dni_nie_occurrences"], f["distinct_values"])
                                                          for f in findings if f["valid_dni_nie_occurrences"]],
                      "text_files_with_valid_dni": file_hits, "scanned": dict(files)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
