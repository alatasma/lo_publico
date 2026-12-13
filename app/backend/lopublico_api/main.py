"""LO PÚBLICO — API pública local (solo lectura). Arranque: scripts/app.sh start  (o uvicorn lopublico_api.main:app)."""
from __future__ import annotations

import contextvars
import csv
import re
import urllib.parse
import io
import json
import logging
import secrets
import shutil
import time
from datetime import date
from typing import Literal

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse

from pydantic import BaseModel

from . import audit as AUDIT, auth as AUTH
from . import __version__, config, db, exports as EX, policy, risk as RISK, risk_body as RB, risk_explore as RX, risk_r011 as R11, services as S

log = logging.getLogger("lopublico_api")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

app = FastAPI(title="LO PÚBLICO — API pública", version=__version__, docs_url="/api/docs", openapi_url="/api/openapi.json",
              description="API de solo lectura. Solo devuelve campos y fuentes AUTORIZADOS en config/publication-policy.yaml.")
REGION_CODES = {"AN", "AR", "AS", "IB", "CN", "CB", "CL", "CM", "CT", "VC", "EX", "GA", "MD", "MC", "NC", "PV", "RI", "CE", "ML"}


async def _region(region: str | None = Query(None, description="Código de comunidad/ciudad autónoma (AN, NC, …). Sin valor: todas.")):
    # dependencia asíncrona: el valor se propaga a los endpoints síncronos (contexto copiado al hilo de trabajo)
    if region is not None and region.upper() not in REGION_CODES:
        raise HTTPException(422, "Código de comunidad no válido.")
    S.REGION.set(region.upper() if region else None)


app.router.dependencies.append(Depends(_region))
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:3000"], allow_methods=["GET"], allow_headers=["*"])

ContractType = Literal["Suministros", "Servicios", "Obras", "Concesión de servicios", "Gestión de servicios públicos", "Concesión de obras",
                       "Administrativo especial", "Privado", "Patrimonial", "Arrendamiento", "Colaboración público-privada", "Otros", "Sin dato"]
Province = str   # código INE de provincia (2 dígitos)
Source = str     # se valida contra las fuentes AUTORIZADO de la política


USER = AUTH.CURRENT
ALLOWED_ORIGINS = {"http://127.0.0.1:3000", "http://localhost:3000"}
PUBLIC = {"/api/v1/health", "/api/v1/auth/login"}
ADMIN_PATHS = ("/api/v1/admin", "/api/docs", "/api/openapi.json")
# consultas que se registran con sus parámetros (las del IRC, la búsqueda y las exportaciones)
RELEVANT = ("/api/v1/risk", "/api/v1/processes", "/api/v1/stats/risk-distribution", "/api/v1/suppliers", "/api/v1/bodies")


def required_perm(path: str, query) -> str | None:
    """Permiso necesario para una ruta. None = pública. 'auth' = cualquier sesión válida."""
    if path in PUBLIC:
        return None
    if path.startswith(ADMIN_PATHS):
        return "admin"
    if path.startswith("/api/v1/auth/"):
        return "auth"
    if path.startswith("/api/v1/risk/export/"):
        return "exportar_irc"
    if path == "/api/v1/risk/methodology":
        return "datos"                     # la metodología es pública según la política
    if path.startswith("/api/v1/risk/") or path.endswith("/risk") or path == "/api/v1/stats/risk-distribution":
        return "irc"
    if path.startswith("/api/v1/processes/") and path.endswith("/risk/r011"):   # R011 v2: diagnóstico fuera del IRC, mismo permiso
        return "irc"
    if path.startswith("/api/v1/processes") and any(k in query for k in ("irc_min", "irc_max", "irc_calculable")):
        return "irc"
    return "datos"


_KEY_RE = re.compile(r"sup(?::|%3A)(?:nif|name|pseudo)(?::|%3A)[^/&\s#]+", re.I)


def _scrub(text: str | None) -> str | None:
    """Las claves internas de proveedor que lleguen como entrada (URL heredadas) se anotan como su referencia opaca, nunca en claro."""
    if not text:
        return text
    from . import refs
    return _KEY_RE.sub(lambda m: refs.to_ref(urllib.parse.unquote(m.group(0))) or "[clave]", text)


