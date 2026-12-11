"""Comprobación operativa final antes del piloto (fase 6). La ejecuta el administrador, con la aplicación en marcha:

    .venv/bin/python -I scripts/final_check.py                  # completa (pide la contraseña del administrador y la de la copia)
    .venv/bin/python -I scripts/final_check.py --skip-fingerprint   # sin recorrer los 53 GB de la ejecución congelada

Pasos (cada uno OK/FALLO; informe sin secretos en data/app-run/checks/):
 0. Condiciones del piloto: publicación externa desactivada, IRC en VISTA_PREVIA_INTERNA, API y web escuchando solo en 127.0.0.1,
    PostgreSQL sin TCP, metodología y código idénticos a los de la ejecución.
 1. Acceso de administrador: inicio de sesión real contra la API, perfil, panel de administración y cierre de sesión.
 2. Permisos de los tres perfiles: pruebas automáticas con usuarios TEMPORALES en un directorio aislado (no se crean usuarios en el
    almacén real) y comprobación en vivo de que sin sesión todo está cerrado.
 3. Integridad de la auditoría: cadena de huellas, permisos y ausencia de claves internas de proveedor.
 4. Copia y restauración en un entorno separado: verificación de la última copia, restauración en un directorio temporal,
    comparación con el estado vivo y arranque de una API aparte (127.0.0.1:8799) sobre el estado restaurado para iniciar sesión.
 5. Comprobación de salud completa.
 6. Ejecución histórica intacta: huella de contenido de las 11 tablas comparada con la línea base, fila de lp_risk.run y vistas.
Las contraseñas se piden por teclado, se usan solo en memoria y no se escriben en ningún sitio."""
from __future__ import annotations

import getpass
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = str(ROOT / ".venv" / "bin" / "python")
sys.path.insert(0, str(ROOT / "app" / "backend"))
from lopublico_api import audit, auth, config, ops, policy, risk_explain  # noqa: E402

API = "http://127.0.0.1:8765/api/v1"
BASELINE = ROOT / "docs" / "operacion" / "linea-base-ejecucion-congelada.json"
results: list[dict] = []


def step(name: str, ok: bool, detail: str) -> bool:
    results.append({"step": name, "ok": ok, "detail": detail})
    print(f"  [{'OK' if ok else 'FALLO'}] {name}: {detail}", flush=True)
    return ok


def req(url: str, method: str = "GET", body: dict | None = None, cookie: str | None = None) -> tuple[int, dict, str | None]:
    h = {"Content-Type": "application/json"} if body is not None else {}
    if cookie:
        h["Cookie"] = cookie
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            sc = resp.headers.get("Set-Cookie")
            return resp.status, json.loads(resp.read() or b"{}"), sc.split(";")[0] if sc else None
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}"), None
    except (urllib.error.URLError, OSError):
        return 0, {"error": "no responde (¿aplicación detenida? scripts/app.sh start)"}, None


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------- 0
def conditions() -> None:
    print("0. Condiciones del piloto")
    step("Publicación externa", not config.EXTERNAL_PUBLICATION, "desactivada" if not config.EXTERNAL_PUBLICATION else "ACTIVADA")
    st = (policy.load().get("features") or {}).get("irc", {}).get("status")
    step("Estado del IRC en la política", st == "VISTA_PREVIA_INTERNA", st or "sin definir")
    out = subprocess.run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"], capture_output=True, text=True).stdout
    binds = {port: sorted({l.split()[8] for l in out.splitlines() if l.split()[-2:-1] and l.split()[8].endswith(f":{port}")}) for port in ("3000", "8765")}
    local = all(b and all(x.startswith("127.0.0.1:") for x in v) for b, v in ((bool(binds[p]), binds[p]) for p in binds))
    step("Escucha solo en 127.0.0.1", local, "; ".join(f"{p}: {', '.join(v) or 'no escucha'}" for p, v in binds.items()))
    pg_tcp = [l for l in out.splitlines() if l.startswith("postgres")]
    step("PostgreSQL sin TCP", not pg_tcp, "solo socket Unix" if not pg_tcp else f"escucha en TCP: {pg_tcp}")
    reg = risk_explain.maturity()["runs"]["20261209T032937Z"]
    same = risk_explain._sha(risk_explain.METHODOLOGY_FILE) == reg["methodology_sha256"] and risk_explain.code_sha256() == reg["code_sha256"]
    step("Metodología y código de reglas", same, "idénticos a los de la ejecución congelada" if same else "DISTINTOS de los de la ejecución")


