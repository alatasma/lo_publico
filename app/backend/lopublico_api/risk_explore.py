"""Exploración del IRC (fase 6, entrega 2): tabla de expedientes ordenable por IRC, filtros y resumen estadístico del conjunto filtrado.

Lee mv_risk_summary (derivada de la puntuación y las señales ya calculadas; migración 0010) y mv_process. Solo lectura: no recalcula
ni modifica el IRC. Los campos de cada fila pasan por la proyección de la política de publicación ('process' y 'risk_score').
Sin datos de proveedores: ni nombres, ni NIF, ni claves internas."""
from __future__ import annotations

from typing import Any

from . import policy
from .db import fetch_all, fetch_one
from .services import REGION, source_label

COVERAGE_OK = "(s.calculable AND s.families_evaluable >= 3 AND s.data_quality >= 0.5)"
SORTS = {
    # predeterminado: primero los expedientes con cobertura suficiente; dentro de cada grupo, por IRC. No altera la puntuación.
    "irc_cobertura": f"{COVERAGE_OK} DESC, s.irc DESC NULLS LAST, s.families_evaluable DESC, s.process_id",
    "irc_desc": "s.irc DESC NULLS LAST, s.process_id",
    "irc_asc": "s.irc ASC NULLS LAST, s.process_id",
    "senales_desc": "s.n_activated DESC, s.irc DESC NULLS LAST, s.process_id",
    "fecha_desc": "s.reference_date DESC NULLS LAST, s.process_id",
}
EVALUABILITY = ("calculable", "no_calculable")


def build_where(f: dict[str, Any], indicator_ids: set[str]) -> tuple[str, dict]:
    w, p = ["true"], {}
    inds = [i for i in (f.get("indicators") or []) if i]
    bad = [i for i in inds + ([f["not_evaluable"]] if f.get("not_evaluable") else []) if i not in indicator_ids]
    if bad:
        raise ValueError(f"indicador desconocido: {', '.join(sorted(set(bad)))}")
    if inds:
        w.append("s.activated @> %(inds)s::text[]"); p["inds"] = sorted(set(inds))
    if f.get("not_evaluable"):
        w.append("s.not_evaluable_data @> ARRAY[%(ne)s]::text[]"); p["ne"] = f["not_evaluable"]
    if f.get("min_signals"):
        w.append("s.n_activated >= %(ms)s"); p["ms"] = int(f["min_signals"])
    ev = f.get("evaluability")
    if ev == "calculable":
        w.append("s.calculable")
    elif ev == "no_calculable":
        w.append("NOT s.calculable")
    if f.get("irc_min") is not None:
        w.append("s.calculable AND s.irc >= %(irc_min)s"); p["irc_min"] = f["irc_min"]
    if f.get("irc_max") is not None:
        w.append("s.calculable AND s.irc <= %(irc_max)s"); p["irc_max"] = f["irc_max"]
    if f.get("body_id"):
        w.append("s.contracting_body_id = %(bid)s"); p["bid"] = f["body_id"]
    if f.get("body"):
        w.append("s.contracting_body_id IN (SELECT id FROM mv_body WHERE lower(name) LIKE '%%' || lower(%(bn)s) || '%%')"); p["bn"] = f["body"]
    if f.get("is_minor") is not None:
        w.append("s.is_minor = %(im)s"); p["im"] = f["is_minor"]
    if f.get("year_from"):
        w.append("s.reference_date >= make_date(%(yf)s, 1, 1)"); p["yf"] = int(f["year_from"])
    if f.get("year_to"):
        w.append("s.reference_date < make_date(%(yt)s + 1, 1, 1)"); p["yt"] = int(f["year_to"])
    if f.get("year"):
        w.append("s.reference_date >= make_date(%(y)s, 1, 1) AND s.reference_date < make_date(%(y)s + 1, 1, 1)"); p["y"] = int(f["year"])
    if REGION.get():
        w.append("s.region_code = %(region)s"); p["region"] = REGION.get()
    return " AND ".join(w), p


_ROWS = """SELECT s.process_id, s.calculable, s.irc, s.families_evaluable, s.n_activated, s.n_not_evaluable, s.n_not_activated,
       s.data_quality, s.activated, s.not_evaluable_data, s.not_applicable,
       p.id, p.source, p.file_number, p.title, p.contracting_body_id, p.contracting_body_name, p.is_minor, p.reference_date,
       p.reference_date_basis, p.contract_type
FROM (SELECT * FROM mv_risk_summary s WHERE {where} ORDER BY {order} LIMIT %(lim)s OFFSET %(off)s) s
JOIN mv_process p ON p.id = s.process_id
ORDER BY {order}"""


