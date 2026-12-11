"""Normalización de las filas estándar autonómicas al modelo común (mismo esquema que data/derived/v3/processed).

    python -m connector_es_ccaa.normalize
- Proceso = clave configurada (`process_key`, campos estándar) dentro de la fuente; la clave se toma del periodo más reciente que la
  contiene (las apariciones anteriores quedan como linaje en entry_versions). Cada fila del periodo vigente = un resultado.
- Órgano: por NIF válido si la fuente lo da (org:nif:…), si no por nombre dentro de la fuente (org:name:<fuente>:<hash>). No se fusiona.
- Proveedor: NIF válido -> sup:nif:…; persona física -> sup:person:<seudónimo>; sin NIF -> sup:name:<fuente>:<hash>.
- Columnas extra respecto a v3: region_code, province_ine (procesos).
Salida (no sobrescribe; carpeta nueva por versión): data/derived/ext/ccaa/<PARSER_VERSION>/processed/<tabla>/part-0.parquet
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from connector_es_andalucia.identifiers import is_natural_person_kind

from .stage import LEGAL_FORM

from .config import PARSER_VERSION, PROCESSED, STAGING, load_sources

PROVINCES = {}   # nombre normalizado o código -> INE (se carga de lp_ref vía fichero estático)
PROV_NAMES = {"04": "almeria", "11": "cadiz", "14": "cordoba", "18": "granada", "21": "huelva", "23": "jaen", "29": "malaga", "41": "sevilla",
              "22": "huesca", "44": "teruel", "50": "zaragoza", "33": "asturias", "07": "illesbalears balears baleares", "35": "laspalmas",
              "38": "santacruzdetenerife tenerife", "39": "cantabria", "05": "avila", "09": "burgos", "24": "leon", "34": "palencia",
              "37": "salamanca", "40": "segovia", "42": "soria", "47": "valladolid", "49": "zamora", "02": "albacete", "13": "ciudadreal",
              "16": "cuenca", "19": "guadalajara", "45": "toledo", "08": "barcelona", "17": "girona gerona", "25": "lleida lerida",
              "43": "tarragona", "03": "alicante alacant", "12": "castellon castello", "46": "valencia", "06": "badajoz", "10": "caceres",
              "15": "acoruna coruna", "27": "lugo", "32": "ourense orense", "36": "pontevedra", "28": "madrid", "30": "murcia",
              "31": "navarra nafarroa", "01": "araba alava", "20": "gipuzkoa guipuzcoa", "48": "bizkaia vizcaya", "26": "larioja",
              "51": "ceuta", "52": "melilla"}
for code, names in PROV_NAMES.items():
    for n in names.split():
        PROVINCES[n] = code


def nk(s) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower())


def h(*parts, n=16) -> str:
    return hashlib.sha256("|".join("" if p is None else str(p) for p in parts).encode()).hexdigest()[:n]


def province(v) -> str | None:
    if not v:
        return None
    s = str(v).strip()
    if re.fullmatch(r"\d{1,2}", s):
        return s.zfill(2) if s.zfill(2) in PROV_NAMES else None
    k = nk(s)
    if k in PROVINCES:
        return PROVINCES[k]
    for name, code in PROVINCES.items():
        if len(name) > 4 and name in k:
            return code
    return None


def cif_ok(v) -> bool:
    return bool(v) and bool(re.fullmatch(r"[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]", v))


def main(argv: list[str] | None = None) -> int:
    srcs = {s["source_id"]: s for s in load_sources()}
    files = sorted(STAGING.glob("*/*/*/rows.parquet"))
    if not files:
        print("sin staging"); return 1
    import time
    final_dir = PROCESSED / time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())   # una carpeta nueva por ejecución (no sobrescribe)
    out_dir = final_dir.with_name(final_dir.name + ".part")                   # se escribe aparte y se renombra al terminar
    con = duckdb.connect()
    con.execute(f"CREATE TABLE r AS SELECT * FROM read_parquet({[str(f) for f in files]}, union_by_name=true)")
    tables = {t: [] for t in ["processes", "awards", "award_suppliers", "contracts", "contract_events", "entry_versions"]}
    orgs, sups, idents = {}, {}, {}
    for sid, s in srcs.items():
        keyf = s.get("process_key", ["file_number", "body_name"])
        alias = {"supplier_name": "supplier_names[1]", "supplier_tax_id": "coalesce(nif_list_public[1], nif_pseudonyms[1])"}
        kexpr = " || '|' || ".join(f"coalesce(CAST({alias.get(k, k)} AS VARCHAR), '')" for k in keyf)
        rows = con.execute(f"""
            WITH x AS (SELECT *, {kexpr} AS pkey FROM r WHERE source_id = ?)
            SELECT *, period = max(period) OVER (PARTITION BY pkey) AS in_latest, count(DISTINCT period) OVER (PARTITION BY pkey) AS n_periods
            FROM x WHERE replace(pkey, '|', '') <> '' ORDER BY pkey, period, record_number""", [sid])
        cols = [c[0] for c in rows.description]
        cur, group = None, []

        def emit(g):
            latest = [x for x in g if x["in_latest"]]
            r0 = latest[0]
            pid = f"{sid}:{h(r0['pkey'])}"
            for x in g:
                tables["entry_versions"].append({"source_id": sid, "entry_id": r0["pkey"], "updated": x["period"], "period": x["period"],
                    "raw_path": x["raw_path"], "raw_sha256": x["raw_sha256"], "member": x["member"] or x["raw_path"].rsplit("/", 1)[-1], "position": x["record_number"],
                    "is_latest": bool(x["in_latest"]), "is_repeat_of_same_version": False})
            bname = r0["body_name"]; btax = (r0["body_tax_id"] or "").upper().replace("-", "")
            okey = f"org:nif:{btax}" if cif_ok(btax) else (f"org:name:{sid}:{h(nk(bname))}" if bname else None)
            prov = province(r0["province"]) or province(r0["execution_place"])
            dates = [d for x in latest for d in (x["award_date"], x["formalization_date"]) if d]
            tables["processes"].append({
                "process_id": pid, "source_id": sid, "entry_id": r0["pkey"], "folder_id": r0["file_number"], "ted_uuid": None,
                "status_code": r0["status"], "root_kind": "ccaa_flat", "title": r0["title"], "buyer_org_key": okey, "buyer_name_raw": bname,
                "contract_type_code": r0["contract_type"], "contract_subtype_code": None, "procedure_code": r0["procedure"],
                "urgency_code": None, "budget_tax_exclusive": r0["budget_tax_exclusive"] if s.get("budget_semantics", "desconocido") == "sin_iva" else None, "budget_total": None,
                "estimated_value": r0["estimated_value"], "currency": "EUR", "cpv_main": (r0["cpv"] or None) and re.sub(r"\D", "", r0["cpv"])[:8] or None,
                "cpv_all": [], "execution_nuts": None, "tender_deadline_date": None,
                "first_publication_date": r0["publication_date"], "n_lots": len({x["lot_id"] for x in latest if x["lot_id"]}),
                "n_awards": len(latest), "n_versions": int(r0["n_periods"]), "first_seen_updated": g[0]["period"], "last_updated": r0["period"],
                "is_deleted": False, "link": r0["url"] if (r0["url"] or "").startswith("http") else None,
                "and_hierarchy": False, "and_buyer_postal": False, "and_execution_nuts": False, "and_source_platform": False,
                "scope_class": "regional_platform", "prov_raw_path": r0["raw_path"], "prov_raw_sha256": r0["raw_sha256"],
                "prov_member": r0["member"] or r0["raw_path"].rsplit("/", 1)[-1], "prov_position": r0["record_number"],
                "region_code": s["region"], "province_ine": prov, "is_minor_flag": bool(r0["is_minor"]) if r0["is_minor"] is not None else None})
            if okey:
                o = orgs.setdefault(okey, {"org_key": okey, "key_basis": "nif" if okey.startswith("org:nif") else "name_in_source",
                                           "names": set(), "sources": set(), "parents": set(), "postal_zone": None, "city": None,
                                           "n_processes": 0, "type_code": None})
                if bname:
                    o["names"].add(bname)
                o["sources"].add(sid); o["n_processes"] += 1
                if okey.startswith("org:nif"):
                    idents[(okey, "NIF", btax)] = {"entity_key": okey, "role": "buyer", "scheme": "NIF", "value": btax, "value_normalized": btax,
                                                   "validity": "cif_valid", "natural_person": False, "sources": [sid]}
            for k, x in enumerate(latest):
                aid = f"{pid}:a{k}"
                kinds, pub, ps, names = x["nif_kinds"] or [], x["nif_list_public"] or [], x["nif_pseudonyms"] or [], x["supplier_names"] or []
                n_sup = max(len(kinds), 1 if names else 0)
                sem = s.get("amount_semantics", "desconocido")   # sin_iva | con_iva | ambos | desconocido
                amt_ex = x["award_amount_tax_excl"] if sem in ("sin_iva", "ambos") else None
                amt_inc = x["award_amount_tax_incl"] if sem in ("con_iva", "ambos") else None
                tables["awards"].append({"award_id": aid, "process_id": pid, "lot_id": x["lot_id"], "result_code": x["status"],
                    "award_date": x["award_date"], "awarded_tax_exclusive": amt_ex, "awarded_payable": amt_inc,
                    "currency": "EUR", "received_tender_quantity": x["n_tenders"], "sme_awarded": None, "contract_id_raw": None,
                    "contract_issue_date": x["formalization_date"], "n_suppliers": n_sup})
                if x["award_date"]:
                    tables["contract_events"].append({"process_id": pid, "event_type": "award", "event_date": x["award_date"], "detail": None, "ref": aid})
                if x["formalization_date"]:
                    tables["contract_events"].append({"process_id": pid, "event_type": "formalization", "event_date": x["formalization_date"], "detail": None, "ref": aid})
                    tables["contracts"].append({"contract_key": f"{aid}:c", "award_id": aid, "process_id": pid, "contract_id_raw": None,
                                                "issue_date": x["formalization_date"]})
                for j in range(n_sup):
                    kind = kinds[j] if j < len(kinds) else "empty"
                    name = names[j] if j < len(names) else (names[0] if names else None)
                    nat = is_natural_person_kind(kind) and kind != "masked_legal_entity"
                    nif = pub[j] if j < len(pub) else None
                    if nat:
                        skey = f"sup:person:{ps[j]}" if j < len(ps) and ps[j] else f"sup:person:{h('row', x['raw_sha256'], x['record_number'], j)}"
                        basis = "nif_pseudonymised"
                    elif nif and kind == "cif_valid":
                        skey, basis = f"sup:nif:{nif}", "nif"
                    elif name and LEGAL_FORM.search(name):
                        skey, basis = f"sup:name:{sid}:{h(nk(name))}", "name_in_source_unresolved"
                    elif name:
                        # sin NIF válido y sin forma jurídica: posible persona física -> no se publica (clave seudónima no reversible)
                        nat = True
                        skey, basis = f"sup:person:{h('name', sid, nk(name), n=24)}", "name_possible_natural_person"
                    else:
                        skey, basis = None, "none"
                    tables["award_suppliers"].append({"award_id": aid, "process_id": pid, "position": j, "supplier_key": skey, "key_basis": basis,
                                                      "name_raw": name, "nif_public": None if nat else nif, "nif_kind": kind, "nuts_code": None})
                    if skey:
                        sp = sups.setdefault(skey, {"supplier_key": skey, "key_basis": basis, "nif": None if nat else nif, "nif_kind": kind,
                                                    "names": set(), "sources": set(), "n_awards": 0, "natural_person": nat})
                        if name:
                            sp["names"].add(name)
                        sp["sources"].add(sid); sp["n_awards"] += 1
                        if basis == "nif":
                            idents[(skey, "NIF", nif)] = {"entity_key": skey, "role": "supplier", "scheme": "NIF", "value": nif,
                                                          "value_normalized": nif, "validity": "cif_valid", "natural_person": False, "sources": [sid]}

        while True:
            batch = rows.fetchmany(20000)
            if not batch:
                break
            for t in batch:
                x = dict(zip(cols, t))
                if x["pkey"] != cur and group:
                    emit(group); group = []
                cur = x["pkey"]; group.append(x)
        if group:
            emit(group)
        print(sid, "procesos:", sum(1 for p in tables["processes"] if p["source_id"] == sid), flush=True)
    tables["organizations"] = [{**o, "names": sorted(o["names"]), "sources": sorted(o["sources"]), "parents": []} for o in orgs.values()]
    tables["suppliers"] = [{**s, "names": sorted(s["names"]), "sources": sorted(s["sources"])} for s in sups.values()]
    tables["entity_identifiers"] = list(idents.values())
    for t in ["lots", "documents", "ted_notices"]:
        tables[t] = []
    v3 = PROCESSED.parents[3] / "v3" / "processed" / "andalucia"     # esquema de referencia (mismas columnas y tipos que v3)
    extra = {"region_code": pa.string(), "province_ine": pa.string(), "is_minor_flag": pa.bool_()}
    for t, recs in tables.items():
        d = out_dir / "tables" / t
        d.mkdir(parents=True, exist_ok=True)
        ref = sorted((v3 / t).glob("*.parquet"))
        schema = pq.read_schema(ref[0]) if ref else None
        if schema is not None:
            schema = pa.schema([f.remove_metadata().with_nullable(True) for f in schema] + [pa.field(k, v) for k, v in extra.items()
                                                                        if recs and k in recs[0] and k not in schema.names])
            schema = schema.remove_metadata()
            recs = [{f.name: r.get(f.name) for f in schema} for r in recs]
            pq.write_table(pa.Table.from_pylist(recs, schema=schema), d / "part-0.parquet", compression="zstd")
        elif recs:
            pq.write_table(pa.Table.from_pylist(recs), d / "part-0.parquet", compression="zstd")
    (out_dir / "_SUMMARY.json").write_text(json.dumps({"parser_version": PARSER_VERSION, "sources": sorted(srcs),
        "counts": {t: len(v) for t, v in tables.items()}}, indent=1))
    out_dir.rename(final_dir)
    print(json.dumps({t: len(v) for t, v in tables.items()}), "->", final_dir.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
