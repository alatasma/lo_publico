from __future__ import annotations

import hashlib
import json
from pathlib import Path

import duckdb
import pytest

from connector_es_andalucia import acquire, normalize, stage
from connector_es_andalucia.catalog import DATASETS, select_periods
from connector_es_andalucia.codice import iter_zip
from connector_es_andalucia.identifiers import classify_nif


# ----------------------------------------------------------------- identifiers
@pytest.mark.parametrize("value,kind", [
    ("B41632266", "cif_valid"), ("A14579296", "cif_valid"), ("S2826002D", "cif_valid"),
    ("P4100000A", "cif_valid"), ("B41632267", "cif_bad_check"), ("es-b41632266", "cif_valid"),
    ("12345678Z", "dni_valid"), ("12345678A", "dni_bad_check"), ("X1234567L", "nie_valid"),
    ("FR12345678901", "foreign_or_other"), ("", "empty"), (None, "empty"),
    ("***1234**", "masked_by_source"), ("A28925899;", "foreign_or_other"),
])
def test_classify_nif(value, kind):
    assert classify_nif(value)[1] == kind


def test_split_nifs():
    from connector_es_andalucia.identifiers import split_nifs
    assert split_nifs("A28925899;") == ["A28925899"]
    assert split_nifs("B32468647;B90156100;") == ["B32468647", "B90156100"]
    assert split_nifs(None) == [] and split_nifs(" ; ") == []


# ----------------------------------------------------------------- catalog
def test_discover_and_select_periods():
    ds = DATASETS["placsp_licitaciones"]
    base = "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3"
    html = "".join(f'<a href="{base}_{p}.zip">x</a>' for p in ["2012", "2025", "202501", "202502", "2026", "202601", "202602"])
    html += '<a href="https://other/sindicacion_1044/PlataformasAgregadasSinMenores_2020.zip">no</a>'
    avail = ds.discover_files(html)
    assert list(avail) == ["2012", "2025", "202501", "202502", "2026", "202601", "202602"]
    # closed years -> annual file; current year -> monthly files; no overlap
    assert select_periods(avail, 2026) == ["2012", "2025", "202601", "202602"]
    # year with only monthly files is still covered
    assert select_periods({"202401": "u", "202402": "u"}, 2026) == ["202401", "202402"]


# ----------------------------------------------------------------- parser
def test_parse_entries_and_tombstones(feed_zip: Path):
    items = list(iter_zip(feed_zip))
    kinds = [k for _, _, k, _, _ in items]
    assert kinds.count("entry") == 5 and kinds.count("deleted") == 1
    recs = {(r["entry_id"], r["updated"]): r for _, _, k, r, _ in items if k == "entry"}
    adj = next(r for (eid, upd), r in recs.items() if eid.endswith("/1") and r["status_code"] == "ADJ")
    assert adj["buyer"]["name"] == "Ayuntamiento de Prueba"
    assert {"scheme": "DIR3", "id": "L01410917"} in adj["buyer"]["ids"]
    assert adj["project"]["budget_tax_exclusive"] == {"raw": "100000.50", "currency": "EUR"}
    assert adj["results"][0]["winners"][0]["ids"][0]["id"] == "B41632266"
    assert adj["results"][0]["contract_issue_date"] == "2025-03-20"
    assert adj["and_hierarchy"] and adj["and_buyer_postal"] and adj["and_execution_nuts"]
    gal = next(r for (eid, _), r in recs.items() if eid.endswith("/2"))
    assert not (gal["and_hierarchy"] or gal["and_buyer_postal"] or gal["and_execution_nuts"])
    # personal contact data is not extracted
    assert "persona@example.org" not in json.dumps(adj)
    # exact original XML is preserved
    xml = next(x for _, _, k, r, x in items if k == "entry" and r is adj)
    assert b"persona@example.org" in xml


# ----------------------------------------------------------------- acquisition validation
def test_validate_zip_counts(feed_zip: Path):
    info = acquire.validate_zip_atom(feed_zip)
    assert info["entries"] == 5 and info["deleted_entries"] == 1 and info["members"] == 2


