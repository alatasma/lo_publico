"""Usuarios, sesiones y perfiles (fase 6, preparación operativa del piloto).

Decisiones (autorizadas el 2026-12-10): acceso solo desde este equipo (127.0.0.1); usuarios y sesiones en ficheros locales
0600 (la base sigue siendo de solo lectura para la aplicación); perfiles Consulta / Analista / Administrador.

- Contraseñas: scrypt (n=2^15, r=8, p=1) con sal aleatoria; nunca se guardan ni se registran en claro. Mínimo 12 caracteres.
- Sesiones: token aleatorio de 256 bits en cookie HttpOnly + SameSite=Strict; en disco solo su SHA-256. Caducan tras 30 min de
  inactividad y 8 h desde el inicio. Al cambiar contraseña, perfil o desactivar un usuario, se cierran sus sesiones.
- Bloqueo: 5 intentos fallidos -> 15 min.
- Los ficheros se releen si cambian (la herramienta scripts/users.py y la API comparten almacén).
Ningún perfil cambia la política de publicación: el IRC sigue sujeto a features.irc (VISTA_PREVIA_INTERNA)."""
from __future__ import annotations

import contextvars
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

from . import config

STATE_DIR = Path(os.environ.get("LOPUBLICO_STATE_DIR", str(config.ROOT / "data")))
USERS_FILE = STATE_DIR / "secrets" / "users.json"
SESSIONS_FILE = STATE_DIR / "app-run" / "sessions.json"
COOKIE = "lp_session"
IDLE_SECONDS = 30 * 60
ABSOLUTE_SECONDS = 8 * 3600
MAX_FAILED, LOCK_SECONDS = 5, 15 * 60
MIN_PASSWORD = 12
USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,31}$")

ROLES = {
    "consulta": {"label": "Consulta", "perms": {"datos"}},
    "analista": {"label": "Analista", "perms": {"datos", "irc", "exportar_irc"}},
    "admin": {"label": "Administrador", "perms": {"datos", "irc", "exportar_irc", "admin"}},
}
PERM_LABELS = {"datos": "Portal de datos públicos", "irc": "Índice de Riesgo (vista previa interna)",
               "exportar_irc": "Exportaciones del IRC", "admin": "Administración (usuarios, auditoría, copias)"}

CURRENT: contextvars.ContextVar[dict | None] = contextvars.ContextVar("lp_user", default=None)   # usuario de la petición en curso
_lock = threading.RLock()
_users: dict = {}
_users_mtime = -1.0
_sessions: dict[str, dict] = {}
_sessions_mtime = -2


class AuthError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------- ficheros

