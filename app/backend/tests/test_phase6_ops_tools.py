"""Fase 6, preparación operativa: copias cifradas y recuperación, instalación (--check), comprobación de salud y gestión de
usuarios por línea de órdenes. Todo con un directorio de estado temporal: no toca los usuarios ni los registros reales."""
import json
import os
import secrets
import shutil
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
PY = str(ROOT / ".venv" / "bin" / "python")


@pytest.fixture()
def state(tmp_path):
    st = tmp_path / "data"
    (st / "secrets").mkdir(parents=True)
    (st / "secrets" / "supplier-ref.key").write_text(secrets.token_hex(32))
    os.chmod(st / "secrets" / "supplier-ref.key", 0o600)
    pw = "Copia-" + secrets.token_hex(8)
    env = dict(os.environ, LOPUBLICO_STATE_DIR=str(st), LP_PASS=pw, LOPUBLICO_BACKUP_PASS_ENV="LP_PASS")
    pwf = tmp_path / "pw"
    pwf.write_text("Administrador-prueba-2026")
    os.chmod(pwf, 0o600)
    env["LOPUBLICO_PASSWORD_FILE"] = str(pwf)
    return st, env, tmp_path


def run(args, env, check=True):
    r = subprocess.run([PY, "-I", *args], env=env, capture_output=True, text=True, cwd=ROOT)
    if check:
        assert r.returncode == 0, r.stdout + r.stderr
    return r


def test_users_cli_and_audit(state):
    st, env, _ = state
    out = run(["scripts/users.py", "add", "ana", "--role", "admin", "--name", "Ana"], env).stdout
    assert "creado" in out
    assert "ana" in run(["scripts/users.py", "list"], env).stdout
    users = json.loads((st / "secrets" / "users.json").read_text())["users"]
    assert "Administrador-prueba-2026" not in json.dumps(users) and users["ana"]["must_change"]
    assert stat.S_IMODE(os.stat(st / "secrets" / "users.json").st_mode) == 0o600
    assert run(["scripts/users.py", "delete", "ana"], env, check=False).returncode == 1          # último administrador
    assert "Íntegro" in run(["scripts/users.py", "verify-audit"], env).stdout
    audit = (st / "app-run" / "audit" / "audit.jsonl").read_text()
    assert '"usuario_creado"' in audit and "cli:" in audit


def _create(env, dest):
    out = run(["scripts/backup.py", "create", "--dest", str(dest)], env).stdout
    return next(dest.glob("*.tar.gz.enc")), out


def test_backup_roundtrip_contents_and_exclusions(state):
    st, env, tmp = state
    run(["scripts/users.py", "add", "ana", "--role", "admin"], env)
    enc, out = _create(env, tmp / "copias")
    assert stat.S_IMODE(os.stat(enc).st_mode) == 0o600 and stat.S_IMODE(os.stat(enc.parent).st_mode) == 0o700
    assert enc.read_bytes()[:8] == b"Salted__"                     # cifrado (cabecera de openssl), no un tar legible
    assert "Copia íntegra" in run(["scripts/backup.py", "verify", str(enc)], env).stdout
    target = tmp / "restaurado"
    run(["scripts/backup.py", "restore", str(enc), "--target", str(target)], env)
    man = json.loads((target / "MANIFEST.json").read_text())
    paths = {f["path"] for f in man["files"]}
    assert "estado/secrets/users.json" in paths and "estado/secrets/supplier-ref.key" in paths
    assert any(p.startswith("estado/app-run/audit/") for p in paths)
    assert any(p.startswith("codigo/app/backend/lopublico_api/") for p in paths) and "codigo/config/publication-policy.yaml" in paths
    assert "db/schema.sql" in paths and "db/lp_risk_run.sql" in paths
    assert not any(("node_modules" in p or "/.next/" in p or "/.venv/" in p or p.startswith("codigo/data/")) for p in paths)
    schema = (target / "db" / "schema.sql").read_text()
    assert "CREATE" in schema and "COPY " not in schema                 # solo definición, sin datos
    # la ejecución congelada solo aparece referenciada por las vistas lp_risk.current_*: ni sus tablas ni sus datos se copian
    assert "CREATE TABLE lp_risk_run_20261209t032937z" not in schema and "COPY lp_risk_run_20261209t032937z" not in schema
    assert "20261209T032937Z" in (target / "db" / "lp_risk_run.sql").read_text()
    assert (target / "estado/secrets/supplier-ref.key").read_text() == (st / "secrets/supplier-ref.key").read_text()
    log = [json.loads(l) for l in (st / "app-run" / "backups.jsonl").read_text().splitlines()]
    assert log[-1]["file"] == enc.name and log[-1]["sha256"]


