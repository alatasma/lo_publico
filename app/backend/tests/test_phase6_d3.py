"""Fase 6, entrega 3: referencias opacas de proveedor, orden por cobertura y comparación de expedientes. Solo lectura."""
import hashlib
import json
import os
import re
import stat

import pytest

from lopublico_api import config, refs, risk

REF = re.compile(r"^e[0-9a-f]{20}$")
NIF = re.compile(r"\b[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]\b|\b\d{8}[A-Z]\b")


def _j(client, path, **params):
    r = client.get(path, params=params)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


# ---------------------------------------------------------------- referencias opacas (seguridad y regresión)

def test_key_file_is_private():
    refs.to_ref("x")
    mode = stat.S_IMODE(os.stat(refs.KEY_FILE).st_mode)
    assert mode == 0o600, oct(mode)
    assert "data" in refs.KEY_FILE.parts   # fuera del código (data/ está en .gitignore)


def test_ref_is_not_a_plain_hash_of_the_key():
    k = "sup:nif:A28041283"
    r = refs.to_ref(k)
    assert REF.match(r) and r == refs.to_ref(k)                   # estable
    for h in (hashlib.sha256, hashlib.md5, hashlib.sha1):
        assert h(k.encode()).hexdigest()[:20] not in r              # no es un hash sin clave (no se puede revertir por fuerza bruta)


def test_supplier_list_and_detail_use_refs(client):
    items = _j(client, "/api/v1/suppliers", page_size=50)["items"]
    assert items and all(REF.match(i["id"]) for i in items)
    d = _j(client, f"/api/v1/suppliers/{items[0]['id']}")
    assert d["supplier"]["id"] == items[0]["id"]
    assert "sup:" not in json.dumps(d)


def test_legacy_key_accepted_as_input_only(client):
    ref = _j(client, "/api/v1/suppliers", page_size=1)["items"][0]["id"]
    key = refs.resolve(ref)
    assert key and key.startswith("sup:")
    d = _j(client, f"/api/v1/suppliers/{key}")
    assert d["supplier"]["id"] == ref and "sup:" not in json.dumps(d)


def test_unknown_or_malformed_ref_is_404(client):
    assert client.get("/api/v1/suppliers/e" + "0" * 20).status_code == 404
    assert client.get("/api/v1/suppliers/whatever").status_code == 404


def test_supplier_filter_with_ref_equals_legacy(client):
    ref = _j(client, "/api/v1/suppliers", page_size=1, q="")["items"][0]["id"]
    a = _j(client, "/api/v1/processes", supplier_id=ref, page_size=5)
    b = _j(client, "/api/v1/processes", supplier_id=refs.resolve(ref), page_size=5)
    assert a["total"] == b["total"] > 0
    nothing = _j(client, "/api/v1/processes", supplier_id="e" + "f" * 20, page_size=1)
    assert nothing["total"] == 0


@pytest.mark.parametrize("path,params", [
    ("/api/v1/processes", {"is_minor": "true", "page_size": 100}),
    ("/api/v1/processes", {"page_size": 100}),
    ("/api/v1/suppliers", {"page_size": 100}),
])
def test_no_internal_supplier_keys_in_responses(client, path, params):
    txt = json.dumps(_j(client, path, **params))
    assert "sup:" not in txt


def test_no_internal_keys_in_process_and_body_detail(client):
    items = _j(client, "/api/v1/processes", is_minor="true", page_size=20)["items"]
    for it in items[:10]:
        txt = json.dumps(_j(client, f"/api/v1/processes/{it['id']}"))
        assert "sup:" not in txt
    body = next(i["contracting_body_id"] for i in items if i.get("contracting_body_id"))
    d = _j(client, f"/api/v1/bodies/{body}")
    assert "sup:" not in json.dumps(d)
    assert all(REF.match(s["id"]) for s in d["suppliers_by_processes"])


def test_export_has_no_supplier_keys(client):
    r = client.get("/api/v1/processes/export.csv", params={"is_minor": "true"})
    assert r.status_code == 200 and "sup:" not in r.text


# ---------------------------------------------------------------- orden por cobertura

def _preview():
    if risk.feature_status() not in ("AUTORIZADO", "VISTA_PREVIA_INTERNA"):
        pytest.skip("IRC no visible con el estado de publicación actual")


