"""Servicios de consulta sobre lp_public (solo vistas públicas). Toda entrada del usuario va como parámetro; las
dimensiones y órdenes admitidos son listas cerradas. Ningún importe se agrega: solo recuentos con definición explícita."""
from __future__ import annotations

from datetime import date
from typing import Any

from . import config, policy, refs
from .db import fetch_all, fetch_one

import contextvars

REGION: contextvars.ContextVar[str | None] = contextvars.ContextVar("region", default=None)   # comunidad seleccionada (código)
_PROV: dict[str, str] = {}


def provinces() -> dict[str, str]:
    if not _PROV:
        _PROV.update({r["ine"]: r["name"] for r in fetch_all("SELECT ine, name FROM lp_ref.province")})
    return _PROV


class _Prov(dict):
    def get(self, k, d=None):
        return provinces().get(k, d)

    def __getitem__(self, k):
        return provinces()[k]

    def __contains__(self, k):
        return k in provinces()


PROVINCES = _Prov()


def rw(alias: str = "") -> str:
    """Filtro SQL de la comunidad seleccionada (o 'true'). Se usa con el parámetro %(region)s."""
    return f"{alias}region_code = %(region)s" if REGION.get() else "true"


def rp(params: dict | None = None) -> dict:
    return {**(params or {}), "region": REGION.get()}
SOURCE_LABEL = {"junta_licitaciones": "Junta de Andalucía · Licitaciones", "junta_menores": "Junta de Andalucía · Contratos menores",
                "nc_registro_contratos": "Gobierno de Navarra · Registro de Contratos"}
SORTS = {"fecha_desc": "p.reference_date DESC NULLS LAST, p.id", "fecha_asc": "p.reference_date ASC NULLS LAST, p.id",
         "objeto": "p.title, p.id", "expediente": "p.file_number, p.id",
         "importe_desc": "am_sort DESC NULLS LAST, p.id", "importe_asc": "am_sort ASC NULLS LAST, p.id"}
MIN_MEANINGFUL_AMOUNT = 1.0   # importes < 1 € (p. ej. acuerdos marco a 0,01 €) son simbólicos: no se muestran ni se ordenan
DIMENSIONS = {"contract_type": "contract_type", "procedure": "procedure", "status": "status", "source": "source",
              "province": "province_code", "is_minor": "is_minor", "execution_place_scope": "execution_place_scope"}
YEAR_MIN, YEAR_MAX = 2012, date.today().year   # ventana de las series temporales (no es la regla de validez)

# Regla ÚNICA de fecha verificable = la de la capa pública (lp_public_v2.mv_process_extra.reference_date_plausible,
# migraciones 0007/0009): entre 2000-01-01 y la fecha de consulta + 366 días. Fuera de ese intervalo la fecha se conserva tal
# cual viene de la fuente, se marca como no verificable y no entra en órdenes por fecha, filtros por fecha ni gráficos por año.
DATE_VALID_FROM = date(2000, 1, 1)
DATE_VALID_DAYS_AHEAD = 366
PLAUSIBLE_SQL = "{c} BETWEEN DATE '2000-01-01' AND current_date + 366"
DATE_RULE_TEXT = ("Fecha verificable: entre el 01/01/2000 y la fecha de consulta más 366 días. Las fechas fuera de ese intervalo son "
                  "errores de la fuente: se muestran con su valor original marcadas como no verificables y se excluyen de órdenes, "
                  "filtros y gráficos por fecha.")


def plausible(c: str = "p.reference_date") -> str:
    return PLAUSIBLE_SQL.format(c=c)


def is_plausible(d) -> bool:
    from datetime import timedelta
    if d is None:
        return False
    d = d.date() if hasattr(d, "date") and callable(d.date) else d
    return DATE_VALID_FROM <= d <= date.today() + timedelta(days=DATE_VALID_DAYS_AHEAD)


def source_label(src, default=None):
    if src in SOURCE_LABEL:
        return SOURCE_LABEL[src]
    lab = (policy.load()["sources"].get(src) or {}).get("label")
    return lab or (default if default is not None else src)


def _src_meta(src: str) -> dict:
    s = policy.load()["sources"].get(src, {})
    return {"source_label": source_label(src, src), "license": policy.license_text(src), "attribution": s.get("attribution")}


