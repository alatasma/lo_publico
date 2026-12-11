"""Pruebas del motor de publicación y de la separación interna/pública (criterios 11–13 y sección 9 del encargo)."""
import json
import re
import subprocess

import pytest

from lopublico_api import policy

DNI = re.compile(r"(?<![A-Za-z0-9])(\d{8}|[XYZxyz]\d{7})[\s\-]?([A-Za-z])(?![A-Za-z0-9])")
FORBIDDEN_KEYS = {"prov_raw_path", "raw_path", "local_path", "run_id", "person_key", "pseudonym", "pseudonyms", "nif_pseudonyms",
                  "winner_id_pseudonyms", "entry_id", "prov_member", "prov_position", "legacy_org_key", "buyer_nif_declared",
                  "buyer_entity_key_declared", "prov_raw_sha256", "nif_kind", "record_json", "fields_json", "raw_line"}
LOCAL = re.compile(r"/Users/|/home/|/private/|/var/folders/|data/raw|\.pseudonym_key|lp_restricted|lp_mirror")


def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield path + "." + k, k, v
            yield from walk(v, path + "." + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f"{path}[{i}]")


def assert_clean(payload):
    for p, k, v in walk(payload):
        assert k not in FORBIDDEN_KEYS, f"clave prohibida {p}"
        if isinstance(v, str):
            for m in DNI.finditer(v):
                assert not policy._valid(m.group(1), m.group(2)), f"DNI/NIE en {p}"
            assert not LOCAL.search(v), f"ruta o esquema interno en {p}"
        if k == "source" and isinstance(v, str) and not p.startswith((".indicators", ".acquisition_history", ".data_layers", ".coverage", ".missing", ".province")):
            assert v in policy.authorized_sources(), f"fuente no autorizada en {p}"


def _sample_ids(client, n_pages=4):
    ids = []
    for q in ["limpieza", "obras", "suministro", "servicio", "mantenimiento", "material"]:
        for page in range(1, n_pages + 1):
            r = client.get("/api/v1/processes", params={"q": q, "page": page, "page_size": 25})
            assert r.status_code == 200
            ids += [i["id"] for i in r.json()["items"]]
    return sorted(set(ids))


ENDPOINTS = ["/api/v1/health", "/api/v1/policy", "/api/v1/stats/overview", "/api/v1/stats/timeseries?split=source",
             "/api/v1/stats/distribution?dim=procedure", "/api/v1/stats/distribution?dim=province", "/api/v1/stats/cpv",
             "/api/v1/stats/top-bodies", "/api/v1/territory/provinces", "/api/v1/methodology", "/api/v1/bodies", "/api/v1/suppliers",
             "/api/v1/processes", "/api/v1/processes?is_minor=true&page_size=100"]


@pytest.mark.parametrize("url", ENDPOINTS)
def test_endpoints_are_clean(client, url):
    r = client.get(url)
    assert r.status_code == 200, url
    if url.endswith("/policy"):
        return   # la política enumera los nombres de campos restringidos a propósito (documentación)
    assert_clean(r.json())


def test_process_details_clean_and_policy_projected(client):
    ids = _sample_ids(client)
    assert len(ids) > 300
    allowed = {e: policy.allowed_fields(e) for e in ("process", "result", "supplier_in_result", "provenance")}
    for pid in ids:
        d = client.get(f"/api/v1/processes/{pid}").json()
        assert_clean(d)
        assert set(d["process"]) <= allowed["process"]
        assert set(d["provenance"]) <= allowed["provenance"]
        for r in d["results"]:
            assert set(r) <= allowed["result"]
            for s in r["suppliers"]:
                assert set(s) <= allowed["supplier_in_result"]
                if s["is_natural_person"]:
                    assert s.get("name") is None and s.get("tax_id") is None and s.get("supplier_id") is None
            if not r["amount_publishable"]:
                assert r.get("awarded_tax_exclusive") is None


def test_natural_person_results_never_named(client, admin):
    pid = admin.execute("SELECT process_id FROM lp_public.mv_result_supplier WHERE is_natural_person LIMIT 50").fetchall()
    for (p,) in pid:
        d = client.get(f"/api/v1/processes/{p}").json()
        nat = [s for r in d["results"] for s in r["suppliers"] if s["is_natural_person"]]
        assert nat and all(s.get("name") is None for s in nat)
        assert_clean(d)


def test_bodies_and_suppliers_details_clean(client):
    for kind in ("bodies", "suppliers"):
        for q in (None, "sevilla", "sl"):
            items = client.get(f"/api/v1/{kind}", params={"q": q, "page_size": 30} if q else {"page_size": 30}).json()["items"]
            for it in items[:30]:
                d = client.get(f"/api/v1/{kind}/{it['id']}")
                assert d.status_code == 200
                assert_clean(d.json())


