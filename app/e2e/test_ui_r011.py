"""Pruebas de interfaz de R011 v2 en la ficha del expediente (diagnóstico fuera del IRC compuesto).

Requisitos: los de test_ui_risk.py (aplicación en marcha, Google Chrome, LOPUBLICO_E2E_ALLOW_TEMP_USERS=1).
Variables opcionales:
- LOPUBLICO_E2E_WEB / LOPUBLICO_E2E_API: otra instancia (p. ej. una base de prueba aislada).
- LOPUBLICO_E2E_R011_PIDS: expedientes a revisar, separados por comas. Por defecto, el primero del listado.
Solo lectura: navegan y comprueban, no escriben nada."""
import json
import os
import urllib.parse
import urllib.request

import pytest

WEB = os.environ.get("LOPUBLICO_E2E_WEB", "http://127.0.0.1:3000")
API = os.environ.get("LOPUBLICO_E2E_API", "http://127.0.0.1:8765/api/v1")
KINDS = {"con_antecedentes": "antecedentes", "sin_antecedentes_observados": "ausencia_observada",
         "no_evaluable_cobertura": "falta_cobertura", "datos_insuficientes": "datos_insuficientes", "no_aplica": "no_aplica"}


def _up(url):
    try:
        return urllib.request.urlopen(url, timeout=5).status == 200
    except Exception:  # noqa: BLE001
        return False


pytestmark = pytest.mark.skipif(not (_up(WEB + "/") and _up(API + "/health")), reason="aplicación no arrancada")
_COOKIE: dict[str, str] = {}


def _api(path):
    from conftest import PASSWORDS
    if not _COOKIE:
        req = urllib.request.Request(API + "/auth/login", data=json.dumps({"username": "e2e-analista", "password": PASSWORDS["e2e-analista"]}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=60) as r:
            _COOKIE["c"] = r.headers["Set-Cookie"].split(";")[0]
    with urllib.request.urlopen(urllib.request.Request(API + path, headers={"Cookie": _COOKIE["c"]}), timeout=60) as r:
        return json.loads(r.read())


def _pids():
    env = os.environ.get("LOPUBLICO_E2E_R011_PIDS")
    return [p for p in env.split(",") if p] if env else [_api("/processes?page_size=1")["items"][0]["id"]]


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome", headless=True)
        except Exception:  # noqa: BLE001
            b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def page(browser):
    from conftest import PASSWORDS
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="es-ES")
    r = ctx.request.post(WEB + "/api/v1/auth/login", data={"username": "e2e-analista", "password": PASSWORDS["e2e-analista"]})
    assert r.ok, r.text()
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    yield pg
    ctx.close()
    assert not errors, errors


def test_r011_panel_on_process_page(page):
    for pid in _pids():
        api = _api(f"/processes/{urllib.parse.quote(pid, safe='')}/risk/r011")
        page.goto(f"{WEB}/contratos/{urllib.parse.quote(pid, safe='')}", wait_until="networkidle", timeout=120000)
        panel = page.locator("[data-testid=r011-panel]")
        assert panel.count() == 1, pid
        assert page.locator("#riesgo [data-testid=r011-panel]").count() == 1          # dentro de la sección de riesgo, tras el IRC
        assert "Fuera del IRC" in panel.inner_text()
        if not api["available"]:
            assert page.locator("[data-testid=r011-unavailable]").count() == 1
            continue
        proc = page.locator("[data-testid=r011-process]")
        assert proc.get_attribute("data-state") == api["process"]["state"]
        assert proc.locator("[data-testid=r011-chip]").first.get_attribute("data-kind") == KINDS[api["process"]["state"]]
        for reason in api["process"]["reasons"]:
            assert reason["label"] in proc.inner_text()
        note = page.locator("[data-testid=r011-observed-note]")
        assert note.count() == (1 if api["process"]["state"] == "sin_antecedentes_observados" else 0)
        if note.count():
            assert "no que el proveedor carezca de antecedentes reales" in note.inner_text()
        # un diagnóstico por proveedor, sin perder el estado agregado
        sups = page.locator("[data-testid=r011-supplier]")
        assert sups.count() == len(api["suppliers"])
        for i, s in enumerate(api["suppliers"]):
            assert sups.nth(i).get_attribute("data-state") == s["state"]
            if len(api["suppliers"]) > 1:      # con varios proveedores se despliegan uno a uno
                sups.nth(i).locator("summary").click()
            assert s["summary"] in sups.nth(i).inner_text()
        assert proc.get_attribute("data-state") == api["process"]["state"]


def test_verified_state_not_offered_as_available(page):
    pid = _pids()[0]
    page.goto(f"{WEB}/contratos/{urllib.parse.quote(pid, safe='')}", wait_until="networkidle", timeout=120000)
    page.locator("[data-testid=r011-panel] summary", has_text="Qué significa cada estado").click()
    kinds = [c.get_attribute("data-kind") for c in page.locator("[aria-label='Leyenda de estados de R011'] [data-testid=r011-chip]").all()]
    assert set(kinds) == set(KINDS.values()) and "verificada" not in kinds
    assert "no se produce actualmente" in page.locator("[data-testid=r011-verified-note]").inner_text()
