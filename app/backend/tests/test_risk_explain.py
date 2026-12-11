"""Fase 6, entrega 1: explicación, desglose y trazabilidad del IRC por expediente.

- Unitarias (sin base): clasificación de 'no evaluable', reconstrucción de la puntuación, madurez de reglas.
- Regresión contra la ejecución congelada lp_risk_run_20261209t032937z: la puntuación reconstruida desde las señales coincide con la
  almacenada, el registro de ejecuciones coincide con lp_risk.run y la ejecución no ha cambiado (recuentos y huellas).
Todas las consultas son de lectura."""
import pytest
import yaml

from lopublico_api import risk, risk_explain as X

FROZEN_RUN = "20261209T032937Z"
FROZEN_SCHEMA = "lp_risk_run_20261209t032937z"


def _m():
    return risk.methodology()


def _sig(ind, status, intensity=None):
    return {"indicator": ind, "status": status, "intensity": intensity}


# ---------- unitarias ----------

@pytest.mark.parametrize("reason,kind", [
    ("No aplica: contrato menor (no exige concurrencia)", "no_aplica"),
    ("No aplica en v0.1: solo se evalúa el umbral del contrato menor", "no_aplica"),
    ("Información insuficiente: adjudicatario sin NIF válido o sin adjudicación", "datos_insuficientes"),
    ("No evaluable: las fuentes disponibles no informan de los importes de las modificaciones (indicador no implementado en esta versión)",
     "no_implementado"),
    ("No evaluable: no hay cantidades, unidades ni objetos normalizados que permitan comparar precios con rigor (indicador no implementado)",
     "no_implementado"),
    ("algo distinto", "otro"), (None, "otro"),
])
def test_classify_not_evaluable(reason, kind):
    assert X.classify_not_evaluable(reason) == kind


def test_breakdown_max_per_family_and_missing_not_zero():
    sig = [_sig("R001", "activada", 0.6), _sig("R008", "activada", 0.2),        # competencia -> 0,6 (R001)
           _sig("R002", "no_activada"), _sig("R003", "no_evaluable"), _sig("R010", "no_evaluable"),  # concentración -> 0
           _sig("R004", "no_evaluable"), _sig("R009", "no_aplica"),            # importe_umbral -> ninguna regla aplicable (no cuenta como 0)
           _sig("R006", "no_activada"), _sig("R005", "no_evaluable"), _sig("R007", "no_evaluable")]
    b = X.score_breakdown(sig, _m(), {"calculable": True, "irc": 20.0})
    f = {x["family"]: x for x in b["families"]}
    assert f["competencia"]["score"] == 0.6 and f["competencia"]["determined_by"] == "R001"
    assert f["concentracion"]["score"] == 0.0 and f["concentracion"]["determined_by"] is None
    assert f["importe_umbral"]["evaluable"] is False and f["importe_umbral"]["points"] is None
    assert b["families_evaluable"] == 3 and b["irc_recomputed"] == 20.0 and b["consistent_with_stored"]
    assert f["competencia"]["points"] == 20.0


def test_breakdown_not_calculable_below_min_families():
    sig = [_sig("R004", "activada", 0.5)] + [_sig(i, "no_evaluable") for i in
                                               ("R001", "R002", "R003", "R005", "R006", "R007", "R008", "R009", "R010")]
    b = X.score_breakdown(sig, _m(), {"calculable": False, "irc": None})
    assert b["families_evaluable"] == 1 and not b["calculable"] and b["irc_recomputed"] is None and b["consistent_with_stored"]


def test_breakdown_detects_inconsistency():
    sig = [_sig("R001", "activada", 1.0), _sig("R002", "no_activada")]
    assert not X.score_breakdown(sig, _m(), {"calculable": True, "irc": 10.0})["consistent_with_stored"]


def test_rounding_half_up_like_postgres_numeric():
    sig = [_sig("R001", "activada", 0.25), _sig("R002", "no_activada"), _sig("R006", "activada", 0.0)]
    # 100 × 0,25 / 3 = 8,333… -> 8,3
    assert X.score_breakdown(sig, _m(), {"calculable": True, "irc": 8.3})["irc_recomputed"] == 8.3


def test_maturity_covers_every_indicator_and_nothing_is_stable_without_authorization():
    mt = X.maturity()
    assert set(mt["indicators"]) == set(_m()["indicators"])
    for k, v in mt["indicators"].items():
        assert v["level"] in X.LEVEL_LABELS, k
        assert v["validation_note"], k
        # coherencia con la metodología: lo no implementado allí es no_implementado aquí
        assert (v["level"] == "no_implementado") == (_m()["indicators"][k]["status"] == "no_implementado"), k
    # a 2026-12-10 ninguna regla está autorizada como estable (cambiarlo exige autorización expresa)
    assert not [k for k, v in mt["indicators"].items() if v["level"] == "estable"]
    assert mt["composite"]["level"] == "experimental"


def test_R011_explanation_marks_it_diagnostic_only():
    e = X.indicator_explanation("R011", _m())
    assert e["candidate_only"] is True
    assert e["included_in_composite"] is False


def test_explanation_fields_and_neutral_language():
    for k in _m()["indicators"]:
        e = X.indicator_explanation(k, _m())
        for f in ("what_it_measures", "why_it_matters", "activation_threshold", "limitations", "what_it_does_not_mean", "level_label"):
            assert e[f], (k, f)
        low = str(e).lower()
        for w in ("corrupto", "corrupta", "fraudulent", "culpable", "delito"):
            assert w not in low, (k, w)


