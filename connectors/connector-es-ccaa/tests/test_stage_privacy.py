"""Pruebas de privacidad y parseo del marco autonómico (datos sintéticos)."""
from connector_es_ccaa.stage import parse_amount, privacy

_L = "TRWAGMYFPDXBNJZSQVHLCKE"
_DNI = "12345678" + _L[12345678 % 23]


def _row(tax, name):
    base = {k: None for k in ["record_id", "file_number", "title", "body_name", "body_tax_id", "contract_type", "procedure", "status", "cpv",
                              "execution_place", "province", "lot_id", "url"]}
    return {**base, "supplier_tax_id": tax, "supplier_name": name}


def test_dni_pseudonymised_never_public():
    r = privacy(_row(_DNI, "Persona Ejemplo"))
    assert r["nif_list_public"] == [None] and r["nif_pseudonyms"][0] and r["nif_kinds"][0].startswith("dni")


def test_x_masked_is_masked_not_public():
    r = privacy(_row("XXXXX112F", "LUIS EJEMPLO"))
    assert r["nif_kinds"] == ["masked_by_source"] and r["nif_list_public"] == [None]


def test_masked_with_legal_form_is_entity():
    r = privacy(_row("****6737*", "Ejemplo Servicios, S.L."))
    assert r["nif_kinds"] == ["masked_legal_entity"]


def test_cif_public():
    r = privacy(_row("B12345674", "Empresa SA"))
    assert r["nif_kinds"] == ["cif_valid"] and r["nif_list_public"] == ["B12345674"]


def test_multi_amount_not_parsed():
    assert parse_amount("60000.00||60000.00") is None
    assert parse_amount("1.234,56") == 1234.56 and parse_amount("1234.56") == 1234.56 and parse_amount("1.234.567") == 1234567.0


def test_leading_zero_dni_is_pseudonymised():
    r = privacy(_row("0" + _DNI, "Persona"))
    assert r["nif_kinds"][0].startswith("dni") and r["nif_list_public"] == [None]