def _err(status: int, msg: str, code: str, rid: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": msg, "code": code, "request_id": rid}, headers={"X-Request-Id": rid})


@app.middleware("http")
async def security(request: Request, call_next):
    """Identificador de petición, sesión obligatoria, permisos por perfil, defensa CSRF por origen y auditoría de accesos."""
    t0 = time.perf_counter()
    rid = secrets.token_hex(8)
    request.state.rid = rid
    path = request.url.path
    perm = required_perm(path, request.query_params)
    user = AUTH.session_user(request.cookies.get(AUTH.COOKIE)) if perm else None
    if perm and not user:
        if path.startswith("/api/"):
            AUDIT.record("sin_sesion", rid=rid, method=request.method, path=_scrub(path))
            return _err(401, "Sesión no iniciada o caducada. Inicie sesión.", "auth_required", rid)
    if perm and perm != "auth" and user.get("must_change"):
        return _err(403, "Debe cambiar la contraseña inicial antes de continuar.", "must_change_password", rid)
    if perm and perm != "auth" and perm not in user["permissions"]:
        AUDIT.record("denegado", rid=rid, user=user["username"], role=user["role"], method=request.method, path=_scrub(path), perm=perm)
        return _err(403, "Su perfil no permite acceder a este recurso.", "forbidden_role", rid)
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if origin and origin not in ALLOWED_ORIGINS:   # sin Origin = cliente no navegador (no hay CSRF posible)
            AUDIT.record("csrf_rechazado", rid=rid, user=user and user["username"], path=_scrub(path), origin=origin)
            return _err(403, "Origen no permitido.", "bad_origin", rid)
    USER.set(user)
    request.state.user = user
    resp = await call_next(request)
    route = request.scope.get("route")
    tpl = getattr(route, "path", path)
    ms = round((time.perf_counter() - t0) * 1000)
    log.info("%s %s %s %dms %s", request.method, tpl, resp.status_code, ms, rid)
    if path != "/api/v1/health":
        AUDIT.record("acceso", rid=rid, user=user and user["username"], role=user and user["role"], method=request.method, route=tpl,
                     path=_scrub(path) if path.startswith(RELEVANT) else None,
                     query=_scrub(str(request.query_params)) if path.startswith(RELEVANT) and request.query_params else None,
                     status=resp.status_code, ms=ms)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["X-Request-Id"] = rid
    resp.headers["Cache-Control"] = resp.headers.get("Cache-Control", "no-store")
    resp.headers["X-Frame-Options"] = "DENY"
    return resp


@app.exception_handler(psycopg.errors.QueryCanceled)
async def _timeout(_r, _e):
    rid = getattr(_r.state, "rid", None)
    return JSONResponse(status_code=503, content={"error": "La consulta es demasiado amplia. Acota los filtros (año, organismo, tipo…).",
                                                  "code": "query_timeout", "request_id": rid})


@app.exception_handler(psycopg.OperationalError)
async def _dbdown(_r, _e):
    rid = getattr(_r.state, "rid", None)
    log.error("base de datos no disponible %s", rid)
    return JSONResponse(status_code=503, content={"error": "La base de datos local no está disponible. Arráncala con scripts/pg.sh start.",
                                                  "code": "db_unavailable", "request_id": rid})


@app.exception_handler(PermissionError)
async def _forbidden(_r, _e):
    return JSONResponse(status_code=403, content={"error": "Contenido no autorizado para publicación.", "code": "not_publishable",
                                                  "request_id": getattr(_r.state, "rid", None)})


@app.exception_handler(Exception)
async def _any(_r, e):
    rid = getattr(_r.state, "rid", None)
    log.error("error interno: %s %s", type(e).__name__, rid)   # sin mensaje: puede contener valores
    AUDIT.record("error_interno", rid=rid, error=type(e).__name__, path=_scrub(_r.url.path))
    return JSONResponse(status_code=500, content={"error": "Error interno. El incidente se ha registrado sin datos personales.",
                                                  "code": "internal", "request_id": rid})


@app.on_event("shutdown")
def _shutdown():
    db.close()


def _years(year_from: int | None, year_to: int | None) -> tuple[int, int]:
    a, b = year_from or S.YEAR_MIN, year_to or S.YEAR_MAX
    if a > b:
        raise HTTPException(422, "year_from no puede ser mayor que year_to")
    return max(a, S.YEAR_MIN), min(b, S.YEAR_MAX)


R = "/api/v1"


@app.get(R + "/health")
def health():
    row = db.fetch_one("SELECT current_user AS u, current_setting('default_transaction_read_only') AS ro")
    return {"status": "ok", "db_role": row["u"], "read_only": row["ro"] == "on", "policy_version": policy.load()["version"],
            "external_publication_enabled": config.EXTERNAL_PUBLICATION}


@app.get(R + "/policy")
def get_policy():
    return policy.public_summary()


@app.get(R + "/stats/overview")
def stats_overview():
    return S.overview()


@app.get(R + "/stats/timeseries")
def stats_timeseries(split: Literal["source", "is_minor", "contract_type", "procedure", "province"] | None = None,
                     year_from: int | None = Query(None, ge=1990, le=2100), year_to: int | None = Query(None, ge=1990, le=2100)):
    return S.timeseries(split, *_years(year_from, year_to))


@app.get(R + "/stats/distribution")
def stats_distribution(dim: Literal["contract_type", "procedure", "status", "source", "province", "is_minor", "execution_place_scope"],
                       year_from: int | None = Query(None, ge=1990, le=2100), year_to: int | None = Query(None, ge=1990, le=2100),
                       contract_type: ContractType | None = None):
    return S.distribution(dim, *_years(year_from, year_to), contract_type)


@app.get(R + "/stats/cpv")
def stats_cpv(limit: int = Query(15, ge=1, le=50)):
    return S.cpv_divisions(limit)


@app.get(R + "/stats/top-bodies")
def stats_top_bodies(limit: int = Query(10, ge=1, le=25)):
    return {"order": "número de procesos (no importe)", "items": S.top_bodies(limit)}


def _search_filters(q, file_number, body, body_id, supplier, supplier_id, year, date_from, date_to, province, contract_type,
                    procedure, status, is_minor, source, irc_min=None, irc_max=None, irc_calculable=None):
    if irc_min is not None or irc_max is not None or irc_calculable is not None:
        _risk_available()
    return {"irc_min": irc_min, "irc_max": irc_max, "irc_calculable": irc_calculable,"q": q, "file_number": file_number, "body": body, "body_id": body_id, "supplier": supplier, "supplier_id": supplier_id,
            "year": year, "date_from": date_from, "date_to": date_to, "province": province, "contract_type": contract_type,
            "procedure": procedure, "status": status, "is_minor": is_minor, "source": source}


SearchParams = dict(
    q=Query(None, max_length=200), file_number=Query(None, max_length=80), body=Query(None, max_length=200),
    body_id=Query(None, max_length=120), supplier=Query(None, max_length=200), supplier_id=Query(None, max_length=120),
    year=Query(None, ge=1990, le=2100), date_from=Query(None), date_to=Query(None), province=Query(None),
    contract_type=Query(None), procedure=Query(None, max_length=80), status=Query(None, max_length=80), is_minor=Query(None),
    source=Query(None))


@app.get(R + "/processes")
def search_processes(q: str | None = SearchParams["q"], file_number: str | None = SearchParams["file_number"],
                     body: str | None = SearchParams["body"], body_id: str | None = SearchParams["body_id"],
                     supplier: str | None = SearchParams["supplier"], supplier_id: str | None = SearchParams["supplier_id"],
                     year: int | None = SearchParams["year"], date_from: date | None = None, date_to: date | None = None,
                     province: Province | None = None, contract_type: ContractType | None = None,
                     procedure: str | None = SearchParams["procedure"], status: str | None = SearchParams["status"],
                     is_minor: bool | None = None, source: Source | None = None,
                     irc_min: float | None = Query(None, ge=0, le=100), irc_max: float | None = Query(None, ge=0, le=100),
                     irc_calculable: bool | None = None,
                     sort: Literal["fecha_desc", "fecha_asc", "objeto", "expediente", "importe_desc", "importe_asc"] = "fecha_desc",
                     page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=config.MAX_PAGE_SIZE)):
    if (page - 1) * page_size > config.MAX_OFFSET:
        raise HTTPException(422, f"Paginación limitada a {config.MAX_OFFSET} resultados: acota la búsqueda con filtros.")
    f = _search_filters(q, file_number, body, body_id, supplier, supplier_id, year, date_from, date_to, province, contract_type,
                        procedure, status, is_minor, source, irc_min, irc_max, irc_calculable)
    res = S.search(f, sort, page, page_size)
    u = USER.get()
    if not u or "irc" not in u["permissions"]:          # perfil sin acceso al IRC: no se devuelven sus campos
        for it in res["items"]:
            for k in ("irc", "irc_calculable", "irc_reliability"):
                it.pop(k, None)
    return res


