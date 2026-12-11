"""PG-CMP-02: verificación fila a fila del espejo PostgreSQL frente a la versión Parquet (ida y vuelta).

    .venv/bin/python -I pg/verify_mirror.py   ->  audit/out/PG-CMP-02_<v>.json
Para cada tabla: se exporta desde PostgreSQL (arrays como JSON, decodificados de forma independiente del cargador) y se
compara con el Parquet original en DuckDB con EXCEPT ALL en los dos sentidos (multiconjunto exacto de filas, todas las
columnas). Los ficheros intermedios van a data/pg/tmp (permisos 700) y se eliminan al terminar cada tabla.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import MIRROR, ROOT, SOURCES, VER, connect  # noqa: E402

TMP = ROOT / "data/pg/tmp"
TMP.mkdir(mode=0o700, parents=True, exist_ok=True)
DTYPE = {"VARCHAR": "VARCHAR", "DOUBLE": "DOUBLE", "BIGINT": "BIGINT", "DATE": "DATE", "BOOLEAN": "BOOLEAN", "VARCHAR[]": "VARCHAR"}
res = {}
# columnas de texto muy largas: se comparan por md5 calculado en cada motor (mismo UTF-8 -> mismo md5)
HASH_COLS = {"stg": {"record_json"}, "jm": {"raw_line"}, "ted_stg": {"fields_json"}}
duck = duckdb.connect(str(TMP / "verify.duckdb"))
duck.execute(f"SET temp_directory='{TMP}'; SET preserve_insertion_order=false; SET threads=4; SET memory_limit='12GB'")
only = sys.argv[1:]
with connect() as pg:
    for t, glob in SOURCES.items():
        if only and t not in only:
            continue
        t0 = time.time()
        cols = [(c, ty) for c, ty, *_ in duck.sql(f"DESCRIBE SELECT * FROM read_parquet('{glob}', union_by_name=true)").fetchall()]
        hc = HASH_COLS.get(t, set())
        sel = ", ".join(f'md5("{c}")' if c in hc else f'array_to_json("{c}")::text' if ty.endswith("[]") else f'"{c}"' for c, ty in cols)
        f = TMP / f"{t}.csv"
        with open(f, "wb") as fh, pg.cursor().copy(f"COPY (SELECT {sel} FROM {MIRROR}.{t}) TO STDOUT (FORMAT csv, NULL '\\N')") as cp:
            for chunk in cp:
                fh.write(chunk)
        f.chmod(0o600)
        colspec = "{" + ", ".join(f"'{c}': '{DTYPE[ty]}'" for c, ty in cols) + "}"
        back = ", ".join(f"""from_json("{c}", '["VARCHAR"]') AS "{c}" """ if ty.endswith("[]") else f'"{c}"' for c, ty in cols)
        duck.execute(f"""CREATE OR REPLACE TEMP VIEW pgv AS SELECT {back} FROM read_csv('{f}', header=false, nullstr='\\N',
                         columns={colspec}, quote='"', escape='"', max_line_size=200000000, parallel=false)""")
        names = ", ".join(f'"{c}"' for c, _ in cols)
        srcsel = ", ".join(f'md5("{c}") AS "{c}"' if c in hc else f'"{c}"' for c, _ in cols)
        src = f"SELECT {srcsel} FROM read_parquet('{glob}', union_by_name=true)"
        a = duck.sql(f"SELECT count(*) FROM ({src} EXCEPT ALL SELECT {names} FROM pgv)").fetchall()[0][0]
        b = duck.sql(f"SELECT count(*) FROM (SELECT {names} FROM pgv EXCEPT ALL {src})").fetchall()[0][0]
        n = duck.sql("SELECT count(*) FROM pgv").fetchall()[0][0]
        f.unlink()
        res[t] = {"hashed_columns": sorted(hc), "rows_pg": n, "only_parquet": a, "only_pg": b, "identical": a == 0 and b == 0, "seconds": round(time.time() - t0)}
        print(t, res[t], flush=True)
duck.close(); (TMP / "verify.duckdb").unlink(missing_ok=True)
out = ROOT / f"audit/out/PG-CMP-02_{VER}.json"
if only and out.exists():   # ejecución parcial: se fusiona con el resultado previo de las demás tablas
    res = {**json.load(open(out))["tables"], **res}
json.dump({"version": VER, "schema": MIRROR, "tables": res, "all_identical": all(r["identical"] for r in res.values())},
          open(out, "w"), indent=1)
print("all_identical:", all(r["identical"] for r in res.values()))