# ---------- regresión contra la ejecución congelada (solo lectura) ----------

def test_frozen_run_registry_matches_database(admin):
    reg = X.maturity()["runs"][FROZEN_RUN]
    row = admin.execute("SELECT schema_name, methodology_version, methodology_sha256, code_sha256, input_release, mode "
                        "FROM lp_risk.run WHERE run_id = %s", (FROZEN_RUN,)).fetchone()
    assert row == (reg["schema"], reg["methodology_version"], reg["methodology_sha256"], reg["code_sha256"], reg["input_release"], "real")


def test_frozen_run_unchanged(admin):
    """La ejecución experimental de referencia no se ha recalculado ni modificado."""
    n_score = admin.execute(f"SELECT count(*) FROM {FROZEN_SCHEMA}.score").fetchone()[0]
    n_signal = admin.execute(f"SELECT count(*) FROM {FROZEN_SCHEMA}.signal").fetchone()[0]
    assert (n_score, n_signal) == (9_479_853, 94_798_530)
    fin = admin.execute("SELECT finished_at FROM lp_risk.run WHERE run_id = %s", (FROZEN_RUN,)).fetchone()[0]
    assert fin.isoformat().startswith("2026-12-09T")


def test_current_methodology_is_a_new_unvalidated_version():
    reg = X.maturity()["runs"][FROZEN_RUN]
    current = yaml.safe_load(X.METHODOLOGY_FILE.read_text())
    assert current["methodology_version"] == "irc-0.4.1-experimental"
    assert current["methodology_version"] != reg["methodology_version"]
    # The frozen 0.3.0 run remains immutable; current code must not masquerade as its implementation.
    assert X._sha(X.METHODOLOGY_FILE) != reg["methodology_sha256"]
    assert X.code_sha256() != reg["code_sha256"]


def _preview_on():
    return risk.feature_status() in ("AUTORIZADO", "VISTA_PREVIA_INTERNA")


def _sample_ids(admin, where: str, n: int) -> list[str]:
    return [r[0] for r in admin.execute(
        f"SELECT process_id FROM lp_public_v2.mv_risk_score WHERE {where} ORDER BY md5(process_id) LIMIT {n}").fetchall()]


@pytest.mark.parametrize("label,where", [
    ("con IRC alto", "calculable AND irc >= 50"),
    ("con IRC intermedio", "calculable AND irc > 0 AND irc < 50"),
    ("con IRC cero", "calculable AND irc = 0"),
    ("no calculable", "NOT calculable"),
])
def test_breakdown_reproduces_stored_score(client, admin, label, where):
    if not _preview_on():
        pytest.skip("IRC no visible con el estado de publicación actual")
    ids = _sample_ids(admin, where, 25)
    assert ids, label
    for pid in ids:
        r = client.get(f"/api/v1/processes/{pid}/risk").json()
        if not r["available"]:
            assert "otra versión metodológica" in r["message"]
            return
        b = r["breakdown"]
        assert b["consistent_with_stored"], (pid, b["irc_recomputed"], b["irc_stored"])
        assert b["calculable"] == r["score"]["calculable"]
        # todos los indicadores de la metodología están presentes y clasificados
        n = len(r["activated"]) + len(r["not_activated"]) + len(r["not_applicable"]) + len(r["not_evaluable"])
        assert n == len(risk.methodology()["indicators"]), pid
        assert all(s.get("not_evaluable_kind") for s in r["not_evaluable"])
        assert sum(len(g["indicators"]) for g in r["not_evaluable_groups"]) == len(r["not_evaluable"])
        # R005 y R007 siempre como no implementados
        kinds = {s["indicator"]: s["not_evaluable_kind"] for s in r["not_evaluable"]}
        assert kinds.get("R005") == "no_implementado" and kinds.get("R007") == "no_implementado"


def test_process_risk_traceability(client, admin):
    if not _preview_on():
        pytest.skip("IRC no visible con el estado de publicación actual")
    pid = _sample_ids(admin, "calculable AND irc > 0", 1)[0]
    response = client.get(f"/api/v1/processes/{pid}/risk").json()
    # Until a 0.4.0 execution exists, the API must not serve frozen 0.3.0 scores
    # as if they had been calculated with the current methodology.
    if not response["available"]:
        assert "otra versión metodológica" in response["message"]
        return
    t = response["traceability"]
    assert t["run_id"] != FROZEN_RUN and t["methodology_version"] == "irc-0.4.1-experimental"
    assert t["integrity_ok"] and all(t["checks"].values()) and t["frozen"]
    assert t["composite_level"] == "experimental"


def test_signal_explanations_in_response(client, admin):
    if not _preview_on():
        pytest.skip("IRC no visible con el estado de publicación actual")
    pid = _sample_ids(admin, "calculable AND signals_activated > 0", 1)[0]
    r = client.get(f"/api/v1/processes/{pid}/risk").json()
    if not r["available"]:
        assert "otra versión metodológica" in r["message"]
        return
    for s in r["activated"] + r["not_activated"] + r["not_applicable"] + r["not_evaluable"]:
        assert s["explanation"]["what_it_measures"] and s["explanation"]["level"] in X.LEVEL_LABELS
        assert s["rule_files"] and all(len(f["sha256"]) == 64 for f in s["rule_files"])
    assert r["activated"] and all(s["intensity"] is not None for s in r["activated"])


def test_public_methodology_exposes_maturity(client):
    m = client.get("/api/v1/risk/methodology").json()
    assert m["composite_level"] == "experimental"
    assert {i["id"]: i["level"] for i in m["indicators"]}["R005"] == "no_implementado"
