"""Fase 6, entrega 3b: análisis por órgano (/risk/bodies/{id}/analysis) y filtro por año del explorador.

Coherencia interna y contraste con las vistas de origen (mv_risk_score, mv_risk_signal) por consulta directa; privacidad;
control de publicación; rendimiento. Solo lectura."""
import json
import re
import time
import urllib.parse

import pytest

from lopublico_api import config, risk, risk_body

NIF = re.compile(r"\b[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]\b|\b\d{8}[A-Z]\b")


@pytest.fixture(autouse=True)
def _preview_only():
    if risk.feature_status() not in ("AUTORIZADO", "VISTA_PREVIA_INTERNA"):
        pytest.skip("IRC no visible con el estado de publicación actual")


def _q(bid):
    return urllib.parse.quote(bid, safe="")


def _get(client, path, **params):
    r = client.get(path, params=params)
    assert r.status_code == 200, (r.status_code, r.text[:300])
    return r.json()


@pytest.fixture(scope="module")
def bodies(admin):
    """Un órgano mediano con señales y el más grande (para rendimiento)."""
    mid = admin.execute("""SELECT contracting_body_id FROM lp_public_v2.mv_risk_summary GROUP BY 1
                           HAVING count(*) BETWEEN 2000 AND 6000 AND sum(n_activated) > 300 ORDER BY md5(contracting_body_id) LIMIT 1""").fetchone()[0]
    big = admin.execute("""SELECT contracting_body_id FROM lp_public_v2.mv_risk_summary GROUP BY 1 ORDER BY count(*) DESC LIMIT 1""").fetchone()[0]
    return {"mid": mid, "big": big}


def test_analysis_internal_consistency(client, bodies):
    d = _get(client, f"/api/v1/risk/bodies/{_q(bodies['mid'])}/analysis")
    n = d["processes"]
    assert n > 0 and d["calculable"] + d["not_calculable"] == n
    assert d["with_signal"] + d["without_signal"] == n and d["with_multiple_signals"] <= d["with_signal"] <= d["signals"]
    assert sum(b["n"] for b in d["bins"]) == d["calculable"]
    assert sum(b["n"] for b in d["by_families_evaluable"]) == n
    assert sum(y["processes"] for y in d["by_year"]) == n and sum(y["signals"] for y in d["by_year"]) == d["signals"]
    assert sum(i["activated"] for i in d["indicators"]) == d["signals"]
    for i in d["indicators"]:
        assert i["activated"] + i["not_activated"] == i["evaluated"]
        assert sum(y_i["activated"] for y in d["by_year"] for y_i in y["indicators"] if y_i["id"] == i["id"]) == i["activated"]
    assert sum(t["processes"] for t in d["by_type"]) == n
    assert sum(sum(t["activations"].values()) for t in d["by_type"]) == d["signals"]
    # la suma de las contribuciones reproduce la suma de los IRC (salvo el redondeo a 0,1 de cada IRC)
    assert abs(sum(c["points"] for c in d["contributions"]) - d["irc_points_total"]) <= 0.05 * d["calculable"] + 1
    assert abs(sum(c["share_of_points"] or 0 for c in d["contributions"]) - 1) < 0.02 or d["irc_points_total"] == 0


def test_analysis_matches_source_views(client, admin, bodies):
    bid = bodies["mid"]
    d = _get(client, f"/api/v1/risk/bodies/{_q(bid)}/analysis")
    row = admin.execute("""SELECT count(*), count(*) FILTER (WHERE r.calculable), round(avg(r.irc) FILTER (WHERE r.calculable), 1),
                                  coalesce(sum(r.irc) FILTER (WHERE r.calculable), 0), sum(r.signals_activated),
                                  sum(r.signals_activated + r.signals_not_activated)
                           FROM lp_public_v2.mv_risk_score r JOIN lp_public_v2.mv_process p ON p.id = r.process_id
                           WHERE p.contracting_body_id = %s""", (bid,)).fetchone()
    n, c, mean, irc_sum, sig, evaluated = row
    assert (d["processes"], d["calculable"], d["signals"]) == (n, c, sig)
    assert d["irc_mean"] == float(mean) and abs(d["irc_points_total"] - float(irc_sum)) < 0.1
    assert d["evaluable_indicator_share"] == round(int(evaluated) / (n * 10), 4)
    by_ind = dict(admin.execute("""SELECT g.indicator, count(*) FROM lp_public_v2.mv_risk_signal g
                                   JOIN lp_public_v2.mv_process p ON p.id = g.process_id
                                   WHERE p.contracting_body_id = %s AND g.status = 'activada' GROUP BY 1""", (bid,)).fetchall())
    assert {i["id"]: i["activated"] for i in d["indicators"] if i["activated"]} == by_ind


