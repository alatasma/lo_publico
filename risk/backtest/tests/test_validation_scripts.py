"""Regression tests for the read-only validation scripts (IRC 0.4.2).

They catch the two defects found in the R011 audit: psql ``format()``
arguments passed in a different order than the template placeholders, and
reads of manual-registry columns that do not exist in the TSV.
"""
import ast
import csv
import re
import unittest
from pathlib import Path

from risk.backtest.evaluate_known_cases import (
    REGISTRY,
    REGISTRY_COLUMNS,
    check_registry_columns,
    registry_irc_0_3,
)

ROOT = Path(__file__).resolve().parents[3]
DIAGNOSTIC = ROOT / "docs/risk/validacion/diagnostico_selectividad_R011.sql"
EVALUATOR = ROOT / "risk/backtest/evaluate_known_cases.py"


def _format_call(sql_text: str) -> tuple[str, list[str]]:
    """Return (template, psql variable arguments) of the single format() call."""
    match = re.search(r"format\(\$query\$(.*?)\$query\$,(.*?)\)\s*\\gexec", sql_text, re.S)
    if not match:
        raise AssertionError("format($query$ ... $query$, ...) \\gexec not found")
    template, args = match.group(1), match.group(2)
    args = re.sub(r"--[^\n]*", "", args)
    return template, re.findall(r":'([a-z0-9_]+)'", args)


class DiagnosticFormatOrderTests(unittest.TestCase):
    def test_placeholders_and_arguments_have_the_same_length(self):
        template, args = _format_call(DIAGNOSTIC.read_text(encoding="utf-8"))
        placeholders = re.findall(r"%([IL])", template)
        self.assertEqual(len(placeholders), len(args))

    def test_identifiers_receive_schema_and_literals_receive_process_ids(self):
        template, args = _format_call(DIAGNOSTIC.read_text(encoding="utf-8"))
        placeholders = re.findall(r"%([IL])", template)
        for kind, arg in zip(placeholders, args):
            if kind == "I":
                self.assertEqual(arg, "schema_name", f"%I must be the schema, got {arg}")
            else:
                self.assertRegex(arg, r"^va0[1-4]_process_id$", f"%L must be a process id, got {arg}")

    def test_known_positive_and_targets_are_in_case_order(self):
        _, args = _format_call(DIAGNOSTIC.read_text(encoding="utf-8"))
        literals = [a for a in args if a != "schema_name"]
        self.assertEqual(literals[:4], ["va01_process_id", "va02_process_id",
                                        "va03_process_id", "va04_process_id"])
        self.assertEqual(literals[4:], ["va03_process_id", "va04_process_id"])


class RegistryColumnTests(unittest.TestCase):
    def setUp(self):
        with REGISTRY.open("r", encoding="utf-8-sig", newline="") as stream:
            self.rows = list(csv.DictReader(stream, delimiter="\t"))

    def test_registry_header_matches_declared_columns(self):
        self.assertEqual(tuple(self.rows[0].keys()), REGISTRY_COLUMNS)
        check_registry_columns(self.rows)

    def test_evaluator_only_reads_existing_registry_columns(self):
        tree = ast.parse(EVALUATOR.read_text(encoding="utf-8"))
        accessed = {
            node.slice.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Name) and node.value.id == "case"
            and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)
        }
        self.assertTrue(accessed)
        self.assertLessEqual(accessed, set(REGISTRY_COLUMNS))
        self.assertNotIn("irc_0_3", accessed)

    def test_irc_0_3_is_read_from_irc_with_its_methodology(self):
        values = {row["case_id"]: registry_irc_0_3(row) for row in self.rows}
        self.assertEqual(values, {"VA-01": 0.0, "VA-02": 0.0, "VA-03": 0.0, "VA-04": 0.0})

    def test_irc_from_another_methodology_is_not_labelled_0_3(self):
        row = {"irc": "12.5", "irc_methodology_version": "irc-0.4.1-experimental"}
        self.assertIsNone(registry_irc_0_3(row))

    def test_blank_irc_is_none(self):
        self.assertIsNone(registry_irc_0_3({"irc": "", "irc_methodology_version": "irc-0.3.0-experimental"}))

    def test_missing_column_is_rejected(self):
        with self.assertRaises(SystemExit):
            check_registry_columns([{"case_id": "VA-01"}])


if __name__ == "__main__":
    unittest.main()
