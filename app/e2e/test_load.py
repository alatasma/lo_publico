"""Rendimiento con consultas y exportaciones concurrentes contra la aplicación en marcha (fase 6, preparación operativa).

Escenario de piloto: varios analistas trabajando a la vez. Se lanzan en paralelo consultas del explorador con filtros distintos
(sin caché), estadísticas, fichas, análisis por órgano, comparaciones y exportaciones. Se exige que no haya errores, que los
tiempos se mantengan acotados y que la API siga sana después. También se comprueba el límite de exportaciones por usuario bajo
concurrencia. Solo lectura sobre los datos."""
import json
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pytest

from test_ui_risk import API, WEB, _up

pytestmark = pytest.mark.skipif(not (_up(WEB + "/acceso") and _up(API + "/health")), reason="aplicación no arrancada")


def _session(user):
    from conftest import PASSWORDS
    req = urllib.request.Request(API + "/auth/login", data=json.dumps({"username": user, "password": PASSWORDS[user]}).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.headers["Set-Cookie"].split(";")[0]


def _get(cookie, path, timeout=120):
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(API + path, headers={"Cookie": cookie}), timeout=timeout) as r:
            r.read()
            return r.status, time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, time.time() - t


def test_concurrent_mixed_workload():
    cookie = _session("e2e-carga")          # usuario propio: su cupo de exportaciones no lo consumen las demás pruebas
    items = json.loads(urllib.request.urlopen(urllib.request.Request(API + "/risk/explore?min_signals=2&page_size=12",
                                                                     headers={"Cookie": cookie}), timeout=60).read())["items"]
    ids = [i["id"] for i in items]
    bodies = list(dict.fromkeys(i["contracting_body_id"] for i in items))[:3]
    q = lambda s: urllib.parse.quote(s, safe="")  # noqa: E731
    work = []
    for k, ind in enumerate(("R001", "R002", "R003", "R004", "R006", "R008", "R009", "R010")):
        work.append(f"/risk/explore?indicator={ind}&min_signals={1 + k % 3}&page_size=25")
        work.append(f"/risk/explore/stats?indicator={ind}&min_signals={1 + k % 3}&region={('AN', 'CT', 'VC', 'MD')[k % 4]}")
    work += [f"/processes/{q(i)}/risk" for i in ids[:6]]
    work += [f"/risk/bodies/{q(b)}/analysis" for b in bodies]
    work += ["/risk/compare?" + "&".join(f"id={q(i)}" for i in ids[:4])]
    work += [f"/risk/export/selection.xlsx?" + "&".join(f"id={q(i)}" for i in ids[:6]),
             f"/risk/export/process/{q(ids[0])}.pdf", "/risk/export/search.csv?min_signals=3",
             f"/risk/export/body/{q(bodies[0])}.pdf"]
    work += ["/processes?is_minor=true&page_size=25", "/bodies?page_size=25", "/suppliers?page_size=25"]
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=12) as ex:
        res = list(ex.map(lambda p: (p, *_get(cookie, p)), work))
    wall = time.time() - t0
    errors = [(p, s) for p, s, _ in res if s != 200]
    times = sorted(t for _, _, t in res)
    p95 = times[int(0.95 * (len(times) - 1))]
    print(f"\n{len(work)} peticiones concurrentes (12 a la vez): total {wall:.1f}s · mediana {statistics.median(times):.2f}s · p95 {p95:.2f}s · máx {times[-1]:.2f}s")
    assert not errors, errors
    assert p95 < 10.0 and times[-1] < 30.0, (p95, times[-1])
    assert _get(cookie, "/health")[0] == 200


def test_export_rate_limit_under_concurrency():
    """35 exportaciones simultáneas del mismo usuario: se sirven como máximo 30 (límite por minuto) y el resto recibe 429."""
    cookie = _session("e2e-admin")
    pid = json.loads(urllib.request.urlopen(urllib.request.Request(API + "/risk/explore?page_size=1&min_signals=1",
                                                                   headers={"Cookie": cookie}), timeout=60).read())["items"][0]["id"]
    path = "/risk/export/selection.csv?id=" + urllib.parse.quote(pid, safe="")
    with ThreadPoolExecutor(max_workers=12) as ex:
        codes = [s for s, _ in ex.map(lambda _: _get(cookie, path), range(35))]
    assert codes.count(200) <= 30 and codes.count(429) >= 5 and set(codes) <= {200, 429}, codes


def test_many_simultaneous_sessions():
    """Varias sesiones abiertas a la vez (piloto): cada una ve su perfil."""
    a, c = _session("e2e-analista"), _session("e2e-consulta")
    with ThreadPoolExecutor(max_workers=8) as ex:
        ra = list(ex.map(lambda _: _get(a, "/risk/explore?page_size=1")[0], range(8)))
        rc = list(ex.map(lambda _: _get(c, "/risk/explore?page_size=1")[0], range(8)))
    assert set(ra) == {200} and set(rc) == {403}
