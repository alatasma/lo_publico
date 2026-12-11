from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_candidates import FIELDS, SOURCES, build


class CandidateBuilderTests(unittest.TestCase):
    def write_source(self, root: Path, relative: str, rows: list[dict[str, str]]) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        headers = [
            "documento", "process_id", "irc", "calculable", "clase",
            "clase_automatica", "referencia_documental", "ref_muestra",
            "hallazgo_especifico", "categorias", "indicadores_activados",
        ]
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers, delimiter="\t")
            writer.writeheader()
            writer.writerows(rows)

    def test_labels_are_source_specific_and_duplicates_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative, _, _, _ in SOURCES:
                self.write_source(root, relative, [])
            self.write_source(root, SOURCES[0][0], [{
                "process_id": "proc-b", "irc": "0.0", "calculable": "t",
                "clase": "exacta_expediente_organo",
                "referencia_documental": "Anexo 1 p.2",
            }])
            self.write_source(root, SOURCES[1][0], [{
                "process_id": "proc-context", "irc": "0.0", "calculable": "t",
                "clase": "contexto (no cuenta)",
                "referencia_documental": "Anexo II p.3",
            }])
            self.write_source(root, SOURCES[3][0], [
                {
                    "documento": "Informe TCu 1.333", "process_id": "proc-c",
                    "irc": "0.0", "calculable": "t",
                    "clase": "exacta_expediente_organo",
                    "hallazgo_especifico": "True", "categorias": "fraccionamiento",
                    "referencia_documental": "Anexo I nº 2",
                },
                {
                    "documento": "Informe TCu 1.333", "process_id": "proc-duplicate",
                    "irc": "0.0", "calculable": "t",
                    "clase": "exacta_expediente_organo",
                    "hallazgo_especifico": "True",
                    "referencia_documental": "Anexo I nº 3",
                },
                {
                    "documento": "Informe TCu 1.333", "process_id": "proc-duplicate",
                    "irc": "0.0", "calculable": "t",
                    "clase": "exacta_expediente_organo",
                    "hallazgo_especifico": "True",
                    "referencia_documental": "Anexo I nº 4",
                },
            ])
            manifest = root / "manifest.tsv"
            report_path = root / "report.json"
            report = build(root, manifest, report_path)
            with manifest.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
            by_id = {row["process_id"]: row for row in rows}
            self.assertEqual(set(by_id), {"proc-b", "proc-context", "proc-c"})
            self.assertEqual(by_id["proc-b"]["label"], "competition_decision")
            self.assertEqual(by_id["proc-b"]["case_id"], "CNMC S/0013/19")
            self.assertEqual(by_id["proc-context"]["label"], "unknown")
            self.assertEqual(by_id["proc-c"]["label"], "administrative_finding")
            self.assertEqual(report["duplicate_process_groups_excluded"], 1)
            self.assertEqual(report["candidate_rows"], 3)
            self.assertEqual(report["candidate_rows_by_label"]["unknown"], 1)
            self.assertEqual(json.loads(report_path.read_text())["status"], "candidate_manifest_not_gold_standard")

    def test_missing_process_id_is_not_promoted_to_zero_or_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative, _, _, _ in SOURCES:
                self.write_source(root, relative, [])
            self.write_source(root, SOURCES[0][0], [{
                "process_id": "", "irc": "", "calculable": "",
                "clase": "no_localizada",
            }])
            report = build(root, root / "manifest.tsv", root / "report.json")
            self.assertEqual(report["candidate_rows"], 0)
            self.assertEqual(report["excluded_rows"], 1)
            self.assertEqual(report["exclusions"][0]["reason"], "no_process_id")


if __name__ == "__main__":
    unittest.main()
