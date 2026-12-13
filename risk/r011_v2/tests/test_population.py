"""Unit tests for the population helpers (no database)."""
import unittest
from datetime import date

from risk.r011_v2 import classify as C
from risk.r011_v2.population import v1_recompute, v1_supplier, v2_non_emergency


def proc(**kw):
    base = dict(urgency_code="3", date_ok=True, ref_date=date(2020, 3, 21),
                ref_date_basis="adjudicacion", body_key="b", cpv_main="18143000")
    base.update(kw)
    return base


def hist(total=0, cpv=0, body=0, same_cpv=0):
    return dict(prior_total=total, prior_cpv_known=cpv, prior_same_body=body, prior_same_cpv=same_cpv)


class V2NonEmergencyTests(unittest.TestCase):
    def test_states(self):
        self.assertEqual(v2_non_emergency("1"), C.NO_APLICA)
        self.assertEqual(v2_non_emergency("2"), C.NO_APLICA)
        self.assertEqual(v2_non_emergency(None), C.DATOS_INSUFICIENTES)
        self.assertEqual(v2_non_emergency("9"), C.DATOS_INSUFICIENTES)


class V1RecomputeTests(unittest.TestCase):
    """Mirror of the CASE in risk/sql/R011.sql."""

    def test_supplier_outcomes(self):
        self.assertEqual(v1_supplier(hist()), "nuevo")
        self.assertEqual(v1_supplier(hist(total=2, cpv=1)), "historial_cpv_incompleto")
        self.assertEqual(v1_supplier(hist(total=1, cpv=1, body=1)), "con_historial")
        self.assertEqual(v1_supplier(hist(total=1, cpv=1, same_cpv=1)), "con_historial")

    def test_process_status(self):
        self.assertEqual(v1_recompute(proc(urgency_code=None), []), "no_evaluable")
        self.assertEqual(v1_recompute(proc(urgency_code="1"), []), "no_aplica")
        self.assertEqual(v1_recompute(proc(date_ok=False), [hist()]), "no_evaluable")
        self.assertEqual(v1_recompute(proc(ref_date=date(2014, 1, 1)), [hist()]), "no_evaluable")
        self.assertEqual(v1_recompute(proc(cpv_main=None), [hist()]), "no_evaluable")
        self.assertEqual(v1_recompute(proc(), []), "no_evaluable")
        self.assertEqual(v1_recompute(proc(), [hist(), hist(total=1, cpv=1, body=1)]), "activada")
        self.assertEqual(v1_recompute(proc(), [hist(total=2, cpv=1)]), "no_evaluable")
        self.assertEqual(v1_recompute(proc(), [hist(total=1, cpv=1, body=1)]), "no_activada")


if __name__ == "__main__":
    unittest.main()
