"""Pruebas del IRC con el conjunto sintético (casos normales, anómalos, incompletos y límite) + propiedades del índice."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pg")); sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import connect  # noqa: E402
import synthetic  # noqa: E402
from risk.backtest.evaluate_known_cases import select_matched_controls  # noqa: E402

S = "lp_risk_synth"


@pytest.fixture(scope="module")
def db():
    subprocess.run([sys.executable, "-I", str(ROOT / "risk/run.py"), "synthetic"], check=True, capture_output=True)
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
    if st in {"no_activada", "no_aplica", "no_evaluable"}:
        assert inten is None
    assert reason  # toda decisión tiene explicación


def test_every_process_has_every_indicator(db):
    n_proc = db.execute(f"SELECT count(*) FROM {S}.proc").fetchone()[0]
    rows = db.execute(f"SELECT indicator, count(*) FROM {S}.signal GROUP BY 1").fetchall()
    assert len(rows) == 11 and all(n == n_proc for _, n in rows)


def test_not_implemented_never_evaluable(db):
    assert db.execute(f"SELECT count(*) FROM {S}.signal WHERE indicator IN ('R005','R007') AND status <> 'no_evaluable'").fetchone()[0] == 0



def test_emergency_and_cpv_fields_survive_input_preparation(db):
    row = db.execute(
        f"SELECT urgency_code, cpv_main FROM {S}.proc WHERE process_id='SYN:INPUT:emergency'"
    ).fetchone()
    assert row == ("3", "33100000")


def test_R011_uses_only_prior_supplier_history_and_reports_peer_context(db):
    st, intensity, reason, evidence = status(db, "SYN:R011:new", "R011")
    assert st == "activada" and intensity == 1.0
    assert evidence["proveedores_sin_historial_observado_3a"] == 1
    assert evidence["ventana_anios"] == 3
    assert evidence["urgency_code"] == "3"
    assert "3 años anteriores" in reason
    # El mismo proveedor recibe otro contrato en 2025: no debe borrar la novedad observada en 2024.
    assert status(db, "SYN:R011:future", "R011")[0] == "no_aplica"



def test_R011_is_diagnostic_only_and_does_not_change_composite(db):
    signal = status(db, "SYN:R011:new", "R011")
    assert signal[0] == "activada"
    row = db.execute(
        f"SELECT irc, families, signals_activated FROM {S}.score WHERE process_id='SYN:R011:new'"
    ).fetchone()
    assert "emergencia" not in row[1]
    # The candidate diagnostic is stored for review but is not part of the score's indicator counts.
    composite_count = db.execute(
        f"SELECT count(*) FROM {S}.signal WHERE process_id='SYN:R011:new' AND indicator <> 'R011'"
    ).fetchone()[0]
    assert composite_count == 10


def test_R011_matched_controls_use_only_preregistered_input_fields(db):
    args = (db, S, ["SYN:R011:new"], [("VA03", "SYN:R011:new")], "fixed-control-seed", 20)
    first = select_matched_controls(*args)
    second = select_matched_controls(*args)
    first_ids = [row[1] for row in first]
    second_ids = [row[1] for row in second]
    assert first_ids == second_ids  # selección determinista
    assert "SYN:R011:new" not in first_ids
    assert {"SYN:R011:known", "SYN:R011:buyer", "SYN:R011:incomplete", "SYN:INPUT:emergency"} <= set(first_ids)
    assert "SYN:R011:old" not in first_ids  # ventana histórica incompleta
    assert "SYN:R011:urgent" not in first_ids
    assert "SYN:R011:unknown" not in first_ids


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
    assert {"irc", "coverage", "applicability", "data_quality", "signals_not_applicable"} <= cols



def test_not_applicable_does_not_create_zero_family_evidence(db):
    # En un procedimiento abierto, R008 no debe convertir la familia competencia
    # en una observación negativa cuando R001 tampoco puede evaluarse.
    assert status(db, "SYN:R001:nobids", "R001")[0] == "no_evaluable"
    assert status(db, "SYN:R001:nobids", "R008")[0] == "no_aplica"
    family = db.execute(
        f"SELECT families->>'competencia' FROM {S}.score WHERE process_id='SYN:R001:nobids'"
    ).fetchone()[0]
    assert family is None


def test_applicability_and_coverage_are_distinct(db):
    row = db.execute(
        f"SELECT coverage, applicability, signals_not_applicable FROM {S}.score WHERE process_id='SYN:R004:open'"
    ).fetchone()
    assert row[0] is not None and row[1] is not None
    assert row[2] >= 1
    assert row[1] < 1  # al menos una regla no corresponde al procedimiento
    assert row[0] <= 1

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