def _write_private(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    os.chmod(path, 0o600)


def _load_users() -> dict:
    global _users, _users_mtime
    with _lock:
        try:
            m = USERS_FILE.stat().st_mtime_ns
        except FileNotFoundError:
            _users, _users_mtime = {}, -1.0
            return _users
        if m != _users_mtime:   # releer si otro proceso (scripts/users.py) cambió el fichero
            _users = json.loads(USERS_FILE.read_text(encoding="utf-8")).get("users", {})
            _users_mtime = m
        return _users


def _save_users(users: dict) -> None:
    global _users_mtime
    with _lock:
        _write_private(USERS_FILE, {"version": 1, "users": users})
        _users_mtime = -1.0
        _load_users()


def _load_sessions() -> None:
    """Relee el fichero si cambió (la herramienta de usuarios puede revocar sesiones desde otro proceso)."""
    global _sessions, _sessions_mtime
    with _lock:
        try:
            m = SESSIONS_FILE.stat().st_mtime_ns
        except FileNotFoundError:
            m = -1
        if m != _sessions_mtime:
            try:
                _sessions = json.loads(SESSIONS_FILE.read_text(encoding="utf-8")) if m != -1 else {}
            except ValueError:
                _sessions = {}
            _sessions_mtime = m


def _save_sessions() -> None:
    global _sessions_mtime
    _write_private(SESSIONS_FILE, _sessions)
    _sessions_mtime = SESSIONS_FILE.stat().st_mtime_ns


# ---------------------------------------------------------------- contraseñas

def _hash(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2 ** 15, r=8, p=1, maxmem=64 * 1024 * 1024, dklen=32).hex()


def check_password_policy(password: str, username: str = "") -> None:
    if len(password) < MIN_PASSWORD:
        raise AuthError("weak_password", f"La contraseña debe tener al menos {MIN_PASSWORD} caracteres.")
    if username and username.lower() in password.lower():
        raise AuthError("weak_password", "La contraseña no puede contener el nombre de usuario.")
    if len(set(password)) < 6:
        raise AuthError("weak_password", "La contraseña es demasiado repetitiva.")


# ---------------------------------------------------------------- gestión de usuarios

def list_users() -> list[dict]:
    return [{"username": u, "name": d.get("name"), "role": d["role"], "role_label": ROLES[d["role"]]["label"], "active": d.get("active", True),
             "created": d.get("created"), "last_login": d.get("last_login"), "locked": (d.get("locked_until") or 0) > time.time(),
             "must_change": d.get("must_change", False)} for u, d in sorted(_load_users().items())]


def create_user(username: str, name: str, role: str, password: str, must_change: bool = True) -> None:
    username = username.strip().lower()
    if not USERNAME_RE.match(username):
        raise AuthError("bad_username", "Nombre de usuario no válido (3-32 caracteres: letras minúsculas, números, punto, guion).")
    if role not in ROLES:
        raise AuthError("bad_role", "Perfil no válido.")
    check_password_policy(password, username)
    with _lock:
        users = dict(_load_users())
        if username in users:
            raise AuthError("exists", "Ya existe un usuario con ese nombre.")
        salt = secrets.token_bytes(16)
        users[username] = {"name": name.strip()[:80], "role": role, "salt": salt.hex(), "hash": _hash(password, salt), "active": True,
                           "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "failed": 0, "locked_until": 0, "must_change": must_change}
        _save_users(users)


def update_user(username: str, *, role: str | None = None, active: bool | None = None, password: str | None = None,
                must_change: bool | None = None) -> None:
    with _lock:
        users = dict(_load_users())
        if username not in users:
            raise AuthError("not_found", "No existe ese usuario.")
        u = dict(users[username])
        if role is not None:
            if role not in ROLES:
                raise AuthError("bad_role", "Perfil no válido.")
            if u["role"] == "admin" and role != "admin" and _active_admins(users) <= 1:
                raise AuthError("last_admin", "No se puede retirar el perfil al último administrador activo.")
            u["role"] = role
        if active is not None:
            if not active and u["role"] == "admin" and _active_admins(users) <= 1:
                raise AuthError("last_admin", "No se puede desactivar al último administrador activo.")
            u["active"] = active
            if active:
                u["failed"], u["locked_until"] = 0, 0
        if password is not None:
            check_password_policy(password, username)
            salt = secrets.token_bytes(16)
            u["salt"], u["hash"] = salt.hex(), _hash(password, salt)
            u["failed"], u["locked_until"] = 0, 0
        if must_change is not None:
            u["must_change"] = must_change
        users[username] = u
        _save_users(users)
        revoke_user_sessions(username)


def delete_user(username: str, force: bool = False) -> None:
    """force=True solo para limpiar usuarios temporales de pruebas (no lo expone la API ni la herramienta de usuarios)."""
    with _lock:
        users = dict(_load_users())
        if username not in users:
            raise AuthError("not_found", "No existe ese usuario.")
        if not force and users[username]["role"] == "admin" and _active_admins(users) <= 1:
            raise AuthError("last_admin", "No se puede eliminar al último administrador activo.")
        del users[username]
        _save_users(users)
        revoke_user_sessions(username)


def _active_admins(users: dict) -> int:
    return sum(1 for d in users.values() if d["role"] == "admin" and d.get("active", True))


# ---------------------------------------------------------------- sesiones

def _th(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def login(username: str, password: str) -> tuple[str, dict]:
    username = (username or "").strip().lower()
    with _lock:
        users = dict(_load_users())
        u = users.get(username)
        now = time.time()
        if not u:
            _hash(password or "x", b"0" * 16)          # tiempo constante aproximado: no revela si el usuario existe
            raise AuthError("invalid", "Usuario o contraseña incorrectos.")
        if not u.get("active", True):
            raise AuthError("disabled", "Usuario desactivado. Contacte con el administrador.")
        if (u.get("locked_until") or 0) > now:
            raise AuthError("locked", "Cuenta bloqueada temporalmente por intentos fallidos. Inténtelo en unos minutos.")
        if not hmac.compare_digest(_hash(password or "", bytes.fromhex(u["salt"])), u["hash"]):
            u = dict(u)
            u["failed"] = u.get("failed", 0) + 1
            locked = u["failed"] >= MAX_FAILED
            if locked:
                u["locked_until"], u["failed"] = now + LOCK_SECONDS, 0
            users[username] = u
            _save_users(users)
            raise AuthError("locked" if locked else "invalid",
                            "Cuenta bloqueada temporalmente por intentos fallidos." if locked else "Usuario o contraseña incorrectos.")
        u = dict(u)
        u["failed"], u["locked_until"], u["last_login"] = 0, 0, time.strftime("%Y-%m-%dT%H:%M:%S%z")
        users[username] = u
        _save_users(users)
        _load_sessions()
        _purge(now)
        token = secrets.token_urlsafe(32)
        _sessions[_th(token)] = {"user": username, "created": now, "last": now}
        _save_sessions()
        return token, public_user(username)


def logout(token: str | None) -> None:
    if not token:
        return
    with _lock:
        _load_sessions()
        if _sessions.pop(_th(token), None) is not None:
            _save_sessions()


def revoke_user_sessions(username: str) -> None:
    with _lock:
        _load_sessions()
        n = len(_sessions)
        for k in [k for k, v in _sessions.items() if v["user"] == username]:
            del _sessions[k]
        if len(_sessions) != n:
            _save_sessions()


def _purge(now: float) -> None:
    for k in [k for k, v in _sessions.items() if now - v["last"] > IDLE_SECONDS or now - v["created"] > ABSOLUTE_SECONDS]:
        del _sessions[k]


def session_user(token: str | None) -> dict | None:
    """Usuario de la sesión, o None si no existe, caducó o el usuario ya no está activo. Renueva la inactividad."""
    if not token:
        return None
    now = time.time()
    with _lock:
        _load_sessions()
        s = _sessions.get(_th(token))
        if not s:
            return None
        if now - s["last"] > IDLE_SECONDS or now - s["created"] > ABSOLUTE_SECONDS:
            del _sessions[_th(token)]
            _save_sessions()
            return None
        u = _load_users().get(s["user"])
        if not u or not u.get("active", True):
            del _sessions[_th(token)]
            _save_sessions()
            return None
        if now - s["last"] > 60:                         # no escribir en disco en cada petición
            s["last"] = now
            _save_sessions()
        return public_user(s["user"])


def public_user(username: str) -> dict:
    u = _load_users()[username]
    role = ROLES[u["role"]]
    return {"username": username, "name": u.get("name") or username, "role": u["role"], "role_label": role["label"],
            "permissions": sorted(role["perms"]), "must_change": u.get("must_change", False)}


def change_own_password(username: str, current: str, new: str) -> None:
    u = _load_users().get(username)
    if not u or not hmac.compare_digest(_hash(current or "", bytes.fromhex(u["salt"])), u["hash"]):
        raise AuthError("invalid", "La contraseña actual no es correcta.")
    if current == new:
        raise AuthError("weak_password", "La nueva contraseña debe ser distinta de la actual.")
    update_user(username, password=new, must_change=False)
