"""Apunta lp_risk.current_* a una ejecución real del IRC (por defecto la última terminada) y refresca la capa pública.
    .venv/bin/python -I risk/publish.py [run_id]
NO cambia el estado de publicación: eso solo lo decide config/publication-policy.yaml (features.irc). Con PENDIENTE las vistas públicas
quedan vacías aunque exista una ejecución."""
import sys
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pg"))
from common import connect  # noqa: E402

methodology = yaml.safe_load((ROOT / "config/risk-methodology.yaml").read_text())
with connect() as pg:
    q = "SELECT run_id, schema_name, methodology_version FROM lp_risk.run WHERE mode='real' AND finished_at IS NOT NULL"
    row = pg.execute(q + (" AND run_id=%s" if len(sys.argv) > 1 else "") + " ORDER BY finished_at DESC LIMIT 1",
                     (sys.argv[1],) if len(sys.argv) > 1 else None).fetchone()
    if not row:
        raise SystemExit("no hay ejecución real terminada")
    run_id, schema, run_methodology = row
    if run_methodology != methodology["methodology_version"]:
        raise SystemExit(
            f"la última ejecución es {run_methodology}, pero la metodología vigente es "
            f"{methodology['methodology_version']}; ejecutar de nuevo antes de publicar"
        )
    pg.execute(f"CREATE OR REPLACE VIEW lp_risk.current_signal AS SELECT process_id, indicator, status, intensity, reason, evidence, comparison FROM {schema}.signal")
    pg.execute(f"""CREATE OR REPLACE VIEW lp_risk.current_score AS SELECT process_id, calculable, irc::numeric, families, families_evaluable::int,
                   signals_activated::bigint, signals_not_activated::bigint, signals_not_evaluable::bigint, coverage::numeric, data_quality::numeric
                   FROM {schema}.score""")
    pg.execute(f"CREATE OR REPLACE VIEW lp_risk.current_run AS SELECT run_id, methodology_version, finished_at FROM lp_risk.run WHERE run_id = '{run_id}'")
    pg.commit()
    for sch in ("lp_public", "lp_public_v2"):   # v1 (Andalucía) y v2 (todas las comunidades publicadas)
        for v in ("mv_risk_signal", "mv_risk_score", "mv_risk_run"):
            pg.execute(f"REFRESH MATERIALIZED VIEW {sch}.{v}"); pg.commit()
            print(f"{sch}.{v}", pg.execute(f"SELECT count(*) FROM {sch}.{v}").fetchone()[0], flush=True)
    st = pg.execute("SELECT status FROM lp_public.policy_feature WHERE feature='irc'").fetchone()
    print("ejecución vigente:", run_id, "| estado de publicación irc:", st[0] if st else "sin definir")
