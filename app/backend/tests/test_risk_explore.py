"""Fase 6, entrega 2: exploración del IRC (/risk/explore y /risk/explore/stats).

- Filtros, ordenación y paginación devuelven lo que dicen.
- El resumen estadístico es coherente con la tabla y se contrasta con las vistas de origen (mv_risk_score / mv_risk_signal), no
  solo con la vista derivada mv_risk_summary.
- Coherencia entre endpoints: el IRC de cada fila es el de la ficha (/processes/{id}/risk).
- Sin datos de proveedores en las respuestas; control de publicación como el resto del IRC.
Solo lectura."""
import json
import re

import pytest

from lopublico_api import config, risk

E = "/api/v1/risk/explore"
NIF = re.compile(r"\b[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]\b|\b\d{8}[A-Z]\b")


@pytest.fixture(autouse=True)
def _preview_only():
    if risk.feature_status() not in ("AUTORIZADO", "VISTA_PREVIA_INTERNA"):
        pytest.skip("IRC no visible con el estado de publicación actual")


def _get(client, path=E, **params):
    r = client.get(path, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_default_sorted_by_irc_desc(client):
    d = _get(client, page_size=50)
    irc = [i["irc"] for i in d["items"]]
    assert d["total"] > 3_000_000 and len(irc) == 50
    assert all(a >= b for a, b in zip(irc, irc[1:]) if a is not None and b is not None)


@pytest.mark.parametrize("sort,key,rev", [("irc_asc", "irc", False), ("senales_desc", "n_activated", True)])
def test_sorts(client, sort, key, rev):
    d = _get(client, sort=sort, evaluability="calculable", page_size=40)
    v = [i[key] for i in d["items"]]
    assert v == sorted(v, reverse=rev)


def test_indicator_filter_requires_all(client):
    d = _get(client, indicator=["R004", "R009"], page_size=50)
    assert d["total"] > 0
    assert all({"R004", "R009"} <= set(i["activated"]) for i in d["items"])


def test_min_signals_and_multiple_signals(client):
    d = _get(client, min_signals=3, page_size=50)
    assert d["total"] > 0 and all(i["n_activated"] >= 3 and len(i["activated"]) == i["n_activated"] for i in d["items"])


def test_evaluability_filters(client):
    nc = _get(client, evaluability="no_calculable", page_size=20)
    assert all(not i["calculable"] and i["irc"] is None for i in nc["items"])
    c = _get(client, evaluability="calculable", page_size=20)
    assert all(i["calculable"] and i["irc"] is not None for i in c["items"])
    s = _get(client, f"{E}/stats")
    assert nc["total"] == s["not_calculable"] and c["total"] == s["calculable"]


def test_not_evaluable_filter(client):
    d = _get(client, not_evaluable="R010", page_size=30)
    assert d["total"] > 0 and all("R010" in i["not_evaluable_data"] for i in d["items"])


def test_body_filter(client):
    first = _get(client, min_signals=2, page_size=1)["items"][0]
    d = _get(client, body_id=first["contracting_body_id"], page_size=50)
    assert d["total"] >= 1 and all(i["contracting_body_id"] == first["contracting_body_id"] for i in d["items"])


def test_unknown_indicator_rejected(client):
    assert client.get(E, params={"indicator": "R999"}).status_code == 422
    assert client.get(f"{E}/stats", params={"indicator": "X"}).status_code == 422


def test_stats_consistent_with_list(client):
    f = {"indicator": "R009", "min_signals": 2}
    s, d = _get(client, f"{E}/stats", **f), _get(client, page_size=1, **f)
    assert s["processes"] == d["total"]
    assert sum(b["n"] for b in s["bins"]) == s["calculable"]
    assert sum(b["n"] for b in s["by_signal_count"]) == s["processes"]
    assert s["by_signal_count"][0]["n"] == 0 and s["by_signal_count"][1]["n"] == 0   # todos tienen ≥ 2 señales
    ind = {i["id"]: i for i in s["indicators"]}
    assert ind["R009"]["activated"] == s["processes"]                                  # todos tienen R009
    assert ind["R005"]["activated"] == 0 and ind["R007"]["activated"] == 0               # no implementados
    for i in s["indicators"]:
        assert 0 <= i["activated"] <= max(i["evaluated"], 0) or i["id"] in ("R005", "R007")


def test_summary_view_matches_source_views(admin):
    """La vista derivada reproduce la puntuación y las señales de las vistas de origen (muestra por órganos)."""
    assert admin.execute("SELECT count(*) FROM lp_public_v2.mv_risk_summary").fetchone()[0] == \
        admin.execute("SELECT count(*) FROM lp_public_v2.mv_risk_score").fetchone()[0]
    rows = admin.execute("""
        WITH b AS (SELECT contracting_body_id FROM lp_public_v2.mv_risk_summary WHERE n_activated >= 2
                   GROUP BY 1 ORDER BY md5(contracting_body_id) LIMIT 5),
             p AS (SELECT process_id FROM lp_public_v2.mv_risk_summary WHERE contracting_body_id IN (SELECT * FROM b))
        SELECT s.process_id, s.irc IS NOT DISTINCT FROM r.irc AND s.calculable = r.calculable AND s.n_activated = r.signals_activated,
               s.activated = coalesce((SELECT array_agg(indicator ORDER BY indicator) FROM lp_public_v2.mv_risk_signal g
                                       WHERE g.process_id = s.process_id AND g.status = 'activada'), '{}')
        FROM lp_public_v2.mv_risk_summary s JOIN lp_public_v2.mv_risk_score r USING (process_id)
        WHERE s.process_id IN (SELECT * FROM p)""").fetchall()
    assert rows and all(a and b for _, a, b in rows), [r for r in rows if not (r[1] and r[2])][:5]


def test_stats_match_source_views_for_a_region(client, admin):
    reg = "NC"
    s = _get(client, f"{E}/stats", region=reg, indicator="R002")
    n = admin.execute("""SELECT count(*) FROM lp_public_v2.mv_risk_signal g JOIN lp_public_v2.mv_process p ON p.id = g.process_id
                         WHERE p.region_code = %s AND g.indicator = 'R002' AND g.status = 'activada'""", (reg,)).fetchone()[0]
    assert s["processes"] == n


def test_rows_match_process_risk_endpoint(client):
    """Integración entre endpoints: IRC y señales de la fila = los de la ficha del expediente."""
    for it in _get(client, min_signals=2, page_size=5)["items"] + _get(client, evaluability="no_calculable", page_size=3)["items"]:
        r = client.get(f"/api/v1/processes/{it['id']}/risk").json()
        assert r["score"]["irc"] == it["irc"] or (r["score"]["irc"] is not None and abs(float(r["score"]["irc"]) - it["irc"]) < 1e-9)
        assert sorted(s["indicator"] for s in r["activated"]) == it["activated"]
        assert r["breakdown"]["consistent_with_stored"]


def test_no_supplier_data_exposed(client):
    for path, params in ((E, {"min_signals": 2, "page_size": 100}), (f"{E}/stats", {"min_signals": 2}),
                         (E, {"indicator": "R010", "page_size": 100})):
        txt = json.dumps(_get(client, path, **params), ensure_ascii=False)
        assert "sup:" not in txt and not NIF.search(txt)
        assert "supplier" not in txt and "tax_id" not in txt


def test_explore_follows_publication_status(client, monkeypatch):
    monkeypatch.setattr(risk, "feature_status", lambda: "PENDIENTE")
    assert client.get(E).status_code == 422 and client.get(f"{E}/stats").status_code == 422
    monkeypatch.setattr(risk, "feature_status", lambda: "VISTA_PREVIA_INTERNA")
    monkeypatch.setattr(config, "EXTERNAL_PUBLICATION", True)
    assert client.get(E).status_code == 403


def test_deep_pagination_limited(client):
    assert client.get(E, params={"page": 1000, "page_size": 100}).status_code == 422