def test_unauthorized_source_not_served(client, admin):
    (pid,) = admin.execute("SELECT process_id FROM lp_r2026_12_v3.procurement_process WHERE source_id = 'placsp_licitaciones' LIMIT 1").fetchone()
    assert client.get(f"/api/v1/processes/{pid}").status_code == 404
    assert client.get("/api/v1/processes", params={"source": "placsp_licitaciones"}).status_code == 422
    items = client.get("/api/v1/processes", params={"q": pid, "page_size": 100}).json()["items"]
    assert all(i["id"] != pid and not i["source"].startswith("placsp") for i in items)   # puede haber coincidencias aproximadas de título


def test_unauthorized_field_dropped_by_engine():
    row = {"id": "x", "source": "junta_menores", "title": "t", "entry_id": "secreto", "prov_raw_path": "/Users/x", "nuevo_campo": 1}
    assert set(policy.project("process", row)) == {"id", "source", "title"}
    with pytest.raises(PermissionError):
        policy.project("process", {"id": "x", "source": "placsp_licitaciones"})


def test_mask_text_masks_valid_dni_only():
    L = "TRWAGMYFPDXBNJZSQVHLCKE"; d = "12345678" + L[12345678 % 23]
    assert "[DNI/NIE]" in policy.mask_text(f"adjudicado a {d}")
    assert policy.mask_text("expediente 12345678A1") == "expediente 12345678A1"


@pytest.mark.parametrize("url", ["/api/v1/../../data/raw", "/data/raw/junta-andalucia", "/api/v1/raw", "/api/v1/files/x",
                                 "/api/v1/processes/..%2F..%2Fdata%2Fraw", "/.pseudonym_key", "/api/v1/sql?q=select+1"])
def test_no_raw_or_arbitrary_access(client, url):
    r = client.get(url)
    assert r.status_code in (404, 405, 422)
    assert "pseudonym" not in r.text and "BEGIN" not in r.text


def test_only_get_methods(client):
    assert client.post("/api/v1/processes", json={}).status_code == 405
    assert client.delete("/api/v1/processes/x").status_code == 405


def test_db_role_is_read_only_and_isolated():
    psql = ["/opt/homebrew/opt/postgresql@17/bin/psql", "-h", str(policy.config.ROOT / "data/pg/run"), "-U", "lopublico_app",
            "-d", "lopublico_v3", "-AtX", "-c"]
    for sql in ["SELECT count(*) FROM lp_r2026_12_v3.procurement_process", "SELECT count(*) FROM lp_meta.raw_file",
                "SELECT count(*) FROM lp_restricted.natural_person_supplier_v3", "SELECT count(*) FROM lp_mirror_v3.jm",
                "CREATE TABLE lp_public.x (a int)", "SELECT pg_read_file('pg_hba.conf')"]:
        r = subprocess.run(psql + [sql], capture_output=True, text=True)
        assert r.returncode != 0 and ("permission denied" in r.stderr or "read-only" in r.stderr), sql
    r = subprocess.run(psql + ["SELECT current_setting('default_transaction_read_only'), rolsuper FROM pg_roles WHERE rolname = current_user"],
                       capture_output=True, text=True)
    assert r.stdout.strip() == "on|f"


def test_export_respects_policy_and_limit(client):
    r = client.get("/api/v1/processes/export.csv", params={"q": "limpieza"})
    assert r.status_code == 200
    import csv, io
    rows = [x for x in csv.reader(io.StringIO(r.text)) if x and not x[0].startswith("#")]   # títulos con saltos de línea: parser CSV
    header = rows[0]
    assert set(header) <= policy.allowed_fields("process")
    assert len(rows) - 1 <= 1000
    assert not DNI.search(r.text) or all(not policy._valid(m.group(1), m.group(2)) for m in DNI.finditer(r.text))


def test_no_money_totals_in_stats(client):
    for url in ["/api/v1/stats/overview", "/api/v1/stats/timeseries", "/api/v1/stats/distribution?dim=contract_type",
                "/api/v1/territory/provinces", "/api/v1/stats/top-bodies"]:
        keys = {k for _, k, _ in walk(client.get(url).json())}
        assert not any(w in k for k in keys for w in ("amount", "importe", "eur", "sum_", "total_value", "spend")), url


def test_errors_are_clean(client):
    r = client.get("/api/v1/processes", params={"page_size": 1000})
    assert r.status_code == 422
    r = client.get("/api/v1/processes", params={"page": 100000})
    assert r.status_code == 422 and "Paginación" in r.text
