"""Pruebas de la fase de estabilización (docs/stabilization/): fechas no verificables, atribución de CSV por fuente,
licencias mostrables y textos multirregión. Solo lectura: rol lopublico_app vía la API en proceso."""
import csv
import io
from datetime import date, timedelta

import pytest

from lopublico_api import policy, services as S

P5384 = "junta_menores:2aa692fb414c6b52"      # adjudicación con fecha 5384-01-04 en la fuente


def _ok(d):
    return d is not None and "2000-01-01" <= d[:10] <= (date.today() + timedelta(days=366)).isoformat()


def _csv(client, qs):
    r = client.get("/api/v1/processes/export.csv?" + qs)
    assert r.status_code == 200, r.text
    text = r.text
    data = [l for l in text.splitlines() if l and not l.startswith("#")]
    rows = list(csv.DictReader(io.StringIO("\n".join(data))))
    foot = [l[2:] for l in text.splitlines() if l.startswith("# ")]
    return rows, foot


# ------------------------------------------------------------------ fechas
@pytest.mark.parametrize("sort", ["fecha_desc", "fecha_asc"])
def test_first_page_has_no_unverifiable_dates(client, sort):
    items = client.get(f"/api/v1/processes?page_size=50&sort={sort}").json()["items"]
    assert items and all(_ok(i["reference_date"]) for i in items), [i["reference_date"] for i in items if not _ok(i["reference_date"])]


@pytest.mark.parametrize("small", [20_000, 0], ids=["una_consulta", "dos_fases"])
def test_unverifiable_dates_are_kept_and_go_last(client, monkeypatch, small):
    """Fuente con fechas 1936, 1946 y 2042: siguen apareciendo (no se ocultan), después de todas las verificables y antes de las
    vacías, sin duplicados ni huecos entre páginas. Se prueban las dos estrategias de paginación."""
    monkeypatch.setattr(S, "SMALL_RESULT_SET", small)
    ids: list[str] = []
    got = []
    for page in range(1, 100):
        it = client.get(f"/api/v1/processes?source=mc_registro_contratos&page_size=100&page={page}").json()["items"]
        got += [i["reference_date"] for i in it]
        ids += [i["id"] for i in it]
        if len(it) < 100:
            break
    total = client.get("/api/v1/processes?source=mc_registro_contratos&page_size=1").json()["total"]
    assert len(got) == total and len(set(ids)) == total
    kinds = [0 if _ok(d) else (2 if d is None else 1) for d in got]
    assert kinds == sorted(kinds), "orden: verificables, no verificables, sin fecha"
    assert sum(k == 1 for k in kinds) >= 1


def test_date_filters_ignore_unverifiable_dates(client):
    assert client.get("/api/v1/processes?year=2042&page_size=1").json()["total"] == 0
    assert client.get("/api/v1/processes?date_to=1999-12-31&page_size=1").json()["total"] == 0
    r = client.get("/api/v1/processes?date_from=2030-01-01&page_size=1").json()
    assert r["total"] == 0


def test_timeline_marks_and_orders_unverifiable_dates(client):
    t = client.get(f"/api/v1/processes/{P5384}").json()["timeline"]
    ev = t["events"]
    bad = [e for e in ev if e["date"] and not e["date_verifiable"]]
    assert bad and bad[0]["date"].startswith("5384")
    assert ev.index(bad[0]) > max(i for i, e in enumerate(ev) if e["date_verifiable"])
    assert any("no es verificable" in n for n in t["not_available"])


def test_body_years_have_no_future_years(client):
    bid = client.get("/api/v1/processes/" + P5384).json()["process"]["contracting_body_id"]
    years = [y["y"] for y in client.get(f"/api/v1/bodies/{bid}").json()["by_year"]]
    assert years and max(years) <= date.today().year + 1 and min(years) >= S.YEAR_MIN


def test_series_stay_in_window(client):
    rows = client.get("/api/v1/stats/timeseries").json()["rows"]
    assert all(S.YEAR_MIN <= r["year"] <= S.YEAR_MAX for r in rows)


