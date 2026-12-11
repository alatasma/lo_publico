"""Fase 3-A (1/2): carga 1:1 de la versión derivada (por defecto v3) en PostgreSQL local, esquema lp_mirror_<v>.

    .venv/bin/python -I pg/load_mirror.py            # no sobrescribe: falla si el esquema ya existe
    .venv/bin/python -I pg/load_mirror.py --add T    # añade una tabla que falte (falla si ya existe)
Tipos: VARCHAR→text, DOUBLE→double precision (sin redondeo), BIGINT→bigint, DATE→date, BOOLEAN→boolean, VARCHAR[]→text[].
Cada tabla se copia por COPY en flujo (sin ficheros intermedios). Se registra en lp_meta.load_log: filas leídas y escritas,
sha256 del manifiesto Parquet de entrada y huella del código.
"""
from __future__ import annotations

import io
import json
import sys
import time

import duckdb
import pyarrow as pa
import pyarrow.csv as pacsv

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import MIRROR, ROOT, SOURCES, VER, code_fingerprint, connect, sha256_file  # noqa: E402

PGTYPE = {"VARCHAR": "text", "DOUBLE": "double precision", "BIGINT": "bigint", "INTEGER": "integer", "DATE": "date",
          "BOOLEAN": "boolean", "VARCHAR[]": "text[]", "TIMESTAMP": "timestamp", "TIMESTAMP WITH TIME ZONE": "timestamptz"}


def pg_array_expr(col: str) -> str:
    # literal de array de PostgreSQL con cada elemento entrecomillado y escapado; NULL se conserva
    el = "CASE WHEN v IS NULL THEN 'NULL' ELSE '\"' || replace(replace(v, '\\', '\\\\'), '\"', '\\\"') || '\"' END"
    return f"CASE WHEN \"{col}\" IS NULL THEN NULL ELSE '{{' || array_to_string(list_transform(\"{col}\", lambda v: {el}), ',') || '}}' END"


def main() -> None:
    manifest = ROOT / f"data/metadata/manifests/derived_{VER}_20261208.json"
    duck = duckdb.connect()
    duck.execute("SET preserve_insertion_order=false")
    only = sys.argv[sys.argv.index("--add") + 1:] if "--add" in sys.argv else None
    resume = "--resume" in sys.argv   # continúa una carga interrumpida: salta las tablas que ya existen
    with connect() as pg:
        exists = bool(pg.execute("SELECT 1 FROM pg_namespace WHERE nspname=%s", (MIRROR,)).fetchall())
        if exists and not only and not resume:
            raise SystemExit(f"el esquema {MIRROR} ya existe: no se sobrescribe (borrarlo es una decisión explícita)")
        pg.execute(open(ROOT / "pg/sql/00_meta.sql").read())
        if not exists:
            pg.execute(f"CREATE SCHEMA {MIRROR}")
            pg.execute(f"REVOKE ALL ON SCHEMA {MIRROR} FROM PUBLIC")
        fp = code_fingerprint()
        for t, glob in SOURCES.items():
            if only and t not in only:
                continue
            if resume and pg.execute("SELECT 1 FROM information_schema.tables WHERE table_schema=%s AND table_name=%s", (MIRROR, t)).fetchone():
                continue
            import glob as _g
            if not _g.glob(glob):   # la versión no trae esta tabla (p. ej. TED o Junta en v4): tabla vacía con la estructura de v3
                if pg.execute("SELECT 1 FROM information_schema.tables WHERE table_schema='lp_mirror_v3' AND table_name=%s", (t,)).fetchone():
                    pg.execute(f"CREATE TABLE {MIRROR}.{t} (LIKE lp_mirror_v3.{t})")
                    if t == "codelists":
                        pg.execute(f"INSERT INTO {MIRROR}.codelists SELECT * FROM lp_mirror_v3.codelists")
                    pg.commit(); print(f"{t:20} sin ficheros en {VER}: tabla vacía con estructura de v3", flush=True)
                continue
            t0 = time.time()
            desc = duck.sql(f"DESCRIBE SELECT * FROM read_parquet('{glob}', union_by_name=true)").fetchall()
            cols = [(c, ty) for c, ty, *_ in desc]
            pg.execute(f"CREATE TABLE {MIRROR}.{t} (" + ", ".join(f'"{c}" {PGTYPE[ty]}' for c, ty in cols) + ")")
            sel = ", ".join(pg_array_expr(c) + f' AS "{c}"' if ty.endswith("[]") else f'"{c}"' for c, ty in cols)
            n_in = duck.sql(f"SELECT count(*) FROM read_parquet('{glob}', union_by_name=true)").fetchall()[0][0]
            rdr = duck.sql(f"SELECT {sel} FROM read_parquet('{glob}', union_by_name=true)").to_arrow_reader(200_000)
            n_out = 0
            with pg.cursor().copy(f"COPY {MIRROR}.{t} FROM STDIN (FORMAT csv, NULL '\\N')") as cp:
                for batch in rdr:
                    # dobles con precisión de ida y vuelta: Arrow escribe el repr más corto exacto
                    buf = io.BytesIO()
                    pacsv.write_csv(pa.Table.from_batches([batch]), buf,
                                    pacsv.WriteOptions(include_header=False, null_string="\\N", quoting_style="needed"))
                    cp.write(buf.getvalue()); n_out += batch.num_rows
            n_pg = pg.execute(f"SELECT count(*) FROM {MIRROR}.{t}").fetchall()[0][0]
            pg.execute("INSERT INTO lp_meta.load_log (schema_name, table_name, derived_version, rows_parquet, rows_loaded, input_manifest_sha256,"
                       " code_sha256, seconds) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                       (MIRROR, t, VER, n_in, n_pg, sha256_file(manifest), fp["sha256"], round(time.time() - t0, 1)))
            pg.commit()
            print(f"{t:20} parquet={n_in:>10} pg={n_pg:>10} {'OK' if n_in == n_pg == n_out else 'DIFERENCIA'} {time.time() - t0:.0f}s", flush=True)
        pg.execute("INSERT INTO lp_meta.code_snapshot (code_sha256, files) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                   (fp["sha256"], json.dumps(fp["files"])))


if __name__ == "__main__":
    main()
