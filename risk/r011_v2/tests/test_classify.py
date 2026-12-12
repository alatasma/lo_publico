"""Unit tests for R011 v2 states and coverage rules (no database)."""
import unittest
from datetime import date

from risk.r011_v2 import classify as C

REF = date(2020, 3, 21)
YEARS_FULL = frozenset(range(2012, 2027))


def channel(source="placsp_licitaciones", years=YEARS_FULL, basis="periodos",
            first=date(2014, 1, 1), main=True):
    return C.Channel(source, frozenset(years), basis, first, main)


def facts(**kw):
    base = dict(process_id="p1", urgency_code="3", date_ok=True, ref_date=REF,
                ref_date_basis="adjudicacion", body_key="body:1", cpv_main="18143000")
    base.update(kw)
    return C.ProcessFacts(**base)


def supplier(**kw):
    base = dict(supplier_key="sup:nif:B00000000", identified=True)
    base.update(kw)
    return C.SupplierHistory(**base)


BUYER_ATTEST = C.Attestation("comprador", "buyer:nif:Q0000000A", date(2010, 1, 1), date(2030, 1, 1), "doc")
NATIONAL_ATTEST = C.Attestation("nacional", "ES", date(2010, 1, 1), date(2030, 1, 1), "doc")


def coverages(attest=(), channels=None, gaps=None, backbone=None):
    chs = channels if channels is not None else [channel()]
    b = C.buyer_coverage(REF, "buyer:nif:Q0000000A", chs, attest)
    s = C.sector_coverage(REF, backbone or channel(main=False), gaps or [], attest)
    return b, s


class WindowTests(unittest.TestCase):
    def test_window_years(self):
        self.assertEqual(C.window_start(REF), date(2017, 3, 21))
        self.assertEqual(C.window_years(REF), [2017, 2018, 2019, 2020])

    def test_leap_day(self):
        self.assertEqual(C.window_start(date(2020, 2, 29)), date(2017, 2, 28))

    def test_january_first_excludes_reference_year(self):
        self.assertEqual(C.window_years(date(2020, 1, 1)), [2017, 2018, 2019])


class CoverageTests(unittest.TestCase):
    def test_complete_verifiable_coverage(self):
        b, s = coverages(attest=(BUYER_ATTEST, NATIONAL_ATTEST))
        self.assertEqual((b.level, s.level), (C.COV_VERIFICADA, C.COV_VERIFICADA))
        r = C.classify_supplier(supplier(), b, s)
        self.assertEqual(r.state, C.SIN_ANTECEDENTES_VERIFICADA)

    def test_old_records_alone_do_not_verify_coverage(self):
        b, s = coverages()  # ingested since 2012, buyer seen since 2014, no attestation
        self.assertEqual(b.level, C.COV_PARCIAL)
        self.assertEqual(s.level, C.COV_PARCIAL)
        self.assertIn("sin_atestacion_de_publicacion_completa", b.reasons)

    def test_partial_coverage_secondary_channel_starts_late(self):
        menores = channel("placsp_menores", range(2018, 2027), main=False)
        b, _ = coverages(attest=(BUYER_ATTEST,), channels=[channel(), menores])
        self.assertEqual(b.level, C.COV_VERIFICADA)  # attested: verified, gap still reported
        self.assertTrue(any(r.startswith("ingesta_incompleta:placsp_menores") for r in b.reasons))
        b2, _ = coverages(channels=[channel(), menores])
        self.assertEqual(b2.level, C.COV_PARCIAL)

    def test_unknown_coverage_when_periods_are_not_documented(self):
        b, _ = coverages(channels=[channel(basis="fichero_unico", years=())])
        self.assertEqual(b.level, C.COV_DESCONOCIDA)

    def test_incomplete_window_main_channel_missing_years(self):
        b, _ = coverages(channels=[channel(years=range(2019, 2027))])
        self.assertEqual(b.level, C.COV_DESCONOCIDA)
        self.assertTrue(b.reasons[0].startswith("ingesta_incompleta"))

    def test_buyer_first_observed_inside_window_is_unknown(self):
        b, _ = coverages(attest=(BUYER_ATTEST,), channels=[channel(first=date(2018, 6, 1))])
        self.assertEqual(b.level, C.COV_DESCONOCIDA)

    def test_backbone_not_ingested_for_window_is_unknown(self):
        _, s = coverages(backbone=channel(years=range(2019, 2027), main=False))
        self.assertEqual(s.level, C.COV_DESCONOCIDA)

    def test_national_attestation_with_known_gaps_is_not_verified(self):
        _, s = coverages(attest=(NATIONAL_ATTEST,), gaps=["ar_registro_mayores:[2017]"])
        self.assertEqual(s.level, C.COV_PARCIAL)

    def test_attestation_must_span_window(self):
        short = C.Attestation("comprador", "buyer:nif:Q0000000A", date(2018, 1, 1), date(2030, 1, 1), "doc")
        b, _ = coverages(attest=(short,))
        self.assertEqual(b.level, C.COV_PARCIAL)

    def test_unidentified_buyer_is_unknown(self):
        b = C.buyer_coverage(REF, None, [channel()])
        self.assertEqual(b.level, C.COV_DESCONOCIDA)


