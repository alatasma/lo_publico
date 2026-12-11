#!/usr/bin/env bash
# Reproduce la auditoría de fase 2 sobre una versión de derivados (por defecto v3). Solo lectura sobre los datos.
#   scripts/run_audit.sh [v3]          comprobaciones locales (sin red)
#   NET=1 scripts/run_audit.sh [v3]    + comprobaciones que consultan servicios públicos (TED API, tamaños de paquetes, páginas legales)
set -euo pipefail
umask 077
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; PY=("$ROOT/.venv/bin/python" -I); V="${1:-v3}"; cd "$ROOT"
export AUDIT_VERSION="$V"
"${PY[@]}" audit/run_audit.py                 # CNT/INT/DUP/TMP/SEM/COV/JXC/TED-01..06  -> audit/out/$V/
"${PY[@]}" audit/entities.py > "audit/out/entities_$V.log"   # ENT-01..03
"${PY[@]}" audit/coverage_orgs.py "$V" > /dev/null           # COV-11
"${PY[@]}" audit/privacy_scan.py > /dev/null                 # PRV-01
"${PY[@]}" audit/privacy_residuals.py > /dev/null            # PRV-02
"${PY[@]}" audit/jxc_c14n_sample.py > /dev/null              # JXC-05 (lee RAW)
"${PY[@]}" audit/ted_agregacion_similarity.py > /dev/null    # TED-07
"${PY[@]}" audit/verify_legal_quotes.py > /dev/null          # LIC-01 (sobre copias locales)
"${PY[@]}" audit/make_evidence.py "$V"
[ -f audit/out/v1/results.json ] && "${PY[@]}" audit/compare_versions.py v1 "$V" || true
if [[ "${NET:-0}" == "1" ]]; then
  "${PY[@]}" audit/ted_unmatched_lookup.py    # TED-08 (API TED, 1 req/s)
  "${PY[@]}" audit/ted_bulk_sizes.py          # TED-09 (Range, sin descargar)
  "${PY[@]}" audit/fetch_legal.py             # copias de páginas legales
fi
echo "auditoría $V completada: audit/out/$V/ y docs/audit/evidencias-$V.md"