# ---------------------------------------------------------------- 1
def admin_access() -> tuple[str, str] | None:
    print("1. Acceso de administrador")
    admins = [u for u in auth.list_users() if u["role"] == "admin" and u["active"]]
    if not step("Administradores activos", bool(admins), ", ".join(u["username"] for u in admins) or "ninguno: cree uno con scripts/users.py add"):
        return None
    user = input(f"   Usuario administrador [{admins[0]['username']}]: ").strip() or admins[0]["username"]
    pw = getpass.getpass("   Contraseña (no se muestra ni se guarda): ")
    code, body, cookie = req(API + "/auth/login", "POST", {"username": user, "password": pw})
    if not step("Inicio de sesión", code == 200 and bool(cookie), f"HTTP {code}" + (f" · {body.get('error')}" if code != 200 else "")):
        return None
    me = req(API + "/auth/me", cookie=cookie)[1].get("user") or {}
    step("Perfil de la sesión", me.get("role") == "admin" and not me.get("must_change"),
         f"{me.get('role_label')}" + (" · DEBE CAMBIAR la contraseña inicial" if me.get("must_change") else ""))
    for path in ("/admin/status", "/admin/users", "/admin/audit?limit=5", "/risk/explore?page_size=1"):
        step(f"Acceso a {path.split('?')[0]}", req(API + path, cookie=cookie)[0] == 200, "permitido")
    req(API + "/auth/logout", "POST", {}, cookie)
    step("Cierre de sesión", req(API + "/auth/me", cookie=cookie)[0] == 401, "la sesión cerrada ya no sirve")
    return user, pw


# ---------------------------------------------------------------- 2
def profiles() -> None:
    print("2. Permisos de los tres perfiles")
    for path in ("/processes?page_size=1", "/risk/explore", "/admin/users", "/risk/export/search.csv"):
        step(f"Sin sesión: {path.split('?')[0]}", req(API + path)[0] == 401, "rechazado (401)")
    r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_phase6_ops.py", "-k",
                        "profile or anonymous or consulta or analyst or admin_profile or must_change or csrf or lockout or disabled or role_change"],
                       cwd=ROOT / "app" / "backend", capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["sin salida"])[-1]
    step("Consulta / Analista / Administrador (pruebas aisladas, sin usuarios reales)", r.returncode == 0, last)


# ---------------------------------------------------------------- 3
def audit_integrity() -> None:
    print("3. Integridad de la auditoría")
    v = audit.verify()
    step("Cadena de huellas", v["ok"], f"{v['entries']} entradas íntegras" if v["ok"] else f"rota en {v['first_error']}")
    mode = oct(os.stat(audit.CURRENT).st_mode & 0o777) if audit.CURRENT.exists() else "—"
    step("Permisos del registro", mode == "0o600", mode)
    txt = "".join(p.read_text(encoding="utf-8") for p in audit.AUDIT_DIR.glob("audit*.jsonl"))
    leaks = len(re.findall(r"sup(?::|%3A)(?:nif|name|pseudo)", txt, re.I))
    step("Sin claves internas de proveedor", leaks == 0, f"{leaks} apariciones")


