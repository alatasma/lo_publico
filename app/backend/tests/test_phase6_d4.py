"""Fase 6, entrega 4: exportación de resultados del IRC (expediente PDF; selección, búsqueda y órgano en CSV, XLSX y PDF).

Contenido e integridad (valores = los de la API y la base), privacidad (sin datos de proveedores), límites, registro de
exportaciones, control de publicación y rendimiento. Solo lectura sobre la base; el registro se escribe en data/app-run."""
import csv
import hashlib
import io
import json
import os
import re
import stat
import time
import urllib.parse

import pytest

from lopublico_api import config, exports, risk

SUPPLIER = re.compile(r"sup:(nif|name|pseudo)|tax_id|supplier_id")


@pytest.fixture(autouse=True)
def _preview_only():
    if risk.feature_status() not in ("AUTORIZADO", "VISTA_PREVIA_INTERNA"):
        pytest.skip("IRC no visible con el estado de publicación actual")
    exports._rate.clear()


def _ids(client, n=5, **f):
    return [i["id"] for i in client.get("/api/v1/risk/explore", params={"page_size": n, **f}).json()["items"]]


def _pdf_text(b: bytes) -> str:
    from pypdf import PdfReader
    return " ".join(" ".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(b)).pages).split())


def _xlsx(b: bytes):
    from openpyxl import load_workbook
    return load_workbook(io.BytesIO(b))


def _csv(b: bytes):
    assert b.startswith(b"\xef\xbb\xbf")                       # BOM: Excel en español detecta UTF-8
    txt = b.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(txt), delimiter=";"))
    data = [r for r in rows if r and not r[0].startswith("#")]
    meta = [r[0] for r in rows if r and r[0].startswith("#")]
    return data[0], data[1:], meta, txt


def _log_entry(eid):
    for line in exports.LOG_FILE.read_text(encoding="utf-8").splitlines()[::-1]:
        e = json.loads(line)
        if e["export_id"] == eid:
            return e
    raise AssertionError(f"exportación {eid} no registrada")


# ---------------------------------------------------------------- expediente individual

