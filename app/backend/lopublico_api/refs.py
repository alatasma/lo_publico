"""Identificadores opacos de proveedor (fase 6, entrega 3).

Las claves internas de proveedor (p. ej. 'sup:nif:<NIF>' o 'sup:name:<fuente>:<hash>') no salen por la API ni aparecen en URL o
pantallas: se sustituyen por una referencia opaca 'e' + 20 hex = HMAC-SHA256(clave secreta local, clave interna).
- Estable mientras no cambie la clave secreta (data/secrets/supplier-ref.key, 0600, fuera del repositorio).
- No reversible sin la clave: no se puede obtener el NIF a partir de la referencia.
- La resolución inversa usa un índice en memoria de los proveedores publicados (mv_supplier: ~154.000).
No cambia la base, la política (mismos nombres de campo) ni ningún resultado."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import threading
import time

from . import config
from .db import fetch_all

KEY_FILE = config.ROOT / "data" / "secrets" / "supplier-ref.key"
REF_RE = re.compile(r"^e[0-9a-f]{20}$")
_lock = threading.RLock()   # reentrante: resolve() -> _build() -> to_ref() -> _secret()
_key: bytes | None = None
_index: dict[str, str] = {}
_built_at = 0.0
REBUILD_MIN_SECONDS = 300


def _secret() -> bytes:
    global _key
    if _key is None:
        with _lock:
            if _key is None:
                if not KEY_FILE.exists():
                    KEY_FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    with os.fdopen(fd, "w") as f:
                        f.write(secrets.token_hex(32))
                _key = bytes.fromhex(KEY_FILE.read_text().strip())
    return _key


def to_ref(key: str | None) -> str | None:
    """Clave interna -> referencia opaca. None se mantiene."""
    if not key:
        return None
    return "e" + hmac.new(_secret(), key.encode(), hashlib.sha256).hexdigest()[:20]


def is_ref(v: str | None) -> bool:
    return bool(v) and bool(REF_RE.match(v))


def _build() -> None:
    global _index, _built_at
    idx = {to_ref(r["id"]): r["id"] for r in fetch_all("SELECT id FROM mv_supplier")}
    _index, _built_at = idx, time.time()


def resolve(ref: str | None) -> str | None:
    """Referencia opaca -> clave interna (solo para consultar). Devuelve None si no existe o no es una referencia."""
    if not is_ref(ref):
        return None
    if not _index:
        with _lock:
            if not _index:
                _build()
    k = _index.get(ref)
    if k is None and time.time() - _built_at > REBUILD_MIN_SECONDS:   # la capa pública pudo refrescarse
        with _lock:
            _build()
        k = _index.get(ref)
    return k
