"""Fase 6, preparación operativa: autenticación, perfiles, sesiones, CSRF, auditoría, administración, errores; y los ajustes de
periodo e importes. El estado (usuarios, sesiones, auditoría) es el temporal de conftest: no toca los ficheros reales."""
import io
import json
import os
import re
import stat
import time
import urllib.parse

import pytest
from fastapi.testclient import TestClient

from lopublico_api import audit, auth, exports, risk
from lopublico_api.main import app

from conftest import TEST_PASSWORDS


def _new_user(username, role, password="Contraseña-larga-2026"):
    if username in {u["username"] for u in auth.list_users()}:
        auth.delete_user(username)
    auth.create_user(username, "", role, password, must_change=False)
    return password


def _login(username, password):
    c = TestClient(app)
    r = c.post("/api/v1/auth/login", json={"username": username, "password": password})
    return c, r


def _pid(client):
    return client.get("/api/v1/risk/explore", params={"page_size": 1, "min_signals": 2}).json()["items"][0]["id"]


# ---------------------------------------------------------------- acceso por perfil

def test_anonymous_is_rejected_except_health(anon):
    assert anon.get("/api/v1/health").status_code == 200
    for path in ("/api/v1/processes", "/api/v1/risk/explore", "/api/v1/admin/users", "/api/docs", "/api/openapi.json", "/api/v1/suppliers",
                 "/api/v1/risk/export/search.csv"):
        r = anon.get(path)
        assert r.status_code == 401, path
        assert r.json()["code"] == "auth_required" and r.json()["request_id"] == r.headers["x-request-id"]


def test_consulta_profile_sees_public_data_without_irc(consulta, client):
    r = consulta.get("/api/v1/processes", params={"page_size": 5})
    assert r.status_code == 200 and all("irc" not in i and "irc_calculable" not in i for i in r.json()["items"])
    pid = _pid(client)
    for path in ("/api/v1/risk/explore", f"/api/v1/processes/{pid}/risk", "/api/v1/stats/risk-distribution", "/api/v1/risk/explore/stats",
                 f"/api/v1/risk/export/process/{urllib.parse.quote(pid, safe='')}.pdf", "/api/v1/admin/status"):
        assert consulta.get(path).status_code == 403, path
    assert consulta.get("/api/v1/processes", params={"irc_min": 50}).status_code == 403
    assert consulta.get("/api/v1/risk/methodology").status_code == 200          # la metodología es pública según la política
    assert consulta.get(f"/api/v1/processes/{pid}").status_code == 200


def test_analyst_profile(analyst, client):
    pid = _pid(client)
    assert analyst.get(f"/api/v1/processes/{pid}/risk").status_code == 200
    assert analyst.get("/api/v1/risk/explore", params={"page_size": 1}).status_code == 200
    assert analyst.get("/api/v1/risk/export/selection.csv", params={"id": [pid]}).status_code == 200
    assert analyst.get("/api/v1/processes", params={"page_size": 1}).json()["items"][0].get("irc_calculable") is not None
    for path in ("/api/v1/admin/users", "/api/v1/admin/audit", "/api/docs"):
        assert analyst.get(path).status_code == 403, path


def test_admin_profile(client):
    for path in ("/api/v1/admin/users", "/api/v1/admin/audit", "/api/v1/admin/status", "/api/docs"):
        assert client.get(path).status_code == 200, path


# ---------------------------------------------------------------- sesiones y contraseñas

def test_session_cookie_flags_and_logout():
    pw = _new_user("t-cookie", "analista")
    c, r = _login("t-cookie", pw)
    sc = r.headers["set-cookie"].lower()
    assert "httponly" in sc and "samesite=strict" in sc and "lp_session=" in sc
    token = c.cookies.get("lp_session")
    assert c.get("/api/v1/auth/me").json()["user"]["username"] == "t-cookie"
    assert c.post("/api/v1/auth/logout").status_code == 200
    c2 = TestClient(app)
    c2.cookies.set("lp_session", token)                        # el token cerrado ya no sirve
    assert c2.get("/api/v1/auth/me").status_code == 401


def test_wrong_password_and_lockout():
    pw = _new_user("t-lock", "consulta")
    for _ in range(auth.MAX_FAILED - 1):
        assert _login("t-lock", "mala-contraseña-123")[1].status_code == 401
    r = _login("t-lock", "mala-contraseña-123")[1]
    assert r.status_code == 429 and r.json()["code"] == "locked"
    assert _login("t-lock", pw)[1].status_code == 429            # bloqueada aunque ahora acierte
    auth.update_user("t-lock", active=True)                       # el administrador desbloquea
    assert _login("t-lock", pw)[1].status_code == 200


def test_unknown_user_same_message_as_wrong_password():
    a = _login("no-existe-nadie", "loquesea-123456")[1].json()
    _new_user("t-msg", "consulta")
    b = _login("t-msg", "mala-contraseña-123")[1].json()
    assert a["error"] == b["error"] and a["code"] == b["code"] == "invalid"