def test_process_pdf_content_and_traceability(client):
    pid = _ids(client, 1, min_signals=2)[0]
    r = client.get(f"/api/v1/risk/export/process/{urllib.parse.quote(pid, safe='')}.pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    eid = r.headers["x-export-id"]
    assert eid in r.headers["content-disposition"]
    txt = _pdf_text(r.content)
    risk_json = client.get(f"/api/v1/processes/{pid}/risk").json()
    irc = risk_json["score"]["irc"]
    assert f"{irc:.1f}".replace(".", ",") in txt
    for s in ("Informe del expediente", "Identificación del procedimiento", "IRC y composición de la puntuación", "Indicadores con señal",
              "no evaluables", "Limitaciones de interpretación", "Trazabilidad", "VISTA PREVIA INTERNA", eid,
              risk_json["traceability"]["run_id"], risk_json["methodology_version"]):
        assert s in txt, s
    for s in risk_json["activated"]:
        assert s["indicator"] in txt
    assert not SUPPLIER.search(txt)
    e = _log_entry(eid)
    assert e["kind"] == "informe de expediente" and e["process_ids"] == [pid] and e["sha256"] == hashlib.sha256(r.content).hexdigest()


def test_process_pdf_unknown_404(client):
    assert client.get("/api/v1/risk/export/process/no-existe:1.pdf").status_code == 404


# ---------------------------------------------------------------- selección

def test_selection_csv_format_and_values(client, admin):
    ids = _ids(client, 5, min_signals=2)
    r = client.get("/api/v1/risk/export/selection.csv", params={"id": ids})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    head, rows, meta, txt = _csv(r.content)
    assert head[0] == "Identificador del expediente" and "IRC (0-100)" in head and "R009 estado" in head
    assert [row[0] for row in rows] == ids
    k = head.index("IRC (0-100)")
    db = dict(admin.execute("SELECT process_id, irc FROM lp_public_v2.mv_risk_score WHERE process_id = ANY(%s)", (ids,)).fetchall())
    for row in rows:
        assert row[k] == (f"{float(db[row[0]]):.1f}".replace(".", ",") if db[row[0]] is not None else "")
    assert any(r.headers["x-export-id"] in m for m in meta) and any("Atribución" in m or "atribución" in m for m in meta)
    assert not SUPPLIER.search(txt)


def test_selection_xlsx_sheets(client):
    ids = _ids(client, 4, min_signals=2)
    r = client.get("/api/v1/risk/export/selection.xlsx", params={"id": ids, "origin": "comparacion"})
    assert r.status_code == 200
    wb = _xlsx(r.content)
    names = wb.sheetnames
    for s in ("Resumen", "Expedientes", "Indicadores por expediente", "Metodología", "Indicadores (definición)", "Fuentes y atribución", "Exportación"):
        assert s in names, s
    ws = wb["Expedientes"]
    assert ws.auto_filter.ref and ws.freeze_panes == "A2" and ws.max_row == len(ids) + 1
    assert [ws.cell(row=i + 2, column=1).value for i in range(len(ids))] == ids
    assert wb["Indicadores por expediente"].max_row == len(ids) * 10 + 1
    met = {row[0].value: row[1].value for row in wb["Metodología"].iter_rows()}
    assert met["Versión de la metodología"] == risk.methodology()["methodology_version"]
    exp = {row[0].value: row[1].value for row in wb["Exportación"].iter_rows()}
    assert exp["Identificador de exportación"] == r.headers["x-export-id"] and "VISTA PREVIA" in exp["Estado de publicación del IRC"]
    blob = json.dumps([[c.value for c in row] for ws in wb.worksheets for row in ws.iter_rows()], default=str, ensure_ascii=False)
    assert not SUPPLIER.search(blob)
    assert _log_entry(r.headers["x-export-id"])["filters"]["origin"] == "comparacion"


def test_selection_pdf(client):
    ids = _ids(client, 3, min_signals=2)
    r = client.get("/api/v1/risk/export/selection.pdf", params={"id": ids})
    txt = _pdf_text(r.content)
    assert r.status_code == 200 and "Selección de expedientes" in txt and "Metodología y trazabilidad" in txt
    assert not SUPPLIER.search(txt)


def test_selection_limits_and_missing(client):
    assert client.get("/api/v1/risk/export/selection.csv", params={"id": [f"x:{i}" for i in range(exports.MAX_IDS + 1)]}).status_code == 422
    assert client.get("/api/v1/risk/export/selection.csv", params={"id": ["no-existe:1"]}).status_code == 404
    ids = _ids(client, 2, min_signals=1) + ["no-existe:1"]
    r = client.get("/api/v1/risk/export/selection.csv", params={"id": ids})
    head, rows, meta, _ = _csv(r.content)
    assert len(rows) == 2 and any("se han omitido" in m for m in meta)


# ---------------------------------------------------------------- búsqueda

def test_search_export_respects_filters_order_and_cap(client):
    f = {"min_signals": 2, "sort": "irc_cobertura"}
    expected = _ids(client, 25, **f)
    total = client.get("/api/v1/risk/explore", params={**f, "page_size": 1}).json()["total"]
    r = client.get("/api/v1/risk/export/search.csv", params=f)
    head, rows, meta, txt = _csv(r.content)
    assert len(rows) == min(total, config.EXPORT_MAX_ROWS)
    assert [row[0] for row in rows[:25]] == expected
    if total > config.EXPORT_MAX_ROWS:
        assert any("limitada a 1000" in m for m in meta)
        e = _log_entry(r.headers["x-export-id"])
        assert e["truncated"] and e["n_rows"] == config.EXPORT_MAX_ROWS and e["filters"]["min_signals"] == 2
    assert not SUPPLIER.search(txt)


def test_search_export_region_and_indicator(client):
    st = client.get("/api/v1/risk/explore/stats", params={"region": "AN"}).json()
    ind = max((i for i in st["indicators"] if i["activated"]), key=lambda i: i["activated"])["id"]
    r = client.get("/api/v1/risk/export/search.xlsx", params={"region": "AN", "indicator": ind})
    assert r.status_code == 200
    ws = _xlsx(r.content)["Expedientes"]
    head = [c.value for c in ws[1]]
    k = head.index(f"{ind} estado")
    vals = [ws.cell(row=i, column=k + 1).value for i in range(2, ws.max_row + 1)]
    assert vals and all(v == "Señal" for v in vals)


def test_search_pdf_caps_rows(client):
    r = client.get("/api/v1/risk/export/search.pdf", params={"min_signals": 1})
    txt = _pdf_text(r.content)
    assert r.status_code == 200 and f"primeros {exports.MAX_PDF_ROWS}" in txt


# ---------------------------------------------------------------- órgano

@pytest.fixture(scope="module")
def body_id(admin):
    return admin.execute("""SELECT contracting_body_id FROM lp_public_v2.mv_risk_summary GROUP BY 1
                            HAVING count(*) BETWEEN 2000 AND 6000 AND sum(n_activated) > 300 ORDER BY md5(contracting_body_id) LIMIT 1""").fetchone()[0]


def test_body_exports_match_analysis(client, body_id):
    q = urllib.parse.quote(body_id, safe="")
    a = client.get(f"/api/v1/risk/bodies/{q}/analysis").json()
    years = [y["year"] for y in a["by_year"] if y["year"]]
    yf, yt = years[0], years[-1]
    ap = client.get(f"/api/v1/risk/bodies/{q}/analysis", params={"year_from": yf, "year_to": yt}).json()
    r = client.get(f"/api/v1/risk/export/body/{q}.xlsx", params={"year_from": yf, "year_to": yt})
    assert r.status_code == 200
    wb = _xlsx(r.content)
    for s in ("Resumen", "Distribución IRC", "Cobertura", "Evolución anual", "Indicadores", "Indicadores por año", "Por tipo de expediente",
              "Expedientes", "Metodología", "Fuentes y atribución", "Exportación"):
        assert s in wb.sheetnames, s
    res = {row[0].value: row[1].value for row in wb["Resumen"].iter_rows()}
    assert res["Expedientes (volumen; no indica riesgo)"] == ap["processes"] and res["Señales"] == ap["signals"]
    assert res["Expedientes con IRC no calculable"] == ap["not_calculable"] and str(yf) in res["Periodo analizado"]
    assert "No es una clasificación de órganos" in res["Interpretación"]
    ind = {row[0].value: row for row in wb["Indicadores"].iter_rows(min_row=2)}
    for i in ap["indicators"]:
        assert ind[i["id"]][2].value == i["activated"]
    assert wb["Expedientes"].max_row - 1 == min(ap["processes"], config.EXPORT_MAX_ROWS)
    rp = client.get(f"/api/v1/risk/export/body/{q}.pdf", params={"year_from": yf, "year_to": yt})
    txt = _pdf_text(rp.content)
    for s in ("Análisis por órgano", "Periodo analizado", "Distribución del IRC", "Evolución anual", "contribución", "Expedientes que componen",
              "No son una clasificación de órganos"):
        assert s in txt, s
    rc = client.get(f"/api/v1/risk/export/body/{q}.csv", params={"year_from": "", "year_to": ""})
    head, rows, meta, ctxt = _csv(rc.content)
    assert rc.status_code == 200 and len(rows) == min(a["processes"], config.EXPORT_MAX_ROWS)
    for b in (r.content, rp.content):
        assert not SUPPLIER.search(b.decode("latin-1"))
    assert not SUPPLIER.search(ctxt + txt)


def test_body_export_validation(client, body_id):
    q = urllib.parse.quote(body_id, safe="")
    assert client.get(f"/api/v1/risk/export/body/{q}.pdf", params={"year_from": 2025, "year_to": 2020}).status_code == 422
    assert client.get("/api/v1/risk/export/body/no-existe.pdf").status_code == 404


# ---------------------------------------------------------------- seguridad, registro y control

def test_export_log_is_private_and_complete(client):
    ids = _ids(client, 2, min_signals=2)
    r = client.get("/api/v1/risk/export/selection.csv", params={"id": ids})
    assert stat.S_IMODE(os.stat(exports.LOG_FILE).st_mode) == 0o600
    e = _log_entry(r.headers["x-export-id"])
    for k in ("export_id", "at", "kind", "format", "filters", "n_rows", "process_ids", "sha256", "run_id", "methodology_version", "policy_version",
              "publication_status"):
        assert k in e, k
    assert e["sha256"] == hashlib.sha256(r.content).hexdigest() and e["process_ids"] == ids and e["format"] == "csv"


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr(exports, "RATE_MAX", 2)
    ids = _ids(client, 1, min_signals=1)
    codes = [client.get("/api/v1/risk/export/selection.csv", params={"id": ids}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_exports_follow_publication_status(client, monkeypatch):
    ids = _ids(client, 1, min_signals=1)
    monkeypatch.setattr(risk, "feature_status", lambda: "PENDIENTE")
    for u in ("/api/v1/risk/export/selection.csv", "/api/v1/risk/export/search.csv"):
        assert client.get(u, params={"id": ids}).status_code == 422
    assert client.get(f"/api/v1/risk/export/process/{urllib.parse.quote(ids[0], safe='')}.pdf").status_code == 422
    monkeypatch.setattr(risk, "feature_status", lambda: "VISTA_PREVIA_INTERNA")
    monkeypatch.setattr(config, "EXTERNAL_PUBLICATION", True)
    assert client.get("/api/v1/risk/export/selection.csv", params={"id": ids}).status_code == 403


def test_unpublished_process_not_exportable(client, admin):
    (pid,) = admin.execute("SELECT process_id FROM lp_r2026_12_v3.procurement_process WHERE source_id='placsp_menores' LIMIT 1").fetchone()
    assert client.get(f"/api/v1/risk/export/process/{urllib.parse.quote(pid, safe='')}.pdf").status_code == 404
    assert client.get("/api/v1/risk/export/selection.csv", params={"id": [pid]}).status_code == 404


def test_supplier_guard_blocks_leaks():
    with pytest.raises(PermissionError):
        exports.assert_no_supplier_data([{"x": "sup:nif:B12345678"}])
    with pytest.raises(PermissionError):
        exports.assert_no_supplier_data({"tax_id": "B12345678"})
    exports.assert_no_supplier_data([{"title": "Suministro de material"}])


# ---------------------------------------------------------------- rendimiento

def test_performance_large_exports(client, admin):
    for fmt, limit in (("csv", 6.0), ("xlsx", 10.0), ("pdf", 10.0)):
        exports._rate.clear()
        t = time.time()
        r = client.get(f"/api/v1/risk/export/search.{fmt}", params={"min_signals": 1})
        assert r.status_code == 200 and time.time() - t < limit, (fmt, time.time() - t)
    big = admin.execute("SELECT contracting_body_id FROM lp_public_v2.mv_risk_summary GROUP BY 1 ORDER BY count(*) DESC LIMIT 1").fetchone()[0]
    t = time.time()
    r = client.get(f"/api/v1/risk/export/body/{urllib.parse.quote(big, safe='')}.xlsx")
    assert r.status_code == 200 and time.time() - t < 25.0, time.time() - t