class SupplierStateTests(unittest.TestCase):
    def setUp(self):
        self.b, self.s = coverages()

    def test_supplier_without_observed_history_is_observed_absence_only(self):
        r = C.classify_supplier(supplier(), self.b, self.s)
        self.assertEqual(r.state, C.SIN_ANTECEDENTES_OBSERVADOS)
        self.assertNotEqual(r.state, C.SIN_ANTECEDENTES_VERIFICADA)

    def test_supplier_with_history_same_cpv(self):
        r = C.classify_supplier(supplier(prior_total=2, prior_cpv_known=2, prior_same_cpv=1), self.b, self.s)
        self.assertEqual(r.state, C.CON_ANTECEDENTES)

    def test_supplier_with_history_same_buyer_key_only(self):
        r = C.classify_supplier(supplier(prior_total=1, prior_cpv_known=1, prior_same_buyer_key=1), self.b, self.s)
        self.assertEqual(r.state, C.CON_ANTECEDENTES)
        self.assertIn("antecedente_mismo_comprador", r.reasons)

    def test_antecedent_found_is_conclusive_even_with_unknown_coverage(self):
        unknown = C.Coverage(C.COV_DESCONOCIDA)
        r = C.classify_supplier(supplier(prior_total=1, prior_cpv_known=1, prior_same_body=1), unknown, unknown)
        self.assertEqual(r.state, C.CON_ANTECEDENTES)

    def test_unrelated_history_is_not_an_antecedent(self):
        r = C.classify_supplier(supplier(prior_total=1, prior_cpv_known=1), self.b, self.s)
        self.assertEqual(r.state, C.SIN_ANTECEDENTES_OBSERVADOS)

    def test_unidentified_supplier(self):
        r = C.classify_supplier(supplier(supplier_key=None, identified=False), self.b, self.s)
        self.assertEqual(r.state, C.DATOS_INSUFICIENTES)

    def test_history_with_missing_cpv(self):
        r = C.classify_supplier(supplier(prior_total=3, prior_cpv_known=1), self.b, self.s)
        self.assertEqual(r.state, C.NO_EVALUABLE_COBERTURA)

    def test_unknown_coverage_never_becomes_absence(self):
        b, s = coverages(channels=[channel(first=date(2019, 1, 1))])
        r = C.classify_supplier(supplier(), b, s)
        self.assertEqual(r.state, C.NO_EVALUABLE_COBERTURA)

    def test_ute_without_identified_members_and_no_nif(self):
        r = C.classify_supplier(supplier(supplier_key="sup:name:x", identified=False, is_ute=True), self.b, self.s)
        self.assertEqual(r.state, C.DATOS_INSUFICIENTES)
        self.assertIn("ute_sin_nif_ni_integrantes_identificados", r.reasons)

    def test_ute_with_nif_but_no_members_cannot_be_verified(self):
        b, s = coverages(attest=(BUYER_ATTEST, NATIONAL_ATTEST))
        r = C.classify_supplier(supplier(supplier_key="sup:nif:U00000000", is_ute=True), b, s)
        self.assertEqual(r.state, C.SIN_ANTECEDENTES_OBSERVADOS)
        self.assertIn("ute_sin_integrantes_identificados", r.reasons)

    def test_ute_with_confirmed_members_uses_member_history(self):
        ute = supplier(supplier_key="sup:nif:U00000000", is_ute=True)
        member = supplier(supplier_key="sup:nif:A11111111", prior_total=2, prior_cpv_known=2, prior_same_cpv=2)
        merged = C.merge_ute_history(ute, [member])
        self.assertEqual(merged.ute_members, ("sup:nif:A11111111",))
        r = C.classify_supplier(merged, self.b, self.s)
        self.assertEqual(r.state, C.CON_ANTECEDENTES)

    def test_ute_with_confirmed_members_without_history_can_be_verified(self):
        b, s = coverages(attest=(BUYER_ATTEST, NATIONAL_ATTEST))
        ute = supplier(supplier_key="sup:nif:U00000000", is_ute=True)
        merged = C.merge_ute_history(ute, [supplier(supplier_key="sup:nif:A11111111")])
        self.assertEqual(C.classify_supplier(merged, b, s).state, C.SIN_ANTECEDENTES_VERIFICADA)