# ------------------------------------------------------------------ indicadores
def overview() -> dict:
    c = fetch_one(f"""SELECT sum(n_processes) n_processes, sum(n_results) n_results, sum(n_awarded_results) n_awarded,
                            sum(n_processes_formalized) n_formalized, sum(n_processes) FILTER (WHERE is_minor) n_minor,
                            min(year) FILTER (WHERE year >= %(a)s) y0, max(year) FILTER (WHERE year <= %(b)s) y1
                     FROM mv_cube WHERE {rw()}""", rp({"a": YEAR_MIN, "b": YEAR_MAX}))
    reg = REGION.get()
    n_bodies = fetch_one(f"SELECT count(*) n FROM mv_body WHERE {rw()}", rp())["n"]
    n_sup = fetch_one("SELECT count(*) n, count(tax_id) with_tax FROM mv_supplier WHERE %(region)s::text IS NULL OR %(region)s = ANY(regions)", rp())
    nat = fetch_one("""SELECT count(*) n FROM mv_result_supplier s JOIN mv_process p ON p.id = s.process_id
                       WHERE s.is_natural_person AND (%(region)s::text IS NULL OR p.region_code = %(region)s)""", rp())["n"]
    ver = fetch_one("""SELECT sum(v.record_versions) v, max(v.acquired_at) acq FROM mv_provenance v JOIN mv_process p ON p.id = v.process_id
                       WHERE %(region)s::text IS NULL OR p.region_code = %(region)s""", rp())
    pol = policy.load()
    srcs = [r["source"] for r in fetch_all(f"SELECT DISTINCT source FROM mv_cube WHERE {rw()}", rp())]
    src = ", ".join(source_label(x, x) for x in sorted(srcs)) or "—"
    period = f"{c['y0']}–{c['y1']}"
    upd = ver["acq"].date().isoformat() if ver["acq"] else None
    base = {"source": src, "period": period, "updated_at": upd}

    def ind(key, value, label, definition, denominator, limitations):
        return {"key": key, "value": int(value or 0), "label": label, "definition": definition, "denominator": denominator,
                "limitations": limitations, **base}
    return {"policy_version": pol["version"], "indicators": [
        ind("processes", c["n_processes"], "Procesos de contratación",
            "Expedientes (procesos) distintos publicados por las fuentes autorizadas. Un proceso puede tener varios lotes y resultados.",
            "Total de procesos de las fuentes autorizadas" + (f" en {reg}" if reg else ""), "No incluye PLACSP (redistribución no autorizada todavía)."),
        ind("results", c["n_results"], "Resultados de licitación",
            "Resultados registrados (adjudicación, formalización, desierto, desistimiento, renuncia…). No equivale a contratos ni a pagos.",
            "Total de resultados de los procesos publicados", "Incluye resultados sin adjudicatario."),
        ind("awarded_results", c["n_awarded"], "Resultados con adjudicación",
            "Resultados de tipo adjudicado o formalizado.", "Resultados de licitación", "Un proceso con lotes puede tener varios."),
        ind("formalized_processes", c["n_formalized"], "Procesos con contrato formalizado",
            "Procesos con al menos un resultado con fecha de formalización o número de contrato.", "Procesos de contratación",
            "La ausencia de formalización puede deberse a que la fuente no la informa."),
        ind("minor_contracts", c["n_minor"], "Contratos menores",
            "Procesos que su fuente identifica como contratos menores (conjunto de menores o procedimiento 'menor').", "Procesos de contratación",
            "Solo los menores de las fuentes autonómicas y municipales autorizadas. Los de otras administraciones que publican en PLACSP "
            "no se incluyen (publicación no autorizada). En Murcia los menores son pagos contabilizados, no contratos."),
        ind("contracting_bodies", n_bodies, "Órganos de contratación",
            "Órganos distintos según su identificación en la fuente (nombre dentro de cada fuente). No se fusionan por parecido.",
            "—", "Sin código DIR3 publicable todavía (licencia DIR3 pendiente)."),
        ind("suppliers", n_sup["n"], "Adjudicatarios identificados (personas jurídicas)",
            "Claves de proveedor distintas (por NIF válido o, si no, por nombre en la fuente). No se fusionan variantes.",
            "—", f"{n_sup['with_tax']} con NIF publicado. Las personas físicas no se publican ({nat} resultados con adjudicatario persona física)."),
        ind("record_versions", ver["v"], "Versiones de registros",
            "Apariciones de los registros en los ficheros de origen (las fuentes republican versiones).", "—",
            "Indicador técnico de trazabilidad, no de actividad."),
    ], "money_note": "LO PÚBLICO no muestra totales de importes: los importes de acuerdos marco y lotes pueden repetirse y aún no están validados como gasto."}


def timeseries(split: str | None, year_from: int, year_to: int) -> dict:
    col = DIMENSIONS.get(split or "", None)
    rows = fetch_all(f"""SELECT year, {col + ' AS key,' if col else ''} sum(n_processes) n_processes, sum(n_results) n_results,
                                sum(n_processes_formalized) n_formalized
                         FROM mv_cube WHERE year BETWEEN %(a)s AND %(b)s AND {rw()} GROUP BY 1{', 2' if col else ''} ORDER BY 1""",
                     rp({"a": max(year_from, YEAR_MIN), "b": min(year_to, YEAR_MAX)}))
    for r in rows:
        if col == "province_code":
            r["key"] = PROVINCES.get(r["key"], "Sin provincia")
    return {"definition": "Procesos por año de referencia (primera adjudicación; si no consta, formalización; si no, primer anuncio).",
            "split": split, "rows": [{k: (v if k == "key" else int(v)) for k, v in r.items()} for r in rows]}


