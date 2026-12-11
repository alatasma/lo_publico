"""IRC — ejecución reproducible del módulo de señales de riesgo (independiente del resto del proyecto).

    .venv/bin/python -I risk/run.py real        -> esquema lp_risk_run_<id> sobre la release (todas las fuentes; uso INTERNO)
    .venv/bin/python -I risk/run.py synthetic   -> esquema lp_risk_synth con datos sintéticos (solo pruebas; nunca publicable)
Registra cada ejecución en lp_risk.run: versión de metodología + sha256 del YAML y del código SQL, release de entrada, recuentos,
validaciones (tasas, correlaciones). No modifica RAW ni la release. Nunca sobrescribe una ejecución real (id nuevo por ejecución).
"""
from __future__ import annotations

import hashlib, json, sys, time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pg"))
from common import connect  # noqa: E402

SQL = ROOT / "risk/sql"
METH = ROOT / "config/risk-methodology.yaml"
RELEASE = "lp_rel"   # v0.3: todas las comunidades (vistas vigentes)
ORDER = ["R001", "R002", "R003", "R004", "R006", "R008", "R009", "R010", "R011", "R_not_implemented"]


def params(m: dict) -> dict:
    thr = ", ".join(f"('{t['from']}', {('NULL' if t['to'] is None else repr(t['to']))}, '{t['legal_basis']}', {t['obras']}, {t['servicios']}, {t['suministros']})"
                    for t in m["minor_thresholds"])
    fam = ", ".join(f"('{f}', '{i}')" for f, inds in m["composite"]["families"].items() for i in inds)
    comp = "ARRAY[" + ", ".join(f"'{c}'" for c in m["competitive_procedure_codes"]) + "]::text[]"
    return {"{THR}": thr, "{FAM}": fam, "{COMP}": comp, "{NSP}": m["non_competitive_negotiated_code"],
            "{Y0}": str(m["plausible_years"][0]), "{Y1}": str(m["plausible_years"][1]),
            "{MINFAM}": str(m["composite"]["min_evaluable_families"]), "{R}": RELEASE,
            "{MAXBODY}": str(m["max_body_processes_per_year"]),
            "{PH_MIN}": str(m["placeholder_date"]["min_processes"]), "{PH_MULT}": str(m["placeholder_date"]["daily_mean_multiple"]),
            "{BATCH_DAY}": str(m["batch_dating"]["min_same_day"]), "{BATCH_SHARE}": str(m["batch_dating"]["min_share"]),
            "{MIN_BODIES}": str(m["min_bodies_per_source_r010"])}


def render(name: str, schema: str, p: dict) -> str:
    s = (SQL / name).read_text().replace("{S}", schema)
    for k, v in p.items():
        s = s.replace(k, v)
    return s


def code_sha() -> str:
    h = hashlib.sha256()
    for f in sorted([*SQL.glob("*.sql"), Path(__file__).resolve()]):
        h.update(f.name.encode()); h.update(f.read_bytes())
    return h.hexdigest()


