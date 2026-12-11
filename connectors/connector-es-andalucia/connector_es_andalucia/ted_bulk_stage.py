"""Staging del histórico XML de TED (paquetes mensuales 2016–2023, esquemas TED_EXPORT R2.0.8/R2.0.9).

Lee cada paquete RAW en flujo (tarfile 'r|gz', sin extraer a disco). Conserva los anuncios con algún código NUTS ES61*
(ejecución, poder adjudicador o adjudicatario) o con país ES y código postal andaluz (04,11,14,18,21,23,29,41) del comprador.
Solo se toma el formulario ORIGINAL (no las traducciones). Minimización: no se extraen contactos (persona de contacto,
teléfono, fax, email, URL); los NIF de persona física se sustituyen por seudónimo HMAC y los textos libres se sanean.

Salida (versión de parser en la ruta; no sobrescribe): data/derived/ext/ted_bulk/<PARSER_VERSION>/<YYYY-MM>/notices.parquet
"""
from __future__ import annotations

import hashlib
import json
import re
import tarfile
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from lxml import etree

from .identifiers import classify_nif, is_natural_person_kind, pseudonym, sanitize_code, sanitize_text
from .paths import DATA

PARSER_VERSION = "ted-bulk-0.1.1"
RAW = DATA / "raw" / "ted" / "ted_bulk_monthly"
OUT = DATA / "derived" / "ext" / "ted_bulk" / PARSER_VERSION
AND_POSTAL = re.compile(r"^(04|11|14|18|21|23|29|41)\d{3}$")
SKIP = {"CONTACT_POINT", "PHONE", "FAX", "E_MAIL", "URL", "URL_GENERAL", "URL_BUYER", "URL_PARTICIPATION", "URL_DOCUMENT",
        "URL_TOOL", "IA_URL_GENERAL", "IA_URL_ETENDERING", "ATTENTION"}


def ln(el) -> str:
    return etree.QName(el).localname if isinstance(el.tag, str) else ""


def first(node, *names):
    for el in node.iter():
        if ln(el) in names:
            return el
    return None


def text(el) -> str | None:
    if el is None:
        return None
    t = " ".join(x.strip() for x in el.itertext() if x.strip())
    return t or None


def party_id(raw: str | None) -> tuple[str | None, str | None, str | None]:
    """-> (ids_publicos | None, tipos, seudonimos | None). Un campo puede traer varios identificadores (p. ej. UTE: "B…; 1234…"):
    se trata cada uno; persona física -> seudónimo y nunca el identificador (corrección 0.1.1)."""
    if not raw:
        return None, None, None
    pubs, kinds, ps = [], [], []
    for tok in re.split(r"[;,/|]+|\s+[yY-]\s+|\s{2,}", raw.upper()):
        v = re.sub(r"[\s\-.]", "", tok)
        if not v:
            continue
        v = v[2:] if v.startswith("ES") and len(v) > 9 else v
        norm, kind = classify_nif(v)
        kinds.append(kind)
        if is_natural_person_kind(kind):
            ps.append(pseudonym(norm or v))
        else:
            pubs.append(sanitize_text(sanitize_code(norm or v)))
    return (";".join(pubs) or None), (";".join(kinds) or None), (";".join(ps) or None)


