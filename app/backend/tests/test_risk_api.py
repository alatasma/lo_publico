"""IRC en la API: por defecto PENDIENTE (no se publican resultados); metodología pública; lenguaje neutral; aviso obligatorio."""
import pytest

from lopublico_api import config, risk


def _pid(client):
    return client.get("/api/v1/processes", params={"page_size": 1}).json()["items"][0]["id"]


def test_methodology_is_public_and_versioned(client):
    m = client.get("/api/v1/risk/methodology").json()
    assert m["methodology_version"].startswith("irc-") and "No determina ilegalidad" in m["disclaimer"]
    ids = {i["id"] for i in m["indicators"]}
    assert ids == {f"R{n:03d}" for n in range(1, 12)}
    for i in m["indicators"]:
        for k in ("name", "definition", "hypothesis", "formula", "variables", "reference_period", "comparison_group",
                  "activation_threshold", "justification", "limitations", "data_requirements", "status"):
            assert i.get(k), (i["id"], k)
    candidate = next(i for i in m["indicators"] if i["id"] == "R011")
    assert candidate["candidate_only"] is True and candidate["family"] == "emergencia"


def test_pending_status_returns_no_results(client):
    if risk.feature_status() != "PENDIENTE":
        pytest.skip("la política no está en PENDIENTE en este entorno")
    r = client.get(f"/api/v1/processes/{_pid(client)}/risk").json()
    assert r["available"] is False and r["publication_status"] == "PENDIENTE"
    assert "score" not in r and "activated" not in r and r["disclaimer"]


def test_unpublished_process_risk_404(client, admin):
    (pid,) = admin.execute("SELECT process_id FROM lp_r2026_12_v3.procurement_process WHERE source_id='placsp_menores' LIMIT 1").fetchone()
    assert client.get(f"/api/v1/processes/{pid}/risk").status_code == 404


def test_preview_refused_when_external_publication(client, monkeypatch):
    monkeypatch.setattr(risk, "feature_status", lambda: "VISTA_PREVIA_INTERNA")
    monkeypatch.setattr(config, "EXTERNAL_PUBLICATION", True)
    assert client.get(f"/api/v1/processes/{_pid(client)}/risk").status_code == 403


def test_public_views_empty_while_pending(admin):
    st = admin.execute("SELECT status FROM lp_public.policy_feature WHERE feature='irc'").fetchone()[0]
    if st == "PENDIENTE":
        for v in ("mv_risk_signal", "mv_risk_score", "mv_risk_run"):
            assert admin.execute(f"SELECT count(*) FROM lp_public.{v}").fetchone()[0] == 0


def test_neutral_language_in_methodology(client):
    txt = str(client.get("/api/v1/risk/methodology").json()).lower()
    for w in ("contrato corrupto", "empresa corrupta", "administración corrupta", "adjudicación fraudulenta"):
        assert w not in txt


def test_risk_distribution_and_filter_follow_publication_status(client):
    st = risk.feature_status()
    d = client.get("/api/v1/stats/risk-distribution").json()
    r = client.get("/api/v1/processes", params={"irc_min": 50, "page_size": 20})
    if st not in ("AUTORIZADO", "VISTA_PREVIA_INTERNA"):
        assert d["available"] is False and "bins" not in d
        assert r.status_code == 422
        return
    assert d["available"] is True and len(d["bins"]) == 10
    assert sum(b["n"] for b in d["bins"]) == d["calculable"] and d["calculable"] + d["not_calculable"] == d["processes"]
    assert r.status_code == 200 and all(i["irc_calculable"] and i["irc"] >= 50 for i in r.json()["items"])
    nc = client.get("/api/v1/processes", params={"irc_calculable": "false", "page_size": 5}).json()
    assert nc["total"] == d["not_calculable"] and all(i["irc"] is None for i in nc["items"])
    rng = client.get("/api/v1/processes", params={"irc_min": 30, "irc_max": 39.9, "page_size": 1}).json()
    assert rng["total"] == d["bins"][3]["n"]
