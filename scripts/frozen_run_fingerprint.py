"""Huella de contenido de la ejecución congelada del IRC (lp_risk_run_20261209t032937z). Solo lectura.

    .venv/bin/python -I scripts/frozen_run_fingerprint.py                      # calcula y muestra
    .venv/bin/python -I scripts/frozen_run_fingerprint.py --save <fichero>     # guarda como línea base
    .venv/bin/python -I scripts/frozen_run_fingerprint.py --compare <fichero>  # compara con una línea base (código 0 si idéntica)

Por cada tabla: número exacto de filas y suma (independiente del orden) de hashtextextended(fila::text, 0). Cualquier fila añadida,
borrada o modificada cambia la huella. Recorre ~53 GB: varios minutos. Además: metadatos de lp_risk.run y punteros lp_risk.current_*."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pg"))
from common import connect  # noqa: E402

SCHEMA = "lp_risk_run_20261209t032937z"
RUN_ID = "20261209T032937Z"


def compute() -> dict:
    out = {"schema": SCHEMA, "computed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "tables": {}}
    with connect() as pg:
        pg.execute("SET default_transaction_read_only = on")
        pg.execute("SET statement_timeout = 0")
        pg.execute("BEGIN READ ONLY")
        tables = [r[0] for r in pg.execute("SELECT tablename FROM pg_tables WHERE schemaname = %s ORDER BY 1", (SCHEMA,)).fetchall()]
        for t in tables:
            t0 = time.time()
            n, h = pg.execute(f'SELECT count(*), coalesce(sum(hashtextextended(x::text, 0)::numeric), 0)::text FROM {SCHEMA}."{t}" x').fetchone()
            out["tables"][t] = {"rows": n, "content_hash_sum": h}
            print(f"  {t:<18} {n:>12,} filas  ({time.time() - t0:.0f} s)", flush=True)
        r = pg.execute("""SELECT run_id, mode, schema_name, methodology_version, methodology_sha256, code_sha256, input_release,
                                 started_at::text, finished_at::text, validation::text, publishable FROM lp_risk.run WHERE run_id = %s""",
                       (RUN_ID,)).fetchone()
        out["run_row"] = list(r) if r else None
        out["current_views"] = {v: pg.execute("SELECT pg_get_viewdef(%s::regclass)", (f"lp_risk.{v}",)).fetchone()[0].strip()
                                for v in ("current_signal", "current_score", "current_run")}
        pg.execute("ROLLBACK")
    return out


def main() -> int:
    args = sys.argv[1:]
    print(f"Huella de contenido de {SCHEMA} (solo lectura)…", flush=True)
    fp = compute()
    if args[:1] == ["--save"]:
        Path(args[1]).write_text(json.dumps(fp, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Línea base guardada en {args[1]}")
        return 0
    if args[:1] == ["--compare"]:
        base = json.loads(Path(args[1]).read_text(encoding="utf-8"))
        diffs = [t for t in set(base["tables"]) | set(fp["tables"]) if base["tables"].get(t) != fp["tables"].get(t)]
        if base["run_row"] != fp["run_row"]:
            diffs.append("lp_risk.run")
        if base["current_views"] != fp["current_views"]:
            diffs.append("lp_risk.current_*")
        print("IDÉNTICA a la línea base del " + base["computed_at"] if not diffs else f"DIFERENTE: {sorted(diffs)}")
        return 0 if not diffs else 2
    print(json.dumps(fp, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
