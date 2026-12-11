"""STAGING -> PROCESSED: first common model (Parquet), Andalucía scope.

Tables written to data/processed/ (see docs/data-dictionary.md):
  entry_versions      every staged occurrence of every in-scope entry (lineage)
  processes           one row per (source_id, entry_id), latest version
  lots, awards, award_suppliers, contracts, contract_events, documents
  organizations       buyers, keyed by strongest identifier available
  suppliers           winners, keyed by valid NIF/CIF; otherwise unresolved
  entity_identifiers  every identifier observed, with validity and source
  validation_errors   rows rejected by the pydantic models (never silently dropped)

No cross-source merging happens here: the same tender published in two feeds
stays as two processes; links between them are proposed in profiling with a
confidence level (ADR-006).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import re
import shutil
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa  # noqa: F401
from .arrowutil import table as arrow_table
import pyarrow.parquet as pq
from pydantic import ValidationError

from .codice import norm_text
from .identifiers import classify_nif, is_natural_person_kind, pseudonym, sanitize_text, split_nifs
from .models import Award, Process
from .paths import NATIONAL, PROCESSED, RECORD_PREFIX, STAGING

log = logging.getLogger("normalize")
_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def h(*parts: Any, n: int = 16) -> str:
    return hashlib.sha256("|".join("" if p is None else str(p) for p in parts).encode()).hexdigest()[:n]


def to_date(s: str | None) -> dt.date | None:
    """ISO date prefix -> date. Impossible dates (e.g. 2025-02-30) -> None."""
    if not s:
        return None
    m = _DATE.match(s.strip())
    if not m:
        return None
    try:
        return dt.date.fromisoformat(m.group(1))
    except ValueError:
        return None


def to_num(a: dict[str, Any] | None) -> tuple[float | None, str | None]:
    if not a or a.get("raw") in (None, ""):
        return None, (a or {}).get("currency")
    try:
        return float(Decimal(a["raw"].replace(",", "."))), a.get("currency")
    except (InvalidOperation, ValueError):
        return None, a.get("currency")


def to_int(s: str | None) -> int | None:
    try:
        return int(Decimal(s)) if s not in (None, "") else None
    except (InvalidOperation, ValueError):
        return None


def to_bool(s: str | None) -> bool | None:
    if s is None:
        return None
    return {"true": True, "false": False, "1": True, "0": False}.get(s.strip().lower())


def first_id(ids: list[dict[str, Any]], scheme: str) -> str | None:
    for i in ids or []:
        if (i.get("scheme") or "").upper() == scheme:
            return i.get("id")
    return None


def org_key(source_id: str, buyer: dict[str, Any]) -> tuple[str | None, str]:
    """(key, basis). Strongest identifier first; name keys are scoped to the source."""
    ids = buyer.get("ids") or []
    dir3 = first_id(ids, "DIR3")
    if dir3:
        return f"org:dir3:{dir3.strip().upper()}", "dir3"
    nif, kind = classify_nif(first_id(ids, "NIF"))
    if nif and kind.endswith("_valid"):
        return f"org:nif:{nif}", "nif"
    plat = first_id(ids, "ID_PLATAFORMA")
    if plat:
        return f"org:placsp:{plat.strip()}", "placsp_platform_id"
    name = norm_text(buyer.get("name"))
    if name:
        parents = "/".join(norm_text(p.get("name")) for p in buyer.get("parents") or [])
        return f"org:name:{source_id}:{h(name, parents)}", "name_in_source"
    return None, "none"


def supplier_key(source_id: str, w: dict[str, Any]) -> tuple[str | None, str, str | None, str]:
    """(key, basis, nif_public, nif_kind). Natural-person NIFs are pseudonymised."""
    for i in w.get("ids") or []:
        if i.get("pseudonym"):   # natural person, already pseudonymised at staging
            return f"sup:person:{i['pseudonym']}", "nif_pseudonymised", None, i.get("kind") or "dni_valid"
    raw = None
    for i in w.get("ids") or []:
        toks = split_nifs(i.get("id"))
        if toks:
            raw = toks[0]
            break
    nif, kind = classify_nif(raw)
    if nif and kind.endswith("_valid"):
        if is_natural_person_kind(kind):
            return f"sup:person:{pseudonym(nif)}", "nif_pseudonymised", None, kind
        return f"sup:nif:{nif}", "nif", nif, kind
    name = norm_text(w.get("name"))
    if name:
        return f"sup:name:{source_id}:{h(name)}", "name_in_source_unresolved", (sanitize_text(nif) if kind != "empty" and not is_natural_person_kind(kind) else None), kind
    return None, "none", None, kind


class Writer:
    def __init__(self, out: Path, batch: int = 200_000):
        self.out, self.batch = out, batch
        self.rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.parts: dict[str, int] = defaultdict(int)
        self.counts: dict[str, int] = defaultdict(int)

    def add(self, table: str, row: dict[str, Any]) -> None:
        self.rows[table].append(row)
        self.counts[table] += 1
        if len(self.rows[table]) >= self.batch:
            self.flush(table)

    def flush(self, table: str | None = None) -> None:
        for t in [table] if table else list(self.rows):
            if not self.rows[t]:
                continue
            d = self.out / t
            d.mkdir(parents=True, exist_ok=True)
            pq.write_table(arrow_table(self.rows[t]), d / f"part-{self.parts[t]:04d}.parquet",
                           compression="zstd")
            self.parts[t] += 1
            self.rows[t] = []


def scope_class(r: dict[str, Any]) -> str:
    if r.get("and_hierarchy") or r.get("and_buyer_postal"):
        return "andalusian_buyer"
    if r.get("and_source_platform"):
        return "junta_platform"
    if NATIONAL and not r.get("and_execution_nuts"):
        return "other_region"
    return "execution_only"


_PROV_CCAA = {"04": "AN", "11": "AN", "14": "AN", "18": "AN", "21": "AN", "23": "AN", "29": "AN", "41": "AN", "22": "AR", "44": "AR",
              "50": "AR", "33": "AS", "07": "IB", "35": "CN", "38": "CN", "39": "CB", "05": "CL", "09": "CL", "24": "CL", "34": "CL",
              "37": "CL", "40": "CL", "42": "CL", "47": "CL", "49": "CL", "02": "CM", "13": "CM", "16": "CM", "19": "CM", "45": "CM",
              "08": "CT", "17": "CT", "25": "CT", "43": "CT", "03": "VC", "12": "VC", "46": "VC", "06": "EX", "10": "EX", "15": "GA",
              "27": "GA", "32": "GA", "36": "GA", "28": "MD", "30": "MC", "31": "NC", "01": "PV", "20": "PV", "48": "PV", "26": "RI",
              "51": "CE", "52": "ML"}
_NUTS2_CCAA = {"ES61": "AN", "ES24": "AR", "ES12": "AS", "ES53": "IB", "ES70": "CN", "ES13": "CB", "ES41": "CL", "ES42": "CM", "ES51": "CT",
               "ES52": "VC", "ES43": "EX", "ES11": "GA", "ES30": "MD", "ES62": "MC", "ES22": "NC", "ES21": "PV", "ES23": "RI", "ES63": "CE",
               "ES64": "ML"}


def region_of(buyer: dict[str, Any], nuts: str | None) -> tuple[str | None, str | None, str | None]:
    """-> (comunidad, provincia INE, base). 1) provincia del código postal del comprador; 2) NUTS2 del lugar de ejecución."""
    addr = buyer.get("address") or {}
    pz = (addr.get("postal_zone") or "").strip()
    cc = (addr.get("country_code") or "ES").upper()
    if cc == "ES" and len(pz) == 5 and pz.isdigit() and pz[:2] in _PROV_CCAA:
        return _PROV_CCAA[pz[:2]], pz[:2], "provincia_comprador"
    if nuts and nuts[:4].upper() in _NUTS2_CCAA:
        return _NUTS2_CCAA[nuts[:4].upper()], None, "nuts_ejecucion"
    return None, None, None


def build(staging: Path, out: Path) -> dict[str, Any]:
    tmp = out.with_name(out.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    con = duckdb.connect()
    con.execute("SET preserve_insertion_order=false")
    andl = str(staging / "codice" / "*" / "*" / "*" / f"{RECORD_PREFIX}-*.parquet")
    idx = str(staging / "codice" / "*" / "*" / "*" / "index-*.parquet")
    con.execute(f"""
        CREATE TABLE v AS
        SELECT source_id, period, raw_path, raw_sha256, member, position, entry_id, updated,
               row_number() OVER (PARTITION BY source_id, entry_id
                                  ORDER BY updated DESC, period DESC, member DESC, position DESC) AS rn,
               count(*) OVER (PARTITION BY source_id, entry_id) AS n_occ,
               count(DISTINCT updated) OVER (PARTITION BY source_id, entry_id) AS n_versions,
               min(updated) OVER (PARTITION BY source_id, entry_id) AS first_seen_updated
        FROM read_parquet('{andl}', union_by_name=true)
    """)
    con.execute(f"""
        CREATE TABLE tomb AS
        SELECT source_id, entry_id, max(deleted_when) AS deleted_when
        FROM read_parquet('{idx}', union_by_name=true) WHERE kind = 'deleted' GROUP BY 1, 2
    """)
    # lineage table, written straight from DuckDB
    (tmp / "entry_versions").mkdir()
    con.execute(f"""
        COPY (SELECT source_id, entry_id, updated, period, raw_path, raw_sha256, member, position,
                     rn = 1 AS is_latest,
                     row_number() OVER (PARTITION BY source_id, entry_id, updated ORDER BY period, member, position) > 1
                         AS is_repeat_of_same_version
              FROM v)
        TO '{tmp / "entry_versions" / "part-0000.parquet"}' (FORMAT parquet, COMPRESSION zstd)
    """)
    w = Writer(tmp)
    orgs: dict[str, dict[str, Any]] = {}
    sups: dict[str, dict[str, Any]] = {}
    idents: dict[tuple[str, str, str], dict[str, Any]] = {}
    verrors = 0

    def ident(entity_key: str, role: str, scheme: str, value: str, source_id: str) -> None:
        norm, kind = (classify_nif(value) if scheme == "NIF" else (value.strip().upper(), "n/a"))
        k = (entity_key, scheme, norm or value)
        if k not in idents:
            natural = is_natural_person_kind(kind)
            idents[k] = {"entity_key": entity_key, "role": role, "scheme": scheme,
                         "value": None if natural else value, "value_normalized": None if natural else norm,
                         "validity": kind, "natural_person": natural, "sources": set()}
        idents[k]["sources"].add(source_id)

    q = con.execute(f"""
        SELECT v.source_id, v.entry_id, v.raw_path, v.raw_sha256, v.member, v.position, v.n_versions,
               v.first_seen_updated, a.record_json, t.deleted_when
        FROM v JOIN read_parquet('{andl}', union_by_name=true) a
          ON a.source_id = v.source_id AND a.raw_sha256 = v.raw_sha256 AND a.member = v.member AND a.position = v.position
        LEFT JOIN tomb t ON t.source_id = v.source_id AND t.entry_id = v.entry_id
        WHERE v.rn = 1
    """)
    n = 0
    while True:
        batch = q.fetchmany(20_000)
        if not batch:
            break
        for (sid, eid, rpath, rsha, member, pos, nver, first_upd, rjson, deleted_when) in batch:
            r = json.loads(rjson)
            n += 1
            pid = f"{sid}:{h(eid)}"
            buyer = r.get("buyer") or {}
            okey, obasis = org_key(sid, buyer)
            proj = r.get("project") or {}
            proc = r.get("process") or {}
            bte, cur1 = to_num(proj.get("budget_tax_exclusive"))
            btot, cur2 = to_num(proj.get("budget_total"))
            est, cur3 = to_num(proj.get("estimated_overall_amount"))
            pub_dates = sorted(d for nt in r.get("notices") or [] for d in (to_date(x) for x in nt.get("issue_dates", [])) if d)
            cpvs = proj.get("cpv") or []
            results = r.get("results") or []
            is_deleted = bool(deleted_when and (deleted_when > (r.get("updated") or "")))
            prow = {
                "process_id": pid, "source_id": sid, "entry_id": eid, "folder_id": r.get("folder_id"),
                "ted_uuid": (r.get("uuid") or "").lower() or None,
                "status_code": r.get("status_code"), "root_kind": r.get("root_kind"), "title": r.get("title"),
                "buyer_org_key": okey, "buyer_name_raw": buyer.get("name"),
                "contract_type_code": proj.get("type_code"), "contract_subtype_code": proj.get("subtype_code"),
                "procedure_code": proc.get("procedure_code"), "urgency_code": proc.get("urgency_code"),
                "budget_tax_exclusive": bte, "budget_total": btot, "estimated_value": est,
                "currency": cur1 or cur2 or cur3, "cpv_main": cpvs[0] if cpvs else None, "cpv_all": cpvs,
                "execution_nuts": ((proj.get("location") or {}).get("nuts_code")),
                "tender_deadline_date": to_date(proc.get("tender_deadline_date")),
                "first_publication_date": pub_dates[0] if pub_dates else None,
                "n_lots": len(r.get("lots") or []), "n_awards": len(results), "n_versions": nver,
                "first_seen_updated": first_upd, "last_updated": r.get("updated"), "is_deleted": is_deleted,
                "link": r.get("link"),
                "and_hierarchy": bool(r.get("and_hierarchy")), "and_buyer_postal": bool(r.get("and_buyer_postal")),
                "and_execution_nuts": bool(r.get("and_execution_nuts")),
                "and_source_platform": bool(r.get("and_source_platform")),
                "scope_class": scope_class(r),
                **(dict(zip(("region_code", "region_province_ine", "region_basis"),
                            region_of(buyer, (proj.get("location") or {}).get("nuts_code")))) if NATIONAL else {}),
                "prov_raw_path": rpath, "prov_raw_sha256": rsha, "prov_member": member, "prov_position": pos,
            }
            try:
                Process(**prow)
                w.add("processes", prow)
            except ValidationError as e:
                verrors += 1
                w.add("validation_errors", {"table": "processes", "key": pid, "error": str(e)[:2000],
                                            "prov_raw_path": rpath, "prov_member": member, "prov_position": pos})
            # buyer organisation
            if okey:
                o = orgs.setdefault(okey, {"org_key": okey, "key_basis": obasis, "names": set(), "sources": set(),
                                           "parents": set(), "postal_zone": None, "city": None,
                                           "n_processes": 0, "type_code": None})
                if buyer.get("name"):
                    o["names"].add(buyer["name"])
                o["sources"].add(sid)
                o["n_processes"] += 1
                if buyer.get("parents"):
                    o["parents"].add(" < ".join(p.get("name") or "" for p in buyer["parents"]))
                addr = buyer.get("address") or {}
                o["postal_zone"] = o["postal_zone"] or addr.get("postal_zone")
                o["city"] = o["city"] or addr.get("city")
                o["type_code"] = o["type_code"] or buyer.get("type_code")
                for i in buyer.get("ids") or []:
                    if i.get("id"):
                        ident(okey, "buyer", (i.get("scheme") or "UNKNOWN").upper(), i["id"], sid)
            # lots
            for lot in r.get("lots") or []:
                lp = lot.get("project") or {}
                lb, lc = to_num(lp.get("budget_tax_exclusive"))
                w.add("lots", {"process_id": pid, "lot_id": lot.get("id"), "name": lp.get("name"),
                               "budget_tax_exclusive": lb, "currency": lc, "cpv_all": lp.get("cpv") or [],
                               "execution_nuts": (lp.get("location") or {}).get("nuts_code")})
            # awards, suppliers, contracts
            for k, tr in enumerate(results):
                aid = f"{pid}:a{k}"
                ate, ac1 = to_num(tr.get("awarded_tax_exclusive"))
                apay, ac2 = to_num(tr.get("awarded_payable"))
                arow = {"award_id": aid, "process_id": pid, "lot_id": tr.get("lot_id"),
                        "result_code": tr.get("result_code"), "award_date": to_date(tr.get("award_date")),
                        "awarded_tax_exclusive": ate, "awarded_payable": apay, "currency": ac1 or ac2,
                        "received_tender_quantity": to_int(tr.get("received_tender_quantity")),
                        "sme_awarded": to_bool(tr.get("sme_awarded")),
                        "contract_id_raw": tr.get("contract_id"),
                        "contract_issue_date": to_date(tr.get("contract_issue_date")),
                        "n_suppliers": len(tr.get("winners") or [])}
                try:
                    Award(**arow)
                    w.add("awards", arow)
                except ValidationError as e:
                    verrors += 1
                    w.add("validation_errors", {"table": "awards", "key": aid, "error": str(e)[:2000],
                                                "prov_raw_path": rpath, "prov_member": member, "prov_position": pos})
                for j, win in enumerate(tr.get("winners") or []):
                    skey, sbasis, nif_pub, nif_kind = supplier_key(sid, win)
                    w.add("award_suppliers", {"award_id": aid, "process_id": pid, "position": j,
                                              "supplier_key": skey, "key_basis": sbasis,
                                              "name_raw": win.get("name"), "nif_public": nif_pub,
                                              "nif_kind": nif_kind, "nuts_code": win.get("nuts_code")})
                    if skey:
                        s = sups.setdefault(skey, {"supplier_key": skey, "key_basis": sbasis, "nif": nif_pub,
                                                   "nif_kind": nif_kind, "names": set(), "sources": set(),
                                                   "n_awards": 0, "natural_person": is_natural_person_kind(nif_kind)})
                        if win.get("name"):
                            s["names"].add(win["name"])
                        s["sources"].add(sid)
                        s["n_awards"] += 1
                        for i in win.get("ids") or []:
                            if i.get("id") and not i.get("pseudonym"):
                                ident(skey, "supplier", (i.get("scheme") or "UNKNOWN").upper(), i["id"], sid)
                if tr.get("contract_id") or tr.get("contract_issue_date"):
                    w.add("contracts", {"contract_key": f"{aid}:c", "award_id": aid, "process_id": pid,
                                        "contract_id_raw": tr.get("contract_id"),
                                        "issue_date": to_date(tr.get("contract_issue_date"))})
                if to_date(tr.get("award_date")):
                    w.add("contract_events", {"process_id": pid, "event_type": "award", "event_date": to_date(tr.get("award_date")),
                                              "detail": tr.get("lot_id"), "ref": aid})
                if to_date(tr.get("contract_issue_date")):
                    w.add("contract_events", {"process_id": pid, "event_type": "formalization",
                                              "event_date": to_date(tr.get("contract_issue_date")),
                                              "detail": tr.get("contract_id"), "ref": aid})
            for nt in r.get("notices") or []:
                for d in nt.get("issue_dates") or []:
                    w.add("contract_events", {"process_id": pid, "event_type": f"notice:{nt.get('notice_type_code')}",
                                              "event_date": to_date(d), "detail": nt.get("media"), "ref": None})
            for m in r.get("modifications") or []:
                ma, _ = to_num(m.get("modification_amount"))
                w.add("contract_events", {"process_id": pid, "event_type": "modification", "event_date": None,
                                          "detail": json.dumps({"id": m.get("id"), "contract_id": m.get("contract_id"),
                                                                "amount": ma}, ensure_ascii=False), "ref": m.get("id")})
            if is_deleted:
                w.add("contract_events", {"process_id": pid, "event_type": "deleted_from_feed",
                                          "event_date": to_date(deleted_when), "detail": deleted_when, "ref": None})
            for d in r.get("documents") or []:
                w.add("documents", {"process_id": pid, **d})
        log.info("normalized %d processes", n)

    # ---------------------------------------------------------------- Junta: contratación menor (CSV)
    # Observed: ID_EXPEDIENTE is reused for different contracts and one expediente
    # may have one row per awardee. Process key = (ID_EXPEDIENTE, NUM_EXPEDIENTE,
    # ORGANO); every row of the latest yearly file that contains the key is one
    # award; rows from earlier files are kept as lineage only.
    jm = staging / "junta_menores"
    if any(jm.glob("*/*/rows.parquet")):
        jglob = str(jm / "*" / "*" / "rows.parquet")
        con.execute(f"""
            CREATE TABLE jm AS
            WITH r AS (
              SELECT *, orig_id_expediente || '|' || coalesce(orig_num_expediente, '') || '|' ||
                        coalesce(orig_organo_contratacion, '') AS pkey
              FROM read_parquet('{jglob}', union_by_name=true)
              WHERE NOT malformed AND coalesce(orig_id_expediente, '') <> '')
            SELECT *, period = max(period) OVER (PARTITION BY pkey) AS in_latest,
                   count(DISTINCT period) OVER (PARTITION BY pkey) AS n_periods,
                   row_number() OVER (PARTITION BY pkey, period, coalesce(orig_nif_adjudicatario,''),
                                      coalesce(importe_sin_iva, -1), coalesce(orig_titulo,'') ORDER BY record_number) > 1
                     AS is_exact_repeat
            FROM r
        """)
        con.execute(f"""
            COPY (SELECT source_id, pkey AS entry_id, period AS updated, period, raw_path, raw_sha256,
                         member, record_number AS position, in_latest AND NOT is_exact_repeat AS is_latest,
                         is_exact_repeat AS is_repeat_of_same_version
                  FROM jm) TO '{tmp / "entry_versions" / "part-junta-menores.parquet"}' (FORMAT parquet, COMPRESSION zstd)
        """)
        cols = [c[0] for c in con.execute("SELECT * FROM jm LIMIT 0").description]
        cur = con.execute("SELECT * FROM jm WHERE in_latest AND NOT is_exact_repeat ORDER BY pkey, record_number")
        nj, cur_key, group = 0, None, []

        def emit(rows: list[dict[str, Any]]) -> None:
            nonlocal nj, verrors
            r0 = rows[0]
            nj += 1
            sid, eid = r0["source_id"], r0["pkey"]
            pid = f"{sid}:{h(eid)}"
            oname = r0.get("orig_organo_contratacion")
            okey = f"org:name:{sid}:{h(norm_text(oname))}" if oname else None
            nuts = r0.get("orig_lugar_ejecucion_codigo") or None
            prow = {
                "process_id": pid, "source_id": sid, "entry_id": eid, "folder_id": r0.get("orig_num_expediente") or None,
                "ted_uuid": None,
                "status_code": r0.get("orig_estado") or None, "root_kind": "junta_menores_csv",
                "title": r0.get("orig_titulo") or None, "buyer_org_key": okey, "buyer_name_raw": oname,
                "contract_type_code": r0.get("orig_tipo_contrato") or None, "contract_subtype_code": None,
                "procedure_code": r0.get("orig_procedimiento_adjudicacion") or None, "urgency_code": None,
                "budget_tax_exclusive": None, "budget_total": None, "estimated_value": r0.get("valor_estimado"),
                "currency": "EUR", "cpv_main": None, "cpv_all": [], "execution_nuts": nuts,
                "tender_deadline_date": None, "first_publication_date": None,
                "n_lots": 0, "n_awards": len(rows), "n_versions": r0["n_periods"],
                "first_seen_updated": None, "last_updated": r0["period"], "is_deleted": False, "link": None,
                "and_hierarchy": False, "and_buyer_postal": False,
                "and_execution_nuts": bool(nuts and nuts.upper().startswith("ES61")), "and_source_platform": True,
                "scope_class": "junta_platform",
                "prov_raw_path": r0["raw_path"], "prov_raw_sha256": r0["raw_sha256"], "prov_member": r0["member"],
                "prov_position": r0["record_number"],
            }
            try:
                Process(**prow)
            except ValidationError as e:
                verrors += 1
                w.add("validation_errors", {"table": "processes", "key": pid, "error": str(e)[:2000],
                                            "prov_raw_path": r0["raw_path"], "prov_member": r0["member"],
                                            "prov_position": r0["record_number"]})
                return
            w.add("processes", prow)
            if okey:
                o = orgs.setdefault(okey, {"org_key": okey, "key_basis": "name_in_source", "names": set(), "sources": set(),
                                           "parents": set(), "postal_zone": None, "city": None, "n_processes": 0,
                                           "type_code": None})
                o["names"].add(oname)
                o["sources"].add(sid)
                o["n_processes"] += 1
            for k, r in enumerate(rows):
                aid = f"{pid}:a{k}"
                adate, fdate = r.get("fecha_adjudicacion"), r.get("fecha_formalizacion")
                kinds = list(r.get("nif_kinds") or [])
                public = list(r.get("nif_list_public") or [])
                names = list(r.get("adjudicatario_names") or [])
                w.add("awards", {"award_id": aid, "process_id": pid, "lot_id": None,
                                 "result_code": r.get("orig_estado") or None, "award_date": adate,
                                 "awarded_tax_exclusive": r.get("importe_sin_iva"), "awarded_payable": r.get("importe_con_iva"),
                                 "currency": "EUR", "received_tender_quantity": to_int(r.get("orig_num_licitadores_presentados")),
                                 "sme_awarded": None, "contract_id_raw": None, "contract_issue_date": fdate,
                                 "n_suppliers": max(len(kinds), 1 if names else 0)})
                if adate:
                    w.add("contract_events", {"process_id": pid, "event_type": "award", "event_date": adate, "detail": None, "ref": aid})
                if fdate:
                    w.add("contract_events", {"process_id": pid, "event_type": "formalization", "event_date": fdate, "detail": None, "ref": aid})
                    w.add("contracts", {"contract_key": f"{aid}:c", "award_id": aid, "process_id": pid,
                                        "contract_id_raw": None, "issue_date": fdate})
                pseudos = list(r.get("nif_pseudonyms") or [])
                pub_iter = iter(public)
                for j in range(max(len(kinds), 1 if names else 0)):
                    kind = kinds[j] if j < len(kinds) else "empty"
                    name = names[j] if j < len(names) else (names[0] if names else None)
                    if is_natural_person_kind(kind):
                        # keyed pseudonym computed at staging (same person -> same key)
                        ps = pseudos[j] if j < len(pseudos) else None
                        skey = f"sup:person:{ps}" if ps else f"sup:person:{h('row', r['raw_sha256'], r['record_number'], j)}"
                        sbasis, nif_pub = ("nif_pseudonymised" if ps else "nif_withheld_unlinkable"), None
                    else:
                        nif = next(pub_iter, None)
                        skey, sbasis, nif_pub, kind = supplier_key(sid, {"name": name, "ids": [{"scheme": "NIF", "id": nif}] if nif else []})
                    w.add("award_suppliers", {"award_id": aid, "process_id": pid, "position": j, "supplier_key": skey,
                                              "key_basis": sbasis, "name_raw": name, "nif_public": nif_pub,
                                              "nif_kind": kind, "nuts_code": None})
                    if skey:
                        sp = sups.setdefault(skey, {"supplier_key": skey, "key_basis": sbasis, "nif": nif_pub, "nif_kind": kind,
                                                    "names": set(), "sources": set(), "n_awards": 0,
                                                    "natural_person": is_natural_person_kind(kind)})
                        if name:
                            sp["names"].add(name)
                        sp["sources"].add(sid)
                        sp["n_awards"] += 1
                        if nif_pub:
                            ident(skey, "supplier", "NIF", nif_pub, sid)

        while True:
            batch = cur.fetchmany(50_000)
            if not batch:
                break
            for t in batch:
                r = dict(zip(cols, t))
                if r["pkey"] != cur_key and group:
                    emit(group)
                    group = []
                cur_key = r["pkey"]
                group.append(r)
        if group:
            emit(group)
        log.info("normalized %d junta_menores processes", nj)

    # ---------------------------------------------------------------- TED: kept as notices (no forced mapping)
    ted = staging / "ted" / "notices.parquet"
    if ted.exists():
        (tmp / "ted_notices").mkdir(exist_ok=True)
        con.execute(f"""COPY (SELECT * EXCLUDE (fields_json) FROM read_parquet('{ted}'))
                        TO '{tmp / "ted_notices" / "part-0000.parquet"}' (FORMAT parquet, COMPRESSION zstd)""")

    for o in orgs.values():
        w.add("organizations", {**o, "names": sorted(o["names"]), "sources": sorted(o["sources"]),
                                "parents": sorted(o["parents"])})
    for s in sups.values():
        w.add("suppliers", {**s, "names": sorted(s["names"]), "sources": sorted(s["sources"])})
    for i in idents.values():
        w.add("entity_identifiers", {**i, "sources": sorted(i["sources"])})
    w.flush()
    if out.exists():
        shutil.rmtree(out)
    tmp.rename(out)
    summary = {"processes_seen": n, "validation_errors": verrors, "rows": dict(w.counts)}
    (out / "_SUMMARY.json").write_text(json.dumps(summary, indent=2))
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the processed common model from staging.")
    ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    s = build(STAGING, PROCESSED / "andalucia")
    log.info("done: %s", s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
