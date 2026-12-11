import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / "pg"))

# Estado de la aplicación (usuarios, sesiones, auditoría, registro de exportaciones) en un directorio temporal: las pruebas nunca
# tocan los usuarios ni los registros reales. Debe fijarse ANTES de importar la aplicación.
import os  # noqa: E402
import tempfile  # noqa: E402

STATE = Path(tempfile.mkdtemp(prefix="lopublico-test-")) / "data"
os.environ["LOPUBLICO_STATE_DIR"] = str(STATE)

from lopublico_api import auth  # noqa: E402
from lopublico_api.main import app  # noqa: E402

TEST_PASSWORDS = {"t-admin": "Prueba-admin-2026!", "t-analista": "Prueba-analista-2026!", "t-consulta": "Prueba-consulta-2026!"}
for _u, _r in (("t-admin", "admin"), ("t-analista", "analista"), ("t-consulta", "consulta")):
    auth.create_user(_u, f"Usuario de prueba {_r}", _r, TEST_PASSWORDS[_u], must_change=False)


def _logged(username: str) -> TestClient:
    c = TestClient(app)
    r = c.post("/api/v1/auth/login", json={"username": username, "password": TEST_PASSWORDS[username]})
    assert r.status_code == 200, r.text
    return c


@pytest.fixture(scope="session")
def client():
    """Cliente con sesión de administrador (todos los permisos): las pruebas funcionales anteriores siguen igual."""
    with _logged("t-admin") as c:
        yield c


@pytest.fixture(scope="session")
def analyst():
    with _logged("t-analista") as c:
        yield c


@pytest.fixture(scope="session")
def consulta():
    with _logged("t-consulta") as c:
        yield c


@pytest.fixture(scope="session")
def anon():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def admin():
    """Conexión de administrador SOLO para preparar casos de prueba (p. ej. obtener un id PLACSP no publicable)."""
    from common import connect
    with connect() as c:
        yield c
