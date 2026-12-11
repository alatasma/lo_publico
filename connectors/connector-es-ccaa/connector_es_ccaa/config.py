from __future__ import annotations

import sys
from pathlib import Path

import yaml

PKG = Path(__file__).resolve().parents[1]
ROOT = PKG.parents[1]
sys.path.insert(0, str(ROOT / "connectors" / "connector-es-andalucia"))
from connector_es_andalucia.paths import DATA  # noqa: E402

SOURCES_DIR = PKG / "sources"
PARSER_VERSION = "ccaa-flat-0.2.0"
STAGING = DATA / "derived" / "ext" / "ccaa" / PARSER_VERSION / "staging"
PROCESSED = DATA / "derived" / "ext" / "ccaa" / PARSER_VERSION / "processed"
RAW_DIR = "ccaa"     # data/raw/ccaa/<source_id>/<period>/<stamp>/<fichero>


def load_sources(only: list[str] | None = None) -> list[dict]:
    out = []
    for f in sorted(SOURCES_DIR.glob("*.yaml")):
        s = yaml.safe_load(f.read_text())
        s["_file"] = f.name
        if not only or s["source_id"] in only or s["region"] in only:
            out.append(s)
    return out
