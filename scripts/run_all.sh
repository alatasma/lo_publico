#!/usr/bin/env bash
# Full reproducible pipeline: acquisition (incremental) -> staging -> processed -> profiling -> reports.
# Usage: scripts/run_all.sh            (everything)
#        SKIP_DOWNLOAD=1 scripts/run_all.sh   (re-process what is already in data/raw)
set -euo pipefail
umask 077   # derived data and logs may contain personal data (names): owner-only
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
cd "$ROOT/connectors/connector-es-andalucia"
mkdir -p "$ROOT/data/metadata/logs"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
log() { echo "[$(date -u +%H:%M:%S)] $*"; }

if [[ "${SKIP_DOWNLOAD:-0}" != "1" ]]; then
  log "1/7 PLACSP open-data feeds (all datasets + static resources)"
  "$PY" -m connector_es_andalucia.acquire --static 2>&1 | tee "$ROOT/data/metadata/logs/acquire_$STAMP.log" | grep -E "downloaded|FAILED|finished" || true
  "$PY" -m connector_es_andalucia.codelists | tail -1
  log "2/7 Junta de Andalucía CKAN (contratación menor, licitaciones publicadas)"
  "$PY" -m connector_es_andalucia.junta 2>&1 | tee "$ROOT/data/metadata/logs/junta_$STAMP.log" | grep -E "downloaded|FAILED|run " || true
  log "3/7 TED API (NUTS ES61)"
  "$PY" -m connector_es_andalucia.ted 2>&1 | tee "$ROOT/data/metadata/logs/ted_$STAMP.log" | grep -E "TED|ERROR" || true
fi
log "4/7 staging CODICE (PLACSP + Junta XML)"
"$PY" -m connector_es_andalucia.stage
log "5/7 staging Junta CSV + TED"
"$PY" -m connector_es_andalucia.junta_csv
"$PY" -c "from connector_es_andalucia.ted import stage; print(stage()['rows'], 'TED notices staged')"
log "6/7 processed common model"
"$PY" -m connector_es_andalucia.normalize
log "7/7 profiling + acquisition report"
"$PY" -m connector_es_andalucia.profile
"$PY" -m connector_es_andalucia.report
log "done"