EXPORT_FIELDS = ["id", "source", "region_code", "file_number", "title", "contracting_body_name", "contract_type", "procedure", "status",
                 "is_minor", "reference_date", "reference_date_basis", "province_name", "n_results", "n_awarded", "has_formalization",
                 "original_url", "license", "attribution"]


@app.get(R + "/processes/export.csv")
def export_processes(q: str | None = SearchParams["q"], file_number: str | None = SearchParams["file_number"],
                     body: str | None = SearchParams["body"], body_id: str | None = SearchParams["body_id"],
                     supplier: str | None = SearchParams["supplier"], supplier_id: str | None = SearchParams["supplier_id"],
                     year: int | None = SearchParams["year"], date_from: date | None = None, date_to: date | None = None,
                     province: Province | None = None, contract_type: ContractType | None = None,
                     procedure: str | None = SearchParams["procedure"], status: str | None = SearchParams["status"],
                     is_minor: bool | None = None, source: Source | None = None):
    """CSV de una búsqueda (máx. EXPORT_MAX_ROWS filas). La atribución se construye con las fuentes REALMENTE presentes en las
    filas exportadas (texto de atribución de la política, licencia solo si es estándar, ficha de origen y fechas de descarga).
    Si una fuente presente no está autorizada o no tiene texto de atribución, la exportación se bloquea (403)."""
    f = _search_filters(q, file_number, body, body_id, supplier, supplier_id, year, date_from, date_to, province, contract_type,
                        procedure, status, is_minor, source)
    res = S.search(f, "fecha_desc", 1, config.EXPORT_MAX_ROWS)
    items = res["items"]
    att = S.export_attribution(items)          # PermissionError -> 403 si una fuente no es atribuible
    allowed = [c for c in EXPORT_FIELDS if c in policy.allowed_fields("process")]
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(allowed)
    for it in items:
        w.writerow([it.get(c) for c in allowed])
    n_bad = sum(1 for it in items if it.get("reference_date") is not None and not S.is_plausible(it["reference_date"]))
    filt = {k: v for k, v in {**f, "region": S.REGION.get()}.items() if v not in (None, "")}
    filt_txt = "; ".join(f"{k}={policy.mask_text(str(v))}" for k, v in sorted(filt.items())).replace("\n", " ").replace("\r", " ")
    out = [f"LO PÚBLICO — exportación de una búsqueda. Máximo {config.EXPORT_MAX_ROWS} filas (descargas masivas deshabilitadas).",
           f"Generada: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} · Política de publicación {policy.load()['version']} · "
           f"Filas exportadas: {len(items)} de {res['total']} procesos que cumplen los filtros (orden: fecha de referencia descendente).",
           f"Filtros: {filt_txt or 'ninguno'}",
           "Una fila = un proceso (expediente). 'original_url' enlaza al registro de la fuente. No contiene importes agregados ni datos de personas físicas.",
           f"Fechas: 'reference_date' es el valor de la fuente sin corregir. {S.DATE_RULE_TEXT} Filas con fecha no verificable en esta exportación: {n_bad}.",
           "Fuentes presentes y atribución obligatoria:"]
    for a in att:
        out.append(f"- {a['label']} [{a['source']}] ({a['rows']} filas): {a['attribution']} | Licencia: {a['license']} | "
                   f"Ficha de origen: {a['landing'] or 'no indicada'} | Datos descargados de la fuente entre {a['acquired_from']} y {a['acquired_to']}.")
    if not att:
        out.append("- (ninguna: la búsqueda no devolvió filas)")
    buf.write("\n" + "".join(f"# {line}\n" for line in out))
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": "attachment; filename=lopublico_busqueda.csv"})


