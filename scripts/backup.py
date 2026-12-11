"""Copias de seguridad cifradas de LO PÚBLICO y su recuperación (fase 6, preparación operativa).

    .venv/bin/python -I scripts/backup.py create  [--dest DIR]          # por defecto data/backups (0700)
    .venv/bin/python -I scripts/backup.py verify  <copia.tar.gz.enc>    # descifra en temporal y comprueba todas las huellas
    .venv/bin/python -I scripts/backup.py restore <copia.tar.gz.enc> --target DIR      # extrae en un directorio VACÍO
    .venv/bin/python -I scripts/backup.py restore <copia.tar.gz.enc> --apply-state     # repone configuración y estado en el proyecto
    .venv/bin/python -I scripts/backup.py list

Qué incluye (decisión del 2026-12-10: copia cifrada con contraseña):
- código fuente (app, risk, scripts, pg, connectors, docs; sin node_modules, .next, .venv ni datos) — el proyecto no tiene historial git;
- configuración (config/): política, metodología, madurez de reglas;
- estado: usuarios (contraseñas solo como scrypt), clave de identificadores opacos de proveedor, auditoría, registro de exportaciones;
- base de datos: DEFINICIÓN de la capa pública y del IRC (pg_dump --schema-only) y la tabla lp_risk.run (metadatos de ejecuciones).
Qué NO incluye: los datos de la base (se regeneran desde las fuentes), los DATOS de la ejecución congelada (contienen claves de
proveedor; copiarlos requiere autorización expresa, decisión de la fase 5), RAW, ni la clave de seudonimización (tiene su propio
procedimiento: scripts/pseudonym_key_backup.sh).

Cifrado: openssl AES-256-CBC + PBKDF2 (600.000 iteraciones, sal aleatoria), como scripts/pseudonym_key_backup.sh. La contraseña se
pide por teclado o se lee de la variable cuyo nombre indica LOPUBLICO_BACKUP_PASS_ENV; nunca se guarda. Cada copia y cada
restauración quedan en la auditoría y en data/app-run/backups.jsonl."""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))
from lopublico_api import audit, auth  # noqa: E402

STATE = auth.STATE_DIR
DEFAULT_DEST = STATE / "backups"
LOG = STATE / "app-run" / "backups.jsonl"
CODE_DIRS = ["app", "risk", "scripts", "pg", "connectors", "docs", "config"]
CODE_FILES = ["README.md", "requirements.txt", ".gitignore"]
EXCLUDE_PARTS = {"node_modules", ".next", ".venv", "__pycache__", ".pytest_cache", "data", ".git", ".stabilization-backup-20261209"}
STATE_ITEMS = ["secrets/users.json", "secrets/supplier-ref.key", "app-run/audit", "app-run/exports.jsonl", "app-run/backups.jsonl"]
PGBIN = Path(os.environ.get("PGBIN", "/opt/homebrew/opt/postgresql@17/bin"))
DB_SCHEMAS = ["lp_public", "lp_public_v2", "lp_risk", "lp_rel"]
OPENSSL = ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "600000"]
ACTOR = f"cli:{getpass.getuser()}"


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _pass_args(confirm: bool) -> tuple[list[str], dict]:
    env_name = os.environ.get("LOPUBLICO_BACKUP_PASS_ENV")
    if env_name:
        if not os.environ.get(env_name):
            raise SystemExit(f"la variable {env_name} está vacía")
        return ["-pass", f"env:{env_name}"], dict(os.environ)
    p1 = getpass.getpass("Contraseña de la copia (mín. 12 caracteres; guárdela en un gestor de contraseñas): ")
    if len(p1) < 12:
        raise SystemExit("La contraseña debe tener al menos 12 caracteres.")
    if confirm and getpass.getpass("Repítala: ") != p1:
        raise SystemExit("Las contraseñas no coinciden.")
    env = dict(os.environ, LP_BACKUP_TMP_PASS=p1)
    return ["-pass", "env:LP_BACKUP_TMP_PASS"], env


def _code_files() -> list[Path]:
    out = [ROOT / f for f in CODE_FILES if (ROOT / f).exists()]
    for d in CODE_DIRS:
        for p in (ROOT / d).rglob("*"):
            rel = p.relative_to(ROOT)
            if p.is_file() and not (set(rel.parts) & EXCLUDE_PARTS) and p.stat().st_size < 50 * 1024 * 1024:
                out.append(p)
    return sorted(set(out))