class _FakeResp:
    def __init__(self, body: bytes, status=200, etag='"abc-1"', lm="Mon, 01 Dec 2026 05:00:28 GMT",
                 ctype="application/zip"):
        self.body, self.status_code = body, status
        self.headers = {"ETag": etag, "Last-Modified": lm, "Content-Type": ctype}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def iter_content(self, n):
        yield self.body


class _FakeSession:
    def __init__(self, resp):
        self.resp, self.calls = resp, []

    def get(self, url, headers=None, **kw):
        self.calls.append(headers or {})
        return self.resp


def _patch_data(monkeypatch, tmp_path: Path):
    data = tmp_path / "data"
    monkeypatch.setattr(acquire, "DATA", data)
    monkeypatch.setattr(acquire, "RAW", data / "raw")
    monkeypatch.setattr(acquire, "METADATA", data / "metadata")
    monkeypatch.setattr(acquire, "DOWNLOADS_LOG", data / "metadata" / "downloads.jsonl")
    monkeypatch.setattr(stage, "DATA", data)
    monkeypatch.setattr(stage, "STAGING", data / "staging")
    return data


def test_download_is_incremental_and_never_overwrites(monkeypatch, tmp_path, feed_zip):
    data = _patch_data(monkeypatch, tmp_path)
    body = feed_zip.read_bytes()
    kw = dict(run_id="r1", source_id="placsp_licitaciones", source_name="x", landing_url="https://l",
              url="https://h/f_2025.zip", raw_dir="placsp", period="2025", license_="lic", pause=0)
    r1 = acquire.download_one(_FakeSession(_FakeResp(body)), history=[], **kw)
    assert r1["status"] == "downloaded" and r1["validation_status"] == "valid" and r1["record_count"] == 5
    assert r1["sha256"] == hashlib.sha256(body).hexdigest()
    # same validator -> skipped, conditional headers sent
    sess = _FakeSession(_FakeResp(b"", status=304))
    r2 = acquire.download_one(sess, history=[r1], **kw)
    assert r2["status"] == "skipped_unchanged" and sess.calls[0]["If-None-Match"] == '"abc-1"'
    # new validator -> a second file next to the first, first untouched
    r3 = acquire.download_one(_FakeSession(_FakeResp(body, etag='"abc-2"')), history=[r1, r2], **kw)
    assert r3["status"] == "downloaded" and r3["local_path"] != r1["local_path"]
    assert (data.parent / r1["local_path"]).read_bytes() == body
    assert "identical to previous" in r3.get("note", "")
    lines = (data / "metadata" / "downloads.jsonl").read_text().splitlines()
    assert [json.loads(x)["status"] for x in lines] == ["downloaded", "skipped_unchanged", "downloaded"]


def test_html_error_page_is_a_failure(monkeypatch, tmp_path):
    _patch_data(monkeypatch, tmp_path)
    r = acquire.download_one(_FakeSession(_FakeResp(b"<html>error</html>", ctype="text/html")), history=[],
                             run_id="r", source_id="s", source_name="s", landing_url="l", url="https://h/x.zip",
                             raw_dir="placsp", period="2025", license_="l", pause=0)
    assert r["status"] == "failed" and "HTML" in r["errors"][0]


