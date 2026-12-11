"""Pruebas de interfaz (navegador real) de la exploración del IRC y de la ficha del expediente. Fase 6, entrega 2.

Requisitos: la aplicación en marcha (scripts/app.sh start) y Google Chrome instalado (se usa con Playwright, channel="chrome").
    .venv/bin/pip install -r app/e2e/requirements.txt
    .venv/bin/python -m pytest -q app/e2e
Se omiten si la web o la API no responden. Solo lectura: navegan y comprueban, no escriben nada."""
import re
import urllib.parse
import urllib.request

import pytest

WEB = "http://127.0.0.1:3000"
API = "http://127.0.0.1:8765/api/v1"
NIF = re.compile(r"\b[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]\b|\b\d{8}[A-Z]\b")


def _up(url):
    try:
        return urllib.request.urlopen(url, timeout=5).status == 200
    except Exception:  # noqa: BLE001
        return False


pytestmark = pytest.mark.skipif(not (_up(WEB + "/") and _up(API + "/health")), reason="aplicación no arrancada")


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


def login_context(browser, username):
    from conftest import PASSWORDS
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="es-ES", accept_downloads=True)
    r = ctx.request.post(WEB + "/api/v1/auth/login", data={"username": username, "password": PASSWORDS[username]})
    assert r.ok, r.text()
    return ctx


@pytest.fixture
def page(browser):
    """Página con sesión de analista (IRC y exportaciones), el perfil de trabajo habitual."""
    ctx = login_context(browser, "e2e-analista")
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    yield pg
    ctx.close()
    assert not errors, errors


_API_COOKIE: dict[str, str] = {}


