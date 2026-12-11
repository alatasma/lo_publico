"""Fase 3-A (2/2): construye la release modelada en PostgreSQL local a partir del espejo lp_mirror_<v>.

    .venv/bin/python -I pg/build_model.py [release_id]     (por defecto r2026-12-v3 -> esquema lp_r2026_12_v3)
- Carga data/metadata/downloads.jsonl y runs/*.json en bruto (jsonb) y deriva lp_meta.source / raw_file / ingestion_run.
- Ejecuta pg/sql/20_model.sql en UNA transacción (si falla, no queda nada a medias).
- Registra la release en lp_meta.release con estado 'candidata', huella del código y manifiestos de entrada.
No sobrescribe: si el esquema de la release ya existe, se detiene.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import MIRROR, ROOT, VER, code_fingerprint, connect, sha256_file  # noqa: E402

release = sys.argv[1] if len(sys.argv) > 1 else f"r2026-12-{VER}"
schema = "lp_" + release.replace("-", "_")
manifest = ROOT / f"data/metadata/manifests/derived_{VER}_20261208.json"

with connect() as pg:
    if pg.execute("SELECT 1 FROM pg_namespace WHERE nspname=%s", (schema,)).fetchall():
        raise SystemExit(f"{schema} ya existe: no se sobrescribe")
    pg.execute(open(ROOT / "pg/sql/00_meta.sql").read())
    pg.execute("CREATE TABLE IF NOT EXISTS lp_meta.download_log_raw (line_no int PRIMARY KEY, doc jsonb NOT NULL)")
    pg.execute("CREATE TABLE IF NOT EXISTS lp_meta.run_raw (file_name text PRIMARY KEY, doc jsonb NOT NULL)")
    with pg.cursor() as cur:
        for i, line in enumerate(open(ROOT / "data/metadata/downloads.jsonl"), 1):
            cur.execute("INSERT INTO lp_meta.download_log_raw VALUES (%s, %s) ON CONFLICT DO NOTHING", (i, line))
        for f in sorted((ROOT / "data/metadata/runs").glob("*.json")):
            cur.execute("INSERT INTO lp_meta.run_raw VALUES (%s, %s) ON CONFLICT DO NOTHING", (f.name, f.read_text()))
    pg.execute(open(ROOT / "pg/sql/10_meta_catalog.sql").read())
    fp = code_fingerprint()
    pg.execute("INSERT INTO lp_meta.code_snapshot (code_sha256, files) VALUES (%s,%s) ON CONFLICT DO NOTHING",
               (fp["sha256"], json.dumps(fp["files"])))
    sql = (open(ROOT / "pg/sql/20_model.sql").read().replace("{S}", schema).replace("{M}", MIRROR).replace("{V}", VER)
           .replace("CHECK (scope_class IN ('andalusian_buyer','junta_platform','execution_only'))",
                    "CHECK (scope_class IN ('andalusian_buyer','junta_platform','execution_only','other_region'))"))
    for t in [r[0] for r in pg.execute("SELECT tablename FROM pg_tables WHERE schemaname = %s", (MIRROR,)).fetchall()]:
        pg.execute(f"ANALYZE {MIRROR}.{t}")   # sin estadísticas el planificador elige bucles anidados
    import time as _t
    for stmt in (x for x in sql.split(";\n") if x.strip()):
        t0 = _t.time(); pg.execute(stmt)
        if stmt.lstrip().upper().startswith(("CREATE TEMP TABLE", "CREATE TABLE")):
            pg.execute(f"ANALYZE {stmt.split('TABLE', 1)[1].split()[0]}")
        if _t.time() - t0 > 5:
            print(f"  [{_t.time() - t0:6.0f}s] {' '.join(l for l in stmt.splitlines() if not l.strip().startswith('--'))[:90]}", flush=True)
    parsers = {"codice": "codice-0.4.1", "junta_menores": "junta-menores-0.4.1"}
    pg.execute("""INSERT INTO lp_meta.release (release_id, schema_name, derived_version, code_sha256, parser_versions,
                  input_manifest_sha256, raw_inventory_sha256, status, notes) VALUES (%s,%s,%s,%s,%s,%s,%s,'candidata',%s)""",
               (release, schema, VER, fp["sha256"], json.dumps(parsers), sha256_file(manifest),
                sha256_file(ROOT / "data/metadata/raw_inventory.csv"),
                "Construida desde lp_mirror; importes NO validados como gasto (acuerdos marco/lotes/duplicidades).")) 
    for t, n in pg.execute("""SELECT relname, n_live_tup FROM pg_stat_user_tables WHERE schemaname = %s ORDER BY 1""", (schema,)).fetchall():
        print(f"{t:28} {n}")
print("release", release, "->", schema)