def test_disabled_user_and_session_revocation():
    pw = _new_user("t-dis", "analista")
    c, _ = _login("t-dis", pw)
    assert c.get("/api/v1/auth/me").status_code == 200
    auth.update_user("t-dis", active=False)
    assert c.get("/api/v1/auth/me").status_code == 401
    assert _login("t-dis", pw)[1].json()["code"] == "disabled"


def test_role_change_revokes_sessions():
    pw = _new_user("t-role", "analista")
    c, _ = _login("t-role", pw)
    auth.update_user("t-role", role="consulta")
    assert c.get("/api/v1/auth/me").status_code == 401
    c, _ = _login("t-role", pw)
    assert c.get("/api/v1/risk/explore").status_code == 403


def test_idle_expiry(monkeypatch):
    pw = _new_user("t-idle", "consulta")
    c, _ = _login("t-idle", pw)
    real = time.time
    monkeypatch.setattr(auth.time, "time", lambda: real() + auth.IDLE_SECONDS + 5)
    assert c.get("/api/v1/auth/me").status_code == 401


def test_password_policy_and_change():
    with pytest.raises(auth.AuthError):
        auth.create_user("t-weak", "", "consulta", "corta")
    with pytest.raises(auth.AuthError):
        auth.create_user("t-weak", "", "consulta", "t-weak-con-nombre-2026")
    pw = _new_user("t-pass", "consulta")
    c, _ = _login("t-pass", pw)
    assert c.post("/api/v1/auth/password", json={"current": "mal", "new": "Otra-contraseña-2026"}).status_code == 400
    r = c.post("/api/v1/auth/password", json={"current": pw, "new": "Otra-contraseña-2026"})
    assert r.status_code == 200 and not r.json()["user"]["must_change"]
    assert c.get("/api/v1/auth/me").status_code == 200           # nueva sesión
    assert _login("t-pass", pw)[1].status_code == 401 and _login("t-pass", "Otra-contraseña-2026")[1].status_code == 200


def test_csrf_origin_check():
    pw = _new_user("t-csrf", "consulta")
    c = TestClient(app)
    r = c.post("/api/v1/auth/login", json={"username": "t-csrf", "password": pw}, headers={"Origin": "http://evil.example"})
    assert r.status_code == 403 and r.json()["code"] == "bad_origin"
    r = c.post("/api/v1/auth/login", json={"username": "t-csrf", "password": pw}, headers={"Origin": "http://127.0.0.1:3000"})
    assert r.status_code == 200


def test_credentials_storage_is_private_and_hashed():
    pw = _new_user("t-store", "consulta", "Texto-muy-reconocible-2026")
    c, _ = _login("t-store", pw)
    for f in (auth.USERS_FILE, auth.SESSIONS_FILE):
        assert stat.S_IMODE(os.stat(f).st_mode) == 0o600, f
    assert "Texto-muy-reconocible-2026" not in auth.USERS_FILE.read_text()
    assert c.cookies.get("lp_session") not in auth.SESSIONS_FILE.read_text()


# ---------------------------------------------------------------- auditoría

def test_audit_records_logins_accesses_and_exports(client):
    pw = _new_user("t-aud", "analista")
    c, _ = _login("t-aud", pw)
    _login("t-aud", "mala-contraseña-123")
    pid = _pid(client)
    c.get("/api/v1/risk/explore", params={"min_signals": 3, "page_size": 1})
    r = c.get("/api/v1/risk/export/selection.csv", params={"id": [pid]})
    ev = audit.entries(500, user="t-aud")
    kinds = {e["event"] for e in ev}
    assert {"login", "login_fallido", "acceso", "exportacion"} <= kinds
    q = [e for e in ev if e["event"] == "acceso" and e.get("route") == "/api/v1/risk/explore"]
    assert q and "min_signals=3" in q[0]["query"]
    exp = [e for e in ev if e["event"] == "exportacion"][0]
    assert exp["export_id"] == r.headers["x-export-id"]
    log = [json.loads(l) for l in exports.LOG_FILE.read_text(encoding="utf-8").splitlines() if r.headers["x-export-id"] in l][0]
    assert log["user"] == "t-aud"
    txt = audit.CURRENT.read_text(encoding="utf-8")
    assert pw not in txt and "mala-contraseña-123" not in txt and "sup:nif" not in txt
    assert stat.S_IMODE(os.stat(audit.CURRENT).st_mode) == 0o600


def test_audit_chain_detects_tampering():
    audit.record("prueba_cadena", user="t-x")
    assert audit.verify()["ok"]
    original = audit.CURRENT.read_text(encoding="utf-8")
    lines = original.splitlines()
    e = json.loads(lines[-2]); e["user"] = "otro"
    lines[-2] = json.dumps(e, ensure_ascii=False)
    audit.CURRENT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        assert not audit.verify()["ok"]
    finally:
        audit.CURRENT.write_text(original, encoding="utf-8")
    assert audit.verify()["ok"]