def distribution(dim: str, year_from: int, year_to: int, contract_type: str | None = None) -> dict:
    col = DIMENSIONS[dim]
    rows = fetch_all(f"""SELECT {col} AS key, sum(n_processes) n FROM mv_cube
                         WHERE year BETWEEN %(a)s AND %(b)s AND (%(ct)s::text IS NULL OR contract_type = %(ct)s) AND {rw()}
                         GROUP BY 1 ORDER BY 2 DESC""", rp({"a": year_from, "b": year_to, "ct": contract_type}))
    total = sum(int(r["n"]) for r in rows)
    out = []
    for r in rows:
        k = r["key"]
        if dim == "province":
            k = PROVINCES.get(k, "Sin provincia identificada")
        elif dim == "source":
            k = source_label(k, k)
        out.append({"key": str(k), "n": int(r["n"]), "share": round(int(r["n"]) / total, 4) if total else None})
    return {"dimension": dim, "denominator": total, "denominator_label": "procesos en el periodo", "period": f"{year_from}–{year_to}",
            "rows": out}


def cpv_divisions(limit: int = 15) -> dict:
    rows = fetch_all(f"""SELECT x.cpv_division AS key, count(*) n FROM mv_process_extra x JOIN mv_process p ON p.id = x.process_id
                        WHERE x.cpv_division IS NOT NULL AND {rw('p.')} GROUP BY 1 ORDER BY 2 DESC LIMIT %(l)s""", rp({"l": limit}))
    den = fetch_one(f"SELECT count(*) n FROM mv_process_extra x JOIN mv_process p ON p.id = x.process_id WHERE x.cpv_division IS NOT NULL AND {rw('p.')}", rp())["n"]
    return {"denominator": den, "denominator_label": "procesos con código CPV informado (no todas las fuentes lo publican; los contratos menores casi nunca lo informan)",
            "rows": [{"key": r["key"], "n": r["n"]} for r in rows]}


def top_bodies(limit: int = 10) -> list[dict]:
    rows = fetch_all(f"SELECT id, name, n_processes, first_year, last_year FROM mv_body WHERE {rw()} ORDER BY n_processes DESC, id LIMIT %(l)s", rp({"l": limit}))
    return [policy.project("contracting_body", r) for r in rows]


# ------------------------------------------------------------------ buscador
def _filters(f: dict[str, Any]) -> tuple[str, dict]:
    w, p = ["true"], {}
    if f.get("q"):
        w.append("to_tsvector('spanish', coalesce(p.title,'') || ' ' || coalesce(p.file_number,'')) @@ websearch_to_tsquery('spanish', %(q)s)")
        p["q"] = f["q"]
    if f.get("fuzzy_q"):
        w.append("lower(p.title) %% lower(%(fq)s)"); p["fq"] = f["fuzzy_q"]
    if f.get("file_number"):
        w.append("upper(p.file_number) LIKE upper(%(fn)s) || '%%'"); p["fn"] = f["file_number"]
    if f.get("body_id"):
        w.append("p.contracting_body_id = %(bid)s"); p["bid"] = f["body_id"]
    if f.get("body"):
        w.append("p.contracting_body_id IN (SELECT id FROM mv_body WHERE lower(name) LIKE '%%' || lower(%(bn)s) || '%%')"); p["bn"] = f["body"]
    if f.get("supplier_id"):   # referencia opaca (o clave interna heredada): la clave no se devuelve nunca
        sid = refs.resolve(f["supplier_id"]) or (f["supplier_id"] if f["supplier_id"].startswith("sup:") else None)
        if sid:
            w.append("EXISTS (SELECT 1 FROM mv_result_supplier s WHERE s.process_id = p.id AND s.supplier_id = %(sid)s)"); p["sid"] = sid
        else:
            w.append("false")   # referencia desconocida: ningún resultado
    if f.get("supplier"):
        w.append("""EXISTS (SELECT 1 FROM mv_result_supplier s WHERE s.process_id = p.id AND s.supplier_id IN (
                     SELECT supplier_id FROM mv_supplier_name WHERE lower(name) LIKE '%%' || lower(%(sn)s) || '%%'
                     UNION SELECT id FROM mv_supplier WHERE tax_id = upper(%(sn)s)))""")
        p["sn"] = f["supplier"]
    if f.get("year") or f.get("date_from") or f.get("date_to"):
        w.append(plausible())   # los filtros por fecha solo consideran fechas verificables
    if f.get("year"):
        w.append("p.reference_date >= make_date(%(y)s, 1, 1) AND p.reference_date < make_date(%(y)s + 1, 1, 1)"); p["y"] = f["year"]
    if f.get("date_from"):
        w.append("p.reference_date >= %(df)s"); p["df"] = f["date_from"]
    if f.get("date_to"):
        w.append("p.reference_date <= %(dt)s"); p["dt"] = f["date_to"]
    if f.get("source") and f["source"] not in policy.authorized_sources():
        raise ValueError("fuente no autorizada")
    for key, col in (("province", "province_code"), ("contract_type", "contract_type"), ("procedure", "procedure"),
                     ("status", "status"), ("source", "source")):
        if f.get(key):
            w.append(f"p.{col} = %({key})s"); p[key] = f[key]
    if f.get("irc_min") is not None or f.get("irc_max") is not None or f.get("irc_calculable") is not None:
        cond = ["r.process_id = p.id"]
        if f.get("irc_calculable") is False:
            cond.append("NOT r.calculable")
        else:
            cond.append("r.calculable")
            if f.get("irc_min") is not None:
                cond.append("r.irc >= %(irc_min)s"); p["irc_min"] = f["irc_min"]
            if f.get("irc_max") is not None:
                cond.append("r.irc <= %(irc_max)s"); p["irc_max"] = f["irc_max"]
        w.append("EXISTS (SELECT 1 FROM mv_risk_score r WHERE " + " AND ".join(cond) + ")")
    if f.get("is_minor") is not None:
        w.append("p.is_minor = %(im)s"); p["im"] = f["is_minor"]
    if REGION.get():
        w.append("p.region_code = %(region)s"); p["region"] = REGION.get()
    return " AND ".join(w), p