class ProcessTests(unittest.TestCase):
    def setUp(self):
        self.b, self.s = coverages()

    def test_invalid_date(self):
        r = C.classify_process(facts(date_ok=False), [supplier()], self.b, self.s)
        self.assertEqual((r["state"], r["reasons"]), (C.DATOS_INSUFICIENTES, ["sin_fecha_valida_de_adjudicacion_o_formalizacion"]))

    def test_announcement_date_is_not_enough(self):
        r = C.classify_process(facts(ref_date_basis="anuncio"), [supplier()], self.b, self.s)
        self.assertEqual(r["state"], C.DATOS_INSUFICIENTES)

    def test_incomplete_cpv(self):
        for cpv in (None, "", "1"):
            r = C.classify_process(facts(cpv_main=cpv), [supplier()], self.b, self.s)
            self.assertEqual(r["state"], C.DATOS_INSUFICIENTES, cpv)

    def test_not_emergency_does_not_apply(self):
        r = C.classify_process(facts(urgency_code="1"), [supplier()], self.b, self.s)
        self.assertEqual(r["state"], C.NO_APLICA)

    def test_reference_before_2015(self):
        r = C.classify_process(facts(ref_date=date(2014, 12, 31)), [supplier()], self.b, self.s)
        self.assertEqual(r["state"], C.DATOS_INSUFICIENTES)

    def test_no_identified_supplier(self):
        r = C.classify_process(facts(), [supplier(supplier_key=None, identified=False)], self.b, self.s)
        self.assertEqual(r["state"], C.DATOS_INSUFICIENTES)

    def test_mixed_suppliers_take_most_review_relevant_state(self):
        r = C.classify_process(facts(), [supplier(prior_total=1, prior_cpv_known=1, prior_same_cpv=1),
                                         supplier(supplier_key="sup:nif:B2")], self.b, self.s)
        self.assertEqual(r["state"], C.SIN_ANTECEDENTES_OBSERVADOS)

    def test_all_suppliers_with_history(self):
        r = C.classify_process(facts(), [supplier(prior_total=1, prior_cpv_known=1, prior_same_body=1)],
                               self.b, self.s)
        self.assertEqual(r["state"], C.CON_ANTECEDENTES)


class AttestationRegistryTests(unittest.TestCase):
    def test_repository_registry_is_empty(self):
        from pathlib import Path
        path = Path(__file__).resolve().parents[3] / "config/r011_v2_coverage_attestations.tsv"
        self.assertEqual(C.load_attestations(path), [])

    def test_rows_require_evidence(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False, encoding="utf-8") as f:
            f.write("scope\tkey\tvalid_from\tvalid_to\tevidence\n")
            f.write("comprador\tbuyer:nif:Q0000000A\t2010-01-01\t2030-01-01\t\n")
        with self.assertRaises(ValueError):
            C.load_attestations(f.name)

    def test_valid_row_is_loaded(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False, encoding="utf-8") as f:
            f.write("scope\tkey\tvalid_from\tvalid_to\tevidence\n")
            f.write("nacional\tES\t2010-01-01\t2030-01-01\tinforme X p. 3\n")
        self.assertEqual(C.load_attestations(f.name)[0].scope, "nacional")