# ----------------------------------------------------------------- staging + normalization
def test_stage_and_normalize(monkeypatch, tmp_path, feed_zip):
    data = _patch_data(monkeypatch, tmp_path)
    kw = dict(run_id="r1", source_id="placsp_licitaciones", source_name="x", landing_url="https://l",
              url="https://h/f_2025.zip", raw_dir="placsp", period="2025", license_="lic", pause=0)
    rec = acquire.download_one(_FakeSession(_FakeResp(feed_zip.read_bytes())), history=[], **kw)
    s = stage.stage_file(rec)
    assert s["entries"] == 5 and s["deleted"] == 1 and s["andalucia"] == 4 and not s.get("count_mismatch")
    assert stage.stage_file(rec)["skipped"] is True  # idempotent
    staged = duckdb.sql(f"select string_agg(record_json, ' ') from '{data}/staging/codice/*/*/*/andalucia-*.parquet'").fetchall()[0][0]
    assert "12345678Z" not in staged and "pseudonym" in staged          # DNI scrubbed at staging

    out = data / "processed" / "andalucia"
    summ = normalize.build(data / "staging", out)
    assert summ["validation_errors"] == 0
    q = lambda sql: duckdb.sql(sql.replace("{o}", str(out))).fetchall()  # noqa: E731
    procs = q("select entry_id, status_code, n_versions, is_deleted, scope_class, prov_raw_sha256 from '{o}/processes/*.parquet' order by entry_id")
    assert [p[0].rsplit("/", 1)[1] for p in procs] == ["1", "3", "4"]          # Galicia excluded
    p1 = procs[0]
    assert p1[1] == "ADJ" and p1[2] == 2 and p1[4] == "andalusian_buyer"   # latest version wins
    assert p1[5] == rec["sha256"]                                           # provenance kept
    assert procs[1][3] is True                                              # tombstoned entry flagged, not dropped
    # every version is kept in lineage
    assert q("select count(*) from '{o}/entry_versions/*.parquet'")[0][0] == 4
    aw = q("select awarded_tax_exclusive, award_date, contract_issue_date from '{o}/awards/*.parquet' order by 1")
    assert (55000.0, ) == aw[0][:1]
    sup = dict(q("select key_basis, nif from '{o}/suppliers/*.parquet'"))
    assert sup["nif"] == "B41632266"
    assert sup["nif_pseudonymised"] is None                                  # DNI never stored in clear
    ids = q("select value from '{o}/entity_identifiers/*.parquet' where natural_person")
    assert all(v[0] is None for v in ids)
    orgs = q("select org_key, key_basis from '{o}/organizations/*.parquet'")
    assert orgs == [("org:dir3:L01410917", "dir3")]


# ----------------------------------------------------------------- privacy v2 (fase 2)
def test_sanitize_text_and_codes():
    from connector_es_andalucia.identifiers import MASK, sanitize_code, sanitize_text, scrub_record
    assert sanitize_text("CONTRATACIÓN DE D. X CON DNI 12345678Z PARA MURAL") == f"CONTRATACIÓN DE D. X CON DNI {MASK} PARA MURAL"
    assert sanitize_text("CONTRATO [12345678-Z - NOMBRE]") == f"CONTRATO [{MASK} - NOMBRE]"
    assert sanitize_text("NIE X1234567L") == f"NIE {MASK}"
    assert sanitize_text("25/22 x1234567l elabor") == f"25/22 {MASK} elabor"                   # lowercase NIE
    assert sanitize_text("B41632266 Y 12345678Z") == f"B41632266 Y {MASK}"                     # multi-id string
    assert sanitize_text("lote 12345678A sin letra válida") == "lote 12345678A sin letra válida"   # check letter invalid
    assert sanitize_text("CIF B41632266") == "CIF B41632266"                                      # legal person kept
    assert sanitize_code("2021/ETSAE0226/12345678Z") == "2021/ETSAE0226/12345678Z"                # embedded: kept
    assert sanitize_code("12345678Z") == MASK                                                     # whole value: masked
    rec = {"folder_id": "12345678Z", "title": "obra 12345678Z", "results": [{"winners": [
        {"name": "Persona 12345678Z", "ids": [{"scheme": "NIF", "id": "12345678Z"}]}]}]}
    out = scrub_record(rec)
    assert "12345678Z" not in str(out)
    assert out["results"][0]["winners"][0]["ids"][0]["pseudonym"]


def test_ted_person_ids_scrubbed():
    from connector_es_andalucia.identifiers import scrub_record
    out = scrub_record({"winner-identifier": ["12345678Z", "B41632266"], "internal-identifier-proc": ["2024/12345678Z"]})
    assert out["winner-identifier"][0].startswith("[PERSONA_FISICA:") and out["winner-identifier"][1] == "B41632266"
    assert out["internal-identifier-proc"] == ["2024/12345678Z"]