_LIST_SQL = """SELECT p.id, p.source, p.region_code, p.file_number, p.title, p.contracting_body_id, p.contracting_body_name, p.contract_type, p.procedure,
       p.status, p.is_minor, p.reference_date, p.reference_date_basis, p.province_code, p.n_results, p.n_awarded, p.has_formalization,
       (SELECT array_agg(CASE WHEN s.is_natural_person THEN 'Persona física (no se publica)' ELSE s.name END ORDER BY s.result_id, s.position)
          FROM (SELECT * FROM mv_result_supplier s WHERE s.process_id = p.id ORDER BY s.result_id, s.position LIMIT 3) s) AS suppliers_preview,
       (SELECT jsonb_agg(jsonb_build_object('id', s.supplier_id, 'name', CASE WHEN s.is_natural_person THEN NULL ELSE s.name END,
                                            'is_natural_person', s.is_natural_person) ORDER BY s.result_id, s.position)
          FROM (SELECT * FROM mv_result_supplier s WHERE s.process_id = p.id ORDER BY s.result_id, s.position LIMIT 3) s) AS suppliers_links,
       (SELECT a.award_amount_single FROM mv_process_amount a WHERE a.process_id = p.id AND a.award_amount_single >= 1) AS award_amount_single,
       rs.irc, rs.calculable AS irc_calculable,
       CASE WHEN rs.calculable THEN CASE WHEN rs.families_evaluable < 3 OR rs.data_quality < 0.5 THEN 'baja' ELSE 'media' END END AS irc_reliability
FROM (SELECT p.*{am_col} FROM mv_process p{am_join} WHERE {where} ORDER BY {order} LIMIT %(lim)s OFFSET %(off)s) p
LEFT JOIN LATERAL (SELECT * FROM mv_risk_score r WHERE r.process_id = p.id) rs ON true
ORDER BY {order}"""


def _list_sql(where: str, sort: str, valid_first: bool = False) -> str:
    order = SORTS.get(sort, SORTS["fecha_desc"])
    if valid_first:   # fechas verificables primero (para conjuntos pequeños: una sola consulta y una ordenación en memoria)
        order = f"(NOT coalesce({plausible()}, false)), " + order
    if sort.startswith("importe"):   # solo entonces se une la tabla de importes (si no, el plan empeora)
        am_col = ", CASE WHEN am.award_amount_single >= 1 THEN am.award_amount_single END AS am_sort"
        am_join = " LEFT JOIN mv_process_amount am ON am.process_id = p.id"
    else:
        am_col, am_join = "", ""
    return _LIST_SQL.format(where=where, order=order, am_col=am_col, am_join=am_join)


SMALL_RESULT_SET = 20_000   # por debajo, una consulta con clave de orden; por encima, dos fases sobre el índice por fecha


def _page(where: str, params: dict, sort: str, page: int, page_size: int, total: int) -> list[dict]:
    """Una página de resultados. En los órdenes por fecha, primero los procesos con fecha verificable (usa el índice por fecha) y
    después los de fecha no verificable o ausente; así una fecha imposible (p. ej. año 5384 o 19) no encabeza el listado.
    La segunda consulta solo se hace si la página no se llena y quedan procesos sin fecha verificable (total > verificables)."""
    off = (page - 1) * page_size
    if not sort.startswith("fecha"):
        return fetch_all(_list_sql(where, sort), {**params, "lim": page_size, "off": off})
    if total <= SMALL_RESULT_SET:
        return fetch_all(_list_sql(where, sort, valid_first=True), {**params, "lim": page_size, "off": off})
    vw = f"({where}) AND {plausible()}"
    rows = fetch_all(_list_sql(vw, sort), {**params, "lim": page_size, "off": off})
    if len(rows) < page_size:
        n_valid = off + len(rows) if (rows or off == 0) else fetch_one(f"SELECT count(*) n FROM mv_process p WHERE {vw}", params)["n"]
        if total > n_valid:
            iw = f"({where}) AND NOT coalesce({plausible()}, false)"
            rows += fetch_all(_list_sql(iw, sort), {**params, "lim": page_size - len(rows), "off": max(0, off - n_valid)})
    return rows


