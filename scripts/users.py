"""Gestión de usuarios de LO PÚBLICO desde la línea de órdenes (alta del primer administrador y operaciones de soporte).

    .venv/bin/python -I scripts/users.py list
    .venv/bin/python -I scripts/users.py add <usuario> --role admin|analista|consulta [--name "Nombre"]
    .venv/bin/python -I scripts/users.py role <usuario> <perfil>
    .venv/bin/python -I scripts/users.py disable|enable <usuario>
    .venv/bin/python -I scripts/users.py reset-password <usuario>
    .venv/bin/python -I scripts/users.py delete <usuario>
    .venv/bin/python -I scripts/users.py verify-audit

La contraseña se pide por teclado (no se acepta como argumento para que no quede en el historial). Con LOPUBLICO_PASSWORD_FILE se
lee de un fichero (uso automatizado; el fichero debe ser 0600). Cada operación queda en el registro de auditoría."""
from __future__ import annotations

import argparse
import getpass
import os
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))
from lopublico_api import audit, auth  # noqa: E402

ACTOR = f"cli:{getpass.getuser()}"


def _password(confirm: bool = True) -> str:
    pf = os.environ.get("LOPUBLICO_PASSWORD_FILE")
    if pf:
        if stat.S_IMODE(os.stat(pf).st_mode) & 0o077:
            raise SystemExit("LOPUBLICO_PASSWORD_FILE debe tener permisos 0600")
        return Path(pf).read_text(encoding="utf-8").strip()
    p1 = getpass.getpass("Contraseña (mín. 12 caracteres): ")
    if confirm and getpass.getpass("Repita la contraseña: ") != p1:
        raise SystemExit("Las contraseñas no coinciden.")
    return p1


def main() -> int:
    ap = argparse.ArgumentParser(description="Usuarios de LO PÚBLICO")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    a = sub.add_parser("add"); a.add_argument("username"); a.add_argument("--role", required=True, choices=list(auth.ROLES)); a.add_argument("--name", default="")
    a.add_argument("--no-must-change", action="store_true", help="no obligar a cambiar la contraseña en el primer acceso")
    r = sub.add_parser("role"); r.add_argument("username"); r.add_argument("role", choices=list(auth.ROLES))
    for c in ("disable", "enable", "reset-password", "delete"):
        sub.add_parser(c).add_argument("username")
    sub.add_parser("verify-audit")
    args = ap.parse_args()
    try:
        if args.cmd == "list":
            for u in auth.list_users():
                print(f"{u['username']:<20} {u['role_label']:<14} {'activo' if u['active'] else 'DESACTIVADO':<12} "
                      f"{'bloqueado ' if u['locked'] else ''}{'debe cambiar contraseña ' if u['must_change'] else ''}último acceso: {u['last_login'] or '—'}")
        elif args.cmd == "add":
            auth.create_user(args.username, args.name, args.role, _password(), must_change=not args.no_must_change)
            audit.record("usuario_creado", user=ACTOR, target=args.username.lower(), role=args.role)
            print(f"Usuario {args.username} creado con perfil {auth.ROLES[args.role]['label']}.")
        elif args.cmd == "role":
            auth.update_user(args.username, role=args.role)
            audit.record("usuario_modificado", user=ACTOR, target=args.username, role=args.role)
            print("Perfil actualizado; sus sesiones abiertas se han cerrado.")
        elif args.cmd in ("disable", "enable"):
            auth.update_user(args.username, active=args.cmd == "enable")
            audit.record("usuario_modificado", user=ACTOR, target=args.username, active=args.cmd == "enable")
            print("Hecho.")
        elif args.cmd == "reset-password":
            auth.update_user(args.username, password=_password(), must_change=True)
            audit.record("usuario_modificado", user=ACTOR, target=args.username, password_reset=True)
            print("Contraseña restablecida; deberá cambiarla en el próximo acceso.")
        elif args.cmd == "delete":
            auth.delete_user(args.username)
            audit.record("usuario_eliminado", user=ACTOR, target=args.username)
            print("Usuario eliminado.")
        elif args.cmd == "verify-audit":
            v = audit.verify()
            print(("Íntegro" if v["ok"] else f"CADENA ROTA en {v['first_error']}") + f" · {v['entries']} entradas")
            return 0 if v["ok"] else 2
    except auth.AuthError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