def _risk_available() -> None:
    st = RISK.feature_status()
    if st not in ("AUTORIZADO", "VISTA_PREVIA_INTERNA"):
        raise HTTPException(422, "El Índice de Riesgo no está disponible: pendiente de validación metodológica y jurídica.")
    if st == "VISTA_PREVIA_INTERNA" and config.EXTERNAL_PUBLICATION:
        raise HTTPException(403, "Vista previa interna no disponible con publicación externa.")


@app.get(R + "/stats/risk-distribution")
def risk_distribution():
    st = RISK.feature_status()
    if st not in ("AUTORIZADO", "VISTA_PREVIA_INTERNA"):
        return {"available": False, "publication_status": st, "disclaimer": RISK.DISCLAIMER}
    _risk_available()
    return {"available": True, "publication_status": st, "preview": st == "VISTA_PREVIA_INTERNA", "disclaimer": RISK.DISCLAIMER,
            "methodology_version": RISK.methodology()["methodology_version"], **S.risk_distribution()}


def _explore_filters(indicator, not_evaluable, min_signals, evaluability, irc_min, irc_max, body_id, body, is_minor, year=None,
                     year_from=None, year_to=None):
    _risk_available()
    return {"indicators": indicator or [], "not_evaluable": not_evaluable, "min_signals": min_signals, "evaluability": evaluability,
            "irc_min": irc_min, "irc_max": irc_max, "body_id": body_id, "body": body, "is_minor": is_minor, "year": year,
            "year_from": year_from, "year_to": year_to}


ExploreParams = dict(
    indicator=Query(None, description="Indicadores que deben estar activados (todos)"),
    not_evaluable=Query(None, pattern=r"^R\d{3}$", description="Indicador no evaluable por falta de datos"),
    min_signals=Query(None, ge=0, le=10), irc_min=Query(None, ge=0, le=100), irc_max=Query(None, ge=0, le=100),
    body_id=Query(None, max_length=120), body=Query(None, max_length=200))


def _risk_ids() -> list[str]:
    return list(RISK.methodology()["indicators"])


@app.get(R + "/risk/explore")
def risk_explore(indicator: list[str] | None = ExploreParams["indicator"], not_evaluable: str | None = ExploreParams["not_evaluable"],
                 min_signals: int | None = ExploreParams["min_signals"],
                 evaluability: Literal["calculable", "no_calculable"] | None = None,
                 irc_min: float | None = ExploreParams["irc_min"], irc_max: float | None = ExploreParams["irc_max"],
                 body_id: str | None = ExploreParams["body_id"], body: str | None = ExploreParams["body"], is_minor: bool | None = None,
                 year: int | None = Query(None, ge=2000, le=2100),
                 year_from: int | None = Query(None, ge=2000, le=2100), year_to: int | None = Query(None, ge=2000, le=2100),
                 sort: Literal["irc_cobertura", "irc_desc", "irc_asc", "senales_desc", "fecha_desc"] = "irc_cobertura",
                 page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=config.MAX_PAGE_SIZE)):
    """Expedientes con su IRC, ordenables y filtrables. Solo con el IRC en VISTA_PREVIA_INTERNA (sin publicación externa) o AUTORIZADO."""
    if (page - 1) * page_size > config.MAX_OFFSET:
        raise HTTPException(422, f"Paginación limitada a {config.MAX_OFFSET} resultados: acota la búsqueda con filtros.")
    f = _explore_filters(indicator, not_evaluable, min_signals, evaluability, irc_min, irc_max, body_id, body, is_minor, year,
                         year_from, year_to)
    try:
        res = RX.search(f, set(_risk_ids()), sort, page, page_size)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    st = RISK.feature_status()
    return {"publication_status": st, "preview": st == "VISTA_PREVIA_INTERNA", "disclaimer": RISK.DISCLAIMER,
            "methodology_version": RISK.methodology()["methodology_version"], **res}


@app.get(R + "/risk/explore/stats")
def risk_explore_stats(indicator: list[str] | None = ExploreParams["indicator"], not_evaluable: str | None = ExploreParams["not_evaluable"],
                       min_signals: int | None = ExploreParams["min_signals"],
                       evaluability: Literal["calculable", "no_calculable"] | None = None,
                       irc_min: float | None = ExploreParams["irc_min"], irc_max: float | None = ExploreParams["irc_max"],
                       body_id: str | None = ExploreParams["body_id"], body: str | None = ExploreParams["body"], is_minor: bool | None = None,
                       year: int | None = Query(None, ge=2000, le=2100)):
    f = _explore_filters(indicator, not_evaluable, min_signals, evaluability, irc_min, irc_max, body_id, body, is_minor, year)
    try:
        key = ("explore_stats", S.REGION.get(), tuple(sorted((k, tuple(v) if isinstance(v, list) else v) for k, v in f.items())))
        res = RB._cached(key, lambda: RX.stats(f, _risk_ids()))   # resultados de la ejecución congelada: caché con caducidad
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    st = RISK.feature_status()
    return {"publication_status": st, "preview": st == "VISTA_PREVIA_INTERNA", "disclaimer": RISK.DISCLAIMER,
            "methodology_version": RISK.methodology()["methodology_version"], **res}