def _count(where: str, params: dict) -> int:
    return fetch_one(f"SELECT count(*) n FROM mv_process p WHERE {where}", params)["n"]   # recuento exacto (límite de tiempo en el rol)


def search(f: dict[str, Any], sort: str, page: int, page_size: int) -> dict:
    where, params = _filters(f)
    total = _count(where, params)
    rows = _page(where, params, sort, page, page_size, total) if total else []
    match_mode = "texto"
    if not rows and f.get("q") and len(f["q"]) >= 4 and page == 1:   # tolerancia a errores: similitud de trigramas
        f2 = {**f, "q": None, "fuzzy_q": f["q"]}
        where, params = _filters(f2)
        total = _count(where, params)
        rows = _page(where, params, sort, 1, page_size, total) if total else []
        match_mode = "aproximada"
    items = []
    for r in rows:
        r["province_name"] = PROVINCES.get(r["province_code"])
        if r.get("suppliers_links"):
            r["suppliers_links"] = [{**x, "id": refs.to_ref(x.get("id"))} for x in r["suppliers_links"]]
        items.append(policy.project("process", {**r, **_src_meta(r["source"])}))
    return {"total": total, "total_is_capped": False, "page": page, "page_size": page_size, "match_mode": match_mode,
            "items": items, "date_rule": DATE_RULE_TEXT,
            "coverage_note": f"Solo fuentes autorizadas para publicación (política {policy.load()['version']}). Los datos de PLACSP no se publican: "
                             "su reutilización está pendiente de autorización."}


# ------------------------------------------------------------------ ficha
def process_detail(pid: str) -> dict | None:
    p = fetch_one("""SELECT p.*, x.cpv_main FROM mv_process p LEFT JOIN mv_process_extra x ON x.process_id = p.id WHERE p.id = %(id)s""", {"id": pid})
    if not p:
        return None
    p["province_name"] = PROVINCES.get(p["province_code"])
    res = fetch_all("SELECT * FROM mv_result WHERE process_id = %(id)s ORDER BY lot_id NULLS FIRST, id", {"id": pid})
    sup = fetch_all("SELECT * FROM mv_result_supplier WHERE process_id = %(id)s ORDER BY result_id, position", {"id": pid})
    by_r: dict[str, list] = {}
    for s in sup:
        if not s["is_natural_person"]:
            s = {**s, "supplier_id": refs.to_ref(s["supplier_id"])}
        by_r.setdefault(s["result_id"], []).append(policy.project("supplier_in_result", s if not s["is_natural_person"] else
                                                                   {"is_natural_person": True, "name": None, "supplier_id": None, "tax_id": None}))
    results = []
    for r in res:
        r["suppliers"] = by_r.get(r["id"], [])
        if not r["amount_publishable"]:
            r["awarded_tax_exclusive"] = r["awarded_payable"] = None
        results.append(policy.project("result", r))
    ev = fetch_all("SELECT event_type, event_date FROM mv_event WHERE process_id = %(id)s ORDER BY event_date NULLS LAST, event_type", {"id": pid})
    prov = fetch_one("SELECT * FROM mv_provenance WHERE process_id = %(id)s", {"id": pid}) or {}
    if prov.get("acquired_at"):
        prov["acquired_at"] = prov["acquired_at"].isoformat()
    prov["original_record_url"] = p.get("original_url")
    prov["source_label"] = source_label(prov.get("source"), prov.get("source"))
    return {"process": policy.project("process", {**p, **_src_meta(p["source"])}),
            "results": results, "timeline": _timeline(ev, p), "provenance": policy.project("provenance", prov),
            "notes": _notes(p, res)}


EVENT_LABEL = {"notice:DOC_PIN": "Anuncio previo", "notice:DOC_CN": "Anuncio de licitación", "notice:DOC_CAN_ADJ": "Anuncio de adjudicación",
               "notice:DOC_FORM": "Anuncio de formalización", "notice:DESISTIMIENTO": "Anuncio de desistimiento",
               "notice:RENUNCIA": "Anuncio de renuncia", "award": "Adjudicación", "formalization": "Formalización",
               "modification": "Modificación"}


