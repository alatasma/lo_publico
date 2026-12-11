#!/usr/bin/env bash
# Fase 3 reproducible: PostgreSQL local (sin TCP) a partir de la versión derivada v3 + extensiones TED histórico y DIR3.
#   scripts/run_phase3.sh            todo lo local (requiere RAW ya descargado)
#   NET=1 scripts/run_phase3.sh      además descarga/actualiza TED mensual 2016–2023 y DIR3 (incremental)
# Ningún paso sobrescribe: los esquemas/ficheros existentes hacen que el paso se detenga o se salte.
set -euo pipefail
umask 077
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; PY=("$ROOT/.venv/bin/python" -I); cd "$ROOT"
export LOPUBLICO_DERIVED_VERSION="${LOPUBLICO_DERIVED_VERSION:-v3}" AUDIT_VERSION="${LOPUBLICO_DERIVED_VERSION}"
scripts/pg.sh init; scripts/pg.sh status >/dev/null || scripts/pg.sh start
scripts/pg.sh psql -q -f pg/sql/05_audit_helpers.sql
"${PY[@]}" pg/load_mirror.py || echo "(espejo ya cargado)"
"${PY[@]}" pg/verify_mirror.py                                  # PG-CMP-02: fila a fila Parquet = PostgreSQL
AUDIT_ENGINE=pg "${PY[@]}" audit/run_audit.py > /dev/null      # 49 comprobaciones sobre PostgreSQL -> audit/out/pg_v3
"${PY[@]}" audit/compare_engines.py "$AUDIT_VERSION"           # PG-CMP-01
"${PY[@]}" pg/build_model.py || echo "(release ya construida)"
if [[ "${NET:-0}" == "1" ]]; then
  (cd connectors/connector-es-andalucia && "${PY[@]}" -m connector_es_andalucia.ted_bulk acquire && "${PY[@]}" -m connector_es_andalucia.dir3 acquire)
fi
(cd connectors/connector-es-andalucia && PYTHONPATH=. "$ROOT/.venv/bin/python" -m connector_es_andalucia.ted_bulk stage && PYTHONPATH=. "$ROOT/.venv/bin/python" -m connector_es_andalucia.dir3 stage)
"${PY[@]}" pg/build_ext.py dir3 || echo "(extensión DIR3 ya construida)"
"${PY[@]}" pg/build_ext.py ted  || echo "(extensión TED ya construida)"
"${PY[@]}" audit/ted_hist_validation.py                         # TED-10
"${PY[@]}" audit/privacy_scan_pg.py                             # PRV-03
echo "fase 3 completada"