class BuyerKeyTests(unittest.TestCase):
    def test_normalize_nif(self):
        self.assertEqual(C.normalize_nif(" q-2867022-b "), "Q2867022B")
        self.assertEqual(C.normalize_nif("ESQ2801660H"), "Q2801660H")
        self.assertIsNone(C.normalize_nif("12345678Z"))  # natural-person NIF is not a buyer CIF
        self.assertIsNone(C.normalize_nif(None))

    # Official rule: DIR3 estricto.
    def test_same_nif_and_source_dir3_entity_merged(self):
        k1 = C.buyer_key("body:name:placsp_licitaciones:74f6", {"Q2867022B"}, "ent:dir3:EA0001278", "fuente_dir3_unico")
        k2 = C.buyer_key("body:placsp:10000170005382", {"q-2867022-b"}, "ent:dir3:EA0001278", "fuente_dir3_unico")
        self.assertEqual(k1, k2)
        self.assertEqual(k1, ("buyer:nif:Q2867022B|ent:dir3:EA0001278", "nif_y_dir3_acreditado"))

    def test_same_nif_different_dir3_entity_not_merged(self):
        k1 = C.buyer_key("body:a", {"S1911001D"}, "ent:dir3:A01", "fuente_dir3_unico")
        k2 = C.buyer_key("body:b", {"S1911001D"}, "ent:dir3:A02", "fuente_dir3_unico")
        self.assertNotEqual(k1[0], k2[0])

    def test_entity_derived_from_nif_is_not_accreditation(self):
        # Villalba case: entity ent:nif:... built from the NIF itself.
        self.assertEqual(C.buyer_key("body:lic", {"P2817200E"}, "ent:nif:P2817200E", "fuente_nif_unico"),
                         ("body:lic", "body_key_sin_dir3_acreditado"))
        # Even a mislabelled basis does not accredit a NIF-derived entity.
        self.assertEqual(C.buyer_key("body:lic", {"P2817200E"}, "ent:nif:P2817200E", "fuente_dir3_unico"),
                         ("body:lic", "body_key_sin_dir3_acreditado"))

    def test_body_without_entity_keeps_body_key(self):
        # AECID / INGESA cases: antecedent body has no entity at all.
        self.assertEqual(C.buyer_key("body:x", {"Q2812001B"}, None, None),
                         ("body:x", "body_key_sin_dir3_acreditado"))

    def test_body_with_conflicting_nifs_keeps_body_key(self):
        key, basis = C.buyer_key("body:x", {"Q2867022B", "Q2801660H"}, "ent:dir3:A", "fuente_dir3_unico")
        self.assertEqual((key, basis), ("body:x", "body_key_nif_multiple"))

    def test_body_without_nif_keeps_body_key(self):
        self.assertEqual(C.buyer_key("body:x", set(), "ent:dir3:A", "fuente_dir3_unico"),
                         ("body:x", "body_key_sin_nif"))


class BuyerKeyNifEntidadUnicaHistoricalTests(unittest.TestCase):
    """Superseded PR #10 rule, kept for the sensitivity analysis."""

    def test_fragmented_buyer_merged_by_unique_nif(self):
        k1 = C.buyer_key_nif_entidad_unica("body:name:placsp_licitaciones:74f6", {"Q2867022B"}, {"ent:dir3:EA0001278"})
        k2 = C.buyer_key_nif_entidad_unica("body:placsp:10000170005382", {"Q2867022B"}, {"ent:dir3:EA0001278"})
        self.assertEqual(k1, k2)
        self.assertEqual(k1, ("buyer:nif:Q2867022B", "nif_unico_entidad_unica"))

    def test_accepted_nif_derived_entity(self):
        # The limitation that motivated the change.
        self.assertEqual(C.buyer_key_nif_entidad_unica("body:lic", {"P2817200E"}, {"ent:nif:P2817200E"}),
                         ("buyer:nif:P2817200E", "nif_unico_entidad_unica"))

    def test_nif_shared_by_several_dir3_entities_is_not_merged(self):
        key, basis = C.buyer_key_nif_entidad_unica("body:x", {"S1911001D"}, {"ent:dir3:A", "ent:dir3:B"})
        self.assertEqual((key, basis), ("body:x", "body_key_nif_compartido_multientidad"))

    def test_body_with_conflicting_nifs_keeps_body_key(self):
        key, basis = C.buyer_key_nif_entidad_unica("body:x", {"Q2867022B", "Q2801660H"}, set())
        self.assertEqual((key, basis), ("body:x", "body_key_nif_multiple"))

    def test_body_without_nif_keeps_body_key(self):
        self.assertEqual(C.buyer_key_nif_entidad_unica("body:x", set(), set()), ("body:x", "body_key_sin_nif"))


if __name__ == "__main__":
    unittest.main()
