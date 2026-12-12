"""Migraciones versionadas de la capa pública + sincronización de la política + refresco de vistas.

    .venv/bin/python -I app/db/migrate.py [--refresh]
- Aplica app/db/migrations/NNNN_*.sql que no estén en lp_public.schema_migration (registra sha256; si un fichero aplicado
  cambia, se detiene: las migraciones aplicadas son inmutables).
- Sincroniza config/publication-policy.yaml -> lp_public.policy_source / policy_field / policy_version.
- --refresh: REFRESH MATERIALIZED VIEW en orden de dependencias.
Se ejecuta con el usuario administrador local (peer). La aplicación usa el rol de solo lectura lopublico_app.
"""
import hashlib, json, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pg"))
from common import connect  # noqa: E402

MIG = ROOT / "app/db/migrations"
POLICY = ROOT / "config/publication-policy.yaml"
ORDER_V2 = ["mv_process", "mv_result", "mv_result_supplier", "mv_supplier", "mv_supplier_name", "mv_body", "mv_event", "mv_provenance",
            "mv_cube", "mv_process_extra", "mv_process_amount", "mv_risk_signal", "mv_risk_score", "mv_risk_run", "mv_risk_summary", "mv_risk_activation", "mv_region_summary", "mv_region_summary2",
            "mv_risk_r011_v2_run", "mv_risk_r011_v2", "mv_risk_r011_v2_supplier"]
ORDER = ["mv_process", "mv_result", "mv_result_supplier", "mv_supplier", "mv_supplier_name", "mv_body", "mv_event", "mv_provenance", "mv_cube", "mv_process_extra", "mv_risk_signal", "mv_risk_score", "mv_risk_run", "mv_process_amount"]

with connect() as pg:
    pg.execute("CREATE SCHEMA IF NOT EXISTS lp_public")
    pg.execute("CREATE TABLE IF NOT EXISTS lp_public.schema_migration (version text PRIMARY KEY, sha256 char(64) NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())")
    done = dict(pg.execute("SELECT version, sha256 FROM lp_public.schema_migration").fetchall())
    for f in sorted(MIG.glob("*.sql")):
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        if f.stem in done:
            if done[f.stem].strip() != h:
                raise SystemExit(f"la migración aplicada {f.name} ha cambiado: crea una nueva en lugar de editarla")
            continue
        pg.execute(f.read_text())
        pg.execute("INSERT INTO lp_public.schema_migration (version, sha256) VALUES (%s, %s)", (f.stem, h))
        print("aplicada", f.name)
    raw = POLICY.read_bytes(); pol = yaml.safe_load(raw)
    pg.execute("DELETE FROM lp_public.policy_source"); pg.execute("DELETE FROM lp_public.policy_field")
    if pg.execute("SELECT to_regclass('lp_public.policy_feature')").fetchone()[0]:
        pg.execute("DELETE FROM lp_public.policy_feature")
        for fid, f in (pol.get("features") or {}).items():
            pg.execute("INSERT INTO lp_public.policy_feature VALUES (%s,%s,%s)", (fid, f["status"], f.get("reason")))
    for sid, s in pol["sources"].items():
        pg.execute("INSERT INTO lp_public.policy_source VALUES (%s,%s,%s,%s,%s,%s)",
                   (sid, s["status"], s.get("license"), s.get("attribution"), s.get("landing"), s.get("reason")))
    for ent, states in pol["fields"].items():
        for st, fields in states.items():
            for fld in fields:
                pg.execute("INSERT INTO lp_public.policy_field VALUES (%s,%s,%s)", (ent, fld, st))
    pg.execute("INSERT INTO lp_public.policy_version (version, sha256) VALUES (%s,%s) ON CONFLICT (version) DO UPDATE SET sha256 = EXCLUDED.sha256, synced_at = now()",
               (pol["version"], hashlib.sha256(raw).hexdigest()))
    print("política", pol["version"], "sincronizada")
    if "--refresh" in sys.argv or "--refresh-v2" in sys.argv:
        pg.commit()
        for v in (ORDER if "--refresh" in sys.argv else []):
            pg.execute(f"REFRESH MATERIALIZED VIEW lp_public.{v}"); pg.commit()
            n = pg.execute(f"SELECT count(*) FROM lp_public.{v}").fetchall()[0][0]
            print(f"refrescada {v}: {n}")
        if pg.execute("SELECT to_regnamespace('lp_public_v2')").fetchone()[0]:
            for v in ORDER_V2:
                pg.execute(f"REFRESH MATERIALIZED VIEW lp_public_v2.{v}"); pg.commit()
                print(f"refrescada v2.{v}: {pg.execute(f'SELECT count(*) FROM lp_public_v2.{v}').fetchone()[0]}")
        pg.execute("ANALYZE")