def _db_dump(stage: Path) -> list[str]:
    """Definición de esquemas + lp_risk.run. Requiere el clúster local en marcha (acceso peer del usuario del sistema)."""
    notes = []
    sock = ROOT / "data" / "pg" / "run"
    env = dict(os.environ, PGHOST=str(sock), PGDATABASE=os.environ.get("LOPUBLICO_PGDATABASE", "lopublico_v3"))
    (stage / "db").mkdir()
    args = [str(PGBIN / "pg_dump"), "--schema-only", "--no-owner"] + [f"--schema={s}" for s in DB_SCHEMAS]
    r = subprocess.run(args + ["-f", str(stage / "db" / "schema.sql")], env=env, capture_output=True, text=True)
    notes.append("db/schema.sql: definición de " + ", ".join(DB_SCHEMAS) if r.returncode == 0 else f"pg_dump de esquema falló: {r.stderr[:200]}")
    r = subprocess.run([str(PGBIN / "pg_dump"), "--data-only", "--no-owner", "--table=lp_risk.run", "-f", str(stage / "db" / "lp_risk_run.sql")],
                       env=env, capture_output=True, text=True)
    notes.append("db/lp_risk_run.sql: metadatos de las ejecuciones del IRC" if r.returncode == 0 else f"pg_dump de lp_risk.run falló: {r.stderr[:200]}")
    return notes


