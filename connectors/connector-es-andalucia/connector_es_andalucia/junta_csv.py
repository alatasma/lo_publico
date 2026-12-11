"""RAW Junta 'Contratación menor' CSV -> STAGING Parquet.

Observed format (2018 and 2026 files, verified 2026-12-08):
- latin-1, '|' separator, header row, CRLF record terminator;
- fields right-padded with spaces (fixed width), no quoting convention
  (double quotes are literal text);
- free-text fields may contain bare LF, so we split records on CRLF only;
- dates ISO-8601 with offset (2018) or dd/mm/yyyy (2026); decimals '.' or ','.

Every staged row keeps the original strings (`orig_*`), the physical record
number and the raw file hash. Rows whose column count is wrong are kept with
`malformed=True` (never dropped).
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import logging
import re
import zipfile
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterator

import pyarrow as pa  # noqa: F401
from .arrowutil import table as arrow_table
import pyarrow.parquet as pq

from .acquire import read_downloads
from .identifiers import classify_nif, is_natural_person_kind, pseudonym, sanitize_code, sanitize_text, split_nifs
from .paths import DATA, STAGING

log = logging.getLogger("junta_csv")
PARSER_VERSION = "junta-menores-0.4.1"
EXPECTED = ["ID_EXPEDIENTE", "ORGANO_CONTRATACION", "NUM_EXPEDIENTE", "TITULO", "DESCRIPCION", "TIPO_CONTRATO",
            "PROCEDIMIENTO_ADJUDICACION", "DURACION_CONTRATO", "DURACION_MEDIDA", "LUGAR_EJECUCION_CODIGO",
            "LUGAR_EJECUCION_DENOMINACION", "VALOR_ESTIMADO", "IMPORTE_ADJUDICACION_SIN_IVA",
            "IMPORTE_ADJUDICACION_CON_IVA", "FINANCIACION_EUROPEA", "FINANCIADO_POR", "TASA_COFINANCIACION",
            "NUM_LICITADORES_PRESENTADOS", "NIF_ADJUDICATARIO", "ADJUDICATARIO_DENOMINACION",
            "FECHA_ADJUDICACION", "FECHA_FORMALIZACION", "ESTADO"]
_DNI_LIKE = re.compile(r"\b(?:\d{8}|[XYZ]\d{7})[A-Z]\b")
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})")
_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def parse_date(s: str | None) -> dt.date | None:
    if not s:
        return None
    s = s.strip()
    try:
        if m := _ISO.match(s):
            return dt.date(int(m[1]), int(m[2]), int(m[3]))
        if m := _DMY.match(s):
            return dt.date(int(m[3]), int(m[2]), int(m[1]))
    except ValueError:
        return None
    return None


def parse_amount(s: str | None) -> float | None:
    if not s or not s.strip():
        return None
    v = s.strip().replace(" ", "")
    if "," in v and "." in v:          # 1.234,56
        v = v.replace(".", "").replace(",", ".")
    elif "," in v:                     # 1234,56
        v = v.replace(",", ".")
    try:
        return float(Decimal(v))
    except InvalidOperation:
        return None


def iter_records(data: bytes) -> Iterator[tuple[int, list[str], str]]:
    text = data.decode("latin-1")
    recs = text.split("\r\n")
    if recs and recs[-1] == "":
        recs.pop()
    for i, rec in enumerate(recs):
        yield i, rec.split("|"), rec


def read_payload(path: Path) -> tuple[str, bytes]:
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if len(names) != 1:
                raise ValueError(f"expected exactly one CSV in {path.name}, found {names}")
            return names[0], zf.read(names[0])
    return path.name, path.read_bytes()


def stage_file(rec: dict[str, Any], force: bool = False) -> dict[str, Any]:
    raw = DATA.parent / rec["local_path"]
    out_dir = STAGING / "junta_menores" / rec["period"] / rec["sha256"][:12]
    marker = out_dir / "_SUCCESS.json"
    if marker.exists() and not force and json.loads(marker.read_text()).get("parser_version") == PARSER_VERSION:
        return {"skipped": True, **json.loads(marker.read_text())}
    out_dir.mkdir(parents=True, exist_ok=True)
    member, data = read_payload(raw)
    rows: list[dict[str, Any]] = []
    header: list[str] | None = None
    counts = {"records": 0, "malformed": 0, "embedded_lf": 0}
    for i, fields, line in iter_records(data):
        if i == 0:
            header = [f.strip().lstrip("﻿") for f in fields]
            continue
        counts["records"] += 1
        ok = header is not None and len(fields) == len(header)
        if "\n" in line:
            counts["embedded_lf"] += 1
        vals = {h: (fields[k].strip() if ok else None) for k, h in enumerate(header or [])}
        tokens = split_nifs(vals.get("NIF_ADJUDICATARIO")) if ok else []
        classified = [classify_nif(t) for t in tokens]
        kinds = [k for _, k in classified]
        natural_flags = [is_natural_person_kind(k) for k in kinds]
        public = [n for (n, k), nat in zip(classified, natural_flags) if not nat]
        natural = any(natural_flags)
        nif, kind = (classified[0] if classified else (None, "empty"))
        row = {
            "source_id": rec["source_id"], "period": rec["period"], "raw_path": rec["local_path"],
            "raw_sha256": rec["sha256"], "member": member, "record_number": i, "malformed": not ok,
            "raw_line": None if ok else line,
            **{f"orig_{h.lower()}": (v if h in ("ID_EXPEDIENTE", "NIF_ADJUDICATARIO") else
                                    sanitize_code(v) if h == "NUM_EXPEDIENTE" else sanitize_text(v))
               for h, v in vals.items()},
            "importe_sin_iva": parse_amount(vals.get("IMPORTE_ADJUDICACION_SIN_IVA")) if ok else None,
            "importe_con_iva": parse_amount(vals.get("IMPORTE_ADJUDICACION_CON_IVA")) if ok else None,
            "valor_estimado": parse_amount(vals.get("VALOR_ESTIMADO")) if ok else None,
            "fecha_adjudicacion": parse_date(vals.get("FECHA_ADJUDICACION")) if ok else None,
            "fecha_formalizacion": parse_date(vals.get("FECHA_FORMALIZACION")) if ok else None,
            "nif_normalized": None if (kinds and natural_flags[0]) else nif, "nif_kind": kind,
            "nif_natural_person": natural, "nif_list_public": public, "nif_kinds": kinds,
            "nif_pseudonyms": [pseudonym(n or t) if nat else None
                               for (n, _), t, nat in zip(classified, tokens, natural_flags)],
            "n_nif_tokens": len(tokens),
            "adjudicatario_names": [sanitize_text(t.strip()) for t in (vals.get("ADJUDICATARIO_DENOMINACION") or "").split(";") if t.strip()] if ok else [],
        }
        if natural and ok:
            # minimisation: DNI/NIE of natural persons are not copied to staging in clear
            row["orig_nif_adjudicatario"] = ";".join("[PERSONA_FISICA]" if nat else t
                                                     for t, nat in zip(tokens, natural_flags))
        if not ok and row["raw_line"]:
            # malformed rows keep the raw line, minus anything that looks like a DNI/NIE
            row["raw_line"] = _DNI_LIKE.sub("[PERSONA_FISICA]", row["raw_line"])
        if not ok:
            counts["malformed"] += 1
        rows.append(row)
    pq.write_table(arrow_table(rows), out_dir / "rows.parquet", compression="zstd")
    summary = {"source_id": rec["source_id"], "period": rec["period"], "raw_path": rec["local_path"],
               "raw_sha256": rec["sha256"], "parser_version": PARSER_VERSION, "member": member,
               "header": header, "header_matches_expected": header == EXPECTED, **counts}
    marker.write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Stage Junta 'contratación menor' CSV files.")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    todo = {r["sha256"]: r for r in read_downloads()
            if r.get("source_id") == "junta_menores" and r.get("status") == "downloaded"
            and r.get("validation_status") in ("valid",)}
    for r in sorted(todo.values(), key=lambda x: x["period"]):
        s = stage_file(r, a.force)
        log.info("%s %s records=%s malformed=%s embedded_lf=%s header_ok=%s", r["period"],
                 "skip" if s.get("skipped") else "done", s["records"], s["malformed"], s["embedded_lf"],
                 s["header_matches_expected"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
