"""Estado operativo del servicio (fase 6, preparación operativa). Lo usan el panel de administración (/admin/status) y la
comprobación de salud (scripts/healthcheck.sh). Solo lectura."""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from . import __version__, audit, auth, config, policy
from . import risk as RISK
from . import risk_explain as X
from .db import fetch_one

BACKUP_LOG = auth.STATE_DIR / "app-run" / "backups.jsonl"
MIN_FREE_GB = 5


def _check(name: str, ok: bool | None, detail: str, level_if_bad: str = "fallo") -> dict:
    return {"name": name, "status": "ok" if ok else ("aviso" if ok is None else level_if_bad), "detail": detail}


def last_backup() -> dict | None:
    if not BACKUP_LOG.exists():
        return None
    lines = [l for l in BACKUP_LOG.read_text(encoding="utf-8").splitlines() if l.strip()]
    return json.loads(lines[-1]) if lines else None


def status() -> dict:
    checks = []
    db = {}
    try:
        row = fetch_one("SELECT current_user AS u, current_setting('default_transaction_read_only') AS ro")
        db = {"role": row["u"], "read_only": row["ro"] == "on"}
        checks.append(_check("Base de datos", True, f"conectada con el rol {row['u']} en solo lectura" if db["read_only"] else "conectada SIN solo lectura"))
        if not db["read_only"]:
            checks[-1]["status"] = "fallo"
    except Exception as e:  # noqa: BLE001
        checks.append(_check("Base de datos", False, f"no disponible ({type(e).__name__})"))
    trace = None
    try:
        run = fetch_one("SELECT run_id, methodology_version, finished_at FROM mv_risk_run")
        trace = X.traceability(run, RISK.methodology(), True)
        checks.append(_check("Ejecución del IRC", trace["integrity_ok"],
                             f"{trace['run_id']} · metodología y código idénticos a los del cálculo" if trace["integrity_ok"]
                             else f"{trace and trace['run_id']} · discrepancias: {[k for k, v in trace['checks'].items() if not v]}"))
    except Exception as e:  # noqa: BLE001
        checks.append(_check("Ejecución del IRC", False, f"no se pudo comprobar ({type(e).__name__})"))
    av = audit.verify()
    checks.append(_check("Registro de auditoría", av["ok"], f"{av['entries']} entradas, cadena de huellas íntegra" if av["ok"]
                         else f"cadena rota en {av['first_error']}"))
    free = shutil.disk_usage(auth.STATE_DIR).free / 1e9
    checks.append(_check("Espacio en disco", free >= MIN_FREE_GB or None, f"{free:,.1f} GB libres".replace(",", "X").replace(".", ",").replace("X", ".")))
    lb = last_backup()
    age_days = (time.time() - lb["epoch"]) / 86400 if lb else None
    checks.append(_check("Copia de seguridad", (age_days is not None and age_days <= 7) or None,
                         "ninguna registrada" if lb is None else f"última hace {age_days:.1f} días ({lb['file']})"))
    checks.append(_check("Publicación externa", not config.EXTERNAL_PUBLICATION,
                         "desactivada" if not config.EXTERNAL_PUBLICATION else "ACTIVADA (no autorizada para el IRC)"))
    users = auth.list_users()
    sessions = 0
    try:
        auth._load_sessions()
        sessions = len(auth._sessions)
    except Exception:  # noqa: BLE001
        pass
    today = time.strftime("%Y-%m-%d")
    n_exports = 0
    from . import exports as EX
    if EX.LOG_FILE.exists():
        n_exports = sum(1 for l in EX.LOG_FILE.read_text(encoding="utf-8").splitlines() if f'"at": "{today}' in l)
    overall = "fallo" if any(c["status"] == "fallo" for c in checks) else ("aviso" if any(c["status"] == "aviso" for c in checks) else "ok")
    return {
        "overall": overall, "checks": checks, "version": __version__, "policy_version": policy.load()["version"],
        "methodology_version": RISK.methodology()["methodology_version"], "irc_publication_status": RISK.feature_status(),
        "run_id": trace and trace["run_id"], "db": db,
        "users": {"total": len(users), "active": sum(1 for u in users if u["active"]),
                  "by_role": {r: sum(1 for u in users if u["role"] == r) for r in auth.ROLES}},
        "active_sessions": sessions, "exports_today": n_exports, "last_backup": lb,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
