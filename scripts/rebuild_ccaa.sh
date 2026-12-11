#!/usr/bin/env bash
# Recarga autonómica completa: normalizar -> release autonómica -> vistas vigentes -> capa pública v2.
set -euo pipefail; umask 077; cd "$(dirname "$0")/.."
(cd connectors/connector-es-ccaa && PYTHONPATH=. ../../.venv/bin/python -m connector_es_ccaa.normalize)
.venv/bin/python -I pg/build_ccaa.py
.venv/bin/python -I pg/build_rel.py
.venv/bin/python -I app/db/migrate.py --refresh-v2
echo "RECARGA CCAA TERMINADA"
