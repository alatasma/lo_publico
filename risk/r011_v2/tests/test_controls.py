"""Unit tests for the hierarchical control protocol v2 (no database)."""
import ast
import math
import unittest
from pathlib import Path

from risk.r011_v2 import controls as K

POS = K.Candidate("pos", "placsp_licitaciones", 2020, "Suministros", "3", "18143000",
                  "body:pos", "buyer:nif:Q1", 1_000_000.0, True, frozenset({"sup:A"}))
KNOWN = {"pos", "known2"}


def cand(pid, **kw):
    base = dict(process_id=pid, source_id="placsp_licitaciones", year=2020, contract_type="Suministros",
                procedure_code="3", cpv_main="18100000", body_key=f"body:{pid}", buyer_key=f"buyer:{pid}",
                amount=1_000_000.0, amount_complete=True, suppliers=frozenset({f"sup:{pid}"}))
    base.update(kw)
    return K.Candidate(**base)


class LevelTests(unittest.TestCase):
    def test_level0_reproduces_v1_interval(self):
        self.assertEqual(len(K.eligible(POS, [cand("a", amount=333_334.0)], KNOWN, 0)), 1)
        self.assertEqual(len(K.eligible(POS, [cand("a", amount=3_000_000.0)], KNOWN, 0)), 1)
        self.assertEqual(len(K.eligible(POS, [cand("a", amount=3_000_001.0)], KNOWN, 0)), 0)
        self.assertEqual(len(K.eligible(POS, [cand("a", cpv_main="33100000")], KNOWN, 0)), 0)

    def test_each_level_relaxes_one_condition(self):
        c_first_digit = cand("b", cpv_main="15100000")
        c_other_cpv = cand("c", cpv_main="33100000")
        c_far_amount = cand("d", cpv_main="33100000", amount=9_000_000.0)
        pool = [c_first_digit, c_other_cpv, c_far_amount]
        self.assertEqual([c.process_id for c in K.eligible(POS, pool, KNOWN, 0)], [])
        self.assertEqual([c.process_id for c in K.eligible(POS, pool, KNOWN, 1)], ["b"])
        self.assertEqual([c.process_id for c in K.eligible(POS, pool, KNOWN, 2)], ["b", "c"])
        self.assertEqual([c.process_id for c in K.eligible(POS, pool, KNOWN, 3)], ["b", "c", "d"])

    def test_minimum_criteria_never_relaxed(self):
        bad = [cand("y1", year=2019), cand("s", source_id="other"), cand("t", contract_type="Obras"),
               cand("pr", procedure_code="1"), cand("u", urgency_code="1"), cand("am", amount_complete=False),
               cand("ns", suppliers=frozenset()), cand("sb", body_key="body:pos"),
               cand("ss", suppliers=frozenset({"sup:A"})), cand("known2"), cand("nc", cpv_main=None),
               cand("fd", ref_date_basis="anuncio")]
        for lvl in K.LEVELS:
            self.assertEqual(K.eligible(POS, bad, KNOWN, lvl), [], lvl)

    def test_same_normalized_buyer_excluded_from_level1(self):
        c = cand("sbk", buyer_key="buyer:nif:Q1", cpv_main="18100000")
        self.assertEqual(len(K.eligible(POS, [c], KNOWN, 0)), 1)  # v1 does not know buyer keys
        self.assertEqual(len(K.eligible(POS, [c], KNOWN, 1)), 0)


class StoppingRuleTests(unittest.TestCase):
    def test_stops_at_first_level_with_minimum(self):
        pool = [cand(f"l1_{i}", cpv_main="15100000") for i in range(5)] + [cand("l2", cpv_main="33100000")]
        r = K.select("VA", POS, pool, KNOWN)
        self.assertEqual(r["selected_level"], 1)
        self.assertEqual(r["counts_by_level"], {0: 0, 1: 5, 2: 6, 3: 6})
        self.assertEqual(len(r["controls"]), 5)
        self.assertTrue(all(c["level"] == 1 for c in r["controls"]))

    def test_declares_not_constructible(self):
        r = K.select("VA", POS, [cand("only", cpv_main="33100000")], KNOWN)
        self.assertIsNone(r["selected_level"])
        self.assertFalse(r["comparable_controls_constructible"])
        self.assertEqual(r["controls"], [])
        self.assertEqual([c["process_id"] for c in r["insufficient_candidates"]], ["only"])

    def test_ordered_by_log_distance_and_capped(self):
        pool = [cand(f"c{i}", cpv_main="18100000", amount=1_000_000.0 * (1 + i / 100)) for i in range(30)]
        r = K.select("VA", POS, pool, KNOWN)
        self.assertEqual(r["selected_level"], 0)
        self.assertEqual(len(r["controls"]), K.MAX_PER_POSITIVE)
        ratios = [c["abs_log_ratio"] for c in r["controls"]]
        self.assertEqual(ratios, sorted(ratios))
        self.assertAlmostEqual(r["controls"][-1]["abs_log_ratio"], round(math.log(1.19), 4))

    def test_selection_is_deterministic(self):
        pool = [cand(f"c{i}", cpv_main="18100000") for i in range(30)]
        self.assertEqual(K.select("VA", POS, pool, KNOWN), K.select("VA", POS, pool, KNOWN))


class IndependenceTests(unittest.TestCase):
    def test_selection_code_does_not_read_signals_or_scores(self):
        root = Path(__file__).resolve().parents[1]
        for path in [root / "controls.py", root / "sql/universe.sql", root / "sql/body_nif.sql"]:
            text = path.read_text(encoding="utf-8").lower()
            self.assertNotIn(".signal", text, path)
            self.assertNotIn(".score", text, path)
            self.assertNotIn("irc", text.replace("irc-r011", ""), path)

    def test_controls_module_has_no_database_access(self):
        tree = ast.parse((Path(__file__).resolve().parents[1] / "controls.py").read_text(encoding="utf-8"))
        imported = {a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
                    for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertFalse({"psycopg", "common"} & imported)


if __name__ == "__main__":
    unittest.main()
