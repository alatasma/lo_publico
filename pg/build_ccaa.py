"""Carga la última normalización autonómica (connector-es-ccaa) en PostgreSQL y construye su release; actualiza las vistas
'vigentes' lp_rel.* que unen la release andaluza y la autonómica (con región y provincia).

    .venv/bin/python -I pg/build_ccaa.py
- Espejo: lp_mirror_ccaa_<stamp> (tablas del modelo común + tablas de compatibilidad vacías: idx, stg, ted_stg; codelists de v3).
- Release: lp_r_ccaa_<stamp> con pg/sql/20_model.sql (scope 'regional_platform' admitido).
- No sobrescribe: cada ejecución crea esquemas nuevos; lp_rel.* se repunta (vistas).
"""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, code_fingerprint, connect, sha256_file  # noqa: E402
from build_ext import copy_parquet  # noqa: E402

BASE = ROOT / "data/derived/ext/ccaa/ccaa-flat-0.2.0/processed"
AN_RELEASE = "lp_r2026_12_v3"
TABLES = ["processes", "awards", "award_suppliers", "contracts", "contract_events", "entry_versions", "organizations", "suppliers",
          "entity_identifiers"]

stamp_dir = sorted(p for p in BASE.iterdir() if p.is_dir() and not p.name.endswith('.part') and (p / '_SUMMARY.json').exists())[-1]
stamp = stamp_dir.name.lower()
M, R = f"lp_mirror_ccaa_{stamp}", f"lp_r_ccaa_{stamp}"
with connect() as pg:
    if pg.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s", (M,)).fetchone():
        raise SystemExit(f"{M} ya existe")
    pg.execute(f"CREATE SCHEMA {M}"); pg.execute(f"REVOKE ALL ON SCHEMA {M} FROM PUBLIC")
    for t in TABLES:
        f = stamp_dir / "tables" / t / "part-0.parquet"
        n = copy_parquet(pg, str(f), f"{M}.{t}") if f.exists() else 0
        print(t, n, flush=True)
    for t in ("lots", "documents"):
        pg.execute(f"CREATE TABLE {M}.{t} (LIKE lp_mirror_v3.{t})")
    pg.execute(f"CREATE TABLE {M}.idx (LIKE lp_mirror_v3.idx)")
    pg.execute(f"CREATE TABLE {M}.stg (LIKE lp_mirror_v3.stg)")
    pg.execute(f"CREATE TABLE {M}.ted_stg (LIKE lp_mirror_v3.ted_stg)")
    pg.execute(f"CREATE TABLE {M}.ted_notices (LIKE lp_mirror_v3.ted_notices)")
    pg.execute(f"CREATE TABLE {M}.codelists AS SELECT * FROM lp_mirror_v3.codelists")
    for t in TABLES:   # estadísticas antes de construir el modelo (sin ellas el planificador elige bucles anidados)
        pg.execute(f"ANALYZE {M}.{t}")
    # catálogo de procedencia (incluye las descargas autonómicas)
    have = pg.execute("SELECT coalesce(max(line_no), 0) FROM lp_meta.download_log_raw").fetchone()[0]
    with pg.cursor() as cur:
        for i, line in enumerate(open(ROOT / "data/metadata/downloads.jsonl"), 1):
            if i > have:
                cur.execute("INSERT INTO lp_meta.download_log_raw VALUES (%s, %s) ON CONFLICT DO NOTHING", (i, line))
    pg.execute(open(ROOT / "pg/sql/10_meta_catalog.sql").read())
    sql = (open(ROOT / "pg/sql/20_model.sql").read().replace("{S}", R).replace("{M}", M).replace("{V}", "ccaa_" + stamp)
           .replace("CHECK (scope_class IN ('andalusian_buyer','junta_platform','execution_only'))",
                    "CHECK (scope_class IN ('andalusian_buyer','junta_platform','execution_only','regional_platform'))"))
    for i, stmt in enumerate(x for x in sql.split(";\n") if x.strip()):   # una a una, con tiempos (diagnóstico de rendimiento)
        t0 = time.time(); pg.execute(stmt)
        if stmt.lstrip().upper().startswith(("CREATE TEMP TABLE", "CREATE TABLE")):
            name = stmt.split("TABLE", 1)[1].split()[0]
            pg.execute(f"ANALYZE {name}")
        dt = time.time() - t0
        if dt > 5:
            print(f"  [{dt:6.0f}s] {' '.join(l for l in stmt.splitlines() if not l.strip().startswith('--'))[:90]}", flush=True)
    fp = code_fingerprint()
    pg.execute("INSERT INTO lp_meta.code_snapshot (code_sha256, files) VALUES (%s,%s) ON CONFLICT DO NOTHING", (fp["sha256"], json.dumps(fp["files"])))
    summ = json.loads((stamp_dir / "_SUMMARY.json").read_text())
    pg.execute("""INSERT INTO lp_meta.release (release_id, schema_name, derived_version, code_sha256, parser_versions, input_manifest_sha256,
                  raw_inventory_sha256, status, notes) VALUES (%s,%s,%s,%s,%s,%s,%s,'candidata',%s)""",
               (f"r-ccaa-{stamp}", R, "ccaa-flat-0.2.0", fp["sha256"], json.dumps({"ccaa": "ccaa-flat-0.2.0"}),
                sha256_file(stamp_dir / "_SUMMARY.json"), sha256_file(ROOT / "data/metadata/downloads.jsonl"),
                "Fuentes autonómicas tabulares: " + ", ".join(summ["sources"])))
    # vistas vigentes: unión Andalucía + autonomías, con región y provincia (INE)
    pg.execute("CREATE SCHEMA IF NOT EXISTS lp_rel"); pg.execute("REVOKE ALL ON SCHEMA lp_rel FROM PUBLIC")
    # NUNCA DROP ... CASCADE: las capas públicas dependen de estas vistas. CREATE OR REPLACE exige mismas columnas; si cambian, se detiene.
    an_prov = ("CASE left(p.execution_nuts,5) WHEN 'ES611' THEN '04' WHEN 'ES612' THEN '11' WHEN 'ES613' THEN '14' WHEN 'ES614' THEN '18' "
               "WHEN 'ES615' THEN '21' WHEN 'ES616' THEN '23' WHEN 'ES617' THEN '29' WHEN 'ES618' THEN '41' END")
    pg.execute(f"""CREATE OR REPLACE VIEW lp_rel.procurement_process AS
        SELECT p.*, 'AN'::text AS region_code, {an_prov}::text AS province_ine, NULL::boolean AS is_minor_flag FROM {AN_RELEASE}.procurement_process p
        UNION ALL
        SELECT p.*, m.region_code::text, m.province_ine::text, m.is_minor_flag FROM {R}.procurement_process p JOIN {M}.processes m USING (process_id)""")
    # proveedores: el mismo NIF puede estar en ambas releases -> una fila por clave (prioridad a la release andaluza)
    pg.execute(f"""CREATE OR REPLACE VIEW lp_rel.supplier AS SELECT DISTINCT ON (supplier_key) supplier_key, key_basis, nif, nif_kind, names,
                   sources, n_awards FROM (SELECT *, 0 AS ord FROM {AN_RELEASE}.supplier UNION ALL SELECT *, 1 FROM {R}.supplier) u
                   ORDER BY supplier_key, ord""")
    for t in ("tender_result", "result_supplier", "contracting_body", "process_event"):
        pg.execute(f"CREATE OR REPLACE VIEW lp_rel.{t} AS SELECT * FROM {AN_RELEASE}.{t} UNION ALL SELECT * FROM {R}.{t}")
    pg.execute(f"CREATE OR REPLACE VIEW lp_rel.codelist AS SELECT * FROM {AN_RELEASE}.codelist")
    pg.execute(f"CREATE OR REPLACE VIEW lp_rel.award_suppliers_raw AS SELECT award_id, position, name_raw FROM lp_mirror_v3.award_suppliers UNION ALL SELECT award_id, position, name_raw FROM {M}.award_suppliers")
    pg.execute("CREATE TABLE IF NOT EXISTS lp_rel.pointer (name text PRIMARY KEY, schema_name text NOT NULL, set_at timestamptz NOT NULL DEFAULT now())")
    pg.execute("INSERT INTO lp_rel.pointer VALUES ('ccaa', %s, now()) ON CONFLICT (name) DO UPDATE SET schema_name = EXCLUDED.schema_name, set_at = now()", (R,))
    print("release", R, "| procesos:", pg.execute(f"SELECT count(*) FROM {R}.procurement_process").fetchone()[0])
