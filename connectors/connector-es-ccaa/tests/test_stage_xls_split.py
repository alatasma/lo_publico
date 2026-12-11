"""Lectura .xls (BIFF) por sniffing y split_regex (datos sintéticos, sin red)."""
import pytest
from connector_es_ccaa.stage import convert, read_table


def test_split_regex_groups():
    n = {"col": "x", "split_regex": r"^(.*?)\s*CIF:\s*\S+$", "group": 1}
    t = {"col": "x", "split_regex": r"CIF:\s*(\S+)$"}
    raw = "EMPRESA EJEMPLO, S.L. CIF: B12345674"
    assert convert("supplier_name", raw, n) == "EMPRESA EJEMPLO, S.L."
    assert convert("supplier_tax_id", raw, t) == "B12345674"
    assert convert("supplier_tax_id", "SIN CIF", t) is None


def test_no_split_backward_compatible():
    assert convert("title", " abc ", {"col": "x"}) == "abc"


def test_xls_sniff_with_xlsx_extension(tmp_path):
    xlwt = pytest.importorskip("xlwt")
    wb = xlwt.Workbook(); ws = wb.add_sheet("S")
    ws.write(0, 0, "TITULO DEL LISTADO")
    for j, h in enumerate(["Expediente", "Importe"]):
        ws.write(1, j, h)
    ws.write(2, 0, "E1"); ws.write(2, 1, 12.5)
    p = tmp_path / "f.xlsx"; wb.save(str(p))
    assert p.read_bytes()[:4] == b"\xD0\xCF\x11\xE0"
    h, rows = read_table(p, {"format": "xlsx", "xlsx": {"header_row": 2}})
    assert h == ["Expediente", "Importe"] and rows == [["E1", 12.5]]
    h2, _ = read_table(p, {"format": "xls", "xls": {"header_row": 2}})
    assert h2 == h


def test_split_regex_null_markers():
    t = {"col": "x", "split_regex": r"CIF:?\s*(?!(?i:null))(?:0(?=\d{8}[A-Za-z]\s*$))?(\S+?)(?i:null)*\s*$"}
    assert convert("supplier_tax_id", "PEREZ*LOPEZ,ANA CIF: 045282761Q", t) == "45282761Q"
    assert convert("supplier_tax_id", "X SL CIF: B12345674", t) == "B12345674"
    assert convert("supplier_tax_id", "X CIF: nullnull", t) is None
    assert convert("supplier_tax_id", "X CIF: 240127551null", t) == "240127551"
    assert convert("supplier_name", "null", {"col": "x", "split_regex": r"^(.*?)\s*$"}) is None


def test_keep_if_no_match():
    sp = {"col": "x", "keep_if_no_match": True, "split_regex": r"^\s*((?:[A-Za-z]{1,2}\s?)?(?=[^\s]*\d)[A-Za-z0-9*\-]{5,14})\s+-\s+\S"}
    assert convert("supplier_tax_id", "A28123297 - SMITH & NEPHEW, S.A.U.", sp) == "A28123297"
    assert convert("supplier_tax_id", "09405164-G - CARLOS EJEMPLO", sp) == "09405164-G"
    assert convert("supplier_tax_id", "B33684945", sp) == "B33684945"