def test_explore_body_and_year_filters(client, bodies):
    bid = bodies["mid"]
    d = _get(client, f"/api/v1/risk/bodies/{_q(bid)}/analysis")
    year = next(y for y in d["by_year"] if y["year"] and y["processes"] > 0)
    lst = _get(client, "/api/v1/risk/explore", body_id=bid, year=year["year"], page_size=100)
    assert lst["total"] == year["processes"]
    assert all(i["reference_date"].startswith(str(year["year"])) for i in lst["items"])
    assert _get(client, "/api/v1/risk/explore", body_id=bid, page_size=1)["total"] == d["processes"]
    ind = next(i for i in d["indicators"] if i["activated"])
    assert _get(client, "/api/v1/risk/explore", body_id=bid, indicator=ind["id"], page_size=1)["total"] == ind["activated"]


def test_analysis_language_and_privacy(client, bodies):
    d = _get(client, f"/api/v1/risk/bodies/{_q(bodies['mid'])}/analysis")
    assert "No son una clasificación de órganos" in d["notes"]["no_ranking"] and "no riesgo" in d["notes"]["volume"]
    txt = json.dumps(d, ensure_ascii=False)
    low = txt.lower().replace('"no_ranking"', "")
    for w in ("ranking", "corrupt", "fraudulent", "culpable"):
        assert w not in low
    assert "sup:" not in txt and not NIF.search(txt) and "tax_id" not in txt


def test_unknown_body_404(client):
    assert client.get("/api/v1/risk/bodies/no-existe/analysis").status_code == 404


def test_analysis_follows_publication_status(client, monkeypatch, bodies):
    monkeypatch.setattr(risk, "feature_status", lambda: "PENDIENTE")
    assert client.get(f"/api/v1/risk/bodies/{_q(bodies['mid'])}/analysis").status_code == 422
    monkeypatch.setattr(risk, "feature_status", lambda: "VISTA_PREVIA_INTERNA")
    monkeypatch.setattr(config, "EXTERNAL_PUBLICATION", True)
    assert client.get(f"/api/v1/risk/bodies/{_q(bodies['mid'])}/analysis").status_code == 403


# ---------------------------------------------------------------- rendimiento

def test_performance_mid_body_and_cache(client, bodies):
    risk_body._cache.clear()
    t = time.time(); _get(client, f"/api/v1/risk/bodies/{_q(bodies['mid'])}/analysis"); cold = time.time() - t
    t = time.time(); _get(client, f"/api/v1/risk/bodies/{_q(bodies['mid'])}/analysis"); warm = time.time() - t
    assert cold < 3.0, cold
    assert warm < 0.2, warm


def test_performance_largest_body(client, bodies):
    """El órgano más grande (≈ 570.000 expedientes): primera consulta acotada; después, caché."""
    risk_body._cache.clear()
    t = time.time(); d = _get(client, f"/api/v1/risk/bodies/{_q(bodies['big'])}/analysis"); cold = time.time() - t
    assert d["processes"] > 100_000 and cold < 15.0, cold
    t = time.time(); _get(client, f"/api/v1/risk/bodies/{_q(bodies['big'])}/analysis"); assert time.time() - t < 0.2
    t = time.time(); _get(client, "/api/v1/risk/explore", body_id=bodies["big"], page_size=25); assert time.time() - t < 2.0
    t = time.time(); _get(client, "/api/v1/risk/explore", body_id=bodies["big"], year=2023, page_size=25); assert time.time() - t < 3.0


def test_performance_explore_stats_cached(client):
    _get(client, "/api/v1/risk/explore/stats")
    t = time.time(); _get(client, "/api/v1/risk/explore/stats"); assert time.time() - t < 0.2