def validate(pg, schema: str) -> dict:
    rates = pg.execute(f"""SELECT indicator, status, count(*) FROM {schema}.signal GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
    ind = sorted({r[0] for r in rates})
    # R011 is a candidate diagnostic outside the composite; it must not block
    # the IRC's cross-family correlation gate before its validation is complete.
    impl = [i for i in ind if i not in ("R005", "R007", "R011")]
    # v0.3: una sola pasada (pivote por proceso) en vez de un auto-join de la tabla de señales por cada par de indicadores
    col = {a: f"x_{a.lower()}" for a in impl}
    pg.execute(f"""CREATE TEMP TABLE _piv ON COMMIT DROP AS SELECT process_id, {", ".join(
        f"max(CASE WHEN indicator='{a}' AND status IN ('activada','no_activada') THEN (status='activada')::int END) {col[a]}" for a in impl)}
        FROM {schema}.signal WHERE indicator IN ({", ".join(f"'{a}'" for a in impl)}) GROUP BY 1""")
    pairs = [(a, b) for i, a in enumerate(impl) for b in impl[i + 1:]]
    aggs = []
    for a, b in pairs:
        x, y = col[a], col[b]
        both = f"{x} IS NOT NULL AND {y} IS NOT NULL"
        aggs += [f"count(*) FILTER (WHERE {both})", f"coalesce(sum({x}) FILTER (WHERE {both}), 0)",
                 f"coalesce(sum({y}) FILTER (WHERE {both}), 0)", f"coalesce(sum({x} * {y}) FILTER (WHERE {both}), 0)"]
    vals = pg.execute(f"SELECT {', '.join(aggs)} FROM _piv").fetchone() if pairs else []
    corr = []
    for k, (a, b) in enumerate(pairs):
        n, na, nb, nab = [int(v or 0) for v in vals[4 * k: 4 * k + 4]]
        phi = None
        if n and 0 < na < n and 0 < nb < n:
            phi = (n * nab - na * nb) / ((na * (n - na) * nb * (n - nb)) ** 0.5)
        corr.append({"a": a, "b": b, "n_both_evaluable": n, "phi": None if phi is None else round(phi, 3)})
    sc = pg.execute(f"""SELECT count(*), count(*) FILTER (WHERE calculable), percentile_cont(ARRAY[0.5,0.9,0.99]) WITHIN GROUP (ORDER BY irc)
                        FROM {schema}.score""").fetchone()
    return {"status_counts": [[r[0], r[1], r[2]] for r in rates], "correlations": corr,
            "score": {"processes": sc[0], "calculable": sc[1], "irc_p50_p90_p99": [float(x) for x in (sc[2] or [])]}}


def main(mode: str) -> None:
    raw = METH.read_bytes(); m = yaml.safe_load(raw); p = params(m)
    with connect() as pg:
        pg.execute("CREATE SCHEMA IF NOT EXISTS lp_risk"); pg.execute("REVOKE ALL ON SCHEMA lp_risk FROM PUBLIC")
        pg.execute("""CREATE TABLE IF NOT EXISTS lp_risk.run (run_id text PRIMARY KEY, mode text NOT NULL CHECK (mode IN ('real','synthetic')),
                      schema_name text NOT NULL, methodology_version text NOT NULL, methodology_sha256 char(64) NOT NULL, code_sha256 char(64) NOT NULL,
                      input_release text, started_at timestamptz NOT NULL, finished_at timestamptz, validation jsonb, publishable boolean NOT NULL DEFAULT false)""")
        run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        if mode == "real":
            schema = "lp_risk_run_" + run_id.lower()
        else:
            schema = "lp_risk_synth"
            pg.execute("DROP SCHEMA IF EXISTS lp_risk_synth CASCADE")   # solo el esquema sintético de pruebas se recrea
        pg.execute(f"CREATE SCHEMA {schema}"); pg.execute(f"REVOKE ALL ON SCHEMA {schema} FROM PUBLIC")
        t0 = time.time()
        pg.execute("INSERT INTO lp_risk.run (run_id, mode, schema_name, methodology_version, methodology_sha256, code_sha256, input_release, started_at) "
                   "VALUES (%s,%s,%s,%s,%s,%s,%s, now())",
                   (run_id + ("-synth" if mode != "real" else ""), mode, schema, m["methodology_version"], hashlib.sha256(raw).hexdigest(),
                    code_sha(), RELEASE if mode == "real" else "sintetico"))
        if mode == "real":
            pg.execute(render("10_inputs_from_release.sql", schema, p))
        else:
            sys.path.insert(0, str(ROOT / "risk/tests"))
            from synthetic import load_synthetic
            load_synthetic(pg, schema)
        pg.execute(render("20_prepare.sql", schema, p))
        for name in ORDER:
            t = time.time(); pg.execute(render(name + ".sql", schema, p)); print(f"{name}: {time.time() - t:.0f}s", flush=True)
        pg.execute(render("90_score.sql", schema, p))
        v = validate(pg, schema)
        pg.execute("UPDATE lp_risk.run SET finished_at = now(), validation = %s WHERE schema_name = %s AND mode = %s AND finished_at IS NULL",
                   (json.dumps(v), schema, mode))
        print(json.dumps(v["score"]), f"{time.time() - t0:.0f}s total ->", schema)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "synthetic")