def parse_notice(b: bytes) -> dict | None:
    root = etree.fromstring(b, parser=etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True))
    nuts_all = [el.get("CODE") for el in root.iter() if "NUTS" in ln(el) and el.get("CODE")]
    fs = first(root, "FORM_SECTION")
    forms = [f for f in fs if isinstance(f.tag, str)] if fs is not None else []
    form = next((f for f in forms if f.get("CATEGORY") == "ORIGINAL"), forms[0] if forms else None)
    if form is None:
        return None
    cb = first(form, "ADDRESS_CONTRACTING_BODY", "CA_CE_CONCESSIONAIRE_PROFILE", "NAME_ADDRESSES_CONTACT_CONTRACT_AWARD",
               "CONTRACTING_AUTHORITY_INFORMATION", "CONTRACTING_BODY")
    b_postal = text(first(cb, "POSTAL_CODE")) if cb is not None else None
    b_country = (first(cb, "COUNTRY").get("VALUE") if cb is not None and first(cb, "COUNTRY") is not None else None)
    es61 = any(c.startswith("ES61") for c in nuts_all)
    and_postal = b_country == "ES" and bool(b_postal and AND_POSTAL.match(b_postal.strip()))
    if not (es61 or and_postal):
        return None
    cd = first(root, "CODED_DATA_SECTION")
    nd = first(cd, "NOTICE_DATA") if cd is not None else None
    codif = first(cd, "CODIF_DATA") if cd is not None else None
    b_id, b_kind, b_ps = party_id(text(first(cb, "NATIONALID")) if cb is not None else None)
    contractors = [el for el in form.iter() if ln(el) in ("CONTRACTOR", "ECONOMIC_OPERATOR_NAME_ADDRESS")]
    w_names, w_ids, w_kinds, w_ps = [], [], [], []
    for c in contractors:
        nm = text(first(c, "OFFICIALNAME"))
        i, k, p = party_id(text(first(c, "NATIONALID")))
        w_names.append(sanitize_text(nm)); w_ids.append(i); w_kinds.append(k); w_ps.append(p)
    vt = first(form, "VAL_TOTAL")
    if vt is None:   # R2.0.8: valor final total en TOTAL_FINAL_VALUE/…/VALUE_COST
        tfv = first(form, "TOTAL_FINAL_VALUE")
        vt = first(tfv, "VALUE_COST") if tfv is not None else None
    vt_cur = vt.get("CURRENCY") if vt is not None else None
    if vt is not None and vt_cur is None and vt.getparent() is not None:
        vt_cur = vt.getparent().get("CURRENCY")
    sv = root.get("VERSION") or form.get("VERSION")
    if not sv:
        m = re.search(r"/(R[\d.]+S\d+\.E\d+)", root.get("{http://www.w3.org/2001/XMLSchema-instance}schemaLocation") or "")
        sv = m.group(1) if m else None
    refs = sorted({text(el) for el in root.iter() if ln(el) in ("NO_DOC_OJS", "NOTICE_NUMBER_OJ") and el.getparent() is not None
                   and ln(el.getparent()) in ("REF_NOTICE", "PROCEDURE", "PREVIOUS_PUBLICATION_INFORMATION_NOTICE_F3",
                                              "PREVIOUS_PUBLICATION_EXISTS_F3", "CNT_NOTICE_INFORMATION")} - {None})

    def code(tag):
        el = first(codif, tag) if codif is not None else None
        return el.get("CODE") if el is not None else None
    return {
        "doc_id": root.get("DOC_ID"), "schema_version": sv, "edition": root.get("EDITION"),
        "publication_number": text(first(nd, "NO_DOC_OJS")) if nd is not None else None,
        "publication_date": text(first(cd, "DATE_PUB")) if cd is not None else None,
        "document_type": code("TD_DOCUMENT_TYPE"), "contract_nature": code("NC_CONTRACT_NATURE"), "procedure": code("PR_PROC"),
        "authority_type": code("AA_AUTHORITY_TYPE"), "form": form.get("FORM") or ln(form), "form_element": ln(form),
        "buyer_name": sanitize_text(text(first(cb, "OFFICIALNAME"))) if cb is not None else None,
        "buyer_id": b_id, "buyer_id_kind": b_kind, "buyer_id_pseudonym": b_ps,
        "buyer_town": text(first(cb, "TOWN")) if cb is not None else None, "buyer_postal": b_postal, "buyer_country": b_country,
        "nuts_codes": sorted(set(nuts_all)), "es61": es61, "and_buyer_postal": and_postal,
        "reference_number": sanitize_code(text(first(form, "REFERENCE_NUMBER", "FILE_REFERENCE_NUMBER"))),
        "title": sanitize_text(text(first(oc if (oc := first(form, "OBJECT_CONTRACT", "OBJECT_CONTRACT_INFORMATION")) is not None else form,
                                          "TITLE", "TITLE_CONTRACT"))),
        "cpv_main": (first(form, "CPV_CODE").get("CODE") if first(form, "CPV_CODE") is not None else None),
        "val_total": text(vt), "val_total_currency": vt_cur,
        "contract_numbers": sorted({sanitize_code(text(el)) for el in form.iter() if ln(el) == "CONTRACT_NO"} - {None}),
        "ref_notices": refs,
        "winner_names": w_names, "winner_ids": w_ids, "winner_id_kinds": w_kinds, "winner_id_pseudonyms": w_ps,
    }


