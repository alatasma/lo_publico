"""Project paths.

LOPUBLICO_DATA            data root (tests use a temp dir).
LOPUBLICO_DERIVED_VERSION version of the derived layers (staging + processed). RAW and METADATA are not
                          versioned (RAW is immutable and append-only). Versions live side by side and are
                          never overwritten by another version (see docs/audit/07-plan-migracion-y-versionado.md):
                            v1 -> data/staging, data/processed            (fase 1, conservado tal cual)
                            vN -> data/derived/vN/staging, .../processed   (N >= 2)
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = Path(os.environ.get("LOPUBLICO_DATA", ROOT / "data")).resolve()
RAW = DATA / "raw"
METADATA = DATA / "metadata"
DERIVED_VERSION = os.environ.get("LOPUBLICO_DERIVED_VERSION", "v3")
# Ámbito: 'andalucia' (por defecto, fases 1-3) o 'national' (todas las entradas de PLACSP, con comunidad asignada). Usar con una versión nueva.
NATIONAL = os.environ.get("LOPUBLICO_SCOPE", "andalucia") == "national"
RECORD_PREFIX = "records" if NATIONAL else "andalucia"
if NATIONAL and DERIVED_VERSION in ("v1", "v2", "v3"):
    raise SystemExit("LOPUBLICO_SCOPE=national requiere una versión derivada nueva (p. ej. LOPUBLICO_DERIVED_VERSION=v4)")
if DERIVED_VERSION == "v1":
    STAGING = DATA / "staging"
    PROCESSED = DATA / "processed"
else:
    STAGING = DATA / "derived" / DERIVED_VERSION / "staging"
    PROCESSED = DATA / "derived" / DERIVED_VERSION / "processed"
