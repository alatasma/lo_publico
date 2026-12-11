import unittest

from risk.backtest.evaluate_known_cases import resolve_mapping


class ResolveMappingTests(unittest.TestCase):
    def test_one_process_is_mapped(self):
        rows = [{"case_id": "VA-01", "process_id": "internal-1", "source_id": "placsp"}]
        result = resolve_mapping(rows, ["VA-01"])
        self.assertEqual(result["VA-01"]["mapping_status"], "mapped")
        self.assertEqual(result["VA-01"]["process_id"], "internal-1")

    def test_multiple_processes_are_not_guessed(self):
        rows = [
            {"case_id": "VA-01", "process_id": "internal-1"},
            {"case_id": "VA-01", "process_id": "internal-2"},
        ]
        result = resolve_mapping(rows, ["VA-01"])
        self.assertEqual(result["VA-01"]["mapping_status"], "ambiguous")
        self.assertIsNone(result["VA-01"]["process_id"])

    def test_empty_mapping_is_unmatched(self):
        rows = [{"case_id": "VA-01", "process_id": ""}]
        result = resolve_mapping(rows, ["VA-01"])
        self.assertEqual(result["VA-01"]["mapping_status"], "unmatched")

    def test_duplicate_rows_for_same_process_remain_unique(self):
        rows = [
            {"case_id": "VA-01", "process_id": "internal-1", "contract_number": "A"},
            {"case_id": "VA-01", "process_id": "internal-1", "contract_number": "B"},
        ]
        result = resolve_mapping(rows, ["VA-01"])
        self.assertEqual(result["VA-01"]["mapping_status"], "mapped")
        self.assertEqual(result["VA-01"]["process_id"], "internal-1")

    def test_missing_case_row_is_unmatched(self):
        result = resolve_mapping([], ["VA-04"])
        self.assertEqual(result["VA-04"]["mapping_status"], "unmatched")


if __name__ == "__main__":
    unittest.main()
