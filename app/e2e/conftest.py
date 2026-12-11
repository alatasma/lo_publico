"""Usuarios temporales para las pruebas de interfaz (fase 6, preparación operativa).

Se crean en el almacén real de la aplicación en marcha (data/secrets/users.json) con contraseñas aleatorias que no se muestran ni
se guardan, y se eliminan al terminar la sesión de pruebas. Sus acciones quedan en el registro de auditoría como cualquier otra."""
import os
import secrets
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app" / "backend"))

E2E_USERS = {"e2e-analista": "analista", "e2e-admin": "admin", "e2e-consulta": "consulta", "e2e-carga": "analista"}
PASSWORDS: dict[str, str] = {}


ALLOW = os.environ.get("LOPUBLICO_E2E_ALLOW_TEMP_USERS") == "1"


def pytest_collection_modifyitems(config, items):
    """Desde el 2026-12-10 no se crean usuarios en el almacén real sin autorización del responsable: estas pruebas solo se
    ejecutan con LOPUBLICO_E2E_ALLOW_TEMP_USERS=1 (crean usuarios temporales y los eliminan al terminar)."""
    if not ALLOW:
        skip = pytest.mark.skip(reason="requiere LOPUBLICO_E2E_ALLOW_TEMP_USERS=1 (crea usuarios temporales; necesita autorización)")
        for it in items:
            it.add_marker(skip)


@pytest.fixture(scope="session", autouse=True)
def e2e_users():
    if not ALLOW:
        yield {}
        return
    from lopublico_api import auth
    for u, role in E2E_USERS.items():
        PASSWORDS[u] = "E2e-" + secrets.token_urlsafe(18)
        if u in {x["username"] for x in auth.list_users()}:
            auth.delete_user(u, force=True)
        auth.create_user(u, f"Pruebas automáticas ({role})", role, PASSWORDS[u], must_change=False)
    yield PASSWORDS
    for u in E2E_USERS:
        try:
            auth.delete_user(u, force=True)
        except auth.AuthError:
            pass