SCHEMA = pa.schema([("source_id", pa.string()), ("period", pa.string()), ("raw_path", pa.string()), ("raw_sha256", pa.string()),
                    ("member", pa.string()), ("position", pa.int64()), ("parse_error", pa.string()),
                    *[(k, pa.string()) for k in ["doc_id", "schema_version", "edition", "publication_number", "publication_date",
                      "document_type", "contract_nature", "procedure", "authority_type", "form", "form_element", "buyer_name",
                      "buyer_id", "buyer_id_kind", "buyer_id_pseudonym", "buyer_town", "buyer_postal", "buyer_country",
                      "reference_number", "title", "cpv_main", "val_total", "val_total_currency"]],
                    ("nuts_codes", pa.list_(pa.string())), ("es61", pa.bool_()), ("and_buyer_postal", pa.bool_()),
                    ("contract_numbers", pa.list_(pa.string())), ("ref_notices", pa.list_(pa.string())),
                    ("winner_names", pa.list_(pa.string())), ("winner_ids", pa.list_(pa.string())),
                    ("winner_id_kinds", pa.list_(pa.string())), ("winner_id_pseudonyms", pa.list_(pa.string()))])


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def stage_one(pkg: Path, period: str) -> dict:
    dest = OUT / period / "notices.parquet"
    if dest.exists():
        return {"period": period, "status": "exists"}
    t0, rows, n, errors = time.time(), [], 0, 0
    sha, rel = sha256(pkg), str(pkg.relative_to(DATA.parent))
    with tarfile.open(pkg, "r|gz") as tf:
        for m in tf:
            if not (m.isfile() and m.name.endswith(".xml")):
                continue
            n += 1
            b = tf.extractfile(m).read()
            if b"ES61" not in b and b"<COUNTRY VALUE=\"ES\"" not in b:
                continue
            base = {"source_id": "ted_bulk_monthly", "period": period, "raw_path": rel, "raw_sha256": sha, "member": m.name,
                    "position": n}
            try:
                r = parse_notice(b)
            except Exception as ex:  # noqa: BLE001 - se registra, no se oculta
                errors += 1
                rows.append({**base, "parse_error": f"{type(ex).__name__}: {str(ex)[:200]}"})
                continue
            if r:
                rows.append({**base, "parse_error": None, **r})
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), tmp, compression="zstd")
    tmp.rename(dest)
    summ = {"period": period, "status": "staged", "raw_sha256": sha, "xml_members": n, "kept": len(rows), "parse_errors": errors,
            "seconds": round(time.time() - t0, 1), "parser_version": PARSER_VERSION}
    (OUT / period / "_SUMMARY.json").write_text(json.dumps(summ, indent=1))
    return summ


def stage() -> None:
    for d in sorted(RAW.iterdir()) if RAW.exists() else []:
        pkgs = sorted(p for p in d.glob("*/*") if p.is_file() and not p.name.endswith(".part"))
        if pkgs:
            print(stage_one(pkgs[-1], d.name), flush=True)   # la descarga más reciente del periodo
