"""Tests del parser del histórico XML de TED (sin red; datos sintéticos)."""
from connector_es_andalucia.ted_bulk_stage import party_id

_L = "TRWAGMYFPDXBNJZSQVHLCKE"
_DNI = "12345678" + _L[12345678 % 23]   # sintético, construido en el test


def test_party_id_multi_ids_never_leak_natural_person():
    for raw in (f"B12345674; {_DNI}", f"{_DNI} y A28000032", _DNI, f"ES{_DNI}"):
        pub, kinds, ps = party_id(raw)
        assert _DNI not in str(pub) and ps, raw


def test_party_id_legal_entity_normalised():
    assert party_id("S-4111001-F")[0] == "S4111001F"