def _timeline(ev: list[dict], p: dict) -> dict:
    # orden: fechas verificables (cronológico), después fechas no verificables y por último eventos sin fecha
    ev = sorted(ev, key=lambda e: (0 if is_plausible(e["event_date"]) else (2 if e["event_date"] is None else 1),
                                   e["event_date"] or date.max, e["event_type"]))
    items = [{"type": e["event_type"], "label": EVENT_LABEL.get(e["event_type"], "Otro evento"), "date": e["event_date"],
              "date_verifiable": is_plausible(e["event_date"])} for e in ev]
    have = {e["event_type"] for e in ev}
    unknown = []
    if p["source"] == "junta_menores":
        unknown += ["Publicación y licitación: los contratos menores no tienen fase de licitación publicada en esta fuente."]
    if "modification" not in have:
        unknown += ["Modificaciones y prórrogas: la fuente no informa de ellas para este registro (no significa que no existan)."]
    if any(e["date"] is not None and not e["date_verifiable"] for e in items):
        unknown += ["Alguna fecha de la fuente no es verificable (anterior a 2000 o posterior a la fecha de consulta): se muestra tal cual y se coloca al final."]
    return {"events": items, "not_available": unknown, "date_rule": DATE_RULE_TEXT}


def _notes(p: dict, res: list[dict]) -> list[str]:
    n = []
    if any(r["amount_scope"] == "total_repetido" for r in res):
        n.append("El mismo importe se repite en varios resultados (probable importe total de un acuerdo marco o de todos los lotes): no se muestra por resultado.")
    if any(r["is_exact_duplicate"] for r in res):
        n.append("La fuente repite algún resultado de forma idéntica; se marca como duplicado.")
    if p["execution_place_scope"] != "provincia":
        n.append(f"Lugar de ejecución: {p['execution_place_scope']}.")
    return n


# ------------------------------------------------------------------ organismos y empresas
def list_bodies(q: str | None, page: int, page_size: int) -> dict:
    w, prm = ("lower(name) LIKE '%%' || lower(%(q)s) || '%%'", {"q": q}) if q else ("true", {})
    w, prm = f"({w}) AND {rw()}", rp(prm)
    rows = fetch_all(f"SELECT * FROM mv_body WHERE {w} ORDER BY n_processes DESC, id LIMIT %(l)s OFFSET %(o)s",
                     {**prm, "l": page_size, "o": (page - 1) * page_size})
    total = fetch_one(f"SELECT count(*) n FROM mv_body WHERE {w}", prm)["n"]
    return {"total": total, "page": page, "page_size": page_size,
            "items": [policy.project("contracting_body", {**r, "source": None, "sources": None})
                      | {"sources": r["sources"], "source_labels": [source_label(x, x) for x in (r["sources"] or [])]} for r in rows],
            "model_note": "Nivel órgano de contratación. El nivel entidad (DIR3) no se publica hasta verificar su licencia; no se fusionan órganos por parecido de nombre."}


def body_detail(bid: str) -> dict | None:
    b = fetch_one("SELECT * FROM mv_body WHERE id = %(id)s", {"id": bid})
    if not b:
        return None
    years = fetch_all("""SELECT extract(year FROM reference_date)::int y, count(*) n FROM mv_process WHERE contracting_body_id = %(id)s
                         AND reference_date >= make_date(%(a)s,1,1) AND reference_date <= current_date + 366 GROUP BY 1 ORDER BY 1""", {"id": bid, "a": YEAR_MIN})
    types = fetch_all("SELECT contract_type key, count(*) n FROM mv_process WHERE contracting_body_id = %(id)s GROUP BY 1 ORDER BY 2 DESC", {"id": bid})
    sups = fetch_all("""SELECT s.supplier_id id, max(s.name) name, max(s.tax_id) tax_id, count(DISTINCT s.process_id) n_processes
                        FROM mv_result_supplier s JOIN mv_process p ON p.id = s.process_id
                        WHERE p.contracting_body_id = %(id)s AND s.supplier_id IS NOT NULL GROUP BY 1 ORDER BY 4 DESC, 1 LIMIT 15""", {"id": bid})
    nat = fetch_one("""SELECT count(DISTINCT s.process_id) n FROM mv_result_supplier s JOIN mv_process p ON p.id = s.process_id
                       WHERE p.contracting_body_id = %(id)s AND s.is_natural_person""", {"id": bid})["n"]
    return {"body": policy.project("contracting_body", {**b, "source": None})
                    | {"sources": b["sources"], "source_labels": [source_label(x, x) for x in (b["sources"] or [])]},
            "by_year": years, "by_contract_type": types,
            "suppliers_by_processes": [{"id": refs.to_ref(s["id"]), "name": policy.mask_text(s["name"] or ""), "tax_id": s["tax_id"], "n_processes": s["n_processes"]} for s in sups],
            "natural_person_processes": nat,
            "ranking_note": "Orden por número de procesos con resultado adjudicado al proveedor, no por importe."}


