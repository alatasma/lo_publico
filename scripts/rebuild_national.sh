#!/usr/bin/env bash
# Cadena: espejo v4 (PLACSP nacional) -> release v4 -> vistas vigentes. Registro en audit/out/PG-national.log
set -euo pipefail; umask 077; cd "$(dirname "$0")/.."
export LOPUBLICO_DERIVED_VERSION=v4
.venv/bin/python -I pg/load_mirror.py --resume
.venv/bin/python -I pg/build_model.py r2026-12-v4
.venv/bin/python -I pg/build_rel.py
echo "CADENA NACIONAL TERMINADA"
