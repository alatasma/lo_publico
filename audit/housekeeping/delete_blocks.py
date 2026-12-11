"""Borrado autorizado (2026-12-08) de los bloques B1–B5 de docs/fase3/00-solicitud-de-borrado.md.

    python delete_blocks.py pre|delete|post <B1..B5>
- pre:    comprueba identidad e integridad del objetivo (hashes contra manifiesto) y escribe el manifiesto de borrado.
- delete: solo si 'pre' se ejecutó en esta misma sesión de bloque y nada cambió; borra exactamente lo del manifiesto.
- post:   comprueba que el objetivo ha desaparecido y que v3 (461 ficheros) y PostgreSQL vigente siguen intactos.
Registro: data/metadata/manifests/deletions_20261208.json (añade; nunca sobrescribe entradas).
Nada fuera de los cinco bloques. No usa papelera (rm directo, sin vaciar papelera ni otras limpiezas).
"""
from __future__ import annotations

import csv, hashlib, json, os, shutil, subprocess, sys, time, zipfile, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pg"))
SCR = Path("/private/tmp/claude-501/-Users-andres-Documents-atomic/d542dc96-3db9-4483-a11a-55869f3be19a/scratchpad")
MAN = ROOT / "data/metadata/manifests"
LOG = MAN / "deletions_20261208.json"
AUTH = "Autorización expresa del usuario en conversación, 2026-12-08: bloques B1, B2, B3, B4, B5 con condiciones."


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def free() -> int:
    s = os.statvfs("/"); return s.f_bavail * s.f_frsize