def list_suppliers(q: str | None, page: int, page_size: int) -> dict:
    if q:
        where = """s.id IN (SELECT supplier_id FROM mv_supplier_name WHERE lower(name) LIKE '%%' || lower(%(q)s) || '%%') OR s.tax_id = upper(%(q)s)"""
        prm = {"q": q}
    else:
        where, prm = "true", {}
    where, prm = f"({where}) AND (%(region)s::text IS NULL OR %(region)s = ANY(s.regions))", rp(prm)
    rows = fetch_all(f"""SELECT s.*, (SELECT array_agg(name ORDER BY n DESC, name) FROM mv_supplier_name n WHERE n.supplier_id = s.id) names
                         FROM mv_supplier s WHERE {where} ORDER BY s.n_processes DESC, s.id LIMIT %(l)s OFFSET %(o)s""",
                     {**prm, "l": page_size, "o": (page - 1) * page_size})
    total = fetch_one(f"SELECT count(*) n FROM mv_supplier s WHERE {where}", prm)["n"]
    items = [policy.project("supplier", {**r, "id": refs.to_ref(r["id"]), "name": (r["names"] or [None])[0]}) for r in rows]
    return {"total": total, "page": page, "page_size": page_size, "items": items,
            "identity_note": "Cada ficha corresponde a un proveedor identificado por NIF válido o por su nombre en la fuente; el identificador de la URL es opaco. Las denominaciones se muestran tal como se publicaron; no se fusionan empresas por parecido."}


def supplier_detail(ref: str) -> dict | None:
    sid = refs.resolve(ref) or (ref if ref.startswith("sup:") else None)   # se acepta la clave heredada solo como entrada
    if not sid:
        return None
    s = fetch_one("SELECT * FROM mv_supplier WHERE id = %(id)s", {"id": sid})
    if not s:
        return None
    names = fetch_all("SELECT name, n FROM mv_supplier_name WHERE supplier_id = %(id)s ORDER BY n DESC, name", {"id": sid})
    years = fetch_all("""SELECT extract(year FROM p.reference_date)::int y, count(DISTINCT p.id) n FROM mv_result_supplier rs
                         JOIN mv_process p ON p.id = rs.process_id WHERE rs.supplier_id = %(id)s AND p.reference_date >= make_date(%(a)s,1,1)
                           AND p.reference_date <= current_date + 366
                         GROUP BY 1 ORDER BY 1""", {"id": sid, "a": YEAR_MIN})
    bodies = fetch_all("""SELECT p.contracting_body_id id, max(p.contracting_body_name) name, count(DISTINCT p.id) n_processes
                          FROM mv_result_supplier rs JOIN mv_process p ON p.id = rs.process_id WHERE rs.supplier_id = %(id)s
                          GROUP BY 1 ORDER BY 3 DESC, 1 LIMIT 15""", {"id": sid})
    procs = fetch_all("""SELECT p.procedure key, count(DISTINCT p.id) n FROM mv_result_supplier rs JOIN mv_process p ON p.id = rs.process_id
                         WHERE rs.supplier_id = %(id)s GROUP BY 1 ORDER BY 2 DESC""", {"id": sid})
    return {"supplier": policy.project("supplier", {**s, "id": refs.to_ref(s["id"]), "name": names[0]["name"] if names else None,
                                                    "names": [n["name"] for n in names]}),
            "names_detail": [{"name": policy.mask_text(n["name"]), "n_results": n["n"]} for n in names],
            "by_year": years, "bodies": [{**b, "name": policy.mask_text(b["name"] or "")} for b in bodies], "by_procedure": procs}


# ------------------------------------------------------------------ territorio
def territory(year_from: int, year_to: int, contract_type: str | None) -> dict:
    rows = fetch_all(f"""SELECT province_code, sum(n_processes) n, sum(n_bodies) nb_upper FROM mv_cube
                        WHERE year BETWEEN %(a)s AND %(b)s AND (%(ct)s::text IS NULL OR contract_type = %(ct)s) AND {rw()} GROUP BY 1""",
                     rp({"a": year_from, "b": year_to, "ct": contract_type}))
    total = sum(int(r["n"]) for r in rows)
    prov = [{"code": r["province_code"], "name": PROVINCES[r["province_code"]], "n_processes": int(r["n"])}
            for r in rows if r["province_code"] in PROVINCES]
    other = total - sum(p["n_processes"] for p in prov)
    return {"period": f"{year_from}–{year_to}", "contract_type": contract_type, "denominator": total,
            "provinces": sorted(prov, key=lambda x: x["code"]), "without_province": other,
            "definition": "Procesos por provincia del LUGAR DE EJECUCIÓN declarado por la fuente (no por sede del organismo).",
            "limitations": "Una parte de los procesos no declara lugar de ejecución o lo declara solo a nivel de comunidad; en las comunidades "
                           "uniprovinciales la provincia no se deduce. Sin datos municipales fiables todavía."}


