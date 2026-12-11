# IRC backtesting (read-only)

This module is an initial, deliberately small benchmark harness. It reads a
curated TSV manifest and writes a JSON report. It does **not** connect to
PostgreSQL, alter IRC calculations, infer labels, or call a control "clean".

## Run

```bash
python risk/backtest/build_candidates.py
python risk/backtest/cli.py docs/risk/validacion/manifesto_candidatos_irc_2026-12.tsv --output /tmp/irc-benchmark.json
python -m unittest discover -s risk/backtest/tests -v
```

## Manifest contract

Required columns:

- `case_id`: independent case/resolution/report/trama grouping unit.
- `process_id`: canonical procedure identifier.
- `cohort`: cohort name; never pool cohorts implicitly.
- `label`: one of `positive_confirmed`, `positive_nonfinal`,
  `administrative_finding`, `competition_decision`,
  `control_not_reported`, `investigation_only`, `unknown`.
- `mechanism`: specific mechanism under study.
- `match_confidence`: `exacta`, `muy_probable`, `posible`, `ambigua`,
  `no_localizada`, or `fuera_de_cobertura`.
- `irc`: numeric 0–100, blank only when not calculable.
- `calculable`: explicit true/false, consistent with `irc`.
- `indicators_activated`: comma-separated rule IDs.
- `evidence_reference`: traceable document/page/reference, including for controls.

Rows are unique by cohort + process_id. The same procedure may appear in
separate cohorts if explicitly justified, but it is never double-counted
within one cohort. Match confidence and procedural status remain explicit.

## Guardrails

- `control_not_reported` means only that the procedure was not reported in
  the relevant source; it is **not** a clean/negative ground-truth label.
- `oversight_indication` is reserved for contracts listed as possible indications
  in an oversight report (for example, Phase 5 F); it is not a proven irregularity.
- Phase 4 and Phase 5 control strata are included only as pre-registered in their
  source tables. Repeated controls are merged within a comparison stratum and
  retain all positive-pair references.
- `investigation_only` is never silently promoted to a positive.
- Positive legal statuses remain separated (confirmed vs non-final); competition
  decisions and administrative findings remain separate from criminal cases.
- Uncalculable IRC remains null, never zero.
- Summary rates are descriptive, cohort- and label-specific, and include case
  counts so that many procedures from one resolution are not mistaken for
  independent cases.
- Deterministic grouped folds assign whole case groups to folds. The function
  refuses to create folds when there are fewer independent cases than folds.

## Current limitation

The repository's existing cohort TSVs are extraction tables, not yet canonical
benchmark manifests: they do not consistently carry all required labels,
case IDs, and evidence references in this normalized form. This tool therefore
requires a reviewed manifest and intentionally does not auto-convert existing
rows or guess labels. The initial four positive procedures are far too few
independent cases for a meaningful train/validation/test split.