def _row(r: dict) -> dict:
    proc = policy.project("process", {k: r[k] for k in ("id", "source", "file_number", "title", "contracting_body_id",
                                                        "contracting_body_name", "is_minor", "reference_date", "reference_date_basis",
                                                        "contract_type")})
    low = r["calculable"] and ((r["families_evaluable"] or 0) < 3 or float(r["data_quality"] or 0) < 0.5)
    return {**proc, "source_label": source_label(r["source"], r["source"]),
            "irc": float(r["irc"]) if r["calculable"] and r["irc"] is not None else None, "calculable": r["calculable"],
            "reliability": None if not r["calculable"] else ("baja" if low else "media"),
            "families_evaluable": r["families_evaluable"], "families_total": 6,
            "coverage_ok": bool(r["calculable"] and (r["families_evaluable"] or 0) >= 3 and float(r["data_quality"] or 0) >= 0.5),
            "data_quality": float(r["data_quality"]) if r["data_quality"] is not None else None,
            "n_activated": r["n_activated"], "n_not_activated": r["n_not_activated"], "n_not_evaluable": r["n_not_evaluable"],
            "activated": list(r["activated"] or []), "not_evaluable_data": list(r["not_evaluable_data"] or []),
            "not_applicable": list(r["not_applicable"] or [])}


def search(f: dict[str, Any], indicator_ids: set[str], sort: str, page: int, page_size: int) -> dict:
    where, p = build_where(f, indicator_ids)
    order = SORTS.get(sort, SORTS["irc_cobertura"])
    total = fetch_one(f"SELECT count(*) n FROM mv_risk_summary s WHERE {where}", p)["n"]
    rows = fetch_all(_ROWS.format(where=where, order=order), {**p, "lim": page_size, "off": (page - 1) * page_size}) if total else []
    return {"total": total, "page": page, "page_size": page_size, "sort": sort, "items": [_row(r) for r in rows]}


def stats(f: dict[str, Any], indicator_ids: list[str]) -> dict:
    where, p = build_where(f, set(indicator_ids))
    t = fetch_one(f"""SELECT count(*) n, count(*) FILTER (WHERE s.calculable) c,
                             avg(s.irc) FILTER (WHERE s.calculable) mean,
                             percentile_cont(0.5) WITHIN GROUP (ORDER BY s.irc) FILTER (WHERE s.calculable) p50,
                             percentile_cont(0.9) WITHIN GROUP (ORDER BY s.irc) FILTER (WHERE s.calculable) p90,
                             count(*) FILTER (WHERE s.n_activated = 0) s0, count(*) FILTER (WHERE s.n_activated = 1) s1,
                             count(*) FILTER (WHERE s.n_activated = 2) s2, count(*) FILTER (WHERE s.n_activated >= 3) s3
                      FROM mv_risk_summary s WHERE {where}""", p)
    cov = fetch_all(f"""SELECT s.families_evaluable fe, count(*) n FROM mv_risk_summary s WHERE {where} GROUP BY 1 ORDER BY 1""", p)
    n_cov_ok = fetch_one(f"SELECT count(*) n FROM mv_risk_summary s WHERE {where} AND {COVERAGE_OK}", p)["n"]
    bins = fetch_all(f"""SELECT least(floor(s.irc / 10)::int, 9) b, count(*) n FROM mv_risk_summary s
                         WHERE {where} AND s.calculable GROUP BY 1 ORDER BY 1""", p)
    act = {r["i"]: r["n"] for r in fetch_all(f"""SELECT i, count(*) n FROM mv_risk_summary s, unnest(s.activated) i
                                                  WHERE {where} GROUP BY 1""", p)}
    ned = {r["i"]: r["n"] for r in fetch_all(f"""SELECT i, count(*) n FROM mv_risk_summary s, unnest(s.not_evaluable_data) i
                                                  WHERE {where} GROUP BY 1""", p)}
    nap = {r["i"]: r["n"] for r in fetch_all(f"""SELECT i, count(*) n FROM mv_risk_summary s, unnest(s.not_applicable) i
                                                  WHERE {where} GROUP BY 1""", p)}
    bodies = fetch_all(f"""SELECT s.contracting_body_id id, count(*) n, count(*) FILTER (WHERE s.n_activated >= 1) n_signal,
                                  count(*) FILTER (WHERE s.n_activated >= 2) n_multi
                           FROM mv_risk_summary s WHERE {where} AND s.contracting_body_id IS NOT NULL
                           GROUP BY 1 HAVING count(*) FILTER (WHERE s.n_activated >= 1) > 0
                           ORDER BY n_multi DESC, n_signal DESC, id LIMIT 10""", p)
    names = {r["id"]: r["name"] for r in fetch_all("SELECT id, name FROM mv_body WHERE id = ANY(%(ids)s)",
                                                   {"ids": [b["id"] for b in bodies]})} if bodies else {}
    n = t["n"]
    by_b = {r["b"]: r["n"] for r in bins}
    rnd = lambda v: None if v is None else round(float(v), 1)  # noqa: E731
    return {
        "processes": n, "calculable": t["c"], "not_calculable": n - t["c"],
        "irc_mean": rnd(t["mean"]), "irc_p50": rnd(t["p50"]), "irc_p90": rnd(t["p90"]),
        "coverage_ok": n_cov_ok,
        "by_families_evaluable": [{"families": fe, "n": next((int(r["n"]) for r in cov if r["fe"] == fe), 0)} for fe in range(0, 7)],
        "bins": [{"from": 10 * b, "to": 10 * b + 10, "n": by_b.get(b, 0)} for b in range(10)],
        "by_signal_count": [{"label": lbl, "min": mn, "n": t[k]} for lbl, mn, k in
                            (("Sin señales", 0, "s0"), ("1 señal", 1, "s1"), ("2 señales", 2, "s2"), ("3 o más", 3, "s3"))],
        "indicators": [{"id": i, "activated": act.get(i, 0), "not_evaluable_data": ned.get(i, 0), "not_applicable": nap.get(i, 0),
                        "evaluated": n - ned.get(i, 0) - nap.get(i, 0) - (n if i in ("R005", "R007") else 0)}
                       for i in indicator_ids],
        "top_bodies": [{"id": b["id"], "name": names.get(b["id"]), "processes": b["n"], "with_signal": b["n_signal"],
                        "with_multiple": b["n_multi"]} for b in bodies],
        "note": ("Recuentos de señales estadísticas sobre los expedientes que cumplen los filtros. Un órgano con más expedientes "
                 "señalados puede ser simplemente un órgano con más contratos: no indica irregularidad."),
    }