def test_denied_access_is_audited(consulta):
    consulta.get("/api/v1/risk/explore")
    assert any(e["event"] == "denegado" for e in audit.entries(50, user="t-consulta"))


# ---------------------------------------------------------------- administración

def test_admin_user_management_api(client):
    r = client.post("/api/v1/admin/users", json={"username": "t-new", "name": "Nueva", "role": "consulta", "password": "Alta-inicial-2026"})
    assert r.status_code == 200
    u = next(x for x in client.get("/api/v1/admin/users").json()["items"] if x["username"] == "t-new")
    assert u["role"] == "consulta" and u["must_change"]
    assert client.patch("/api/v1/admin/users/t-new", json={"role": "analista"}).status_code == 200
    assert client.patch("/api/v1/admin/users/t-new", json={"active": False}).status_code == 200
    assert client.post("/api/v1/admin/users", json={"username": "t-new", "role": "consulta", "password": "Alta-inicial-2026"}).status_code == 400
    assert client.post("/api/v1/admin/users", json={"username": "x", "role": "consulta", "password": "corta"}).status_code == 400
    assert client.delete("/api/v1/admin/users/t-new").status_code == 200
    assert {"usuario_creado", "usuario_modificado", "usuario_eliminado"} <= {e["event"] for e in audit.entries(100, user="t-admin")}


def test_last_admin_cannot_be_removed():
    admins = [u["username"] for u in auth.list_users() if u["role"] == "admin" and u["active"]]
    assert admins == ["t-admin"]
    for kw in ({"role": "consulta"}, {"active": False}):
        with pytest.raises(auth.AuthError):
            auth.update_user("t-admin", **kw)


def test_status_endpoint(client):
    s = client.get("/api/v1/admin/status").json()
    names = {c["name"] for c in s["checks"]}
    assert {"Base de datos", "Ejecución del IRC", "Registro de auditoría", "Espacio en disco", "Copia de seguridad", "Publicación externa"} <= names
    st = {c["name"]: c["status"] for c in s["checks"]}
    assert st["Base de datos"] == "ok" and st["Ejecución del IRC"] == "ok" and st["Registro de auditoría"] == "ok"
    assert st["Publicación externa"] == "ok" and s["irc_publication_status"] == "VISTA_PREVIA_INTERNA"


def test_errors_carry_request_id(client):
    r = client.get("/api/v1/risk/explore", params={"indicator": "R999"})
    assert r.status_code == 422 and r.headers["x-request-id"]


# ---------------------------------------------------------------- ajustes: periodo e importes

def test_explore_period_filter(client):
    a = client.get("/api/v1/risk/explore", params={"year_from": 2023, "year_to": 2024, "page_size": 100}).json()
    assert a["total"] > 0 and all("2023" <= i["reference_date"][:4] <= "2024" for i in a["items"])


def test_pdf_amounts_two_decimals_spanish(client):
    pid = client.get("/api/v1/risk/explore", params={"indicator": "R009", "page_size": 1}).json()["items"][0]["id"]
    r = client.get(f"/api/v1/risk/export/process/{urllib.parse.quote(pid, safe='')}.pdf")
    from pypdf import PdfReader
    txt = " ".join(" ".join(p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages).split())
    m = re.search(r"Suma grupo sin iva (\S+ €)", txt)
    assert m and re.fullmatch(r"\d{1,3}(\.\d{3})*,\d{2} €", m.group(1)), m and m.group(1)
    assert re.search(r"Umbral \d{1,3}(\.\d{3})*,\d{2} €", txt)


def test_must_change_password_blocks_until_changed():
    auth.create_user("t-first", "", "analista", "Inicial-provisional-2026", must_change=True) if "t-first" not in {u["username"] for u in auth.list_users()} else None
    c, r = _login("t-first", "Inicial-provisional-2026")
    assert r.json()["user"]["must_change"]
    x = c.get("/api/v1/processes", params={"page_size": 1})
    assert x.status_code == 403 and x.json()["code"] == "must_change_password"
    assert c.get("/api/v1/auth/me").status_code == 200
    assert c.post("/api/v1/auth/password", json={"current": "Inicial-provisional-2026", "new": "Definitiva-propia-2026"}).status_code == 200
    assert c.get("/api/v1/processes", params={"page_size": 1}).status_code == 200


def test_audit_never_stores_internal_supplier_keys(client):
    from lopublico_api import refs
    ref = client.get("/api/v1/suppliers", params={"page_size": 1}).json()["items"][0]["id"]
    key = refs.resolve(ref)
    client.get(f"/api/v1/suppliers/{key}")                                     # URL heredada con la clave interna
    client.get("/api/v1/processes", params={"supplier_id": key, "page_size": 1})
    txt = audit.CURRENT.read_text(encoding="utf-8")
    assert key not in txt and urllib.parse.quote(key, safe="") not in txt and "sup:nif" not in txt and "sup%3Anif" not in txt
    assert ref in txt                                                          # se anota la referencia opaca