@app.get(R + "/risk/compare")
def risk_compare(id: list[str] = Query(..., description="Identificadores de expediente (2 a 6)")):
    """Comparación de indicadores, puntuaciones, cobertura y datos disponibles de varios expedientes. Mismo control de publicación."""
    _risk_available()
    ids = [i for i in id if i][: RX.MAX_COMPARE + 1]
    if len(set(ids)) < 2 or len(set(ids)) > RX.MAX_COMPARE:
        raise HTTPException(422, f"Indica entre 2 y {RX.MAX_COMPARE} expedientes distintos.")

    def row(pid):
        r = S.fetch_one("""SELECT id, source, file_number, title, contracting_body_id, contracting_body_name, contract_type, procedure,
                                  is_minor, reference_date, reference_date_basis, status FROM mv_process WHERE id = %(id)s""", {"id": pid})
        return {**policy.project("process", r), "source_label": S.source_label(r["source"], r["source"])} if r else None

    try:
        res = RX.compare(ids, RISK.process_risk, row)
    except PermissionError as e:
        raise HTTPException(403, str(e)) from e
    st = RISK.feature_status()
    return {"publication_status": st, "preview": st == "VISTA_PREVIA_INTERNA", "disclaimer": RISK.DISCLAIMER,
            "methodology_version": RISK.methodology()["methodology_version"], **res}


@app.get(R + "/risk/bodies/{bid}/analysis")
def risk_body_analysis(bid: str, year_from: int | None = Query(None, ge=2000, le=2100), year_to: int | None = Query(None, ge=2000, le=2100)):
    """Análisis del IRC de un órgano: totales, distribución, cobertura, evolución anual, indicadores, contribución y tipos.
    Mismo control de publicación que el resto del IRC. No es una clasificación de órganos."""
    _risk_available()
    b = S.fetch_one("SELECT id, name, n_processes, first_year, last_year, sources FROM mv_body WHERE id = %(id)s", {"id": bid})
    if not b:
        raise HTTPException(404, "No existe un órgano publicado con ese identificador.")
    st = RISK.feature_status()
    body = {**policy.project("contracting_body", {**b, "source": None}),
            "source_labels": [S.source_label(x, x) for x in (b["sources"] or [])]}
    return {"publication_status": st, "preview": st == "VISTA_PREVIA_INTERNA", "disclaimer": RISK.DISCLAIMER,
            "methodology_version": RISK.methodology()["methodology_version"], "body": body, **RB.analysis(bid, RISK.methodology(), year_from, year_to)}


