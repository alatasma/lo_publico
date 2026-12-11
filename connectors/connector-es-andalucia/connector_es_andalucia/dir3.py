"""DIR3 — Directorio Común de Unidades Orgánicas y Oficinas (SGAD, administracionelectronica.gob.es).

Adquisición:  python -m connector_es_andalucia.dir3 acquire
  Descarga los listados oficiales (XLSX) de unidades orgánicas por nivel de administración y los catálogos de tipos,
  con procedencia en downloads.jsonl. RAW en data/raw/otros/dir3/<AAAA-MM-DD>/… (nunca se sobrescribe).
Staging:      python -m connector_es_andalucia.dir3 stage
  -> data/derived/ext/dir3/<PARSER_VERSION>/<snapshot>/units.parquet (todas las columnas originales, nombres normalizados).
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
import uuid

from .acquire import download_one, make_session, read_downloads, utcnow
from .paths import DATA

BASE = "https://administracionelectronica.gob.es/ctt/resources/Soluciones/238/Descargas/"
FILES = {
    "unidades_age": "Listado%20Unidades%20AGE.xlsx", "unidades_ccaa": "Listado%20Unidades%20CCAA.xlsx",
    "unidades_eell": "Listado%20Unidades%20EELL.xlsx", "unidades_institucionales": "Listado%20Unidades%20Institucionales.xlsx",
    "unidades_universidades": "Listado%20Unidades%20Universidades.xlsx",
    "cat_tipos_entidad_publica": "Catalogo%20de%20Tipos%20de%20Entidad%20Publica.xlsx",
    "cat_tipos_unidad_organica": "Catalogo%20de%20Tipos%20de%20Unidad%20Organica.xlsx",
    "cat_comunidades_autonomas": "Catalogo-de-Comunidades-Autonomas.xlsx",
    "cat_provincias": "Catalogo%20de%20Provincias.xlsx",
}
LICENSE = ("datos.gob.es / SGAD: información del sector público reutilizable (Ley 37/2007, RD 1495/2011); "
           "catálogo datos.gob.es e05251701. Condiciones a verificar en docs/fase3/04-dir3.md")
PARSER_VERSION = "dir3-0.1.0"
OUT = DATA / "derived" / "ext" / "dir3" / PARSER_VERSION


def acquire() -> None:
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    snap = utcnow().strftime("%Y-%m-%d")
    s, hist = make_session(), read_downloads()
    for key, f in FILES.items():
        r = download_one(s, run_id=run_id, source_id="dir3", source_name=f"DIR3 - {key}",
                         landing_url="https://administracionelectronica.gob.es/ctt/dir3/descargas", url=BASE + f,
                         raw_dir="otros", period=f"{snap}/{key}", license_=LICENSE, history=hist, pause=2.0)
        print(key, r["status"], r.get("size_bytes"), r.get("errors") or "", flush=True)


def norm_col(c: str) -> str:
    c = unicodedata.normalize("NFKD", str(c)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", c).strip("_")


DROP = {"contactos"}   # contactos (emails/teléfonos) solo quedan en RAW (minimización)


def stage() -> None:
    import openpyxl
    import pyarrow as pa
    import pyarrow.parquet as pq
    raw = DATA / "raw" / "otros" / "dir3"
    snap = sorted(p.name for p in raw.iterdir())[-1]
    dest = OUT / snap / "units.parquet"
    if dest.exists():
        print("ya existe", dest); return
    rows, summary = [], {}
    for key in [k for k in FILES if k.startswith("unidades_")]:
        files = sorted((raw / snap / key).glob("*/*.xlsx"))
        if not files:
            summary[key] = "falta"; continue
        f = files[-1]
        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        ws = wb.worksheets[0]
        ws.reset_dimensions()   # los XLSX oficiales declaran mal la dimensión de la hoja
        it = ws.iter_rows(values_only=True)
        header = None
        for row in it:
            if row and "C_ID_UD_ORGANICA" in row:
                header = []
                for i, x in enumerate(row):
                    h = norm_col(x) if x else f"col{i}"
                    if h == "c_dnm_ud_organica" and header and header[-1].startswith("c_id_"):
                        h = "c_dnm_" + header[-1][len("c_id_"):]   # denominación de la unidad del código anterior
                    header.append(h)
                break
        n = 0
        for row in it:
            rec = {h: (None if v in (None, "") else str(v).strip()) for h, v in zip(header, row) if not h.startswith("col") and h not in DROP}
            if not rec.get("c_id_ud_organica"):
                continue
            rows.append({"level_file": key, "raw_file": str(f.relative_to(DATA.parent)), **rec})
            n += 1
        summary[key] = {"rows": n, "columns": [h for h in header if not h.startswith("col") and h not in DROP]}
    cols = sorted({k for r in rows for k in r})
    tbl = pa.Table.from_pylist([{c: r.get(c) for c in cols} for r in rows], schema=pa.schema([(c, pa.string()) for c in cols]))
    dest.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(tbl, dest.with_suffix(".part"), compression="zstd")
    dest.with_suffix(".part").rename(dest)
    (OUT / snap / "_SUMMARY.json").write_text(json.dumps({"snapshot": snap, "parser_version": PARSER_VERSION, "files": summary,
                                                         "dropped_columns": sorted(DROP)}, ensure_ascii=False, indent=1))
    print(json.dumps(summary, ensure_ascii=False)[:3000])


if __name__ == "__main__":
    {"acquire": acquire, "stage": stage}[sys.argv[1]]()