def test_backup_wrong_password_and_tampering(state):
    st, env, tmp = state
    enc, _ = _create(env, tmp / "copias")
    bad = dict(env, LP_PASS="otra-contraseña-x")
    r = run(["scripts/backup.py", "verify", str(enc)], bad, check=False)
    assert r.returncode != 0 and "No se pudo descifrar" in (r.stdout + r.stderr)
    # manipulación con la contraseña correcta: se altera un fichero y se vuelve a cifrar -> la verificación lo detecta
    work = tmp / "manip"
    work.mkdir()
    tarp = work / "c.tar.gz"
    subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "600000", "-in", str(enc), "-out", str(tarp),
                    "-pass", "env:LP_PASS"], env=env, check=True)
    with tarfile.open(tarp) as tf:
        tf.extractall(work / "x", filter="data")
    rootdir = next((work / "x").iterdir())
    pol = rootdir / "codigo" / "config" / "publication-policy.yaml"
    pol.write_text(pol.read_text() + "\n# alterado\n")
    with tarfile.open(tarp, "w:gz") as tf:
        tf.add(rootdir, arcname=rootdir.name)
    forged = tmp / "manipulada.tar.gz.enc"
    subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "600000", "-salt", "-in", str(tarp), "-out", str(forged),
                    "-pass", "env:LP_PASS"], env=env, check=True)
    r = run(["scripts/backup.py", "verify", str(forged)], env, check=False)
    assert r.returncode == 2 and "DAÑADA" in r.stdout and "publication-policy.yaml" in r.stdout
    r = run(["scripts/backup.py", "restore", str(forged), "--target", str(tmp / "no")], env, check=False)
    assert r.returncode != 0 and not (tmp / "no").exists()


def test_restore_apply_state_recovers_users_and_keeps_previous(state):
    st, env, tmp = state
    run(["scripts/users.py", "add", "ana", "--role", "admin"], env)
    enc, _ = _create(env, tmp / "copias")
    (st / "secrets" / "users.json").unlink()                         # pérdida del estado
    run(["scripts/backup.py", "restore", str(enc), "--apply-state"], env)
    assert "ana" in json.loads((st / "secrets" / "users.json").read_text())["users"]
    assert stat.S_IMODE(os.stat(st / "secrets" / "users.json").st_mode) == 0o600
    assert list((st / "app-run").glob("pre-restore-*"))
    assert '"restauracion"' in (st / "app-run" / "audit" / "audit.jsonl").read_text()


def test_restore_refuses_non_empty_target(state):
    st, env, tmp = state
    enc, _ = _create(env, tmp / "copias")
    t = tmp / "ocupado"
    t.mkdir(); (t / "x").write_text("x")
    assert run(["scripts/backup.py", "restore", str(enc), "--target", str(t)], env, check=False).returncode != 0


def test_install_check_mode_changes_nothing():
    before = sorted(p.name for p in (ROOT / "data").iterdir())
    r = subprocess.run([str(ROOT / "scripts" / "install.sh"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    for s in ("Requisitos del sistema", "Python", "Node.js", "PostgreSQL", "Listo para instalar"):
        assert s in r.stdout
    assert sorted(p.name for p in (ROOT / "data").iterdir()) == before


def test_healthcheck_script(state):
    st, env, _ = state
    r = run(["scripts/healthcheck.py"], env, check=False)
    assert r.returncode in (0, 1, 2) and "Base de datos" in r.stdout and "Ejecución del IRC" in r.stdout and "Resultado:" in r.stdout
    assert "[FALLO] Base de datos" not in r.stdout and "[FALLO] Ejecución del IRC" not in r.stdout