def test_default_sort_is_coverage_first(client):
    _preview()
    d = _j(client, "/api/v1/risk/explore", page_size=100)
    assert d["sort"] == "irc_cobertura"
    ok = [i["coverage_ok"] for i in d["items"]]
    assert ok == sorted(ok, reverse=True) and ok[0]
    grp = [i["irc"] for i in d["items"] if i["coverage_ok"]]
    assert grp == sorted(grp, reverse=True)


def test_coverage_sort_does_not_alter_scores(client):
    _preview()
    a = {i["id"]: i["irc"] for i in _j(client, "/api/v1/risk/explore", min_signals=3, page_size=100)["items"]}
    b = {i["id"]: i["irc"] for i in _j(client, "/api/v1/risk/explore", min_signals=3, sort="irc_desc", page_size=100)["items"]}
    for k in a.keys() & b.keys():
        assert a[k] == b[k]
    assert _j(client, "/api/v1/risk/explore", page_size=1, sort="irc_desc")["items"][0]["irc"] == 100.0


def test_coverage_stats_consistent(client, admin):
    _preview()
    s = _j(client, "/api/v1/risk/explore/stats", region="NC")
    assert sum(b["n"] for b in s["by_families_evaluable"]) == s["processes"]
    n = admin.execute("""SELECT count(*) FROM lp_public_v2.mv_risk_score r JOIN lp_public_v2.mv_process p ON p.id = r.process_id
                         WHERE p.region_code = 'NC' AND r.calculable AND r.families_evaluable >= 3 AND r.data_quality >= 0.5""").fetchone()[0]
    assert s["coverage_ok"] == n
    assert s["by_families_evaluable"][5]["n"] == 0 and s["by_families_evaluable"][6]["n"] == 0   # R005/R007 no implementados


# ---------------------------------------------------------------- comparación

def _ids(client, n, **f):
    return [i["id"] for i in _j(client, "/api/v1/risk/explore", page_size=n, **f)["items"]]


def test_compare_basic_and_consistent_with_process_risk(client):
    _preview()
    ids = _ids(client, 3, min_signals=2) + _ids(client, 1, evaluability="no_calculable")
    d = _j(client, "/api/v1/risk/compare", id=ids)
    assert [it["process"]["id"] for it in d["items"]] == ids and d["same_run"]
    act = []
    for it in d["items"]:
        r = _j(client, f"/api/v1/processes/{it['process']['id']}/risk")
        assert it["risk"]["score"] == r["score"]
        act.append({s["indicator"] for s in r["activated"]})
        assert set(it["availability"]) >= {"budget", "award_amount", "supplier_identified", "natural_person"}
    assert d["shared_activated"] == sorted(set.intersection(*act))
    assert d["any_activated"] == sorted(set.union(*act))


def test_compare_limits_and_dedup(client):
    _preview()
    ids = _ids(client, 7, min_signals=1)
    assert client.get("/api/v1/risk/compare", params={"id": ids[:1]}).status_code == 422
    assert client.get("/api/v1/risk/compare", params={"id": [ids[0], ids[0]]}).status_code == 422
    assert client.get("/api/v1/risk/compare", params={"id": ids[:7]}).status_code == 422
    d = _j(client, "/api/v1/risk/compare", id=ids[:2] + ["no-existe:1"])
    assert len(d["items"]) == 2 and d["missing"] == ["no-existe:1"]


def test_compare_exposes_no_supplier_data(client):
    _preview()
    d = _j(client, "/api/v1/risk/compare", id=_ids(client, 6, indicator="R010"))
    txt = json.dumps(d, ensure_ascii=False)
    assert "sup:" not in txt and not NIF.search(txt) and "tax_id" not in txt


def test_compare_follows_publication_status(client, monkeypatch):
    ids = _ids(client, 2, min_signals=1) if risk.feature_status() in ("AUTORIZADO", "VISTA_PREVIA_INTERNA") else ["a:1", "b:2"]
    monkeypatch.setattr(risk, "feature_status", lambda: "PENDIENTE")
    assert client.get("/api/v1/risk/compare", params={"id": ids}).status_code == 422
    monkeypatch.setattr(risk, "feature_status", lambda: "VISTA_PREVIA_INTERNA")
    monkeypatch.setattr(config, "EXTERNAL_PUBLICATION", True)
    assert client.get("/api/v1/risk/compare", params={"id": ids}).status_code == 403