def _open(url, timeout=60):
    """Petición directa a la API con sesión de analista."""
    if not _API_COOKIE:
        import json as _j
        from conftest import PASSWORDS
        req = urllib.request.Request(API + "/auth/login", data=_j.dumps({"username": "e2e-analista", "password": PASSWORDS["e2e-analista"]}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            _API_COOKIE["c"] = r.headers["Set-Cookie"].split(";")[0]
    return urllib.request.urlopen(urllib.request.Request(url, headers={"Cookie": _API_COOKIE["c"]}), timeout=timeout)


def _api(path):
    import json
    return json.loads(_open(API + path).read())


def goto(page, path):
    """Carga completa; la página se transmite por partes (streaming), así que se espera al contenido."""
    page.goto(WEB + path)
    page.wait_for_selector("main h1")
    if path == "/riesgo" or path.startswith("/riesgo?"):
        page.wait_for_selector("[data-testid=filter-form]")


def nav(page, pattern):
    """Navegación interna de Next.js (sin evento 'load'): URL nueva y fin de las peticiones."""
    page.wait_for_url(pattern, wait_until="commit")
    page.wait_for_load_state("networkidle")


def _rows(page):
    return page.locator("[data-testid=result-row]")


def test_overview_renders_with_warnings_and_summary(page):
    goto(page, "/riesgo")
    assert page.get_by_role("status").filter(has_text="Vista previa interna").count() == 1
    assert "No determina ilegalidad" in page.get_by_role("note", name="Aviso sobre el índice").inner_text()
    assert page.locator("[data-testid=kpis]").is_visible()
    s = _api("/risk/explore/stats")
    kpi = page.locator("[data-testid=kpi-processes]").inner_text()
    assert int(re.sub(r"\D", "", kpi)) == s["processes"]
    assert page.locator("[data-testid=indicator-table] tbody tr").count() == 10
    assert 0 < _rows(page).count() <= 25


def test_filter_by_indicator_and_multiple_signals(page):
    goto(page, "/riesgo")
    form = page.locator("[data-testid=filter-form]")
    form.locator("select[name=min_signals]").select_option("2")
    form.locator("input[name=indicator][value=R009]").check()
    form.get_by_role("button", name="Aplicar filtros").click()
    page.wait_for_url(re.compile(r"indicator=R009"))
    page.wait_for_selector("[data-testid=active-filters]")
    chips = page.locator("[data-testid=active-filters]").inner_text()
    assert "Señal R009" in chips and "≥ 2 señales" in chips
    n = _rows(page).count()
    assert n > 0
    for i in range(n):
        row = _rows(page).nth(i)
        assert row.locator('[data-status=activada]', has_text="R009").count() == 1
        assert row.locator("[data-status=activada]").count() >= 2
    s = _api("/risk/explore/stats?indicator=R009&min_signals=2")
    assert int(re.sub(r"\D", "", page.locator("[data-testid=kpi-processes]").inner_text())) == s["processes"]


def test_remove_filter_chip(page):
    goto(page, "/riesgo?indicator=R004&min_signals=2")
    page.locator("[data-testid=active-filters] a", has_text="Señal R004").click()
    nav(page, lambda u: "indicator=R004" not in u)
    assert "min_signals=2" in page.url


def test_sort_by_number_of_signals(page):
    goto(page, "/riesgo?evaluability=calculable")
    assert page.get_by_role("navigation", name="Ordenar").locator("strong").inner_text() == "IRC con cobertura suficiente primero"
    page.get_by_role("navigation", name="Ordenar").get_by_role("link", name="Más señales primero").click()
    nav(page, re.compile(r"sort=senales_desc"))
    counts = [_rows(page).nth(i).locator("[data-status=activada]").count() for i in range(_rows(page).count())]
    assert counts == sorted(counts, reverse=True)


def test_drill_down_body_then_process(page):
    goto(page, "/riesgo?min_signals=3")
    body = _rows(page).first.locator("td").nth(4).inner_text().split("\n")[0]
    _rows(page).first.get_by_role("link", name="Solo este órgano").click()
    nav(page, re.compile(r"body_id="))
    assert "Órgano:" in page.locator("[data-testid=active-filters]").inner_text()
    for i in range(_rows(page).count()):
        assert _rows(page).nth(i).locator("td").nth(4).inner_text().startswith(body)
    row_irc = _rows(page).first.locator("td").nth(1).inner_text().split("\n")[0].replace("*", "").strip()
    _rows(page).first.locator("td").nth(3).get_by_role("link").first.click()
    nav(page, re.compile(r"/contratos/.+#riesgo"))
    page.wait_for_selector("#trazabilidad-irc")
    head = page.locator("h1 + p").inner_text()
    assert row_irc in head or "no calculable" in head
    # desglose, explicación y trazabilidad accesibles desde el resultado
    assert page.locator("#riesgo table").is_visible()
    assert page.locator("#trazabilidad-irc").get_by_text("Índice experimental").count() == 1
    assert page.locator("#trazabilidad-irc").get_by_text("Regla experimental").count() == 0
    assert "todas correctas" in page.locator("#trazabilidad-irc").inner_text()
    assert page.locator("#riesgo details summary", has_text="Qué significa este indicador").count() >= 1


def test_three_states_are_visually_distinct(page):
    goto(page, "/riesgo?min_signals=2&not_evaluable=R006")
    pid = _rows(page).first.locator("td").nth(3).get_by_role("link").first.get_attribute("href").split("#")[0]
    goto(page, pid + "#riesgo")
    styles = {}
    for st in ("activada", "no_activada", "no_evaluable"):
        el = page.locator(f"#riesgo table [data-status={st}]").first
        assert el.count() == 1, st
        styles[st] = el.evaluate("e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).borderStyle, e.innerText.trim()[0]]")
    assert len({s[0] for s in styles.values()}) == 3            # color de fondo distinto
    assert styles["no_evaluable"][1] == "dashed"                 # borde discontinuo
    assert len({s[2] for s in styles.values()}) == 3            # símbolo distinto (no solo color)


def test_no_supplier_keys_or_nif_on_screen(page):
    goto(page, "/riesgo?min_signals=2&indicator=R010")
    txt = page.locator("main").inner_text()
    assert "sup:" not in txt and not NIF.search(txt)
    pid = _rows(page).first.locator("td").nth(3).get_by_role("link").first.get_attribute("href").split("#")[0]
    goto(page, pid)
    risk_txt = page.locator("#riesgo").inner_text()
    for d in page.locator("#riesgo details").all():
        d.evaluate("e => e.open = true")
    risk_txt = page.locator("#riesgo").inner_text()
    assert "sup:" not in risk_txt and not NIF.search(risk_txt)


def test_home_links_to_exploration(page):
    goto(page, "/")
    page.get_by_role("link", name="Explorar expedientes por señales de riesgo →").click()
    nav(page, re.compile(r"/riesgo"))
    page.wait_for_selector("[data-testid=filter-form]")
    assert page.locator("h1").inner_text().startswith("Exploración de señales de riesgo")


def test_region_selector_on_exploration(page):
    goto(page, "/riesgo?min_signals=2")
    page.locator("#region-select").select_option("NC")
    page.wait_for_url(re.compile(r"region=NC"))
    page.wait_for_selector("[data-testid=kpis]")
    assert "Comunidad Foral de Navarra" in page.locator("h1").inner_text()
    s = _api("/risk/explore/stats?region=NC&min_signals=2")
    assert int(re.sub(r"\D", "", page.locator("[data-testid=kpi-processes]").inner_text())) == s["processes"]


def test_pagination_on_exploration(page):
    goto(page, "/riesgo?min_signals=2")
    first = _rows(page).first.inner_text()
    page.get_by_role("navigation", name="Paginación").get_by_text("Siguiente →").click()
    page.wait_for_url(re.compile(r"page=2"))
    page.wait_for_selector("[data-testid=result-row]")
    assert _rows(page).first.inner_text() != first


# ---------------------------------------------------------------- entrega 3: ajustes, comparación y referencias opacas

def test_default_sort_puts_sufficient_coverage_first(page):
    goto(page, "/riesgo")
    cov = [_rows(page).nth(i).locator("[data-testid=coverage]").inner_text() for i in range(_rows(page).count())]
    ok = ["cobertura suficiente" in c for c in cov]
    assert ok[0] and ok == sorted(ok, reverse=True)          # primero las de cobertura suficiente
    assert page.locator("[data-testid=kpi-coverage]").is_visible()
    assert page.locator("[data-testid=coverage-dist] li").count() == 7


def test_pure_irc_sort_still_available(page):
    goto(page, "/riesgo")
    page.get_by_role("navigation", name="Ordenar").get_by_role("link", name="IRC puro, de mayor a menor").click()
    nav(page, re.compile(r"sort=irc_desc"))
    vals = [float(_rows(page).nth(i).locator("td").nth(1).inner_text().split("\n")[0].replace("*", "").replace(",", "."))
            for i in range(_rows(page).count())]
    assert vals == sorted(vals, reverse=True) and vals[0] == 100.0


def test_form_does_not_send_empty_params(page):
    goto(page, "/riesgo")
    form = page.locator("[data-testid=filter-form]")
    form.locator("select[name=min_signals]").select_option("3")
    form.get_by_role("button", name="Aplicar filtros").click()
    page.wait_for_url(re.compile(r"min_signals=3"))
    assert re.search(r"[?&][a-z_]+=(&|$)", page.url) is None, page.url


def test_server_cleans_empty_params(page):
    goto(page, "/riesgo?body=&min_signals=2&evaluability=&indicator=")
    assert page.url.endswith("/riesgo?min_signals=2"), page.url


def test_compare_flow_from_explorer(page):
    goto(page, "/riesgo?min_signals=2&indicator=R009")
    page.evaluate("localStorage.removeItem('lp-compare-v1')")
    goto(page, "/riesgo?min_signals=2&indicator=R009")
    ids = [_rows(page).nth(i).get_attribute("data-id") for i in range(2)]
    for i in range(2):
        _rows(page).nth(i).get_by_test_id("compare-toggle").check()
    assert page.get_by_test_id("compare-count").inner_text() == "2"
    page.get_by_test_id("compare-go").click()
    page.wait_for_url(re.compile(r"/riesgo/comparar\?"))
    page.wait_for_selector("[data-testid=compare-table]")
    assert page.locator("[data-testid=compare-col]").count() == 2
    api = _api("/risk/compare?" + "&".join("id=" + urllib.parse.quote(i) for i in ids))
    for i, it in enumerate(api["items"]):
        cell = page.locator("[data-testid=row-irc] td").nth(i).inner_text().replace("*", "").strip()
        irc = it["risk"]["score"]["irc"]
        assert (cell == "no calculable") if irc is None else (cell == f"{irc:.1f}".replace(".", ",").replace(",0", "") or cell == f"{irc}".replace(".", ","))
    assert "R009" in page.get_by_test_id("shared").inner_text()
    # filas de indicadores con los tres estados distinguibles y marca de diferencia coherente
    for ind in ("R001", "R009"):
        row = page.locator(f"[data-testid=row-{ind}]")
        states = {row.locator("td").nth(i).locator("[data-status]").get_attribute("data-status") for i in range(2)}
        assert row.get_attribute("data-differs") == ("1" if len(states) > 1 else "0")


def test_compare_toggle_from_process_page_and_limits(page):
    goto(page, "/riesgo?min_signals=3")
    page.evaluate("localStorage.removeItem('lp-compare-v1')")
    pid = _rows(page).first.get_attribute("data-id")
    goto(page, "/contratos/" + urllib.parse.quote(pid))
    page.get_by_text("Añadir a la comparación").click()
    assert page.get_by_test_id("compare-count").inner_text() == "1"
    assert page.get_by_test_id("compare-tray").get_by_text("Selecciona al menos 2").is_visible()
    goto(page, "/riesgo/comparar?id=" + urllib.parse.quote(pid))
    assert "Selecciona al menos 2" in page.locator("main").inner_text()


def test_supplier_links_use_opaque_refs(page):
    goto(page, "/empresas")
    hrefs = page.locator("main a[href^='/empresas/']").evaluate_all("els => els.map(e => e.getAttribute('href'))")
    assert hrefs and all(re.fullmatch(r"/empresas/e[0-9a-f]{20}", h) for h in hrefs), hrefs[:3]
    page.goto(WEB + hrefs[0]); page.wait_for_selector("main h1")
    assert "sup:" not in page.content()
    goto(page, "/contratos?is_minor=true")
    html = page.content()
    assert "sup:" not in html and "sup%3A" not in html


def test_legacy_supplier_url_redirects_to_ref(page):
    import json
    ref = json.loads(_open(API + "/suppliers?page_size=1").read())["items"][0]["id"]
    legacy = _legacy_key_for(ref)
    if not legacy:
        pytest.skip("sin acceso de administrador para obtener una clave heredada")
    page.goto(WEB + "/empresas/" + urllib.parse.quote(legacy)); page.wait_for_selector("main h1")
    assert page.url.endswith("/empresas/" + ref)


def _legacy_key_for(ref):
    try:
        import sys
        from pathlib import Path
        root = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(root / "app" / "backend"))
        from lopublico_api import refs
        return refs.resolve(ref)
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- entrega 3b: análisis por órgano

def _a_body_with_signals():
    import json
    s = json.loads(_open(API + "/risk/explore/stats?indicator=R004&min_signals=2", timeout=60).read())
    return s["top_bodies"][0]["id"]


def test_body_analysis_from_explorer(page):
    goto(page, "/riesgo?indicator=R004&min_signals=2")
    link = page.locator("[data-testid=top-bodies] a[href^='/riesgo/organismo/']").first
    name = link.inner_text()
    link.click()
    page.wait_for_selector("[data-testid=body-kpis]", timeout=60000)
    assert page.locator("[data-testid=body-name]").inner_text() == name
    kpis = page.locator("[data-testid=body-kpis]").inner_text().upper()
    for label in ("EXPEDIENTES", "SEÑALES", "INDICADORES EVALUABLES", "IRC MEDIA · MEDIANA", "IRC NO CALCULABLE"):
        assert label in kpis, label
    notes = page.locator("[data-testid=body-notes]").inner_text()
    assert "No es una clasificación de órganos" in notes and "Volumen no es riesgo" in notes
    for t in ("body-years", "body-indicators", "body-types", "body-results"):
        assert page.locator(f"[data-testid={t}]").is_visible(), t


def test_body_analysis_kpis_match_api(page):
    import json
    bid = _a_body_with_signals()
    d = json.loads(_open(API + "/risk/bodies/" + urllib.parse.quote(bid, safe="") + "/analysis", timeout=60).read())
    goto(page, "/riesgo/organismo/" + urllib.parse.quote(bid, safe=""))
    num = lambda t: int(re.sub(r"\D", "", page.locator(f"[data-testid={t}] p.num").inner_text()))  # noqa: E731
    assert num("kpi-expedientes") == d["processes"] and num("kpi-senales") == d["signals"]
    assert num("kpi-no-calculable") == d["not_calculable"] and num("kpi-con-senal") == d["with_signal"]


def test_body_results_filters_and_drilldown(page):
    import json
    bid = _a_body_with_signals()
    d = json.loads(_open(API + "/risk/bodies/" + urllib.parse.quote(bid, safe="") + "/analysis", timeout=60).read())
    year = max((y for y in d["by_year"] if y["year"]), key=lambda y: y["processes"])["year"]
    goto(page, "/riesgo/organismo/" + urllib.parse.quote(bid, safe=""))
    form = page.locator("[data-testid=body-filter-form]")
    form.locator("select[name=year]").select_option(str(year))
    form.locator("select[name=indicator]").select_option("R004")
    form.get_by_role("button", name="Filtrar").click()
    page.wait_for_url(re.compile(r"year=%d" % year))
    assert re.search(r"[?&][a-z_]+=(&|#|$)", page.url) is None, page.url      # sin parámetros vacíos
    rows = page.locator("[data-testid=body-row]")
    assert rows.count() > 0
    for i in range(rows.count()):
        assert str(year) in rows.nth(i).locator("td").nth(3).inner_text()
        assert rows.nth(i).locator("[data-status=activada]", has_text="R004").count() == 1
    rows.first.locator("td").nth(3).get_by_role("link").first.click()
    page.wait_for_url(re.compile(r"/contratos/.+#riesgo"), wait_until="commit")
    page.wait_for_selector("#trazabilidad-irc")


def test_body_results_to_comparator(page):
    bid = _a_body_with_signals()
    goto(page, "/riesgo/organismo/" + urllib.parse.quote(bid, safe=""))
    page.evaluate("localStorage.removeItem('lp-compare-v1')")
    goto(page, "/riesgo/organismo/" + urllib.parse.quote(bid, safe=""))
    rows = page.locator("[data-testid=body-row]")
    for i in range(2):
        rows.nth(i).get_by_test_id("compare-toggle").check()
    page.get_by_test_id("compare-go").click()
    page.wait_for_selector("[data-testid=compare-table]")
    assert page.locator("[data-testid=compare-col]").count() == 2


def test_body_period_comparison(page):
    import json
    bid = _a_body_with_signals()
    d = json.loads(_open(API + "/risk/bodies/" + urllib.parse.quote(bid, safe="") + "/analysis", timeout=60).read())
    years = [y["year"] for y in d["by_year"] if y["year"]]
    if len(years) < 2:
        pytest.skip("órgano con un solo año")
    goto(page, "/riesgo/organismo/" + urllib.parse.quote(bid, safe=""))
    form = page.locator("[data-testid=period-form]")
    form.locator("select[name=ya]").select_option(str(years[0]))
    form.locator("select[name=yb]").select_option(str(years[1]))
    form.get_by_role("button", name="Comparar").click()
    page.wait_for_url(re.compile(r"ya=%d" % years[0]))
    head = page.locator("[data-testid=body-periods] thead").inner_text()
    assert str(years[0]) in head and str(years[1]) in head
    assert "volumen, no riesgo" in page.locator("[data-testid=body-periods]").inner_text()


def test_organism_page_links_to_analysis(page):
    bid = _a_body_with_signals()
    goto(page, "/organismos/" + urllib.parse.quote(bid, safe=""))
    page.get_by_role("link", name=re.compile("Análisis de señales de riesgo")).click()
    page.wait_for_selector("[data-testid=body-kpis]", timeout=60000)
    assert "/riesgo/organismo/" in page.url


def test_navigation_back_to_explorer_from_analysis(page):
    bid = _a_body_with_signals()
    goto(page, "/riesgo/organismo/" + urllib.parse.quote(bid, safe=""))
    page.get_by_role("navigation", name="Ruta de navegación").get_by_role("link", name="Exploración del riesgo").click()
    page.wait_for_selector("[data-testid=filter-form]", timeout=30000)


# ---------------------------------------------------------------- entrega 4: exportaciones (descargas reales)

def _download(page, locator):
    with page.expect_download(timeout=60000) as d:
        locator.click()
    dl = d.value
    path = dl.path()
    return dl.suggested_filename, open(path, "rb").read()


def test_download_process_pdf_from_ficha(page):
    goto(page, "/riesgo?min_signals=2")
    pid = _rows(page).first.get_attribute("data-id")
    goto(page, "/contratos/" + urllib.parse.quote(pid, safe=""))
    name, data = _download(page, page.get_by_test_id("export-process-pdf"))
    assert re.fullmatch(r"lopublico_expediente_EXP-\d{8}T\d{6}Z-[0-9A-F]{6}\.pdf", name) and data.startswith(b"%PDF")


def test_download_search_results_csv_and_xlsx(page):
    goto(page, "/riesgo?min_signals=3")
    name, data = _download(page, page.get_by_test_id("export-search").locator("a[data-format=csv]"))
    assert name.endswith(".csv") and data.startswith(b"\xef\xbb\xbf") and b"sup:" not in data
    first = data.decode("utf-8-sig").splitlines()[1].split(";")[0]
    assert first == _rows(page).first.get_attribute("data-id")          # mismo orden que la tabla
    name, data = _download(page, page.get_by_test_id("export-search").locator("a[data-format=xlsx]"))
    assert name.endswith(".xlsx") and data[:2] == b"PK"


def test_download_selection_from_tray_and_comparison(page):
    goto(page, "/riesgo?min_signals=2")
    page.evaluate("localStorage.removeItem('lp-compare-v1')")
    goto(page, "/riesgo?min_signals=2")
    for i in range(2):
        _rows(page).nth(i).get_by_test_id("compare-toggle").check()
    name, data = _download(page, page.get_by_test_id("export-selection").locator("a[data-format=pdf]"))
    assert "seleccion" in name and data.startswith(b"%PDF")
    page.get_by_test_id("compare-go").click()
    page.wait_for_selector("[data-testid=compare-table]")
    name, data = _download(page, page.get_by_test_id("export-compare").locator("a[data-format=xlsx]"))
    assert "comparacion" in name and data[:2] == b"PK"


def test_download_body_report_with_period(page):
    """El periodo elegido en la página se aplica a cifras, tablas y exportaciones."""
    import json
    bid = _a_body_with_signals()
    q = urllib.parse.quote(bid, safe="")
    full = json.loads(_open(API + f"/risk/bodies/{q}/analysis", timeout=60).read())
    years = [y["year"] for y in full["by_year"] if y["year"]]
    if len(years) < 2:
        pytest.skip("órgano con un solo año")
    yf, yt = years[-2], years[-1]
    per = json.loads(_open(API + f"/risk/bodies/{q}/analysis?year_from={yf}&year_to={yt}", timeout=60).read())
    goto(page, "/riesgo/organismo/" + q)
    form = page.get_by_test_id("period-select-form")
    form.locator("select[name=year_from]").select_option(str(yf))
    form.locator("select[name=year_to]").select_option(str(yt))
    form.get_by_role("button", name="Aplicar periodo").click()
    page.wait_for_url(re.compile(r"year_from=%d&year_to=%d" % (yf, yt)))
    page.wait_for_selector("[data-testid=body-kpis]")
    assert page.get_by_test_id("period-text").inner_text() == f"{yf}–{yt}"
    num = lambda t: int(re.sub(r"\D", "", page.locator(f"[data-testid={t}] p.num").inner_text()))  # noqa: E731
    assert num("kpi-expedientes") == per["processes"] and num("kpi-senales") == per["signals"]
    yrs = page.locator("[data-testid=body-years] tbody tr td:first-child").all_inner_texts()
    assert set(yrs) <= {str(yf), str(yt)}, yrs
    rows = page.locator("[data-testid=body-row]")
    for i in range(rows.count()):
        assert any(str(y) in rows.nth(i).locator("td").nth(3).inner_text() for y in (yf, yt))
    name, data = _download(page, page.get_by_test_id("export-body").locator("a[data-format=pdf]"))
    assert "organo" in name and data.startswith(b"%PDF")
    name, data = _download(page, page.get_by_test_id("export-body").locator("a[data-format=csv]"))
    assert data.startswith(b"\xef\xbb\xbf")
    eid = re.search(r"(EXP-[0-9TZ]+-[0-9A-F]{6})", name).group(1)
    log = [json.loads(l) for l in open(_log_file(), encoding="utf-8").read().splitlines() if eid in l][0]
    assert log["filters"]["year_from"] == yf and log["filters"]["year_to"] == yt


def _log_file():
    from pathlib import Path
    return Path(__file__).resolve().parents[2] / "data" / "app-run" / "exports.jsonl"


# ---------------------------------------------------------------- preparación operativa: acceso, perfiles y administración

def test_pages_require_login(browser):
    ctx = browser.new_context()
    pg = ctx.new_page()
    pg.goto(WEB + "/riesgo?min_signals=2")
    assert "/acceso" in pg.url and "next=%2Friesgo" in pg.url
    r = ctx.request.get(WEB + "/api/v1/risk/export/search.csv?min_signals=2")
    assert r.status == 401                                       # las descargas también exigen sesión
    ctx.close()


def test_login_errors_and_success_redirects_to_next(browser):
    from conftest import PASSWORDS
    ctx = browser.new_context()
    pg = ctx.new_page()
    pg.goto(WEB + "/riesgo?min_signals=3")
    pg.fill("input[name=username]", "e2e-analista")
    pg.fill("input[name=password]", "contraseña-equivocada")
    pg.get_by_role("button", name="Entrar").click()
    assert "incorrectos" in pg.get_by_test_id("login-error").inner_text()
    pg.fill("input[name=password]", PASSWORDS["e2e-analista"])
    pg.get_by_role("button", name="Entrar").click()
    pg.wait_for_url(re.compile(r"/riesgo\?min_signals=3"))
    pg.wait_for_selector("[data-testid=filter-form]")
    assert "Analista" in pg.get_by_test_id("user-menu").inner_text()
    pg.get_by_test_id("logout").click()
    pg.wait_for_url(re.compile(r"/acceso"))
    pg.goto(WEB + "/riesgo")
    assert "/acceso" in pg.url
    ctx.close()


def test_open_redirect_is_blocked(browser):
    ctx = browser.new_context()
    pg = ctx.new_page()
    pg.goto(WEB + "/acceso?next=//evil.example/x")
    from conftest import PASSWORDS
    pg.fill("input[name=username]", "e2e-consulta")
    pg.fill("input[name=password]", PASSWORDS["e2e-consulta"])
    pg.get_by_role("button", name="Entrar").click()
    pg.wait_for_url(WEB + "/")
    ctx.close()


def test_consulta_profile_has_no_irc(browser):
    ctx = login_context(browser, "e2e-consulta")
    pg = ctx.new_page()
    pg.goto(WEB + "/"); pg.wait_for_selector("main h1")
    assert pg.get_by_role("navigation", name="Principal").get_by_role("link", name="Riesgo").count() == 0
    pg.goto(WEB + "/riesgo"); pg.wait_for_selector("[data-testid=no-irc-access]")
    goto(pg, "/contratos?is_minor=true")
    pg.locator("main table a[href^='/contratos/']").first.click()
    pg.wait_for_selector("[data-testid=no-irc-access]")
    assert pg.get_by_test_id("export-process-pdf").count() == 0 and "IRC (experimental)" not in pg.locator("main").inner_text()
    assert pg.get_by_test_id("admin-link").count() == 0
    ctx.close()


def test_admin_panel_status_users_and_audit(browser):
    ctx = login_context(browser, "e2e-admin")
    pg = ctx.new_page()
    pg.goto(WEB + "/"); pg.wait_for_selector("main h1")
    pg.get_by_test_id("admin-link").click()
    pg.wait_for_selector("[data-testid=admin-status]")
    st = {c.get_attribute("data-check"): c.get_attribute("data-status") for c in pg.locator("[data-check]").all()}
    assert st["Base de datos"] == "ok" and st["Ejecución del IRC"] == "ok" and st["Registro de auditoría"] == "ok"
    assert "íntegra" in pg.get_by_test_id("audit-verify").inner_text()
    form = pg.get_by_test_id("create-user-form")
    form.locator("input[name=username]").fill("e2e-temporal")
    form.locator("input[name=name]").fill("Temporal")
    form.locator("select[name=role]").select_option("consulta")
    form.locator("input[name=password]").fill("Provisional-larga-2026")
    form.get_by_role("button", name="Crear").click()
    pg.wait_for_selector("[data-testid=user-row][data-user=e2e-temporal]", timeout=15000)
    row = pg.locator("[data-testid=user-row][data-user=e2e-temporal]")
    assert "debe cambiar contraseña" in row.inner_text()
    pg.on("dialog", lambda d: d.accept())
    row.get_by_role("button", name="Eliminar").click()
    pg.wait_for_selector("[data-testid=user-row][data-user=e2e-temporal]", state="detached", timeout=15000)
    pg.goto(WEB + "/admin?event=usuario_creado"); pg.wait_for_selector("[data-testid=audit-table]")
    assert "e2e-temporal" in pg.get_by_test_id("audit-table").inner_text()
    ctx.close()


def test_analyst_cannot_open_admin(page):
    page.goto(WEB + "/admin"); page.wait_for_selector("main")
    assert "solo para el perfil Administrador" in page.locator("main").inner_text()
    assert page.context.request.get(WEB + "/api/v1/admin/users").status == 403


def test_first_login_forces_password_change(browser):
    from lopublico_api import auth
    if "e2e-nuevo" in {u["username"] for u in auth.list_users()}:
        auth.delete_user("e2e-nuevo")
    auth.create_user("e2e-nuevo", "Nuevo", "analista", "Provisional-larga-2026", must_change=True)
    try:
        ctx = browser.new_context()
        pg = ctx.new_page()
        pg.goto(WEB + "/acceso")
        pg.fill("input[name=username]", "e2e-nuevo")
        pg.fill("input[name=password]", "Provisional-larga-2026")
        pg.get_by_role("button", name="Entrar").click()
        pg.wait_for_url(re.compile(r"/cuenta\?primera=1"))
        pg.goto(WEB + "/riesgo")
        pg.wait_for_url(re.compile(r"/cuenta\?primera=1"))           # no puede trabajar sin cambiarla
        f = pg.get_by_test_id("password-form")
        f.locator("input[name=current]").fill("Provisional-larga-2026")
        f.locator("input[name=new]").fill("Definitiva-propia-2026")
        f.locator("input[name=repeat]").fill("Definitiva-propia-2026")
        f.get_by_role("button", name="Cambiar contraseña").click()
        pg.wait_for_url(WEB + "/")
        goto(pg, "/riesgo")
        ctx.close()
    finally:
        auth.delete_user("e2e-nuevo")
