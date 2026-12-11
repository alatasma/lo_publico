from __future__ import annotations

import datetime as dt
import hashlib
import zipfile

import duckdb

from connector_es_andalucia import junta, junta_csv, ted
from connector_es_andalucia.codice import iter_zip

HDR = "|".join(junta_csv.EXPECTED)


def _row(**kw):
    base = {h: "" for h in junta_csv.EXPECTED}
    base.update(kw)
    return "|".join(f"{base[h]}   " for h in junta_csv.EXPECTED)  # padded like the real files


def test_parsers():
    assert junta_csv.parse_date("2017-01-04T00:00:00+0100") == dt.date(2017, 1, 4)
    assert junta_csv.parse_date("29/04/2026") == dt.date(2026, 4, 29)
    assert junta_csv.parse_date("31/02/2026") is None
    assert junta_csv.parse_amount("17847,5") == 17847.5
    assert junta_csv.parse_amount("1.234,56") == 1234.56
    assert junta_csv.parse_amount("11700") == 11700.0
    assert junta_csv.parse_amount("") is None


def test_stage_junta_csv(monkeypatch, tmp_path):
    data = tmp_path / "data"
    monkeypatch.setattr(junta_csv, "DATA", data)
    monkeypatch.setattr(junta_csv, "STAGING", data / "staging")
    body = "\r\n".join([
        HDR,
        _row(ID_EXPEDIENTE="1", ORGANO_CONTRATACION="Canal Sur", TITULO="A", DESCRIPCION="linea1\nlinea2",
             IMPORTE_ADJUDICACION_SIN_IVA="11700", NIF_ADJUDICATARIO="B92214741",
             FECHA_ADJUDICACION="2017-01-04T00:00:00+0100", FECHA_FORMALIZACION="31/01/2018"),
        _row(ID_EXPEDIENTE="2", ORGANO_CONTRATACION="SAS", NIF_ADJUDICATARIO="12345678Z",
             IMPORTE_ADJUDICACION_SIN_IVA="100,5"),
        _row(ID_EXPEDIENTE="4", ORGANO_CONTRATACION="SAS", NIF_ADJUDICATARIO="B32468647;87654321X;***1234**;",
             ADJUDICATARIO_DENOMINACION="EMPRESA SL;Persona Uno;Persona Dos;"),
        "3|roto|sin columnas",
    ]) + "\r\n"
    raw = data / "raw" / "junta-andalucia" / "junta_menores" / "2018" / "x" / "m.csv.zip"
    raw.parent.mkdir(parents=True)
    with zipfile.ZipFile(raw, "w") as zf:
        zf.writestr("Menores 2018.csv", body.encode("latin-1"))
    rec = {"source_id": "junta_menores", "period": "2018", "local_path": str(raw.relative_to(tmp_path)),
           "sha256": hashlib.sha256(raw.read_bytes()).hexdigest()}
    s = junta_csv.stage_file(rec)
    assert s["records"] == 4 and s["malformed"] == 1 and s["embedded_lf"] == 1 and s["header_matches_expected"]
    rows = duckdb.sql(f"select * from '{data}/staging/junta_menores/2018/*/rows.parquet' order by record_number").fetchall()
    cols = [c[0] for c in duckdb.sql(f"describe select * from '{data}/staging/junta_menores/2018/*/rows.parquet'").fetchall()]
    r = [dict(zip(cols, x)) for x in rows]
    assert r[0]["orig_descripcion"] == "linea1\nlinea2" and r[0]["importe_sin_iva"] == 11700.0
    assert r[0]["fecha_formalizacion"] == dt.date(2018, 1, 31) and r[0]["nif_kind"] == "cif_valid"
    assert r[1]["nif_natural_person"] and r[1]["orig_nif_adjudicatario"] == "[PERSONA_FISICA]" and r[1]["nif_normalized"] is None
    assert "12345678Z" not in str(r)  # DNI never reaches staging in clear
    multi = r[2]
    assert multi["n_nif_tokens"] == 3 and multi["nif_list_public"] == ["B32468647"]
    assert multi["nif_kinds"] == ["cif_valid", "dni_bad_check", "masked_by_source"] or multi["nif_kinds"][0] == "cif_valid"
    assert multi["orig_nif_adjudicatario"] == "B32468647;[PERSONA_FISICA];[PERSONA_FISICA]"
    assert multi["adjudicatario_names"] == ["EMPRESA SL", "Persona Uno", "Persona Dos"]
    assert r[3]["malformed"] and r[3]["raw_line"] == "3|roto|sin columnas"


def test_codice_xml_members(tmp_path):
    from tests.conftest import HEADER, entry  # noqa: F401  (reuse the fixture builder)
    p = tmp_path / "j.zip"
    single = entry(9, link="http://www.juntadeandalucia.es/temas/contratacion-publica/perfiles-licitaciones/detalle/1")
    single = single.replace("<entry>", '<entry xmlns="http://www.w3.org/2005/Atom" '
                            'xmlns:cbc-place-ext="urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonBasicComponents-2" '
                            'xmlns:cac-place-ext="urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonAggregateComponents-2" '
                            'xmlns:cbc="urn:dgpe:names:draft:codice:schema:xsd:CommonBasicComponents-2" '
                            'xmlns:cac="urn:dgpe:names:draft:codice:schema:xsd:CommonAggregateComponents-2">', 1)
    with zipfile.ZipFile(p, "w") as zf:
        zf.writestr("2018-xml/0001.xml", '<?xml version="1.0" encoding="UTF-8"?>' + single)
    items = list(iter_zip(p))
    assert len(items) == 1 and items[0][3]["and_source_platform"] is True


def test_junta_url_rewrite():
    u = "https://gdc-pdpopendata-ckan.paas.junta-andalucia.es/datosabiertos/portal/dataset/x/resource/y/download/a.csv"
    assert junta.public_url(u) == "https://www.juntadeandalucia.es/datosabiertos/portal/dataset/x/resource/y/download/a.csv"


def test_ted_helpers():
    assert ted._spa({"spa": ["Diputación de Málaga"], "eng": ["x"]}) == "Diputación de Málaga"
    assert ted._list({"spa": ["a", "b"]}) == ["a", "b"]
    assert ted._list(None) == [] and ted._list("x") == ["x"]
    assert "ES61*" in ted.year_query(2024) and "20241231" in ted.year_query(2024)
