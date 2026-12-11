"""Pruebas funcionales con datos reales (criterios 3–9)."""


def test_health_uses_read_only_app_role(client):
    h = client.get("/api/v1/health").json()
    assert h["db_role"] == "lopublico_app" and h["read_only"] is True and h["external_publication_enabled"] is False


def test_filters_combine_and_narrow(client):
    base = client.get("/api/v1/processes", params={"q": "limpieza"}).json()["total"]
    f1 = client.get("/api/v1/processes", params={"q": "limpieza", "province": "41"}).json()
    f2 = client.get("/api/v1/processes", params={"q": "limpieza", "province": "41", "is_minor": "true", "year": 2024}).json()
    assert base > f1["total"] > f2["total"] > 0
    for it in f2["items"]:
        assert it["province_code"] == "41" and it["is_minor"] and it["reference_date"].startswith("2024")


def test_real_pagination_and_sort(client):
    p1 = client.get("/api/v1/processes", params={"contract_type": "Obras", "page": 1, "page_size": 20}).json()
    p2 = client.get("/api/v1/processes", params={"contract_type": "Obras", "page": 2, "page_size": 20}).json()
    assert p1["total"] == p2["total"] and not {i["id"] for i in p1["items"]} & {i["id"] for i in p2["items"]}
    dates = [i["reference_date"] for i in p1["items"] + p2["items"] if i["reference_date"]]
    assert dates == sorted(dates, reverse=True)
    asc = client.get("/api/v1/processes", params={"contract_type": "Obras", "sort": "fecha_asc", "page_size": 20}).json()["items"]
    d = [i["reference_date"] for i in asc if i["reference_date"]]
    assert d == sorted(d)


def test_detail_matches_search_and_traceability(client):
    it = client.get("/api/v1/processes", params={"source": "junta_licitaciones", "page_size": 1}).json()["items"][0]
    d = client.get(f"/api/v1/processes/{it['id']}").json()
    assert d["process"]["id"] == it["id"] and d["process"]["title"] == it["title"]
    pv = d["provenance"]
    assert pv["license"] == "CC BY 4.0" and len(pv["file_sha256"]) == 64 and pv["file_name"] and pv["acquired_at"]
    assert "/" not in pv["file_name"]


def test_body_and_supplier_consistency(client):
    b = client.get("/api/v1/bodies", params={"page_size": 1}).json()["items"][0]
    n = client.get("/api/v1/processes", params={"body_id": b["id"], "page_size": 1}).json()["total"]
    assert n == b["n_processes"]
    s = client.get("/api/v1/suppliers", params={"q": "sl", "page_size": 1}).json()["items"][0]
    n2 = client.get("/api/v1/processes", params={"supplier_id": s["id"], "page_size": 1}).json()["total"]
    assert n2 == s["n_processes"]


def test_overview_definitions_and_consistency(client):
    o = client.get("/api/v1/stats/overview").json()
    ind = {i["key"]: i for i in o["indicators"]}
    for i in o["indicators"]:
        assert i["definition"] and i["denominator"] and i["period"] and i["source"] and i["updated_at"] and i["limitations"]
    assert ind["processes"]["value"] >= ind["minor_contracts"]["value"]
    assert ind["results"]["value"] >= ind["awarded_results"]["value"]
    ts = client.get("/api/v1/stats/timeseries").json()["rows"]
    assert sum(r["n_processes"] for r in ts) <= ind["processes"]["value"]   # la serie excluye fechas implausibles


def test_fuzzy_search(client):
    r = client.get("/api/v1/processes", params={"q": "limpiesa colegio"}).json()
    assert r["match_mode"] == "aproximada" and r["total"] > 0


def test_territory_counts_add_up(client):
    t = client.get("/api/v1/territory/provinces", params={"year_from": 2020, "year_to": 2023, "region": "AN"}).json()
    assert sum(p["n_processes"] for p in t["provinces"]) + t["without_province"] == t["denominator"]
    g = client.get("/api/v1/territory/geometry", params={"region": "AN"}).json()
    assert len(g["features"]) == 8 and {f["properties"]["ine_province"] for f in g["features"]} == {p["code"] for p in t["provinces"]}
    assert len(client.get("/api/v1/territory/geometry").json()["features"]) == 52


def test_region_filter_consistency(client):
    regs = {r["code"]: r for r in client.get("/api/v1/regions").json()["items"]}
    assert len(regs) == 19
    tot = client.get("/api/v1/processes", params={"page_size": 1}).json()["total"]
    s = 0
    for code, r in regs.items():
        n = client.get("/api/v1/processes", params={"region": code, "page_size": 1}).json()["total"]
        assert n == r["published_processes"]
        s += n
    assert s == tot
    assert client.get("/api/v1/processes", params={"region": "ZZ"}).status_code == 422
    nc = client.get("/api/v1/processes", params={"region": "NC", "page_size": 5}).json()["items"]
    assert nc and all(i["source"] == "nc_registro_contratos" for i in nc)