def create(dest: Path, with_db: bool = True) -> Path:
    dest.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(dest, 0o700)
    ts = time.strftime("%Y%m%dT%H%M%S")
    pass_args, env = _pass_args(confirm=True)
    with tempfile.TemporaryDirectory(prefix="lp-backup-") as tmp:
        stage = Path(tmp) / f"lopublico-backup-{ts}"
        stage.mkdir(mode=0o700)
        files = []
        for p in _code_files():
            t = stage / "codigo" / p.relative_to(ROOT)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, t)
        for item in STATE_ITEMS:
            src = STATE / item
            if src.is_dir():
                shutil.copytree(src, stage / "estado" / item)
            elif src.exists():
                (stage / "estado" / item).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, stage / "estado" / item)
        notes = _db_dump(stage) if with_db else ["base de datos no incluida (--no-db)"]
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                files.append({"path": str(p.relative_to(stage)), "bytes": p.stat().st_size, "sha256": _sha(p)})
        manifest = {"created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "host": os.uname().nodename, "files": files, "notes": notes,
                    "excluded": ["datos de la base (se regeneran desde las fuentes)", "DATOS de la ejecución congelada (autorización expresa)",
                                 "RAW", "clave de seudonimización (scripts/pseudonym_key_backup.sh)", "node_modules, .next, .venv"]}
        (stage / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        tar_path = Path(tmp) / f"{stage.name}.tar.gz"
        with tarfile.open(tar_path, "w:gz") as tf:
            tf.add(stage, arcname=stage.name)
        out = dest / f"{stage.name}.tar.gz.enc"
        r = subprocess.run(OPENSSL + ["-salt", "-in", str(tar_path), "-out", str(out)] + pass_args, env=env, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"error de cifrado: {r.stderr[:300]}")
    os.chmod(out, 0o600)
    digest = _sha(out)
    entry = {"file": out.name, "path": str(out), "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "epoch": time.time(), "bytes": out.stat().st_size,
             "sha256": digest, "n_files": len(files)}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(LOG, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    audit.record("copia_seguridad", user=ACTOR, file=out.name, sha256=digest, n_files=len(files))
    print(f"Copia cifrada: {out}\n  {len(files)} ficheros · {entry['bytes'] / 1e6:.1f} MB · SHA-256 {digest}")
    for n in notes:
        print("  " + n)
    return out


def _open(enc: Path, tmp: Path) -> Path:
    pass_args, env = _pass_args(confirm=False)
    tar_path = tmp / "copia.tar.gz"
    r = subprocess.run(OPENSSL + ["-d", "-in", str(enc), "-out", str(tar_path)] + pass_args, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("No se pudo descifrar la copia (contraseña incorrecta o fichero dañado).")
    with tarfile.open(tar_path) as tf:
        for m in tf.getmembers():                                   # sin rutas absolutas ni '..'
            if m.name.startswith("/") or ".." in Path(m.name).parts or m.issym() or m.islnk():
                raise SystemExit(f"entrada no permitida en la copia: {m.name}")
        tf.extractall(tmp / "x", filter="data")
    roots = list((tmp / "x").iterdir())
    if len(roots) != 1:
        raise SystemExit("estructura de copia no reconocida")
    return roots[0]


def _check(root: Path) -> dict:
    man = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
    bad = [f["path"] for f in man["files"] if not (root / f["path"]).exists() or _sha(root / f["path"]) != f["sha256"]]
    extra = {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()} - {f["path"] for f in man["files"]} - {"MANIFEST.json"}
    return {"manifest": man, "bad": bad, "extra": sorted(extra)}


def verify(enc: Path) -> bool:
    with tempfile.TemporaryDirectory(prefix="lp-verify-") as tmp:
        root = _open(enc, Path(tmp))
        c = _check(root)
        ok = not c["bad"] and not c["extra"]
        print(("Copia íntegra" if ok else "COPIA DAÑADA") + f" · {len(c['manifest']['files'])} ficheros · creada {c['manifest']['created']}")
        for b in c["bad"][:20]:
            print("  huella incorrecta o ausente:", b)
        for e in c["extra"][:20]:
            print("  fichero no declarado:", e)
        return ok


def restore(enc: Path, target: Path | None, apply_state: bool) -> None:
    with tempfile.TemporaryDirectory(prefix="lp-restore-") as tmp:
        root = _open(enc, Path(tmp))
        c = _check(root)
        if c["bad"] or c["extra"]:
            raise SystemExit("La copia no supera la comprobación de huellas: no se restaura.")
        if target:
            if target.exists() and any(target.iterdir()):
                raise SystemExit(f"{target} no está vacío: elija un directorio vacío.")
            shutil.copytree(root, target, dirs_exist_ok=True)
            print(f"Copia extraída y comprobada en {target}")
        if apply_state:
            keep = STATE / "app-run" / f"pre-restore-{time.strftime('%Y%m%dT%H%M%S')}"
            keep.mkdir(parents=True, mode=0o700)
            for item in STATE_ITEMS:
                src, cur = root / "estado" / item, STATE / item
                if not src.exists():
                    continue
                if cur.exists():
                    (keep / item).parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(cur), str(keep / item))
                cur.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                (shutil.copytree if src.is_dir() else shutil.copy2)(src, cur)
            for p in (STATE / "secrets").rglob("*"):
                os.chmod(p, 0o600 if p.is_file() else 0o700)
            print(f"Estado restaurado (usuarios, clave de identificadores, auditoría, registros). Estado anterior guardado en {keep}")
            print("Reinicie la aplicación: scripts/app.sh stop && scripts/app.sh start")
        audit.record("restauracion", user=ACTOR, file=enc.name, apply_state=apply_state or None, target=str(target) if target else None)


def main() -> int:
    ap = argparse.ArgumentParser(description="Copias de seguridad de LO PÚBLICO")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create"); c.add_argument("--dest", type=Path, default=DEFAULT_DEST); c.add_argument("--no-db", action="store_true")
    v = sub.add_parser("verify"); v.add_argument("file", type=Path)
    r = sub.add_parser("restore"); r.add_argument("file", type=Path); r.add_argument("--target", type=Path); r.add_argument("--apply-state", action="store_true")
    sub.add_parser("list")
    a = ap.parse_args()
    if a.cmd == "create":
        create(a.dest, not a.no_db)
    elif a.cmd == "verify":
        return 0 if verify(a.file) else 2
    elif a.cmd == "restore":
        if not a.target and not a.apply_state:
            raise SystemExit("Indique --target DIR (extraer en un directorio vacío) y/o --apply-state (reponer el estado del proyecto).")
        restore(a.file, a.target, a.apply_state)
    elif a.cmd == "list":
        for line in (LOG.read_text(encoding="utf-8").splitlines() if LOG.exists() else []):
            e = json.loads(line)
            print(f"{e['at']}  {e['file']}  {e['bytes'] / 1e6:.1f} MB  {e['n_files']} ficheros")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
