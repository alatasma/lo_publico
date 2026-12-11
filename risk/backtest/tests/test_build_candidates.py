from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_candidates import PHASE4, PHASE5, REVIEWS, SOURCES, build


class CandidateBuilderTests(unittest.TestCase):
    def write_tsv(self, root: Path, relative: str, headers: list[str], rows: list[dict[str, str]]) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers, delimiter="\t")
            writer.writeheader()
            writer.writerows(rows)

    def write_source(self, root: Path, relative: str, rows: list[dict[str, str]]) -> None:
        headers = [
            "documento", "process_id", "irc", "calculable", "clase",
            "clase_automatica", "referencia_documental", "ref_muestra",
            "hallazgo_especifico", "categorias", "indicadores_activados",
        ]
        self.write_tsv(root, relative, headers, rows)

    def write_empty_reviews(self, root: Path) -> None:
        headers = ["process_id", "veredicto_revision"]
        for relative in REVIEWS:
            self.write_tsv(root, relative, headers, [])
        self.write_tsv(root, PHASE4, [
            "hipotesis", "caso", "rol", "grupo", "positivo_ref", "process_id",
            "nivel_relajacion", "orden_control", "clase_correspondencia", "categorias",
            "hallazgo_especifico", "calculable", "irc", "R001", "R002", "R003",
            "R004", "R005", "R006", "R007", "R008", "R009", "R010",
        ], [])
        self.write_tsv(root, PHASE5, [
            "process_id", "roles", "cadena_F", "ayuntamiento_F", "codigo_F",
            "calculable", "irc", "R001", "R002", "R003", "R004", "R005",
            "R006", "R007", "R008", "R009", "R010",
        ], [])

    def test_labels_manual_review_and_duplicates_are_respected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative, _, _, _ in SOURCES:
                self.write_source(root, relative, [])
            self.write_empty_reviews(root)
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
            self.write_source(root, SOURCES[2][0], [
                {
                    "documento": "CNMC caso rechazado", "process_id": "proc-rejected",
                    "irc": "0.0", "calculable": "t", "clase": "exacta_expediente_organo",
                },
                {
                    "documento": "CNMC no localizada", "process_id": "proc-unmatched",
                    "irc": "0.0", "calculable": "t", "clase": "no_localizada",
                },
            ])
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
            self.write_tsv(root, REVIEWS[0], ["process_id", "veredicto_revision"], [
                {"process_id": "proc-b", "veredicto_revision": "rebajada a muy_probable"},
            ])
            self.write_tsv(root, REVIEWS[1], ["process_id", "veredicto_revision"], [
                {"process_id": "proc-rejected", "veredicto_revision": "rechazada"},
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
            self.assertEqual(by_id["proc-b"]["match_confidence"], "muy_probable")
            self.assertEqual(by_id["proc-context"]["label"], "unknown")
            self.assertEqual(by_id["proc-c"]["label"], "administrative_finding")
            self.assertEqual(report["duplicate_process_groups_excluded"], 1)
            self.assertEqual(report["candidate_rows"], 3)
            self.assertEqual(report["candidate_rows_by_label"]["unknown"], 1)
            self.assertEqual(json.loads(report_path.read_text())["status"], "candidate_manifest_not_gold_standard")
            reasons = {item["reason"] for item in report["exclusions"]}
            self.assertIn("rejected_by_manual_review", reasons)
            self.assertIn("unmatched_or_out_of_scope_class:no_localizada", reasons)


    def test_preregistered_phase4_and_phase5_controls_keep_comparison_strata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative, _, _, _ in SOURCES:
                self.write_source(root, relative, [])
            self.write_empty_reviews(root)
            phase4_headers = [
                "hipotesis", "caso", "rol", "grupo", "positivo_ref", "process_id",
                "nivel_relajacion", "orden_control", "clase_correspondencia",
                "categorias", "hallazgo_especifico", "calculable", "irc",
                "R001", "R002", "R003", "R004", "R005", "R006", "R007",
                "R008", "R009", "R010",
            ]
            self.write_tsv(root, PHASE4, phase4_headers, [
                {
                    "hipotesis": "H1", "caso": "TCuTest", "rol": "positivo",
                    "positivo_ref": "p-pos", "process_id": "p-pos",
                    "clase_correspondencia": "exacta_expediente_organo",
                    "hallazgo_especifico": "True", "categorias": "fraccionamiento",
                    "calculable": "t", "irc": "0.0",
                },
                {
                    "hipotesis": "H1", "caso": "TCuTest", "rol": "control",
                    "grupo": "C1", "positivo_ref": "p-pos", "process_id": "p-c1",
                    "nivel_relajacion": "1", "orden_control": "1",
                    "calculable": "t", "irc": "0.0",
                },
                {
                    "hipotesis": "H1", "caso": "TCuTest", "rol": "control",
                    "grupo": "C1", "positivo_ref": "p-pos", "process_id": "p-c1",
                    "nivel_relajacion": "1", "orden_control": "2",
                    "calculable": "t", "irc": "0.0",
                },
                {
                    "hipotesis": "H1", "caso": "TCuTest", "rol": "control",
                    "grupo": "C2", "positivo_ref": "p-pos", "process_id": "p-c2",
                    "nivel_relajacion": "1", "orden_control": "1",
                    "calculable": "t", "irc": "0.0",
                },
            ])
            phase5_headers = [
                "process_id", "roles", "cadena_F", "ayuntamiento_F", "codigo_F",
                "calculable", "irc", "R001", "R002", "R003", "R004", "R005",
                "R006", "R007", "R008", "R009", "R010",
            ]
            self.write_tsv(root, PHASE5, phase5_headers, [
                {
                    "process_id": "p-f5", "roles": "F", "cadena_F": "BAN-1",
                    "calculable": "t", "irc": "33.3",
                },
                {
                    "process_id": "p-m1", "roles": "M1[BAN-1/L0] base",
                    "calculable": "t", "irc": "0.0",
                },
                {
                    "process_id": "p-m2", "roles": "M2[BAN-1/L0] base",
                    "calculable": "t", "irc": "0.0",
                },
            ])
            manifest = root / "manifest.tsv"
            report = build(root, manifest, root / "report.json")
            with manifest.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter="\\t"))
            self.assertEqual(len(rows), 8)
            self.assertEqual(
                {r["cohort"] for r in rows if r["label"] == "administrative_finding"},
                {"F4_H1_TCuTest_C1", "F4_H1_TCuTest_C2"},
            )
            f4_control = next(r for r in rows if r["process_id"] == "p-c1")
            self.assertEqual(f4_control["evidence_reference"].count("phase4_positivos_controles.tsv#L"), 2)
            self.assertEqual(
                {r["cohort"] for r in rows if r["label"] == "oversight_indication"},
                {"F5_BAN-1_M1", "F5_BAN-1_M2"},
            )
            self.assertEqual(report["merged_repeated_control_groups"], 1)

    def test_missing_process_id_is_not_promoted_to_zero_or_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative, _, _, _ in SOURCES:
                self.write_source(root, relative, [])
            self.write_empty_reviews(root)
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
