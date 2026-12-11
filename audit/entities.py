"""ENT-*: clasificación de proveedores (CIF válido) y órganos con varias denominaciones.

NO fusiona nada: produce una clasificación con reglas explícitas y una muestra para revisión humana.
Reglas (aplicadas por entidad, sobre sus denominaciones distintas tal cual aparecen):
  1. normalizar: mayúsculas, sin tildes ni puntuación, sin formas jurídicas (SL, SA, SLU, SAU, SOCIEDAD LIMITADA…).
  2. agrupar denominaciones en clústeres: misma forma normalizada, o similitud SequenceMatcher ≥ 0.85, o
     los tokens de una están contenidos en la otra (≥ 2 tokens).
  3. clase (la más grave que aplique, en este orden):
     identificador_compartido  ≥ 2 clústeres con ≥ 3 adjudicaciones y ≥ 10 % cada uno, solapados en el tiempo
     cambio_denominacion       ≥ 2 clústeres relevantes sin solape temporal (uno termina antes de que empiece el otro)
     posible_error_origen      clústeres minoritarios (≤ 2 adjudicaciones o < 5 %) distintos del dominante
     sin_resolucion            clústeres distintos que no encajan en las reglas anteriores (p. ej. sin fechas)
     variantes_ortograficas    un solo clúster, con formas normalizadas distintas
     equivalentes              todas las denominaciones son iguales tras normalizar
Personas físicas (seudonimizadas) se cuentan solo en agregado y sus nombres no se escriben en ningún fichero.
"""
from __future__ import annotations

import csv
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import duckdb
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "connectors/connector-es-andalucia"))
from connector_es_andalucia.identifiers import sanitize_text  # noqa: E402  (outputs never carry DNI/NIE)

import os
ROOT = Path(__file__).resolve().parents[1]
VER = os.environ.get("AUDIT_VERSION", "v3")
P = (ROOT / "data/processed/andalucia") if VER == "v1" else (ROOT / f"data/derived/{VER}/processed/andalucia")
OUT = ROOT / "audit/out" / VER
OUT.mkdir(parents=True, exist_ok=True)
LEGAL = r"\b(S\s?L\s?U|S\s?A\s?U|S\s?L\s?L|S\s?L\s?P|S\s?L|S\s?A|S\s?C\s?A|S\s?COOP(?:\s?AND)?|SOCIEDAD\s+LIMITADA(?:\s+UNIPERSONAL)?|" \
        r"SOCIEDAD\s+ANONIMA(?:\s+UNIPERSONAL)?|SOCIEDAD\s+COOPERATIVA(?:\s+ANDALUZA)?|UNIPERSONAL|SOCIEDAD|LIMITADA|ANONIMA|C\s?B|S\s?C|LTD|GMBH|SPA|SRL|SAS|INC)\b"


def norm(s: str | None) -> str:
    s = unicodedata.normalize("NFKD", (s or "").upper())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^A-Z0-9 ]", " ", s.replace(".", ""))
    s = re.sub(LEGAL, " ", s)
    return " ".join(s.split())


def similar(a: str, b: str) -> bool:
    if a == b:
        return True
    ta, tb = set(a.split()), set(b.split())
    if min(len(ta), len(tb)) >= 2 and (ta <= tb or tb <= ta):
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.85


def cluster(names: list[dict]) -> list[dict]:
    """names: [{name, n, dmin, dmax}] sorted by n desc -> clusters with totals."""
    cl: list[dict] = []
    for x in sorted(names, key=lambda r: (-r["n"], r["name"])):  # desempate determinista (corrección 2026-12-08)
        nx = norm(x["name"])
        for c in cl:
            if similar(nx, c["rep"]):
                c["members"].append(x)
                c["n"] += x["n"]
                c["dmin"] = min(filter(None, [c["dmin"], x["dmin"]]), default=None)
                c["dmax"] = max(filter(None, [c["dmax"], x["dmax"]]), default=None)
                break
        else:
            cl.append({"rep": nx, "members": [x], "n": x["n"], "dmin": x["dmin"], "dmax": x["dmax"]})
    return cl