# ------------------------------------------------------------------ comparación de expedientes (fase 6, entrega 3)
MAX_COMPARE = 6


def _availability(pid: str) -> dict:
    """Qué datos constan para el expediente (solo sí/no; ningún dato de proveedor)."""
    r = fetch_one("""SELECT p.budget_tax_exclusive IS NOT NULL AS budget, p.procedure IS NOT NULL AS procedure,
                            p.contract_type IS NOT NULL AS contract_type, p.reference_date_basis,
                            (p.reference_date BETWEEN DATE '2000-01-01' AND current_date + 366) AS date_ok,
                            x.cpv_main IS NOT NULL AS cpv,
                            EXISTS (SELECT 1 FROM mv_process_amount a WHERE a.process_id = p.id AND a.award_amount_single >= 1) AS award_amount,
                            EXISTS (SELECT 1 FROM mv_result_supplier s WHERE s.process_id = p.id AND NOT s.is_natural_person
                                    AND s.tax_id IS NOT NULL) AS supplier_identified,
                            EXISTS (SELECT 1 FROM mv_result_supplier s WHERE s.process_id = p.id AND s.is_natural_person) AS natural_person
                     FROM mv_process p LEFT JOIN mv_process_extra x ON x.process_id = p.id WHERE p.id = %(id)s""", {"id": pid}) or {}
    return {"budget": bool(r.get("budget")), "award_amount": bool(r.get("award_amount")), "procedure": bool(r.get("procedure")),
            "contract_type": bool(r.get("contract_type")), "cpv": bool(r.get("cpv")), "date_ok": bool(r.get("date_ok")),
            "date_basis": r.get("reference_date_basis"),
            "supplier_identified": bool(r.get("supplier_identified")), "natural_person": bool(r.get("natural_person"))}


AVAILABILITY_LABELS = {
    "budget": "Presupuesto base", "award_amount": "Importe adjudicado individual fiable", "procedure": "Procedimiento",
    "contract_type": "Tipo de contrato", "cpv": "CPV", "date_ok": "Fecha de referencia plausible",
    "supplier_identified": "Adjudicatario identificado por NIF (empresa)", "natural_person": "Adjudicatario persona física (no se publica)",
}


def compare(ids: list[str], process_risk, process_row) -> dict:
    """`process_risk(pid)` = risk.process_risk; `process_row(pid)` = fila publicable del proceso o None."""
    seen, items, missing = set(), [], []
    for pid in ids:
        if pid in seen:
            continue
        seen.add(pid)
        row = process_row(pid)
        if not row:
            missing.append(pid)
            continue
        items.append({"process": row, "risk": process_risk(pid), "availability": _availability(pid)})
    act = [set(s["indicator"] for s in (it["risk"].get("activated") or [])) for it in items]
    return {
        "items": items, "missing": missing, "max": MAX_COMPARE, "availability_labels": AVAILABILITY_LABELS,
        "shared_activated": sorted(set.intersection(*act)) if len(act) >= 2 else [],
        "any_activated": sorted(set.union(*act)) if act else [],
        "same_run": len({it["risk"].get("run_id") for it in items}) <= 1,
        "note": ("Comparar expedientes muestra coincidencias y diferencias de señales estadísticas y de datos disponibles. "
                 "Que varios expedientes compartan señales no indica que estén relacionados ni que haya irregularidad."),
    }