def log(entry: dict) -> None:
    d = json.load(open(LOG)) if LOG.exists() else {"authorization": AUTH, "entries": []}
    d["entries"].append({**entry, "at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    tmp = LOG.with_suffix(".part"); json.dump(d, open(tmp, "w"), indent=1, ensure_ascii=False); os.replace(tmp, LOG); os.chmod(LOG, 0o600)


def plan_path(b): return MAN / f"deletion_plan_{b}_20261208.json"


# ------------------------------------------------------------------ planes por bloque
def plan_version(v: str) -> dict:
    m = json.load(open(MAN / f"derived_{v}_20261208.json"))
    bad = [f["path"] for f in m["files"] if not (ROOT / f["path"]).is_file() or sha(ROOT / f["path"]) != f["sha256"]]
    if bad:
        raise SystemExit(f"{v}: {len(bad)} ficheros no coinciden con el manifiesto, p.ej. {bad[:3]}")
    on_disk = sorted(str(p.relative_to(ROOT)) for d in m["dirs"] for p in (ROOT / d).rglob("*") if p.is_file())
    extra = sorted(set(on_disk) - {f["path"] for f in m["files"]})
    if extra:
        raise SystemExit(f"{v}: hay ficheros no incluidos en el manifiesto: {extra[:5]}")
    return {"kind": "files", "dirs": m["dirs"], "files": [{"path": f["path"], "bytes": f["bytes"], "sha256": f["sha256"]} for f in m["files"]],
            "manifest_kept": str((MAN / f"derived_{v}_20261208.json").relative_to(ROOT))}


def plan_b3() -> dict:
    inv = list(csv.DictReader(open(ROOT / "audit/out/HK-03_scratch_inventory_v2.csv")))
    raw_sha = {json.loads(l).get("sha256") for l in open(ROOT / "data/metadata/downloads.jsonl")}
    raw_sha_present = set()
    for l in open(ROOT / "data/metadata/downloads.jsonl"):
        d = json.loads(l)
        if d.get("sha256") and d.get("local_path") and (ROOT / d["local_path"]).is_file():
            raw_sha_present.add(d["sha256"])
    members = {}
    for z in (ROOT / "data/raw").rglob("*.zip"):
        try:
            for i in zipfile.ZipFile(z).infolist():
                members[(Path(i.filename).name, i.file_size, i.CRC)] = str(z.relative_to(ROOT))
        except zipfile.BadZipFile:
            pass
    arch = ROOT / "data/raw/otros/descubrimiento-fase1/20261207"
    arch_man = {f["path"]: f["sha256"] for f in json.load(open(arch / "_MANIFEST.json"))["files"]}
    files, refused = [], []
    for r in inv:
        p = SCR / r["path"]
        if not p.is_file():
            refused.append((r["path"], "ya no existe")); continue
        b = p.read_bytes(); h = hashlib.sha256(b).hexdigest()
        if h != r["sha256"]:
            refused.append((r["path"], "cambió desde el inventario")); continue
        why = None
        if r["cls"] == "raw_identical" and h in raw_sha_present:
            why = "idéntico (sha256) a fichero RAW presente"
        elif r["cls"] == "raw_zip_member" and (p.name, len(b), zlib.crc32(b) & 0xFFFFFFFF) in members \
                and (ROOT / members[(p.name, len(b), zlib.crc32(b) & 0xFFFFFFFF)]).is_file():
            why = "idéntico (nombre+tamaño+CRC32) a miembro de ZIP RAW " + members[(p.name, len(b), zlib.crc32(b) & 0xFFFFFFFF)]
        elif r["cls"] in ("public_download", "own_script") and r["path"] in arch_man:
            ap = arch / r["path"]
            if ap.is_file() and sha(ap) == h == arch_man[r["path"]]:
                why = "copia verificada en RAW " + str(ap.relative_to(ROOT))
        elif r["path"].startswith("ent0") and r["path"].endswith(".csv"):
            ref = ROOT / "audit/out/v3" / ("ENT-01_suppliers.csv" if r["path"].startswith("ent01") else "ENT-02_orgs.csv")
            if sorted(open(ref, encoding="utf-8").read().splitlines()) == sorted(b.decode("utf-8").splitlines()):
                why = "reproducible: idéntico (filas) a " + str(ref.relative_to(ROOT))
        if why:
            files.append({"path": str(p), "bytes": len(b), "sha256": h, "reason": why})
        else:
            refused.append((r["path"], f"no verificado ({r['cls']})"))
    # dir3probe/descargas.html: se archiva antes en RAW (copia verificada) y después entra en el borrado
    for p in sorted((SCR / "dir3probe").rglob("*")) if (SCR / "dir3probe").exists() else []:
        if p.is_file():
            dst = ROOT / "data/raw/otros/descubrimiento-fase1/20261208/dir3probe" / p.name
            h = sha(p)
            if dst.is_file() and sha(dst) == h:
                files.append({"path": str(p), "bytes": p.stat().st_size, "sha256": h, "reason": "copia verificada en RAW " + str(dst.relative_to(ROOT))})
            else:
                refused.append((str(p), "sin copia en RAW"))
    return {"kind": "files", "files": files, "refused": refused}


def pg_one(sql, db="lopublico_v3"):
    out = subprocess.run([str(ROOT / "scripts/pg.sh"), "psql", "-AtX", "-d", db, "-c", sql], capture_output=True, text=True, check=True,
                         env={**os.environ, "LOPUBLICO_PGDATABASE": db})
    return out.stdout.strip()


def plan_b4() -> dict:
    rows = pg_one("SELECT datname||'|'||oid||'|'||datlocprovider::text||'|'||datcollate||'|'||coalesce(datlocale,'')||'|'||pg_database_size(datname) "
                  "FROM pg_database WHERE datname IN ('lopublico','lopublico_v3') ORDER BY 1").splitlines()
    info = {r.split("|")[0]: dict(zip(["datname", "oid", "provider", "collate", "locale", "bytes"], r.split("|"))) for r in rows}
    old, new = info.get("lopublico"), info.get("lopublico_v3")
    if not old or not new:
        raise SystemExit(f"bases no encontradas: {info}")
    if not (old["provider"] == "c" and old["collate"] == "C" and new["provider"] == "b" and new["locale"] == "C.UTF-8"):
        raise SystemExit(f"identidad inesperada: {info}")
    datadir = pg_one("SHOW data_directory")
    if Path(datadir).resolve() != (ROOT / "data/pg/cluster17").resolve():
        raise SystemExit(f"clúster inesperado {datadir}")
    conns = pg_one("SELECT count(*) FROM pg_stat_activity WHERE datname='lopublico'")
    tables = pg_one("SELECT string_agg(schemaname||'.'||relname||'='||n_live_tup, ',' ORDER BY 1) FROM pg_stat_user_tables", db="lopublico")
    return {"kind": "database", "drop": "lopublico", "keep": "lopublico_v3", "identity": info, "data_directory": datadir,
            "connections": int(conns), "tables_in_dropped_db": tables.split(",")}


def plan_b5() -> dict:
    d = ROOT / "data/derived/ext/ted_bulk/ted-bulk-0.1.0"
    files = [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha(p)} for p in sorted(d.rglob("*")) if p.is_file()]
    objs = pg_one("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE nspname='lp_ext_ted_hist_ted_bulk_0_1_0'")
    ext_deps = pg_one("""SELECT count(*) FROM pg_depend d JOIN pg_class c ON c.oid=d.refobjid JOIN pg_namespace n ON n.oid=c.relnamespace
                         JOIN pg_class o ON o.oid=d.objid JOIN pg_namespace on2 ON on2.oid=o.relnamespace
                         WHERE n.nspname='lp_ext_ted_hist_ted_bulk_0_1_0' AND on2.nspname<>'lp_ext_ted_hist_ted_bulk_0_1_0'
                           AND NOT (on2.nspname='pg_toast' AND o.relkind='t' AND d.deptype='i')""")  # TOAST propio de las tablas del esquema
    if int(ext_deps):
        raise SystemExit(f"hay {ext_deps} objetos externos que dependen del esquema 0.1.0")
    keep_ok = all((ROOT / k).exists() for k in ["data/derived/ext/ted_bulk/ted-bulk-0.1.1",
                  "connectors/connector-es-andalucia/connector_es_andalucia/ted_bulk_stage.py",
                  "connectors/connector-es-andalucia/tests/test_ted_bulk.py", "docs/fase3/01-informe-fase3.md"])
    if not keep_ok or "0.1.1" not in (ROOT / "connectors/connector-es-andalucia/connector_es_andalucia/ted_bulk_stage.py").read_text():
        raise SystemExit("falta la versión corregida 0.1.1 o su documentación")
    return {"kind": "files+schema", "files": files, "dir": str(d.relative_to(ROOT)), "schema": "lp_ext_ted_hist_ted_bulk_0_1_0",
            "schema_objects": int(objs), "external_dependents": 0}


PLANS = {"B1": lambda: plan_version("v1"), "B2": lambda: plan_version("v2"), "B3": plan_b3, "B4": plan_b4, "B5": plan_b5}


def pre(b):
    p = PLANS[b](); p["block"] = b; p["free_before"] = free()
    p["total_bytes"] = sum(f["bytes"] for f in p.get("files", [])) if "files" in p else int(p["identity"]["lopublico"]["bytes"])
    json.dump(p, open(plan_path(b), "w"), indent=1, ensure_ascii=False); os.chmod(plan_path(b), 0o600)
    print(b, "plan:", len(p.get("files", [])), "ficheros", round(p["total_bytes"] / 1e6, 1), "MB",
          "rechazados:", len(p.get("refused", [])))
    for r in p.get("refused", [])[:20]:
        print("   NO se borra:", r)


def rmdir_empty(d: Path, stop: Path):
    while d != stop and d.exists() and not any(d.iterdir()):
        d.rmdir(); d = d.parent


def delete(b):
    p = json.load(open(plan_path(b)))
    n = 0
    if "files" in p:
        for f in p["files"]:
            fp = Path(f["path"]) if f["path"].startswith("/") else ROOT / f["path"]
            if sha(fp) != f["sha256"]:
                raise SystemExit(f"cambió antes de borrar: {fp}")
        for f in p["files"]:
            fp = Path(f["path"]) if f["path"].startswith("/") else ROOT / f["path"]
            fp.unlink(); n += 1
            rmdir_empty(fp.parent, SCR if str(fp).startswith(str(SCR)) else ROOT / "data")
    if b == "B4":
        pg_one("DROP DATABASE lopublico")
    if b == "B5":
        pg_one("BEGIN; DROP SCHEMA lp_ext_ted_hist_ted_bulk_0_1_0 CASCADE; "
               "ALTER TABLE lp_meta.extension ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'vigente'; "
               "ALTER TABLE lp_meta.extension ADD COLUMN IF NOT EXISTS retired_note text; "
               "UPDATE lp_meta.extension SET status='retirada', retired_note='DNI/NIE en 4 winner_ids; sustituida por 0.1.1; esquema eliminado 2026-12-08 con autorización' "
               "WHERE schema_name='lp_ext_ted_hist_ted_bulk_0_1_0'; COMMIT;")
    after = free()
    log({"block": b, "plan": str(plan_path(b).relative_to(ROOT)), "files_deleted": n, "bytes_planned": p["total_bytes"],
         "free_before": p["free_before"], "free_after": after, "freed_measured": after - p["free_before"]})
    print(b, "borrado:", n, "ficheros", "| espacio liberado medido:", round((after - p["free_before"]) / 1e9, 2), "GB")


def post(b):
    p = json.load(open(plan_path(b)))
    gone = True
    for f in p.get("files", []):
        fp = Path(f["path"]) if f["path"].startswith("/") else ROOT / f["path"]
        if fp.exists():
            gone = False; print("SIGUE EXISTIENDO", fp)
    if b in ("B1", "B2"):
        gone &= not any((ROOT / d).exists() and any((ROOT / d).rglob("*")) for d in p["dirs"])
    if b == "B4":
        gone &= pg_one("SELECT count(*) FROM pg_database WHERE datname='lopublico'") == "0"
    if b == "B5":
        gone &= pg_one("SELECT count(*) FROM pg_namespace WHERE nspname='lp_ext_ted_hist_ted_bulk_0_1_0'") == "0"
        gone &= not (ROOT / p["dir"]).exists()
    m3 = json.load(open(MAN / "derived_v3_20261208.json"))
    v3_ok = all(sha(ROOT / f["path"]) == f["sha256"] for f in m3["files"])
    counts = pg_one("SELECT (SELECT count(*) FROM lp_mirror_v3.processes)||','||(SELECT count(*) FROM lp_mirror_v3.idx)||','||"
                    "(SELECT count(*) FROM lp_r2026_12_v3.procurement_process)||','||(SELECT count(*) FROM lp_r2026_12_v3.tender_result)||','||"
                    "(SELECT count(*) FROM lp_ext_ted_hist_ted_bulk_0_1_1.ted_link_hist)||','||(SELECT count(*) FROM lp_ext_dir3_2026_12_08.dir3_unit)")
    pg_ok = counts == "1563950,10688802,1563950,1738938,16037,74048"
    raw_arch_ok = (ROOT / "data/raw/otros/descubrimiento-fase1/20261207/_MANIFEST.json").is_file()
    res = {"block": b, "target_gone": gone, "v3_461_hashes_ok": v3_ok, "postgres_counts_ok": pg_ok, "pg_counts": counts,
           "raw_archive_present": raw_arch_ok}
    log({"post_check": res})
    print(json.dumps(res))
    if not (gone and v3_ok and pg_ok and raw_arch_ok):
        raise SystemExit("COMPROBACIÓN POSTERIOR FALLIDA")


if __name__ == "__main__":
    {"pre": pre, "delete": delete, "post": post}[sys.argv[1]](sys.argv[2])
