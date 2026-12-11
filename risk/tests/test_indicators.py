"""Pruebas del IRC con el conjunto sintético (casos normales, anómalos, incompletos y límite) + propiedades del índice."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pg")); sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import connect  # noqa: E402
import synthetic  # noqa: E402

S = "lp_risk_synth"


@pytest.fixture(scope="module")
def db():
    subprocess.run([str(ROOT / ".venv/bin/python"), "-I", str(ROOT / "risk/run.py"), "synthetic"], check=True, capture_output=True)
    synthetic.build()
    with connect() as c:
        yield c


def status(db, pid, ind):
    r = db.execute(f"SELECT status, intensity, reason, evidence FROM {S}.signal WHERE process_id=%s AND indicator=%s", (pid, ind)).fetchone()
    assert r, (pid, ind)
    return r


@pytest.mark.parametrize("key", sorted(synthetic.build()[2]))
def test_expected_status(db, key):
    pid, ind = key
    st, inten, reason, _ = status(db, pid, ind)
    assert st == synthetic.EXPECTED[key], f"{pid} {ind}: {st} ({reason})"
    if st == "activada":
        assert inten is not None and 0 <= inten <= 1
    if st == "no_activada":
        assert inten is None
    assert reason  # toda decisión tiene explicación


def test_every_process_has_every_indicator(db):
    n_proc = db.execute(f"SELECT count(*) FROM {S}.proc").fetchone()[0]
    rows = db.execute(f"SELECT indicator, count(*) FROM {S}.signal GROUP BY 1").fetchall()
    assert len(rows) == 10 and all(n == n_proc for _, n in rows)


def test_not_implemented_never_evaluable(db):
    assert db.execute(f"SELECT count(*) FROM {S}.signal WHERE indicator IN ('R005','R007') AND status <> 'no_evaluable'").fetchone()[0] == 0


def test_threshold_depends_on_date(db):
    # 39.000 € en obras: bajo TRLCSP (umbral 50.000) el 08/03/2018 no está en la banda; con LCSP (40.000) el 09/03/2018 sí
    assert status(db, "SYN:R004:h", "R004")[3]["umbral"] == 50000
    assert status(db, "SYN:R004:i", "R004")[3]["umbral"] == 40000


def test_missing_data_is_not_zero(db):
    r = db.execute(f"SELECT calculable, irc FROM {S}.score WHERE process_id='SYN:IDX:empty'").fetchone()
    assert r == (False, None)


def test_score_decomposes_and_bounds(db):
    for pid, irc, fam, fe in db.execute(f"SELECT process_id, irc, families, families_evaluable FROM {S}.score WHERE calculable").fetchall():
        vals = [v for v in fam.values() if v is not None]
        assert len(vals) == fe and 0 <= irc <= 100
        assert abs(float(irc) - round(100 * sum(float(v) for v in vals) / fe, 1)) < 0.11, pid


def test_family_max_avoids_double_counting(db):
    # concentración = max(R002, R003, R010), no la suma
    rows = db.execute(f"""SELECT s.process_id, (s.families->>'concentracion')::float, max(g.intensity)
                          FROM {S}.score s JOIN {S}.signal g USING (process_id)
                          WHERE g.indicator IN ('R002','R003','R010') AND g.status='activada' GROUP BY 1, 2""").fetchall()
    assert rows and all(abs(f - m) < 1e-4 for _, f, m in rows)


def test_quality_and_coverage_are_separate_dimensions(db):
    cols = {r[0] for r in db.execute(f"SELECT column_name FROM information_schema.columns WHERE table_schema='{S}' AND table_name='score'").fetchall()}
    assert {"irc", "coverage", "data_quality"} <= cols


def test_neutral_language(db):
    banned = ["corrup", "fraud", "ilegal", "delito", "culpable", "sospechos"]
    for (reason,) in db.execute(f"SELECT DISTINCT reason FROM {S}.signal").fetchall():
        low = reason.lower().replace("no implica fraccionamiento ilegal", "")
        assert not any(b in low for b in banned), reason


def test_synthetic_never_in_real_runs(db):
    for (schema,) in db.execute("SELECT schema_name FROM lp_risk.run WHERE mode='real'").fetchall():
        assert db.execute(f"SELECT count(*) FROM {schema}.signal WHERE process_id LIKE 'SYN:%%'").fetchone()[0] == 0


def test_coarse_body_reason(db):
    r = status(db, "SYN:COARSE:0", "R003")[2]
    assert "agrupa" in r and "10000" in r
