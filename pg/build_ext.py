"""Fase 3-D/E: extensiones de la release en PostgreSQL local (no modifican la release base).

    .venv/bin/python -I pg/build_ext.py ted  [base_release]   -> esquema lp_ext_ted_hist_<parser>  (desde data/derived/ext/ted_bulk)
    .venv/bin/python -I pg/build_ext.py dir3 [base_release]   -> esquema lp_ext_dir3_<instantánea>  (desde data/derived/ext/dir3)
No sobrescribe: si el esquema existe, se detiene. Cada extensión se registra en lp_meta.extension con sus entradas.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.csv as pacsv

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, VER, code_fingerprint, connect, sha256_file  # noqa: E402
from load_mirror import PGTYPE, pg_array_expr  # noqa: E402


def copy_parquet(pg, glob: str, table: str) -> int:
    duck = duckdb.connect()
    cols = [(c, ty) for c, ty, *_ in duck.sql(f"DESCRIBE SELECT * FROM read_parquet('{glob}', union_by_name=true)").fetchall()]
    pg.execute(f"CREATE TABLE {table} (" + ", ".join(f'"{c}" {PGTYPE[ty]}' for c, ty in cols) + ")")
    sel = ", ".join(pg_array_expr(c) + f' AS "{c}"' if ty.endswith("[]") else f'"{c}"' for c, ty in cols)
    with pg.cursor().copy(f"COPY {table} FROM STDIN (FORMAT csv, NULL '\\N')") as cp:
        for b in duck.sql(f"SELECT {sel} FROM read_parquet('{glob}', union_by_name=true)").to_arrow_reader(100_000):
            buf = io.BytesIO()
            pacsv.write_csv(pa.Table.from_batches([b]), buf, pacsv.WriteOptions(include_header=False, null_string="\\N"))
            cp.write(buf.getvalue())
    return pg.execute(f"SELECT count(*) FROM {table}").fetchall()[0][0]


def main() -> None:
    kind = sys.argv[1]
    base = "lp_" + (sys.argv[2] if len(sys.argv) > 2 else f"r2026-12-{VER}").replace("-", "_")
    ext_root = ROOT / "data/derived/ext"
    if kind == "ted":
        pv = sorted(p.name for p in (ext_root / "ted_bulk").iterdir())[-1]
        schema, glob, sqlf = "lp_ext_ted_hist_" + pv.replace("-", "_").replace(".", "_"), f"{ext_root}/ted_bulk/{pv}/*/notices.parquet", "30_ted_hist.sql"
        inputs = sorted(str(p.relative_to(ROOT)) for p in (ext_root / "ted_bulk" / pv).glob("*/notices.parquet"))
        repl = {"{X}": schema, "{S}": base}
        table = f"{schema}.ted_notice_hist"
    else:
        pv = sorted(p.name for p in (ext_root / "dir3").iterdir())[-1]
        snap = sorted(p.name for p in (ext_root / "dir3" / pv).iterdir())[-1]
        schema, glob, sqlf = "lp_ext_dir3_" + snap.replace("-", "_"), f"{ext_root}/dir3/{pv}/{snap}/units.parquet", "40_dir3.sql"
        inputs = [str((ext_root / "dir3" / pv / snap / "units.parquet").relative_to(ROOT))]
        repl = {"{D}": schema, "{S}": base, "{SNAP}": snap}
        table = f"{schema}.dir3_unit"
    with connect() as pg:
        if pg.execute("SELECT 1 FROM pg_namespace WHERE nspname=%s", (schema,)).fetchall():
            raise SystemExit(f"{schema} ya existe: no se sobrescribe")
        pg.execute("""CREATE TABLE IF NOT EXISTS lp_meta.extension (schema_name text PRIMARY KEY, kind text NOT NULL, base_release_schema text NOT NULL,
                      parser_version text, inputs jsonb NOT NULL, code_sha256 char(64) NOT NULL, created_at timestamptz NOT NULL DEFAULT now())""")
        sql = open(ROOT / "pg/sql" / sqlf).read()
        for k, v in repl.items():
            sql = sql.replace(k, v)
        create_schema, rest = sql.split("REVOKE ALL", 1)
        pg.execute(create_schema)
        n = copy_parquet(pg, glob, table)
        pg.execute("REVOKE ALL" + rest)
        fp = code_fingerprint()
        pg.execute("INSERT INTO lp_meta.code_snapshot (code_sha256, files) VALUES (%s,%s) ON CONFLICT DO NOTHING", (fp["sha256"], json.dumps(fp["files"])))
        pg.execute("INSERT INTO lp_meta.extension VALUES (%s,%s,%s,%s,%s,%s)",
                   (schema, kind, base, pv, json.dumps({i: sha256_file(ROOT / i) for i in inputs}), fp["sha256"]))
        print(schema, "filas cargadas:", n)


if __name__ == "__main__":
    main()
