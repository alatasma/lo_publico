from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmark import Record, grouped_folds, load_manifest, summarize


HEADER = "case_id\tprocess_id\tcohort\tlabel\tmechanism\tmatch_confidence\tirc\tcalculable\tindicators_activated\tevidence_reference\n"


class BenchmarkTests(unittest.TestCase):
    def make_manifest(self, body: str) -> Path:
        tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", delete=False)
        tmp.write(HEADER + body)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink, missing_ok=True)
        return Path(tmp.name)

    def test_load_and_separate_labels(self):
        path = self.make_manifest(
            "case-a\tp-1\tA\tpositive_nonfinal\tpliegos\texacta\t0\ttrue\t\tsentencia p.1\n"
            "case-b\tp-2\tA\tcontrol_not_reported\t\texacta\t12.5\ttrue\tR006\tcontrol preregistrado\n"
        )
        records = load_manifest(path)
        result = summarize(records)["cohorts"]["A"]["labels"]
        self.assertEqual(result["positive_nonfinal"]["irc_positive"], 0)
        self.assertEqual(result["control_not_reported"]["alert_rate"], 1.0)
        self.assertEqual(result["positive_nonfinal"]["case_level_any_alert_rate"], 0.0)
        self.assertEqual(result["control_not_reported"]["indicator_activation_counts"], {"R006": 1})
        self.assertNotIn("positive_confirmed", result)

    def test_missing_score_must_not_be_zero(self):
        path = self.make_manifest("case-a\tp-1\tA\tpositive_confirmed\t\texacta\t0\tfalse\t\tref\n")
        with self.assertRaisesRegex(ValueError, "agree with presence"):
            load_manifest(path)

    def test_duplicate_process_rejected_within_cohort(self):
        row = "case-a\tp-1\tA\tpositive_confirmed\t\texacta\t0\ttrue\t\tref\n"
        with self.assertRaisesRegex(ValueError, "duplicate"):
            load_manifest(self.make_manifest(row + row))

    def test_grouped_folds_never_split_cases(self):
        rows = [Record(f"case-{i}", f"p-{i}", "B", "competition_decision", "", "exacta", 0.0, True, (), "ref") for i in range(6)]
        a = grouped_folds(rows, seed="fixed", folds=3)
        b = grouped_folds(rows, seed="fixed", folds=3)
        self.assertEqual(a, b)
        self.assertEqual(len(set(a.values())), 3)
        self.assertEqual(len(a), 6)

    def test_grouped_folds_refuses_too_few_independent_cases(self):
        rows = [Record("same-case", "p-1", "A", "positive_confirmed", "", "exacta", 0.0, True, (), "ref")]
        with self.assertRaisesRegex(ValueError, "independent case groups"):
            grouped_folds(rows, seed="fixed", folds=3)

    def test_shared_process_links_cases_into_one_fold_component(self):
        rows = [
            Record("case-a", "shared", "A", "positive_confirmed", "", "exacta", 0.0, True, (), "ref"),
            Record("case-b", "shared", "B", "control_not_reported", "", "exacta", 0.0, True, (), "ref"),
            Record("case-c", "p-c", "C", "unknown", "", "exacta", 0.0, True, (), "ref"),
            Record("case-d", "p-d", "D", "unknown", "", "exacta", 0.0, True, (), "ref"),
            Record("case-e", "p-e", "E", "unknown", "", "exacta", 0.0, True, (), "ref"),
        ]
        folds = grouped_folds(rows, seed="fixed", folds=3)
        self.assertEqual(folds["case-a"], folds["case-b"])
        self.assertEqual(len(set(folds.values())), 3)

    def test_oversight_indication_is_a_separate_label(self):
        self.assertIn("oversight_indication", __import__("benchmark").LABELS)


if __name__ == "__main__":
    unittest.main()
