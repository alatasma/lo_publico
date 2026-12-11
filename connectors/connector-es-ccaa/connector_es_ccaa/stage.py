"""Staging de fuentes autonómicas: RAW (CSV/XLSX/JSON) -> filas estándar en Parquet, con privacidad aplicada.

    python -m connector_es_ccaa.stage [source_id|region ...]
Campos estándar (STD): ver README. Mapeo por fuente en sources/*.yaml (`parse`, `mapping`, `process_key`).
Privacidad: NIF de persona física -> seudónimo HMAC (misma clave que Andalucía), nunca el NIF; textos saneados (DNI/NIE enmascarado).
Salida (no sobrescribe): data/derived/ext/ccaa/<PARSER_VERSION>/staging/<source_id>/<period>/<sha12>/rows.parquet
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from connector_es_andalucia.acquire import read_downloads
from connector_es_andalucia.identifiers import classify_nif, is_natural_person_kind, pseudonym, sanitize_code, sanitize_text
from connector_es_andalucia.paths import DATA

from .config import PARSER_VERSION, STAGING, load_sources

TEXT = ["record_id", "file_number", "title", "body_name", "body_tax_id", "contract_type", "procedure", "status", "cpv",
        "execution_place", "province", "lot_id", "url"]
NUM = ["budget_tax_exclusive", "estimated_value", "award_amount_tax_excl", "award_amount_tax_incl"]
DATES = ["award_date", "formalization_date", "publication_date"]
INTS = ["n_tenders"]
BOOLS = ["is_minor"]
SUPPLIER = ["supplier_tax_id", "supplier_name"]
STD = TEXT + NUM + DATES + INTS + BOOLS + SUPPLIER
DATE_FORMATS = ["%d/%m/%Y", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",
                "%d-%m-%Y", "%Y/%m/%d", "%d.%m.%Y", "%Y-%m-%d %H:%M:%S", "%Y%m%d"]


def norm_key(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", s)


def parse_amount(v) -> float | None:
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if re.search(r"\|\||;", str(v)):   # varios importes en una celda: no se interpreta (evita sumar o leer separadores mal)
        return None
    s = re.sub(r"[^\d,.\-]", "", str(v))
    if not s or s in "-.,":
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:   # formato español: una coma = decimal; varias = separador de miles
        s = s.replace(",", ".") if s.count(",") == 1 else s.replace(",", "")
    elif s.count(".") > 1:   # varios puntos = separador de miles
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def parse_date(v, formats: list[str] | None = None) -> dt.date | None:
    if v is None or v == "":
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = str(v).strip()
    if re.fullmatch(r"\d{5}(\.\d+)?", s):   # número de serie de Excel
        return dt.date(1899, 12, 30) + dt.timedelta(days=int(float(s)))
    s = s.replace("Z", "")[:26]
    for f in (formats or []) + DATE_FORMATS:
        try:
            return dt.datetime.strptime(s if "%H" in f or "T" in f else s[:10] if f != "%Y%m%d" else s[:8], f).date()
        except ValueError:
            continue
    return None


def read_table(path: Path, spec: dict) -> tuple[list[str], list[list]]:
    fmt = spec.get("format", "csv")
    data = path.read_bytes()
    if data[:2] == b"PK" and fmt != "xlsx":             # CSV/JSON comprimido en ZIP
        z = zipfile.ZipFile(io.BytesIO(data))
        name = next(n for n in z.namelist() if not n.endswith("/"))
        data = z.read(name)
    if fmt == "csv":
        c = spec.get("csv", {})
        text = None
        for enc in [c.get("encoding")] + ["utf-8-sig", "cp1252", "latin-1"]:
            if not enc:
                continue
            try:
                text = data.decode(enc); break
            except UnicodeDecodeError:
                continue
        delim = c.get("delimiter") or csv.Sniffer().sniff(text[:20000], delimiters=";,\t|").delimiter
        rows = list(csv.reader(io.StringIO(text), delimiter=delim, quotechar=c.get("quotechar", '"')))
        skip = c.get("skip_rows", 0)
        return rows[skip], rows[skip + 1:]
    if fmt in ("xlsx", "xls") and data[:4] == b"\xD0\xCF\x11\xE0":   # OLE2/BIFF: .xls aunque la extensión/formato diga xlsx
        fmt = "xls"
    if fmt == "xls":
        import xlrd
        x = spec.get("xls") or spec.get("xlsx") or {}
        wb = xlrd.open_workbook(file_contents=data)
        ws = wb.sheet_by_index(x.get("sheet", 0)) if isinstance(x.get("sheet", 0), int) else wb.sheet_by_name(x["sheet"])

        def _cell(c):
            if c.ctype == xlrd.XL_CELL_DATE:
                try:
                    return xlrd.xldate_as_datetime(c.value, wb.datemode)
                except Exception:
                    return c.value
            if c.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK, xlrd.XL_CELL_ERROR):
                return None
            return c.value
        it = [[_cell(c) for c in ws.row(i)] for i in range(ws.nrows)]
        h = x.get("header_row", 1) - 1
        return [str(c) if c is not None else "" for c in it[h]], it[h + 1:]
    if fmt == "xlsx":
        import openpyxl
        x = spec.get("xlsx", {})
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        ws = wb.worksheets[x.get("sheet", 0)] if isinstance(x.get("sheet", 0), int) else wb[x["sheet"]]
        ws.reset_dimensions()
        it = list(ws.iter_rows(values_only=True))
        h = x.get("header_row", 1) - 1
        return [str(c) if c is not None else "" for c in it[h]], [list(r) for r in it[h + 1:]]
    if fmt == "json":
        obj = json.loads(data)
        for k in (spec.get("json", {}).get("records_path") or "").split("."):
            if k:
                obj = obj[k]
        flat = [_flatten(r) for r in obj]
        cols = sorted({k for r in flat for k in r})
        return cols, [[r.get(k) for k in cols] for r in flat]
    raise ValueError(fmt)


def _flatten(d, prefix=""):
    out = {}
    for k, v in (d or {}).items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flatten(v, key + "."))
        elif isinstance(v, list):
            out[key] = "; ".join(json.dumps(x, ensure_ascii=False) if isinstance(x, (dict, list)) else str(x) for x in v)
        else:
            out[key] = v
    return out


def resolve(header: list[str], mapping: dict) -> dict:
    """mapping[std] -> índice de columna (acepta nombre o lista de nombres alternativos, sin distinguir mayúsculas/acentos)."""
    idx = {}
    for i, h in enumerate(header):          # columnas repetidas: se usa la PRIMERA aparición (p. ej. Madrid 2022+)
        idx.setdefault(norm_key(h), i)
    out = {}
    for std, m in mapping.items():
        if isinstance(m, dict) and "const" in m:
            out[std] = ("const", m["const"]); continue
        spec = m if isinstance(m, dict) else {"col": m}
        cols = spec["col"] if isinstance(spec["col"], list) else [spec["col"]]
        if spec.get("coalesce"):   # primer valor no vacío entre varias columnas presentes
            found_all = [idx[norm_key(c)] for c in cols if norm_key(c) in idx]
            out[std] = ("coalesce", found_all, spec) if found_all else ("missing", cols)
            continue
        found = next((idx[norm_key(c)] for c in cols if norm_key(c) in idx), None)
        out[std] = ("col", found, spec) if found is not None else ("missing", cols)
    return out


def convert(std: str, raw, spec: dict):
    if raw is None or (isinstance(raw, str) and raw.strip() in ("", "-", "NULL", "null", "None", "N/A", "n/a")):
        return None
    if spec.get("split_regex"):   # celda combinada ('NOMBRE CIF: B123'): se conserva solo el grupo de captura indicado
        m = re.search(spec["split_regex"], str(raw).strip())
        if not m:
            if spec.get("keep_if_no_match"):   # columnas que según el año vienen combinadas o ya separadas
                return convert(std, raw, {k: v for k, v in spec.items() if k != "split_regex"})
            return None
        raw = m.group(spec.get("group", 1))
        if raw is None or str(raw).strip().lower() in ("", "null", "none"):
            return None
    if std in NUM:
        return parse_amount(raw)
    if std in DATES:
        return parse_date(raw, spec.get("formats"))
    if std in INTS:
        a = parse_amount(raw); return int(a) if a is not None else None
    if std in BOOLS:
        tv = [str(x).lower() for x in spec.get("true_values", ["true", "si", "sí", "1", "s", "yes"])]
        return str(raw).strip().lower() in tv or any(t in str(raw).lower() for t in spec.get("true_contains", []))
    s = str(raw).strip()
    if isinstance(raw, float) and raw.is_integer():
        s = str(int(raw))
    return s


LEGAL_FORM = re.compile(r"\b(S\.?\s?L\.?(\s?U\.?)?|S\.?\s?U\.?\s?L\.?|A\.?\s?G\.?|S\.?\s?COOPE?|S\.?\s?A\.?(\s?U\.?)?|S\.?\s?L\.?\s?L\.?|S\.?\s?COOP|SOCIEDAD|LIMITADA|AN[OÓ]NIMA|"
                        r"U\.?\s?T\.?\s?E\.?|UNI[OÓ]N TEMPORAL|FUNDACI[OÓ]N|ASOCIACI[OÓ]N|COOPERATIVA|S\.?\s?C\.?|C\.?\s?B\.?|"
                        r"CONSORCIO|AYUNTAMIENTO|UNIVERSIDAD|GMBH|LTD|INC|S\.?R\.?L|B\.?V\.?|SAS|SLP|S\.?L\.?P)\b", re.I)
MASKED = re.compile(r"(X{3,}|\*{2,}|#{2,})")
SPLIT = re.compile(r"\s*[;|]\s*|\s*/\s*(?=[A-Z0-9])")


def privacy(row: dict) -> dict:
    ids = [t for t in SPLIT.split(row.pop("supplier_tax_id") or "") if t]
    names_raw = row.pop("supplier_name")
    names = [t for t in re.split(r"\s*[;|]\s*", names_raw or "") if t] if names_raw else []
    pub, kinds, ps = [], [], []
    for t in ids:
        v = re.sub(r"[\s\-.]", "", t.upper())
        v = v[2:] if v.startswith("ES") and len(v) > 9 else v
        if re.fullmatch(r"0\d{8}[A-Z]", v):        # DNI con un cero delante (p. ej. Melilla '045282761Q')
            v = v[1:]
        n, k = classify_nif(v)
        if k != "masked_by_source" and MASKED.search(v):   # p. ej. 'XXXXX112F', '***1234**', '####': enmascarado por la fuente
            n, k = v, "masked_by_source"
        if k == "masked_by_source":
            # NIF enmascarado por la fuente: solo se trata como persona jurídica si el nombre lleva forma jurídica explícita
            nm = names[len(kinds)] if len(kinds) < len(names) else (names[0] if names else "")
            k = "masked_legal_entity" if LEGAL_FORM.search(nm or "") else "masked_by_source"
        kinds.append(k)
        if k == "masked_legal_entity":
            pub.append(None); ps.append(None)
        elif is_natural_person_kind(k):
            pub.append(None); ps.append(pseudonym(n or v))
        else:
            pub.append(sanitize_code(n or v)); ps.append(None)
    if len(names) > 1 and len(ids) <= 1:          # varios nombres, un id: se tratan como un único adjudicatario conjunto
        names = ["; ".join(names)]
    row["nif_list_public"] = pub; row["nif_kinds"] = kinds; row["nif_pseudonyms"] = ps
    row["supplier_names"] = [sanitize_text(x) for x in names]
    for k in TEXT:
        if row.get(k):
            row[k] = sanitize_code(row[k]) if k in ("file_number", "record_id", "lot_id") else sanitize_text(row[k])
    return row


SCHEMA = pa.schema([("source_id", pa.string()), ("region", pa.string()), ("period", pa.string()), ("raw_path", pa.string()),
                    ("raw_sha256", pa.string()), ("member", pa.string()), ("record_number", pa.int64()), ("unmapped_issue", pa.string()),
                    *[(k, pa.string()) for k in TEXT], *[(k, pa.float64()) for k in NUM], *[(k, pa.date32()) for k in DATES],
                    *[(k, pa.int64()) for k in INTS], *[(k, pa.bool_()) for k in BOOLS],
                    ("nif_list_public", pa.list_(pa.string())), ("nif_kinds", pa.list_(pa.string())),
                    ("nif_pseudonyms", pa.list_(pa.string())), ("supplier_names", pa.list_(pa.string()))])


def latest_files(source_id: str) -> list[dict]:
    """Último fichero descargado correctamente por periodo (incluye 'sin cambios' que apuntan a un fichero previo)."""
    best = {}
    for d in read_downloads():
        if d.get("source_id") != source_id:
            continue
        path = d.get("local_path") or d.get("previous_path")
        if d.get("status") in ("downloaded", "skipped_unchanged") and path and (DATA.parent / path).is_file():
            best[d["period"]] = {"period": d["period"], "path": path, "sha256": d.get("sha256")}
    return [best[k] for k in sorted(best)]


def stage_source(s: dict) -> list[dict]:
    out = []
    for f in latest_files(s["source_id"]):
        dest = STAGING / s["source_id"] / f["period"] / (f["sha256"] or "nohash")[:12] / "rows.parquet"
        if dest.exists():
            out.append({"period": f["period"], "status": "exists"}); continue
        header, rows = read_table(DATA.parent / f["path"], s["parse"])
        res = resolve(header, s["mapping"])
        missing = sorted(k for k, v in res.items() if v[0] == "missing")
        recs, dropped = [], 0
        nulls = set(s["parse"].get("null_values", []))           # marcadores de 'sin dato' propios de la fuente (p. ej. _U, _Z)
        null_if = s["parse"].get("null_if", [])                  # valores de relleno que no son datos (p. ej. fechas ficticias)
        fd = s["parse"].get("fill_down")   # filas de continuación: heredan campos de la fila anterior con 'trigger' informado
        last = None
        for n, r in enumerate(rows, 1):
            if not any(c not in (None, "") for c in r):
                continue
            row = {}
            for std in STD:
                m = res.get(std)
                if not m or m[0] == "missing":
                    row[std] = None
                elif m[0] == "const":
                    row[std] = m[1]
                elif m[0] == "coalesce":
                    row[std] = next((v for v in (convert(std, r[i] if i < len(r) else None, m[2]) for i in m[1]) if v not in (None, "")), None)
                else:
                    raw = r[m[1]] if m[1] < len(r) else None
                    if nulls and isinstance(raw, str) and raw.strip() in nulls:
                        raw = None
                    row[std] = convert(std, raw, m[2])
            if fd:
                if row.get(fd["trigger"]) in (None, ""):
                    if last is not None:
                        for k in fd["fields"]:
                            if row.get(k) in (None, ""):
                                row[k] = last.get(k)
                        row["unmapped_issue"] = "fila_continuacion"
                else:
                    last = dict(row)
            for rule in null_if:
                if rule.get("periods") and f["period"] not in [str(x) for x in rule["periods"]]:
                    continue
                for k in rule["fields"]:
                    if row.get(k) is not None and re.fullmatch(rule["regex"], str(row[k])):
                        row[k] = None
            issue = row.pop("unmapped_issue", None)
            req = s["parse"].get("require")   # filas inválidas (p. ej. registros partidos por saltos de línea): se descartan y se cuentan
            if req and any(not re.fullmatch(rx, str(row.get(k) or "")) for k, rx in req.items()):
                dropped += 1
                continue
            row = privacy(row)
            row.update(source_id=s["source_id"], region=s["region"], period=f["period"], raw_path=f["path"], raw_sha256=f["sha256"],
                       member=None, record_number=n,
                       unmapped_issue=",".join(x for x in (issue, ",".join(missing)) if x) or None)
            recs.append(row)
        dest.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pylist(recs, schema=SCHEMA), dest.with_suffix(".part"), compression="zstd")
        dest.with_suffix(".part").rename(dest)
        summ = {"source_id": s["source_id"], "period": f["period"], "rows": len(recs), "dropped_invalid_rows": dropped, "header": header[:80],
                "mapping_missing": missing, "parser_version": PARSER_VERSION}
        (dest.parent / "_SUMMARY.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1, default=str))
        out.append({"period": f["period"], "status": "staged", "rows": len(recs), "missing": missing})
        print(s["source_id"], f["period"], len(recs), "filas; sin mapear:", missing, flush=True)
    return out


def main(argv: list[str] | None = None) -> int:
    for s in load_sources((argv if argv is not None else sys.argv[1:]) or None):
        stage_source(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