# ------------------------------------------------------------------ licencias y atribución
def test_license_display_only_standard_identifiers():
    assert policy.license_display("junta_menores") == "CC BY 4.0"
    for src in ("ct_pscp_publicacions", "ib_contratos_caib", "vc_roc_contratos", "mc_registro_contratos"):
        assert policy.license_display(src) is None
        assert policy.license_text(src) == policy.PUBLISHER_TERMS


def test_policy_endpoint_does_not_leak_internal_license_notes(client):
    for s in client.get("/api/v1/policy").json()["sources"]:
        lic = s["license"] or ""
        assert "PENDIENTE" not in lic and "->" not in lic and "recargar" not in lic, s["id"]


def test_csv_andalucia_attribution(client):
    rows, foot = _csv(client, "region=AN&q=limpieza")
    assert rows and {r["source"] for r in rows} <= {"junta_menores", "junta_licitaciones"}
    joined = "\n".join(foot)
    assert "Junta de Andalucía — Portal de Datos Abiertos" in joined and "Licencia: CC BY 4.0" in joined
    assert all(r["license"] == "CC BY 4.0" for r in rows)


def test_csv_other_region_is_not_attributed_to_junta(client):
    rows, foot = _csv(client, "region=CT&q=neteja")
    assert rows and all(r["source"].startswith("ct_") for r in rows)
    joined = "\n".join(foot)
    assert "Junta de Andalucía" not in joined
    assert "Generalitat de Catalunya" in joined
    assert "Licencia: " + policy.PUBLISHER_TERMS in joined          # licencia no estándar: no se presenta como licencia
    assert "Socrata" not in joined and all("Socrata" not in r["license"] for r in rows)


def test_csv_lists_exactly_the_sources_present(client):
    rows, foot = _csv(client, "q=limpieza")
    present = {r["source"] for r in rows}
    listed = {l.split("[", 1)[1].split("]", 1)[0] for l in foot if l.startswith("- ")}
    assert present == listed and len(present) > 1
    for l in foot:
        if l.startswith("- "):
            src = l.split("[", 1)[1].split("]", 1)[0]
            n = int(l.split("] (", 1)[1].split(" filas", 1)[0])
            assert n == sum(r["source"] == src for r in rows)
    assert any(l.startswith("Fechas:") for l in foot) and any(l.startswith("Filtros: q=limpieza") for l in foot)


def test_csv_blocked_when_a_source_has_no_attribution(client, monkeypatch):
    real = policy.load()
    fake = {**real, "sources": {**real["sources"], "junta_menores": {**real["sources"]["junta_menores"], "attribution": ""}}}
    monkeypatch.setattr(policy, "load", lambda: fake)
    assert client.get("/api/v1/processes/export.csv?region=AN&q=limpieza").status_code == 403
    assert client.get("/api/v1/processes/export.csv?region=CT&q=neteja").status_code == 200   # sin esa fuente: se exporta


# ------------------------------------------------------------------ textos multirregión
def test_texts_are_not_andalucia_only(client):
    ov = client.get("/api/v1/stats/overview?region=CT").json()
    minor = next(i for i in ov["indicators"] if i["key"] == "minor_contracts")
    assert "Junta de Andalucía" not in minor["limitations"] + minor["definition"]
    assert "Junta" not in client.get("/api/v1/processes?region=CT&page_size=1").json()["coverage_note"]
    assert "Andalucía" not in client.get("/api/v1/territory/provinces?region=CT").json()["limitations"]
    assert "Junta" not in client.get("/api/v1/stats/cpv").json()["denominator_label"]


def test_body_source_labels(client):
    it = client.get("/api/v1/bodies?region=CT&page_size=3").json()["items"]
    assert it and all(b["source_labels"] and not b["source_labels"][0].startswith("ct_") for b in it)


def test_methodology_is_multiregion(client):
    m = client.get("/api/v1/methodology").json()
    assert m["data_layers"]["published"]["processes"] > 3_000_000
    assert not any("Junta de Andalucía (CC BY 4.0)" in l for l in m["limitations"])
    assert all(s["license"] is None or policy._STD_LICENSE.match(s["license"]) for s in m["sources"])
    assert m["source_labels"]["ct_pscp_publicacions"].startswith("Cataluña")