# ------------------------------------------------------------------ exportaciones del IRC (fase 6, entrega 4)
MEDIA = {"csv": "text/csv; charset=utf-8", "pdf": "application/pdf",
         "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}


def _export_guard() -> dict:
    _risk_available()
    try:
        EX.check_rate((USER.get() or {}).get("username", "anon"))
    except EX.RateLimited as e:
        raise HTTPException(429, str(e)) from e
    return EX.context(RISK.feature_status() == "VISTA_PREVIA_INTERNA")


def _export_response(payload: bytes, fmt: str, name: str, export_id: str) -> Response:
    return Response(payload, media_type=MEDIA[fmt], headers={
        "Content-Disposition": f'attachment; filename="lopublico_{name}_{export_id}.{fmt}"', "X-Export-Id": export_id,
        "Cache-Control": "no-store"})


@app.get(R + "/risk/export/process/{pid}.pdf")
def export_process_pdf(pid: str):
    """Informe PDF de un expediente: identificación, IRC y composición, señales, no evaluables, evidencias, limitaciones y trazabilidad."""
    ctx = _export_guard()
    d = S.process_detail(pid)
    if not d:
        raise HTTPException(404, "No existe un proceso publicado con ese identificador.")
    r = RISK.process_risk(pid)
    if not r.get("available"):
        raise HTTPException(404, "No hay análisis del IRC para este proceso en la ejecución vigente.")
    proc = {k: v for k, v in d["process"].items() if k not in ("suppliers_preview", "suppliers_links")}
    try:
        EX.assert_no_supplier_data([proc, {k: v for k, v in r.items() if k != "traceability"}])
    except PermissionError as e:
        raise HTTPException(403, str(e)) from e
    from . import exports_pdf
    eid = EX.new_export_id()
    payload = exports_pdf.process_report(proc, r, ctx, eid)
    EX.finish(payload, export_id=eid, kind="informe de expediente", fmt="pdf", filters={"id": pid}, ids=[pid], truncated=False, ctx=ctx)
    return _export_response(payload, "pdf", "expediente", eid)


@app.get(R + "/risk/export/selection.{fmt}")
def export_selection(fmt: Literal["csv", "xlsx", "pdf"], id: list[str] = Query(..., description=f"Expedientes (máx. {EX.MAX_IDS})"),
                     origin: Literal["seleccion", "comparacion"] = "seleccion"):
    ctx = _export_guard()
    ids = list(dict.fromkeys(i for i in id if i))
    if not ids or len(ids) > EX.MAX_IDS:
        raise HTTPException(422, f"Indica entre 1 y {EX.MAX_IDS} expedientes.")
    rows = EX.rows_for_ids(ids)
    if not rows:
        raise HTTPException(404, "Ninguno de los expedientes indicados está publicado con resultado del IRC.")
    missing = len(ids) - len(rows)
    note = f"{missing} identificador(es) no corresponden a expedientes publicados y se han omitido." if missing else None
    kind = "comparación de expedientes" if origin == "comparacion" else "selección de expedientes"
    eid = EX.new_export_id()
    try:
        payload = EX.selection_payload(fmt, rows, export_id=eid, ctx=ctx, kind=kind, title=kind.capitalize(), filters={"id": ids},
                                       filters_text=f"{len(ids)} expedientes seleccionados", total=len(ids), truncated_note=note)
    except PermissionError as e:
        raise HTTPException(403, str(e)) from e
    EX.finish(payload, export_id=eid, kind=kind, fmt=fmt, filters={"id": ids, "origin": origin}, ids=[r["id"] for r in rows], truncated=False, ctx=ctx)
    return _export_response(payload, fmt, origin, eid)


@app.get(R + "/risk/export/search.{fmt}")
def export_search(fmt: Literal["csv", "xlsx", "pdf"], indicator: list[str] | None = ExploreParams["indicator"],
                  not_evaluable: str | None = ExploreParams["not_evaluable"], min_signals: int | None = ExploreParams["min_signals"],
                  evaluability: Literal["calculable", "no_calculable"] | None = None,
                  irc_min: float | None = ExploreParams["irc_min"], irc_max: float | None = ExploreParams["irc_max"],
                  body_id: str | None = ExploreParams["body_id"], body: str | None = ExploreParams["body"], is_minor: bool | None = None,
                  year: int | None = Query(None, ge=2000, le=2100),
                  sort: Literal["irc_cobertura", "irc_desc", "irc_asc", "senales_desc", "fecha_desc"] = "irc_cobertura"):
    """Resultados del explorador con los filtros aplicados (máx. EXPORT_MAX_ROWS expedientes, en el orden elegido)."""
    ctx = _export_guard()
    f = _explore_filters(indicator, not_evaluable, min_signals, evaluability, irc_min, irc_max, body_id, body, is_minor, year)
    try:
        where, prm = RX.build_where(f, set(_risk_ids()))
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    ids, total = EX.ids_for_filters(where, prm, RX.SORTS[sort], config.EXPORT_MAX_ROWS)
    if not ids:
        raise HTTPException(404, "Ningún expediente cumple los filtros.")
    rows = EX.rows_for_ids(ids)
    note = (f"Exportación limitada a {config.EXPORT_MAX_ROWS} expedientes de {total} (descargas masivas deshabilitadas por la política "
            "de publicación): acote los filtros." if total > len(ids) else None)
    filters = {k: v for k, v in {**f, "sort": sort, "region": S.REGION.get()}.items() if v not in (None, "", [])}
    ftxt = "; ".join(f"{k}={','.join(v) if isinstance(v, list) else v}" for k, v in filters.items()) or "sin filtros"
    eid = EX.new_export_id()
    try:
        payload = EX.selection_payload(fmt, rows, export_id=eid, ctx=ctx, kind="resultados de búsqueda del explorador",
                                       title="Resultados del explorador de riesgo", filters=filters, filters_text=ftxt, total=total, truncated_note=note)
    except PermissionError as e:
        raise HTTPException(403, str(e)) from e
    EX.finish(payload, export_id=eid, kind="búsqueda", fmt=fmt, filters=filters, ids=ids, truncated=bool(note), ctx=ctx)
    return _export_response(payload, fmt, "busqueda", eid)


@app.get(R + "/risk/export/body/{bid}.{fmt}")
def export_body(bid: str, fmt: Literal["csv", "xlsx", "pdf"], year_from: str | None = Query(None, pattern=r"^(|\d{4})$"),
                year_to: str | None = Query(None, pattern=r"^(|\d{4})$")):
    """Informe del análisis por órgano: resumen, distribución, cobertura, evolución, indicadores, contribución, tipos y expedientes."""
    year_from, year_to = (int(year_from) if year_from else None), (int(year_to) if year_to else None)   # vacío = sin límite
    if any(y is not None and not 2000 <= y <= 2100 for y in (year_from, year_to)):
        raise HTTPException(422, "Año fuera de rango.")
    ctx = _export_guard()
    if year_from and year_to and year_from > year_to:
        raise HTTPException(422, "El año inicial no puede ser posterior al final.")
    b = S.fetch_one("SELECT id, name, n_processes, first_year, last_year, sources FROM mv_body WHERE id = %(id)s", {"id": bid})
    if not b:
        raise HTTPException(404, "No existe un órgano publicado con ese identificador.")
    body = {**policy.project("contracting_body", {**b, "source": None}), "source_labels": [S.source_label(x, x) for x in (b["sources"] or [])]}
    a = RB.analysis(bid, RISK.methodology(), year_from, year_to)
    if not a.get("processes"):
        raise HTTPException(404, "El órgano no tiene expedientes con resultado del IRC en el periodo indicado.")
    f = {"body_id": bid}
    where, prm = RX.build_where(f, set(_risk_ids()))
    if year_from:
        where += " AND s.reference_date >= make_date(%(yf)s, 1, 1)"; prm["yf"] = year_from
    if year_to:
        where += " AND s.reference_date < make_date(%(yt)s + 1, 1, 1)"; prm["yt"] = year_to
    ids, total = EX.ids_for_filters(where, prm, RX.SORTS["irc_cobertura"], config.EXPORT_MAX_ROWS)
    rows = EX.rows_for_ids(ids)
    note = (f"La tabla de expedientes se limita a {config.EXPORT_MAX_ROWS} de {total} (descargas masivas deshabilitadas por la política); "
            "las cifras del análisis sí incluyen todos los expedientes del periodo." if total > len(ids) else None)
    yrs = a["period"]["years_present"]
    period = (f"{year_from or (yrs[0] if yrs else '—')}–{year_to or (yrs[-1] if yrs else '—')}"
              + ("" if (year_from or year_to) else " (todos los años con expedientes)"))
    eid = EX.new_export_id()
    try:
        payload = EX.body_payload(fmt, body, a, rows, export_id=eid, ctx=ctx, period_text=period, total_rows=total, truncated_note=note,
                                  filters={"body_id": bid, "year_from": year_from, "year_to": year_to})
    except PermissionError as e:
        raise HTTPException(403, str(e)) from e
    EX.finish(payload, export_id=eid, kind="análisis por órgano", fmt=fmt, filters={"body_id": bid, "year_from": year_from, "year_to": year_to},
              ids=ids, truncated=bool(note), ctx=ctx)
    return _export_response(payload, fmt, "organo", eid)


@app.get(R + "/risk/methodology")
def risk_methodology():
    return RISK.public_methodology()


@app.get(R + "/processes/{pid}/risk")
def process_risk(pid: str):
    if not S.fetch_one("SELECT 1 AS x FROM mv_process WHERE id = %(id)s", {"id": pid}):
        raise HTTPException(404, "No existe un proceso publicado con ese identificador.")
    return RISK.process_risk(pid)


@app.get(R + "/processes/{pid}/risk/r011")
def process_r011(pid: str):
    """R011 v2 del expediente: estado agregado, motivos, cobertura y diagnóstico por proveedor. Fuera del IRC compuesto."""
    if not S.fetch_one("SELECT 1 AS x FROM mv_process WHERE id = %(id)s", {"id": pid}):
        raise HTTPException(404, "No existe un proceso publicado con ese identificador.")
    return R11.process_r011(pid)


@app.get(R + "/processes/{pid}")
def get_process(pid: str):
    d = S.process_detail(pid)
    if not d:
        raise HTTPException(404, "No existe un proceso publicado con ese identificador.")
    return d


@app.get(R + "/bodies")
def bodies(q: str | None = Query(None, max_length=200), page: int = Query(1, ge=1, le=500), page_size: int = Query(25, ge=1, le=100)):
    return S.list_bodies(q, page, page_size)


@app.get(R + "/bodies/{bid}")
def body(bid: str):
    d = S.body_detail(bid)
    if not d:
        raise HTTPException(404, "No existe un órgano publicado con ese identificador.")
    return d


@app.get(R + "/suppliers")
def suppliers(q: str | None = Query(None, max_length=200), page: int = Query(1, ge=1, le=500), page_size: int = Query(25, ge=1, le=100)):
    return S.list_suppliers(q, page, page_size)


@app.get(R + "/suppliers/{sid}")
def supplier(sid: str):
    d = S.supplier_detail(sid)
    if not d:
        raise HTTPException(404, "No existe un proveedor publicado con ese identificador.")
    return d


@app.get(R + "/territory/provinces")
def territory(year_from: int | None = Query(None, ge=1990, le=2100), year_to: int | None = Query(None, ge=1990, le=2100),
              contract_type: ContractType | None = None):
    return S.territory(*_years(year_from, year_to), contract_type)


@app.get(R + "/territory/geometry")
def geometry():
    """Provincias (IGN, CC BY 4.0). Con ?region=XX solo las de esa comunidad; sin región, todas las disponibles."""
    f = config.DATA_DIR / "espana_provincias.geojson"
    g = json.loads((f if f.exists() else config.DATA_DIR / "andalucia_provincias.geojson").read_text())
    reg = S.REGION.get()
    if reg:
        codes = {r["ine"] for r in db.fetch_all("SELECT ine FROM lp_ref.province WHERE ccaa_code = %(r)s", {"r": reg})}
        g["features"] = [x for x in g["features"] if x["properties"].get("ine_province") in codes]
    return g


@app.get(R + "/regions")
def regions():
    return {"items": S.regions(), "note": "Publicado = datos de fuentes autonómicas con licencia abierta verificada. Los recuentos internos de "
            "PLACSP son solo cifras agregadas: esos datos no se publican hasta aclarar sus condiciones de reutilización."}


@app.get(R + "/methodology")
def methodology():
    p = config.DATA_DIR / "methodology.json"
    if not p.exists():
        return {"error": "metodología no generada: ejecutar app/db/build_methodology.py"}
    m = json.loads(p.read_text())
    # la licencia mostrada sigue la misma regla que el resto de la API (solo identificadores estándar); etiquetas legibles
    for s_ in m.get("sources", []):
        s_["license"] = policy.license_display(s_.get("id"))
        s_["license_note"] = None if s_["license"] else policy.PUBLISHER_TERMS
        s_["label"] = S.source_label(s_.get("id"), s_.get("id"))
    m["source_labels"] = {k: S.source_label(k, k) for k in policy.load()["sources"]}
    m["date_rule"] = S.DATE_RULE_TEXT
    return m


@app.exception_handler(ValueError)
async def _bad_value(_r, e):
    return JSONResponse(status_code=422, content={"error": "Parámetro no válido: " + str(e)[:120]})


# ------------------------------------------------------------------ sesión (fase 6, preparación operativa)
class LoginIn(BaseModel):
    username: str
    password: str


class PasswordIn(BaseModel):
    current: str
    new: str


def _set_session_cookie(resp: Response, token: str) -> None:
    # HttpOnly: no accesible desde JavaScript; SameSite=Strict: no viaja en peticiones de otros sitios. Sin Secure: solo 127.0.0.1 (HTTP).
    resp.set_cookie(AUTH.COOKIE, token, httponly=True, samesite="strict", path="/", max_age=AUTH.ABSOLUTE_SECONDS)


@app.post(R + "/auth/login")
def auth_login(body: LoginIn, request: Request):
    rid = request.state.rid
    try:
        token, user = AUTH.login(body.username, body.password)
    except AUTH.AuthError as e:
        AUDIT.record("login_fallido", rid=rid, user=(body.username or "").strip().lower()[:40], code=e.code)
        return _err(429 if e.code == "locked" else 401, str(e), e.code, rid)
    AUDIT.record("login", rid=rid, user=user["username"], role=user["role"])
    resp = JSONResponse({"user": user})
    _set_session_cookie(resp, token)
    return resp


@app.post(R + "/auth/logout")
def auth_logout(request: Request):
    AUTH.logout(request.cookies.get(AUTH.COOKIE))
    u = request.state.user
    AUDIT.record("logout", rid=request.state.rid, user=u and u["username"])
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(AUTH.COOKIE, path="/")
    return resp


@app.get(R + "/auth/me")
def auth_me(request: Request):
    return {"user": request.state.user, "roles": {k: {"label": v["label"], "permissions": sorted(v["perms"])} for k, v in AUTH.ROLES.items()},
            "permission_labels": AUTH.PERM_LABELS, "irc_publication_status": RISK.feature_status()}


@app.post(R + "/auth/password")
def auth_password(body: PasswordIn, request: Request):
    u = request.state.user
    try:
        AUTH.change_own_password(u["username"], body.current, body.new)
    except AUTH.AuthError as e:
        AUDIT.record("cambio_contrasena_fallido", rid=request.state.rid, user=u["username"], code=e.code)
        return _err(400, str(e), e.code, request.state.rid)
    AUDIT.record("cambio_contrasena", rid=request.state.rid, user=u["username"])
    token, user = AUTH.login(u["username"], body.new)      # las sesiones anteriores se cerraron; se abre una nueva
    resp = JSONResponse({"user": user})
    _set_session_cookie(resp, token)
    return resp


# ------------------------------------------------------------------ administración (perfil admin)
class UserIn(BaseModel):
    username: str
    name: str = ""
    role: Literal["consulta", "analista", "admin"]
    password: str


class UserPatch(BaseModel):
    role: Literal["consulta", "analista", "admin"] | None = None
    active: bool | None = None
    password: str | None = None


@app.get(R + "/admin/users")
def admin_users():
    return {"items": AUTH.list_users(), "roles": {k: {"label": v["label"], "permissions": sorted(v["perms"])} for k, v in AUTH.ROLES.items()},
            "permission_labels": AUTH.PERM_LABELS}


@app.post(R + "/admin/users")
def admin_create_user(body: UserIn, request: Request):
    try:
        AUTH.create_user(body.username, body.name, body.role, body.password, must_change=True)
    except AUTH.AuthError as e:
        return _err(400, str(e), e.code, request.state.rid)
    AUDIT.record("usuario_creado", rid=request.state.rid, user=request.state.user["username"], target=body.username.strip().lower(), role=body.role)
    return {"ok": True}


@app.patch(R + "/admin/users/{username}")
def admin_update_user(username: str, body: UserPatch, request: Request):
    try:
        AUTH.update_user(username, role=body.role, active=body.active, password=body.password,
                         must_change=True if body.password else None)
    except AUTH.AuthError as e:
        return _err(404 if e.code == "not_found" else 400, str(e), e.code, request.state.rid)
    AUDIT.record("usuario_modificado", rid=request.state.rid, user=request.state.user["username"], target=username, role=body.role,
                 active=body.active, password_reset=bool(body.password) or None)
    return {"ok": True}


@app.delete(R + "/admin/users/{username}")
def admin_delete_user(username: str, request: Request):
    try:
        AUTH.delete_user(username)
    except AUTH.AuthError as e:
        return _err(404 if e.code == "not_found" else 400, str(e), e.code, request.state.rid)
    AUDIT.record("usuario_eliminado", rid=request.state.rid, user=request.state.user["username"], target=username)
    return {"ok": True}


@app.get(R + "/admin/audit")
def admin_audit(limit: int = Query(200, ge=1, le=2000), user: str | None = Query(None, max_length=40),
                event: str | None = Query(None, max_length=40)):
    return {"items": AUDIT.entries(limit, user, event)}


@app.get(R + "/admin/audit/verify")
def admin_audit_verify():
    return AUDIT.verify()


@app.get(R + "/admin/status")
def admin_status():
    """Estado operativo: base, integridad de la ejecución, auditoría, disco, copias y uso."""
    from . import ops
    return ops.status()
