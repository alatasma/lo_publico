"""Registro de auditoría (fase 6, preparación operativa): accesos, consultas relevantes, exportaciones y operaciones sensibles.

- Fichero JSONL 0600 en data/app-run/audit/audit.jsonl; rota al superar ROTATE_BYTES (audit-<fecha>.jsonl) sin romper la cadena.
- Cadena de huellas: cada entrada incluye la huella de la anterior (prev) y la suya (hash = SHA-256(prev + entrada)), de modo
  que cualquier modificación o borrado intermedio se detecta con verify().
- Sin contraseñas, tokens ni datos de proveedores. Las consultas se registran con su plantilla de ruta y sus parámetros
  (identificadores de expediente y referencias opacas, no claves internas)."""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path

from .auth import STATE_DIR

AUDIT_DIR = STATE_DIR / "app-run" / "audit"
CURRENT = AUDIT_DIR / "audit.jsonl"
ROTATE_BYTES = 50 * 1024 * 1024
GENESIS = "0" * 64
_lock = threading.Lock()
LOCK_FILE = AUDIT_DIR / ".lock"


def _tail_hash(f: Path) -> str | None:
    with open(f, "rb") as fh:
        fh.seek(0, os.SEEK_END)
        size = fh.tell()
        fh.seek(max(0, size - 65536))
        lines = [l for l in fh.read().splitlines() if l.strip()]
    return json.loads(lines[-1])["hash"] if lines else None


def _last_hash() -> str:
    """Última huella, leída del fichero (la API y la herramienta de usuarios escriben en el mismo registro)."""
    files = ([CURRENT] if CURRENT.exists() else []) + sorted(AUDIT_DIR.glob("audit-*.jsonl"), reverse=True)
    for f in files:
        h = _tail_hash(f)
        if h:
            return h
    return GENESIS


def _digest(prev: str, body: dict) -> str:
    return hashlib.sha256((prev + json.dumps(body, ensure_ascii=False, sort_keys=True, default=str)).encode()).hexdigest()


def record(event: str, **fields) -> None:
    import fcntl
    with _lock:
        AUDIT_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
        lfd = os.open(LOCK_FILE, os.O_WRONLY | os.O_CREAT, 0o600)
        try:
            fcntl.flock(lfd, fcntl.LOCK_EX)          # exclusión entre procesos
            if CURRENT.exists() and CURRENT.stat().st_size > ROTATE_BYTES:
                CURRENT.rename(AUDIT_DIR / f"audit-{time.strftime('%Y%m%dT%H%M%S')}.jsonl")
            prev = _last_hash()
            body = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "event": event, **{k: v for k, v in fields.items() if v is not None}}
            h = _digest(prev, body)
            fd = os.open(CURRENT, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as f:
                f.write(json.dumps({**body, "prev": prev, "hash": h}, ensure_ascii=False, default=str) + "\n")
        finally:
            fcntl.flock(lfd, fcntl.LOCK_UN)
            os.close(lfd)


def entries(limit: int = 200, user: str | None = None, event: str | None = None) -> list[dict]:
    out = []
    files = ([CURRENT] if CURRENT.exists() else []) + sorted(AUDIT_DIR.glob("audit-*.jsonl"), reverse=True)
    for f in files:
        for line in reversed(f.read_text(encoding="utf-8").splitlines()):
            e = json.loads(line)
            if user and e.get("user") != user:
                continue
            if event and e.get("event") != event:
                continue
            out.append({k: v for k, v in e.items() if k not in ("prev", "hash")})
            if len(out) >= limit:
                return out
    return out


def verify() -> dict:
    """Recorre toda la cadena. Devuelve {ok, entries, first_error}."""
    prev, n = GENESIS, 0
    for f in sorted(AUDIT_DIR.glob("audit-*.jsonl")) + ([CURRENT] if CURRENT.exists() else []):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            e = json.loads(line)
            h, p = e.pop("hash"), e.pop("prev")
            if p != prev or _digest(p, e) != h:
                return {"ok": False, "entries": n, "first_error": f"{f.name}:{i}"}
            prev, n = h, n + 1
    return {"ok": True, "entries": n, "first_error": None}