# ---------------------------------------------------------------- 4
def backup_restore(creds: tuple[str, str] | None, backup_path: str | None) -> None:
    print("4. Copia y restauración en un entorno separado")
    log = auth.STATE_DIR / "app-run" / "backups.jsonl"
    entries = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    enc = Path(backup_path) if backup_path else (Path(entries[-1]["path"]) if entries else None)
    if not step("Copia disponible", bool(enc and enc.exists()), str(enc) if enc else "ninguna: scripts/backup.py create"):
        return
    env = dict(os.environ, LP_FC_PASS=getpass.getpass("   Contraseña de la copia (no se muestra ni se guarda): "), LOPUBLICO_BACKUP_PASS_ENV="LP_FC_PASS")
    with tempfile.TemporaryDirectory(prefix="lp-final-check-") as tmp:
        tmp = Path(tmp)
        os.chmod(tmp, 0o700)
        r = subprocess.run([PY, "-I", str(ROOT / "scripts" / "backup.py"), "verify", str(enc)], env=env, capture_output=True, text=True)
        if not step("Verificación de huellas de la copia", r.returncode == 0, (r.stdout.strip() or r.stderr.strip())[:160]):
            return
        r = subprocess.run([PY, "-I", str(ROOT / "scripts" / "backup.py"), "restore", str(enc), "--target", str(tmp / "restaurado")],
                           env=env, capture_output=True, text=True)
        if not step("Restauración en directorio temporal", r.returncode == 0, str(tmp / "restaurado")):
            return
        rest = tmp / "restaurado" / "estado"
        live = auth.STATE_DIR
        step("Clave de identificadores opacos", sha(rest / "secrets/supplier-ref.key") == sha(live / "secrets/supplier-ref.key"),
             "idéntica a la vigente")
        users_r = set(json.loads((rest / "secrets/users.json").read_text())["users"])
        users_l = set(json.loads((live / "secrets/users.json").read_text())["users"])
        step("Usuarios", users_r == users_l, f"copia: {sorted(users_r)} · vigentes: {sorted(users_l)}")
        a_r = (rest / "app-run/audit/audit.jsonl").read_text(encoding="utf-8").splitlines() if (rest / "app-run/audit/audit.jsonl").exists() else []
        a_l = audit.CURRENT.read_text(encoding="utf-8").splitlines()
        created = json.loads((tmp / "restaurado" / "MANIFEST.json").read_text())["created"]
        first_live = json.loads(a_l[0])["ts"] if a_l else None
        empty_ok = not a_r and (first_live is None or first_live >= created)   # no había auditoría cuando se hizo la copia
        step("Auditoría restaurada", (bool(a_r) or empty_ok) and a_l[: len(a_r)] == a_r,
             f"{len(a_r)} entradas, prefijo exacto del registro vigente" if a_r else
             ("vacía: no había auditoría al crear la copia" if empty_ok else "VACÍA aunque había auditoría al crear la copia"))
        # entorno separado: una segunda API sobre el estado restaurado, solo en 127.0.0.1:8799
        state = tmp / "estado-separado" / "data"
        shutil.copytree(rest, state)
        senv = dict(os.environ, LOPUBLICO_STATE_DIR=str(state))
        proc = subprocess.Popen([PY, "-m", "uvicorn", "lopublico_api.main:app", "--host", "127.0.0.1", "--port", "8799", "--log-level", "warning"],
                                cwd=ROOT / "app" / "backend", env=senv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            for _ in range(40):
                try:
                    if urllib.request.urlopen("http://127.0.0.1:8799/api/v1/health", timeout=2).status == 200:
                        break
                except Exception:  # noqa: BLE001
                    time.sleep(0.5)
            if creds:
                code, body, cookie = req("http://127.0.0.1:8799/api/v1/auth/login", "POST", {"username": creds[0], "password": creds[1]})
                ok = code == 200 and req("http://127.0.0.1:8799/api/v1/admin/status", cookie=cookie)[0] == 200
                step("Inicio de sesión en el entorno restaurado (127.0.0.1:8799)", ok,
                     "el administrador entra con el estado restaurado" if ok else f"HTTP {code} · {body.get('error')} (¿contraseña cambiada después de la copia?)")
            else:
                step("Inicio de sesión en el entorno restaurado", False, "sin credenciales de administrador (paso 1)")
        finally:
            proc.terminate()
            proc.wait(timeout=20)
        step("Limpieza del entorno separado", True, "API temporal detenida; el directorio temporal se elimina")


# ---------------------------------------------------------------- 5
def health() -> None:
    print("5. Comprobación de salud")
    r = subprocess.run([PY, "-I", str(ROOT / "scripts" / "healthcheck.py")], capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("["):
            status, rest = line[1:6].strip(), line[8:]
            name, _, detail = rest.partition(": ")
            step(f"Salud · {name}", status in ("OK", "AVISO") and not (name == "Copia de seguridad" and status != "OK"), f"{status.lower()} · {detail}")


# ---------------------------------------------------------------- 6
def frozen_run(skip: bool) -> None:
    print("6. Ejecución histórica")
    if skip:
        r = subprocess.run([PY, "-I", "-c", "import sys;sys.path.insert(0,'pg');from common import connect\n"
                            "with connect() as c:\n c.execute('SET default_transaction_read_only=on')\n"
                            " print(c.execute('select (select count(*) from lp_risk_run_20261209t032937z.score),(select count(*) from lp_risk_run_20261209t032937z.signal)').fetchone())"],
                           cwd=ROOT, capture_output=True, text=True)
        step("Recuento de filas (rápido)", "(9479853, 94798530)" in r.stdout, r.stdout.strip() or r.stderr.strip()[:120])
        return
    if not step("Línea base disponible", BASELINE.exists(), str(BASELINE.relative_to(ROOT))):
        return
    reg = {l.split()[1]: l.split()[0] for l in (ROOT / "docs/operacion/linea-base-ejecucion-congelada.sha256").read_text().splitlines() if l.strip()}
    intact = all(sha(ROOT / f) == h for f, h in reg.items())
    if not step("Línea base y script sin alterar", intact, "huellas registradas en linea-base-ejecucion-congelada.sha256" if intact
                else "LA LÍNEA BASE O EL SCRIPT HAN CAMBIADO: no se puede usar como referencia"):
        return
    print("   Recorriendo las 11 tablas (~53 GB, varios minutos)…", flush=True)
    r = subprocess.run([PY, "-I", str(ROOT / "scripts" / "frozen_run_fingerprint.py"), "--compare", str(BASELINE)], capture_output=True, text=True)
    step("Huella de contenido, fila de lp_risk.run y vistas lp_risk.current_*", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[:200])


def main() -> int:
    skip = "--skip-fingerprint" in sys.argv
    if req(API + "/health")[0] != 200:
        print("La aplicación no responde en 127.0.0.1:8765. Arránquela antes: scripts/pg.sh start && scripts/app.sh start")
        return 3
    bpath = sys.argv[sys.argv.index("--backup") + 1] if "--backup" in sys.argv else None
    print("Comprobación operativa final — LO PÚBLICO (piloto controlado)\n")
    conditions()
    creds = admin_access()
    profiles()
    audit_integrity()
    backup_restore(creds, bpath)
    health()
    frozen_run(skip)
    creds = None  # noqa: F841 — la contraseña no se conserva
    bad = [r for r in results if not r["ok"]]
    out = auth.STATE_DIR / "app-run" / "checks"
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    report = out / f"comprobacion-{time.strftime('%Y%m%dT%H%M%S')}.json"
    fd = os.open(report, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "ok": not bad, "results": results}, f, ensure_ascii=False, indent=1)
    audit.record("comprobacion_final", user=f"cli:{getpass.getuser()}", ok=not bad, failed=[r["step"] for r in bad] or None, report=report.name)
    print(f"\nResultado: {'TODO CORRECTO' if not bad else f'{len(bad)} comprobaciones con FALLO'} · informe: {report}")
    return 0 if not bad else 2


if __name__ == "__main__":
    raise SystemExit(main())
