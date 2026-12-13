"""Unit tests for risk/r011_v2/publish.py (no database)."""
import json
import re
import unittest
from datetime import date
from pathlib import Path

from risk.r011_v2 import classify as C
from risk.r011_v2 import publish as P

MIGRATION = Path(__file__).resolve().parents[3] / "app/db/migrations/0013_risk_r011_v2.sql"

EMERGENCY = {
    "process_id": "placsp_licitaciones:a", "v1_status": "activada", "v2_state": C.SIN_ANTECEDENTES_OBSERVADOS,
    "v2_reasons": ["cobertura_comprador:parcial", "cobertura_sectorial:parcial"], "ref_date": date(2020, 4, 14),
    "window_start": date(2017, 4, 14), "buyer_basis": "nif_y_dir3_acreditado", "buyer_key": "buyer:nif:Q1|ent:dir3:X",
    "buyer_nif": "Q1", "buyer_bodies": ["b1", "b2"], "body_key": "b1", "cpv_main": "33600000",
    "buyer_coverage": "parcial", "buyer_coverage_reasons": ["sin_atestacion_de_publicacion_completa"],
    "sector_coverage": "parcial", "sector_coverage_reasons": ["sin_atestacion_nacional"],
    "suppliers": [
        {"supplier_key": "sup:nif:B1", "identified": True, "is_ute": False, "v1": "nuevo", "v2": C.SIN_ANTECEDENTES_OBSERVADOS,
         "v2_reasons": ["cobertura_comprador:parcial"], "prior_total": 0, "prior_cpv_known": 0, "prior_same_body": 0,
         "prior_same_buyer": 0, "prior_same_cpv": 0},
        {"supplier_key": "sup:nif:B2", "identified": True, "is_ute": False, "v1": "con_historial", "v2": C.CON_ANTECEDENTES,
         "v2_reasons": ["antecedente_misma_division_cpv"], "prior_total": 3, "prior_cpv_known": 3, "prior_same_body": 0,
         "prior_same_buyer": 0, "prior_same_cpv": 2},
        {"supplier_key": None, "identified": False, "is_ute": True, "v1": None, "v2": C.DATOS_INSUFICIENTES,
         "v2_reasons": ["ute_sin_nif_ni_integrantes_identificados"]},
    ],
}
PRECHECK = {"process_id": "placsp_menores:z", "v1_status": "no_evaluable", "v2_state": C.DATOS_INSUFICIENTES,
            "v2_reasons": ["sin_cpv"], "suppliers": []}


def placeholder_columns(view: str) -> list[tuple[str, str]]:
    body = re.search(rf"CREATE VIEW lp_risk\.{view} AS SELECT (.*?) WHERE false", MIGRATION.read_text(), re.S).group(1)
    return [(m.group(2), m.group(1)) for m in re.finditer(r"NULL::([a-z\[\]]+) (\w+)", body)]


class NonEmergencyStateTests(unittest.TestCase):
    def test_same_rule_as_classify_precheck(self):
        self.assertEqual(P.non_emergency_state("1"), (C.NO_APLICA, "no_es_emergencia"))
        self.assertEqual(P.non_emergency_state("2"), (C.NO_APLICA, "no_es_emergencia"))
        self.assertEqual(P.non_emergency_state(None), (C.DATOS_INSUFICIENTES, "sin_tipo_de_tramitacion"))
        self.assertEqual(P.non_emergency_state("9"), (C.DATOS_INSUFICIENTES, "tramitacion_no_reconocida"))

    def test_emergency_code_is_rejected(self):
        with self.assertRaises(ValueError):
            P.non_emergency_state("3")


class RowTests(unittest.TestCase):
    def test_process_row_matches_columns(self):
        row = P.process_row(EMERGENCY)
        self.assertEqual(len(row), len(P.PROCESS_COLUMNS))
        d = dict(zip([c for c, _ in P.PROCESS_COLUMNS], row))
        self.assertEqual(d["state"], C.SIN_ANTECEDENTES_OBSERVADOS)
        self.assertEqual((d["n_suppliers"], d["n_identified"]), (3, 2))
        self.assertEqual(d["window_start"], date(2017, 4, 14))

    def test_precheck_process_has_no_coverage(self):
        d = dict(zip([c for c, _ in P.PROCESS_COLUMNS], P.process_row(PRECHECK)))
        self.assertEqual((d["state"], d["reasons"], d["buyer_coverage"], d["n_suppliers"]), (C.DATOS_INSUFICIENTES, ["sin_cpv"], None, 0))

    def test_supplier_rows_keep_each_supplier_and_antecedents(self):
        ants = {("placsp_licitaciones:a", "sup:nif:B2"): {"total": 7, "items": [{"process_id": "x", "ref_date": "2019-01-01",
                                                                                 "source_id": "s", "same_buyer": False, "same_cpv": True}]}}
        rows = [dict(zip([c for c, _ in P.SUPPLIER_COLUMNS], r)) for r in P.supplier_rows(EMERGENCY, ants)]
        self.assertEqual([r["ord"] for r in rows], [1, 2, 3])
        self.assertEqual([r["state"] for r in rows], [C.SIN_ANTECEDENTES_OBSERVADOS, C.CON_ANTECEDENTES, C.DATOS_INSUFICIENTES])
        self.assertEqual((rows[0]["antecedents_total"], json.loads(rows[0]["antecedents"])), (0, []))
        self.assertEqual(rows[1]["antecedents_total"], 7)
        self.assertEqual(json.loads(rows[1]["antecedents"])[0]["same_cpv"], True)
        self.assertIsNone(rows[2]["antecedents"])          # proveedor no identificado: sin búsqueda de antecedentes
        self.assertTrue(rows[2]["is_ute"])

    def test_antecedent_params_use_official_buyer_groups(self):
        p = P.antecedent_params({"emergency": [EMERGENCY, PRECHECK]})
        self.assertEqual(p["process_id"], ["placsp_licitaciones:a"])       # solo expedientes evaluables
        self.assertEqual(p["group_key"], ["buyer:nif:Q1|ent:dir3:X"])
        self.assertEqual(sorted(p["map_body"]), ["b1", "b2"])
        no_group = dict(EMERGENCY, buyer_nif=None, buyer_key="b1", buyer_bodies=["b1"])
        self.assertEqual(P.antecedent_params({"emergency": [no_group]})["group_key"], [None])


class SchemaContractTests(unittest.TestCase):
    def test_target_schema_name(self):
        self.assertEqual(P.target_schema("20261211T165637Z"), "lp_risk_r011v2_20261211t165637z")
        with self.assertRaises(SystemExit):
            P.target_schema("x; DROP SCHEMA lp_risk")

    def test_tables_match_migration_placeholders(self):
        for view, table in P.VIEWS.items():
            self.assertEqual(placeholder_columns(view), P.TABLES[table], view)

    def test_publish_only_creates_new_objects(self):
        stmts = P.ddl("lp_risk_r011v2_x") + P.post_ddl("lp_risk_r011v2_x") + P.view_sql("lp_risk_r011v2_x")
        for s in stmts:
            self.assertNotRegex(s, r"\b(DROP|DELETE|TRUNCATE|UPDATE)\b")
            self.assertTrue(re.search(r"lp_risk_r011v2_x|lp_risk\.current_r011_v2_", s), s)


if __name__ == "__main__":
    unittest.main()