# ------------------------------------------------------------------ IRC: distribución (solo si la funcionalidad está disponible)
def risk_distribution() -> dict:
    rows = fetch_all(f"""SELECT least(floor(r.irc / 10)::int, 9) AS b, count(*) n,
                               count(*) FILTER (WHERE r.families_evaluable < 3 OR r.data_quality < 0.5) n_low
                        FROM mv_risk_score r JOIN mv_process p ON p.id = r.process_id WHERE r.calculable AND {rw('p.')} GROUP BY 1 ORDER BY 1""", rp())
    tot = fetch_one(f"SELECT count(*) n, count(*) FILTER (WHERE r.calculable) c FROM mv_risk_score r JOIN mv_process p ON p.id = r.process_id WHERE {rw('p.')}", rp())
    by_src = fetch_all(f"""SELECT p.source, count(*) n, count(*) FILTER (WHERE r.calculable) c,
                                 percentile_cont(0.5) WITHIN GROUP (ORDER BY r.irc) FILTER (WHERE r.calculable) p50,
                                 percentile_cont(0.9) WITHIN GROUP (ORDER BY r.irc) FILTER (WHERE r.calculable) p90
                          FROM mv_risk_score r JOIN mv_process p ON p.id = r.process_id WHERE {rw('p.')} GROUP BY 1 ORDER BY 1""", rp())
    by_b = {r["b"]: r for r in rows}
    bins = [{"from": 10 * b, "to": 10 * b + 10, "n": int(by_b[b]["n"]) if b in by_b else 0,
             "n_low_reliability": int(by_b[b]["n_low"]) if b in by_b else 0} for b in range(10)]
    return {"processes": tot["n"], "calculable": tot["c"], "not_calculable": tot["n"] - tot["c"],
            "denominator_label": "procesos publicados con índice calculable", "bins": bins,
            "by_source": [{"source": source_label(r["source"], r["source"]), "processes": r["n"], "calculable": r["c"],
                           "p50": None if r["p50"] is None else round(float(r["p50"]), 1),
                           "p90": None if r["p90"] is None else round(float(r["p90"]), 1)} for r in by_src],
            "note": "Distribución de la intensidad de señales estadísticas. No mide irregularidades ni su probabilidad. El último tramo incluye el valor 100."}



# ------------------------------------------------------------------ territorios (comunidades)
def regions() -> list[dict]:
    import json as _json
    disc = {}
    ddir = config.ROOT / "docs" / "ccaa" / "discovery"
    for f in ddir.glob("*.json"):
        try:
            d = _json.loads(f.read_text()); disc[d["code"]] = d
        except Exception:  # noqa: BLE001
            pass
    out = []
    pol = policy.load()["sources"]
    for r in fetch_all("SELECT * FROM mv_region_summary2 ORDER BY name"):
        d = disc.get(r["code"], {})
        srcs, internal = r["published_sources"] or [], r["internal_regional_sources"] or []
        if r["published_processes"]:
            status = "publicado"
        elif internal:
            status = "incorporada_no_publicada"
        elif d.get("recommended_source") and not str(d.get("recommended_source")).lower().startswith(("ninguna", "no ")):
            status = "fuente_identificada"
        else:
            status = "sin_fuente_publicable"
        out.append({"code": r["code"], "name": r["name"], "status": status, "published_processes": int(r["published_processes"] or 0),
                    "published_sources": [{"id": x, "label": source_label(x)} for x in srcs],
                    "internal_regional_processes": int(r["internal_regional_processes"] or 0),
                    "internal_regional_sources": [{"id": x, "label": source_label(x), "reason": (pol.get(x) or {}).get("reason")} for x in internal],
                    "internal_placsp_entries": int(r["internal_placsp_entries"] or 0),
                    "regional_source": d.get("recommended_source") if isinstance(d.get("recommended_source"), str) else None,
                    "blockers": d.get("blockers", [])[:4]})
    return out


# ------------------------------------------------------------------ atribución de exportaciones
def export_attribution(items: list[dict]) -> list[dict]:
    """Atribución por fuente PRESENTE en las filas exportadas. Lanza PermissionError (403) si una fuente no está autorizada o la
    política no le da texto de atribución: no se inventa una atribución ni se presenta una licencia no estándar como licencia."""
    pol = policy.load()["sources"]
    counts: dict[str, int] = {}
    for it in items:
        counts[it["source"]] = counts.get(it["source"], 0) + 1
    if not counts:
        return []
    acq = {r["source"]: r for r in fetch_all(
        """SELECT v.source, min(v.acquired_at)::date d0, max(v.acquired_at)::date d1 FROM mv_provenance v
           WHERE v.process_id = ANY(%(ids)s) GROUP BY 1""", {"ids": [it["id"] for it in items]})}
    out = []
    for src in sorted(counts):
        meta = pol.get(src) or {}
        if meta.get("status") != "AUTORIZADO" or not (meta.get("attribution") or "").strip():
            raise PermissionError(f"fuente sin atribución publicable: {src}")
        a = acq.get(src) or {}
        out.append({"source": src, "label": source_label(src, src), "rows": counts[src], "attribution": meta["attribution"].strip(),
                    "license": policy.license_text(src), "landing": meta.get("landing"),
                    "acquired_from": a.get("d0") or "fecha no disponible", "acquired_to": a.get("d1") or "fecha no disponible"})
    return out
