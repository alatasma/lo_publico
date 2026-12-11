"""Recover the exact original record behind any staged/processed row.

    python -m connector_es_andalucia.locate --process-id placsp_licitaciones:3f2a...
    python -m connector_es_andalucia.locate --raw data/raw/...zip --member x.atom --position 17
"""
from __future__ import annotations

import argparse
import sys
import zipfile

import duckdb
from lxml import etree

from .codice import ATOM, TOMB
from .paths import DATA, PROCESSED


def original_xml(raw_path: str, member: str, position: int) -> bytes:
    with zipfile.ZipFile(DATA.parent / raw_path) as zf, zf.open(member) as fh:
        for pos, (_, el) in enumerate(etree.iterparse(fh, events=("end",), tag=(f"{{{ATOM}}}entry", f"{{{TOMB}}}deleted-entry"),
                                                      huge_tree=True, resolve_entities=False, no_network=True)):
            if pos == position:
                return etree.tostring(el, pretty_print=True, encoding="utf-8")
            el.clear()
    raise KeyError(f"position {position} not found in {raw_path}!{member}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--process-id")
    ap.add_argument("--raw")
    ap.add_argument("--member")
    ap.add_argument("--position", type=int)
    a = ap.parse_args(argv)
    if a.process_id:
        rows = duckdb.sql(f"""SELECT prov_raw_path, prov_member, prov_position, root_kind
                             FROM read_parquet('{PROCESSED / "andalucia" / "processes" / "*.parquet"}')
                             WHERE process_id = $pid""", params={"pid": a.process_id}).fetchall()
        row = rows[0] if rows else None
        if not row:
            print("process not found", file=sys.stderr)
            return 1
        if row[3] == "junta_menores_csv":
            print(f"CSV record {row[2]} in {row[0]}!{row[1]} (see staging junta_menores rows.parquet raw columns)")
            return 0
        a.raw, a.member, a.position = row[0], row[1], row[2]
    sys.stdout.buffer.write(original_xml(a.raw, a.member, a.position))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
