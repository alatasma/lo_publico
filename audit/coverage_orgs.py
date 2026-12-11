"""COV-11/12: organismos potencialmente ausentes.

Universo de referencia:
  - INE, municipios de Andalucía (CODAUTO=01): 785.
  - PLACSP, OrganosContratacion.xlsx: órganos alojados en PLACSP (con CP andaluz).
Presencia en los datos: procesos con órgano cuyo árbol ParentLocatedParty contiene '<Municipio> < Ayuntamientos <
<Provincia>' o cuyo ID_PLATAFORMA aparece en el XLSX.
Uso: .venv/bin/python -I audit/coverage_orgs.py [v1|v2]
"""
from __future__ import annotations

import csv
import glob
import json
import re
import sys
import unicodedata
from pathlib import Path

import duckdb
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
VER = sys.argv[1] if len(sys.argv) > 1 else "v3"
P = ROOT / ("data/processed/andalucia" if VER == "v1" else f"data/derived/{VER}/processed/andalucia")
OUT = ROOT / "audit/out"
PROV = {"almeria": "04", "cadiz": "11", "cordoba": "14", "granada": "18", "huelva": "21", "jaen": "23",
        "malaga": "29", "sevilla": "41"}


def n(s: str | None) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    m = re.match(r"^(.*),\s*(la|el|los|las)$", s.strip())          # INE: "Línea de la Concepción, La"
    if m:
        s = f"{m.group(2)} {m.group(1)}"
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(s.split())


ine_f = glob.glob(str(ROOT / "data/raw/otros/ine_municipios/2026/*/diccionario26.xlsx"))[0]
ine = [(r[1], r[2], r[4]) for r in openpyxl.load_workbook(ine_f, read_only=True).worksheets[0].iter_rows(values_only=True)
       if r and str(r[0]) == "01"]
ine_keys = {(p, n(name)): (p, c, name) for p, c, name in ine}

org_f = glob.glob(str(ROOT / "data/raw/placsp/placsp_organos/static/*/*.xlsx"))[0]
rows = [r for r in list(openpyxl.load_workbook(org_f, read_only=True).worksheets[0].iter_rows(values_only=True))[6:] if any(r)]
andal = [r for r in rows if r[7] and len(str(r[7])) == 5 and str(r[7])[:2] in set(PROV.values())]
placsp_muni: dict[tuple, set] = {}
for r in andal:
    dep = r[4] or ""
    parts = dep.split(">")
    if len(parts) >= 3 and n(parts[1]) == "ayuntamientos":
        placsp_muni.setdefault((PROV.get(n(parts[0]), "??"), n(parts[2])), set()).add(str(r[0]))

con = duckdb.connect()
parents = con.sql(f"""SELECT unnest(parents) chain, org_key, n_processes FROM read_parquet('{P}/organizations/*.parquet')""").fetchall()
data_muni: dict[tuple, int] = {}
for chain, key, nproc in parents:
    seg = [s.strip() for s in (chain or "").split("<")]
    for i in range(1, len(seg) - 1):
        if n(seg[i]) == "ayuntamientos":
            k = (PROV.get(n(seg[i + 1]), "??"), n(seg[i - 1]))
            data_muni[k] = data_muni.get(k, 0) + nproc
plat_in_data = {r[0] for r in con.sql(f"""SELECT DISTINCT value_normalized FROM read_parquet('{P}/entity_identifiers/*.parquet')
                                           WHERE scheme = 'ID_PLATAFORMA'""").fetchall()}

res = {"version": VER, "ine_municipios_andalucia": len(ine_keys)}
res["municipios_con_organo_en_placsp"] = sum(1 for k in ine_keys if k in placsp_muni)
res["municipios_con_procesos_en_datos"] = sum(1 for k in ine_keys if k in data_muni)
res["municipios_sin_organo_en_placsp"] = len(ine_keys) - res["municipios_con_organo_en_placsp"]
res["municipios_con_organo_pero_sin_procesos"] = sum(1 for k in ine_keys if k in placsp_muni and k not in data_muni)
res["nombres_placsp_no_casados_con_ine"] = sorted(f"{p}/{m}" for (p, m) in placsp_muni if (p, m) not in ine_keys)[:40]
res["nombres_datos_no_casados_con_ine"] = sorted(f"{p}/{m}" for (p, m) in data_muni if (p, m) not in ine_keys)[:40]
active = [r for r in andal if r[9] == "Activo"]
res["organos_placsp_andaluces_activos"] = len(active)
res["organos_placsp_activos_con_procesos"] = sum(1 for r in active if str(r[0]) in plat_in_data)
res["organos_placsp_activos_sin_procesos"] = res["organos_placsp_andaluces_activos"] - res["organos_placsp_activos_con_procesos"]
by_type: dict[str, list[int]] = {}
for r in active:
    t = by_type.setdefault(r[2] or "?", [0, 0])
    t[0] += 1
    t[1] += str(r[0]) in plat_in_data
res["organos_activos_por_ubicacion"] = {k: {"activos": v[0], "con_procesos": v[1]} for k, v in by_type.items()}
by_prov: dict[str, list[int]] = {}
for k, (p, c, name) in ine_keys.items():
    b = by_prov.setdefault(p, [0, 0, 0])
    b[0] += 1
    b[1] += k in placsp_muni
    b[2] += k in data_muni
res["por_provincia"] = {p: {"municipios": v[0], "con_organo_placsp": v[1], "con_procesos": v[2]} for p, v in sorted(by_prov.items())}
with (OUT / "COV-11_municipios.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["cpro", "cmun", "municipio_ine", "organos_en_placsp", "procesos_en_datos"])
    for k, (p, c, name) in sorted(ine_keys.items()):
        w.writerow([p, c, name, len(placsp_muni.get(k, ())), data_muni.get(k, 0)])
(OUT / f"COV-11_{VER}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
print(json.dumps({k: v for k, v in res.items() if not k.startswith("nombres")}, ensure_ascii=False, indent=1))
print("no casados (placsp):", res["nombres_placsp_no_casados_con_ine"][:15])
print("no casados (datos):", res["nombres_datos_no_casados_con_ine"][:15])