def classify(names: list[dict]) -> tuple[str, list[dict]]:
    if len({norm(x["name"]) for x in names}) == 1:
        return "equivalentes", cluster(names)
    cl = cluster(names)
    if len(cl) == 1:
        return "variantes_ortograficas", cl
    total = sum(c["n"] for c in cl)
    major = [c for c in cl if c["n"] >= 3 and c["n"] / total >= 0.10]
    minor = [c for c in cl[1:] if c["n"] <= 2 or c["n"] / total < 0.05]
    if len(major) >= 2:
        dated = [c for c in major if c["dmin"] and c["dmax"]]
        if len(dated) == len(major):
            dated.sort(key=lambda c: c["dmin"])
            overlap = any(dated[i + 1]["dmin"] <= dated[i]["dmax"] for i in range(len(dated) - 1))
            return ("identificador_compartido" if overlap else "cambio_denominacion"), cl
        return "sin_resolucion", cl
    if minor and len(minor) == len(cl) - 1:
        return "posible_error_origen", cl
    return "sin_resolucion", cl


def run_suppliers(con) -> dict:
    rows = con.sql(f"""
        SELECT s.supplier_key, s.key_basis, s.name_raw, count(*) n, min(a.award_date) dmin, max(a.award_date) dmax,
               count(DISTINCT p.source_id) nsrc
        FROM read_parquet('{P}/award_suppliers/*.parquet', union_by_name=true) s
        JOIN read_parquet('{P}/awards/*.parquet', union_by_name=true) a USING (award_id)
        JOIN read_parquet('{P}/processes/*.parquet', union_by_name=true) p ON p.process_id = a.process_id
        WHERE s.supplier_key IS NOT NULL AND s.name_raw IS NOT NULL
        GROUP BY 1, 2, 3""").fetchall()
    by: dict[str, list] = defaultdict(list)
    basis = {}
    for k, b, name, n, dmin, dmax, _ in rows:
        by[k].append({"name": sanitize_text(name), "n": n, "dmin": dmin, "dmax": dmax})
        basis[k] = b
    res = Counter()
    natural_multi = 0
    detail = []
    for k, names in by.items():
        if len(names) < 2:
            continue
        if basis[k] != "nif":
            natural_multi += basis[k].startswith("nif_pseudonymised")
            continue
        cls, cl = classify(names)
        res[cls] += 1
        detail.append({"supplier_key": k, "clase": cls, "n_denominaciones": len(names), "n_clusters": len(cl),
                       "adjudicaciones": sum(x["n"] for x in names),
                       "clusters": [{"rep": c["rep"], "n": c["n"], "desde": str(c["dmin"]), "hasta": str(c["dmax"]),
                                     "ejemplo": c["members"][0]["name"]} for c in cl[:4]]})
    with (OUT / "ENT-01_suppliers.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["supplier_key", "clase", "n_denominaciones", "n_clusters", "adjudicaciones", "cluster_1", "n1", "cluster_2", "n2", "cluster_3", "n3"])
        for d in sorted(detail, key=lambda x: (x["clase"], -x["adjudicaciones"])):
            cs = d["clusters"] + [{"ejemplo": "", "n": ""}] * 3
            w.writerow([d["supplier_key"], d["clase"], d["n_denominaciones"], d["n_clusters"], d["adjudicaciones"],
                        cs[0]["ejemplo"], cs[0]["n"], cs[1]["ejemplo"], cs[1]["n"], cs[2]["ejemplo"], cs[2]["n"]])
    random.seed(20261208)
    sample = {c: random.sample([d for d in detail if d["clase"] == c], min(10, res[c])) for c in res}
    (OUT / "ENT-01_review_sample.json").write_text(json.dumps(sample, ensure_ascii=False, indent=1, default=str))
    total_multi = sum(res.values())
    return {"proveedores_cif_con_varias_denominaciones": total_multi, "clases": dict(res.most_common()),
            "personas_fisicas_seudonimizadas_con_varios_nombres": natural_multi,
            "nota": "nombres de personas físicas no se exportan"}


def run_orgs(con) -> dict:
    rows = con.sql(f"""
        SELECT p.buyer_org_key, split_part(p.buyer_org_key, ':', 2) basis, p.buyer_name_raw, count(*) n,
               min(coalesce(try_cast(left(p.first_seen_updated,10) AS DATE), a.d)) dmin,
               max(coalesce(try_cast(left(p.last_updated,10) AS DATE), a.d)) dmax
        FROM read_parquet('{P}/processes/*.parquet', union_by_name=true) p
        LEFT JOIN (SELECT process_id, min(award_date) d FROM read_parquet('{P}/awards/*.parquet', union_by_name=true) GROUP BY 1) a
          USING (process_id)
        WHERE p.buyer_org_key IS NOT NULL AND p.scope_class <> 'execution_only' GROUP BY 1, 2, 3""").fetchall()
    by: dict[str, list] = defaultdict(list)
    basis = {}
    for k, b, name, n, dmin, dmax in rows:
        by[k].append({"name": sanitize_text(name), "n": n, "dmin": dmin, "dmax": dmax})
        basis[k] = b
    res = Counter()
    detail = []
    for k, names in by.items():
        if len(names) < 2:
            continue
        cls, cl = classify(names)
        res[(basis[k], cls)] += 1
        detail.append({"org_key": k, "basis": basis[k], "clase": cls, "n_denominaciones": len(names),
                       "ejemplos": [c["members"][0]["name"] for c in cl[:3]]})
    # candidate cross-key links: same normalised name under different keys (never merged)
    name_keys: dict[str, set] = defaultdict(set)
    for k, names in by.items():
        for x in names:
            name_keys[norm(x["name"])].add(k)
    cross = [(nm, sorted(ks)) for nm, ks in name_keys.items() if len(ks) > 1]
    conf = Counter()
    for nm, ks in cross:
        kinds = {k.split(":")[1] for k in ks}
        if "dir3" in kinds and "name" in kinds:
            conf["media: nombre exacto normalizado ↔ clave DIR3 (proponer DIR3)"] += 1
        elif kinds == {"name"}:
            conf["baja: solo nombre en fuentes distintas"] += 1
        else:
            conf["revisar: varias claves fuertes con el mismo nombre (p. ej. DIR3 distintos)"] += 1
    with (OUT / "ENT-02_orgs.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["org_key", "basis", "clase", "n_denominaciones", "ej1", "ej2", "ej3"])
        for d in sorted(detail, key=lambda x: (x["clase"], x["org_key"])):
            e = d["ejemplos"] + ["", "", ""]
            w.writerow([d["org_key"], d["basis"], d["clase"], d["n_denominaciones"], e[0], e[1], e[2]])
    with (OUT / "ENT-03_org_cross_key_candidates.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["nombre_normalizado", "n_claves", "claves"])
        for nm, ks in sorted(cross, key=lambda x: -len(x[1])):
            w.writerow([nm, len(ks), sanitize_text(" | ".join(ks))])
    return {"organos_con_varias_denominaciones": len(detail),
            "por_base_y_clase": {f"{b}/{c}": v for (b, c), v in sorted(res.items())},
            "nombres_compartidos_entre_claves": len(cross), "candidatos_por_confianza": dict(conf)}


if __name__ == "__main__":
    con = duckdb.connect()
    out = {"suppliers": run_suppliers(con), "organizations": run_orgs(con)}
    (OUT / "ENT-summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out, ensure_ascii=False, indent=1))
