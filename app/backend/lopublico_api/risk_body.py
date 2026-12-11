"""Análisis del IRC por órgano de contratación (fase 6, entrega 3b).

Fuentes: mv_risk_summary (una fila por expediente) y mv_risk_activation (una fila por señal activada), ambas derivadas de la
ejecución vigente sin recalcular nada; mv_process solo para el tipo de contrato. Todas las consultas filtran por órgano con índice.
Caché en memoria con caducidad: los resultados de la ejecución congelada no cambian mientras la API está en marcha.

Lenguaje: recuentos de expedientes y de señales estadísticas. No es una clasificación de órganos ni una medida de irregularidad; el
número de expedientes (volumen) no indica riesgo. Los importes no se agregan (no son sumables entre fuentes)."""
from __future__ import annotations

import threading
import time
from typing import Any

from .db import fetch_all, fetch_one

TTL = 600
_cache: dict[tuple, tuple[float, Any]] = {}
_lock = threading.Lock()
YEAR_MIN = 2000
COVERAGE_OK = "(s.calculable AND s.families_evaluable >= 3 AND s.data_quality >= 0.5)"
NOT_IMPLEMENTED = ("R005", "R007")


def _cached(key: tuple, fn):
    now = time.time()
    with _lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < TTL:
            return hit[1]
    val = fn()
    with _lock:
        if len(_cache) > 500:
            _cache.clear()
        _cache[key] = (now, val)
    return val


def _r1(v):
    return None if v is None else round(float(v), 1)


def _year_expr(alias: str = "s.") -> str:
    return (f"CASE WHEN {alias}reference_date >= DATE '{YEAR_MIN}-01-01' AND {alias}reference_date <= current_date + 366 "
            f"THEN extract(year FROM {alias}reference_date)::int END")


def analysis(bid: str, methodology: dict, year_from: int | None = None, year_to: int | None = None) -> dict:
    return _cached(("analysis", bid, year_from, year_to), lambda: _analysis(bid, methodology, year_from, year_to))


def _period(alias: str, year_from: int | None, year_to: int | None) -> str:
    w = ""
    if year_from:
        w += f" AND {alias}reference_date >= make_date(%(yf)s, 1, 1)"
    if year_to:
        w += f" AND {alias}reference_date < make_date(%(yt)s + 1, 1, 1)"
    return w


def _analysis(bid: str, methodology: dict, year_from: int | None = None, year_to: int | None = None) -> dict:
    ids = list(methodology["indicators"])
    n_ind = len(ids)
    p = {"b": bid, "yf": year_from, "yt": year_to}
    W = "s.contracting_body_id = %(b)s" + _period("s.", year_from, year_to)

    t = fetch_one(f"""SELECT count(*) n, count(*) FILTER (WHERE s.calculable) c,
                             count(*) FILTER (WHERE s.n_activated > 0) with_signal, coalesce(sum(s.n_activated), 0) signals,
                             count(*) FILTER (WHERE s.n_activated >= 2) multi,
                             coalesce(sum(s.n_activated + s.n_not_activated), 0) evaluated_ind,
                             count(*) FILTER (WHERE {COVERAGE_OK}) coverage_ok,
                             avg(s.irc) FILTER (WHERE s.calculable) mean,
                             percentile_cont(0.5) WITHIN GROUP (ORDER BY s.irc) FILTER (WHERE s.calculable) p50,
                             percentile_cont(0.9) WITHIN GROUP (ORDER BY s.irc) FILTER (WHERE s.calculable) p90,
                             coalesce(sum(s.irc) FILTER (WHERE s.calculable), 0) irc_sum
                      FROM mv_risk_summary s WHERE {W}""", p)
    n = t["n"]
    if not n:
        return {"processes": 0, "period": {"year_from": year_from, "year_to": year_to}}

    bins = {r["b"]: r["n"] for r in fetch_all(f"""SELECT least(floor(s.irc / 10)::int, 9) b, count(*) n FROM mv_risk_summary s
                                                  WHERE {W} AND s.calculable GROUP BY 1""", p)}
    fam = {r["fe"]: r["n"] for r in fetch_all(f"SELECT s.families_evaluable fe, count(*) n FROM mv_risk_summary s WHERE {W} GROUP BY 1", p)}

    years = fetch_all(f"""SELECT {_year_expr()} y, count(*) n, count(*) FILTER (WHERE s.calculable) c,
                                 count(*) FILTER (WHERE s.n_activated > 0) with_signal, coalesce(sum(s.n_activated), 0) signals,
                                 count(*) FILTER (WHERE {COVERAGE_OK}) coverage_ok,
                                 avg(s.irc) FILTER (WHERE s.calculable) mean,
                                 percentile_cont(0.5) WITHIN GROUP (ORDER BY s.irc) FILTER (WHERE s.calculable) p50
                          FROM mv_risk_summary s WHERE {W} GROUP BY 1 ORDER BY 1 NULLS LAST""", p)

    # indicadores por año: con señal (activated), faltan datos (ne_data), no aplica (na); evaluados = n − ne_data − na
    per_year_ind: dict[tuple, dict] = {}
    for col, key in (("activated", "activated"), ("not_evaluable_data", "ne_data"), ("not_applicable", "na")):
        for r in fetch_all(f"""SELECT {_year_expr()} y, i, count(*) n FROM mv_risk_summary s, unnest(s.{col}) i
                               WHERE {W} GROUP BY 1, 2""", p):
            per_year_ind.setdefault((r["y"], r["i"]), {})[key] = r["n"]
    year_n = {r["y"]: r["n"] for r in years}

    def ind_stats(rows_n: int, get) -> list[dict]:
        out = []
        for i in ids:
            act, ned, na = get(i, "activated"), get(i, "ne_data"), get(i, "na")
            evaluated = 0 if i in NOT_IMPLEMENTED else max(0, rows_n - ned - na)
            out.append({"id": i, "activated": act, "not_activated": max(0, evaluated - act), "not_evaluable_data": ned,
                        "not_applicable": rows_n if i in NOT_IMPLEMENTED else na, "evaluated": evaluated,
                        "activation_rate": round(act / evaluated, 4) if evaluated else None,
                        "missing_data_rate": round(ned / rows_n, 4) if rows_n else None})
        return out

    total_get = lambda i, k: sum(v.get(k, 0) for (y, ii), v in per_year_ind.items() if ii == i)  # noqa: E731
    indicators = ind_stats(n, total_get)
    by_year_ind = {y: ind_stats(year_n[y], lambda i, k, y=y: per_year_ind.get((y, i), {}).get(k, 0)) for y in year_n}

    # contribución a la puntuación: en cada familia solo cuenta la señal más intensa; puntos = 100 × intensidad / familias evaluables
    fam_of = [(i, f) for f, inds in methodology["composite"]["families"].items() for i in inds]
    values = ", ".join(f"(%(fi{k})s, %(ff{k})s)" for k in range(len(fam_of)))
    fam_p = {**{f"fi{k}": i for k, (i, _) in enumerate(fam_of)}, **{f"ff{k}": f for k, (_, f) in enumerate(fam_of)}}
    contrib = fetch_all(f"""WITH fam(indicator, family) AS (VALUES {values}),
        a AS (SELECT a.*, f.family,
                     row_number() OVER (PARTITION BY a.process_id, f.family ORDER BY a.intensity DESC, a.indicator) rn
              FROM mv_risk_activation a JOIN fam f ON f.indicator = a.indicator
              WHERE a.contracting_body_id = %(b)s{_period('a.', year_from, year_to)})
        SELECT indicator, count(*) n_activated, avg(intensity) mean_intensity,
               count(*) FILTER (WHERE rn = 1 AND calculable) n_determines,
               coalesce(sum(100 * intensity / families_evaluable) FILTER (WHERE rn = 1 AND calculable), 0) points
        FROM a GROUP BY 1""", {**p, **fam_p})
    cmap = {r["indicator"]: r for r in contrib}
    irc_sum = float(t["irc_sum"] or 0)
    contributions = [{"id": i, "n_activated": int(cmap[i]["n_activated"]) if i in cmap else 0,
                      "mean_intensity": round(float(cmap[i]["mean_intensity"]), 3) if i in cmap else None,
                      "n_determines_family": int(cmap[i]["n_determines"]) if i in cmap else 0,
                      "points": round(float(cmap[i]["points"]), 1) if i in cmap else 0.0,
                      "share_of_points": round(float(cmap[i]["points"]) / irc_sum, 4) if i in cmap and irc_sum else None}
                     for i in ids]

    # tipo de expediente
    types = fetch_all(f"""SELECT s.is_minor, p.contract_type, count(*) n, count(*) FILTER (WHERE s.n_activated > 0) with_signal,
                                 coalesce(sum(s.n_activated), 0) signals, count(*) FILTER (WHERE s.calculable) c,
                                 avg(s.irc) FILTER (WHERE s.calculable) mean
                          FROM mv_risk_summary s JOIN mv_process p ON p.id = s.process_id WHERE {W}
                          GROUP BY 1, 2 ORDER BY 3 DESC""", p)
    type_ind = fetch_all(f"""SELECT a.is_minor, a.contract_type, a.indicator, count(*) n FROM mv_risk_activation a
                             WHERE a.contracting_body_id = %(b)s{_period("a.", year_from, year_to)} GROUP BY 1, 2, 3""", p)
    tmap: dict[tuple, dict] = {}
    for r in type_ind:
        tmap.setdefault((r["is_minor"], r["contract_type"]), {})[r["indicator"]] = r["n"]

    return {
        "period": {"year_from": year_from, "year_to": year_to,
                   "years_present": [r["y"] for r in years if r["y"] is not None]},
        "processes": n, "calculable": t["c"], "not_calculable": n - t["c"],
        "with_signal": t["with_signal"], "without_signal": n - t["with_signal"], "with_multiple_signals": t["multi"],
        "signals": int(t["signals"]), "coverage_ok": t["coverage_ok"],
        "evaluable_indicator_share": round(int(t["evaluated_ind"]) / (n * n_ind), 4),
        "irc_mean": _r1(t["mean"]), "irc_p50": _r1(t["p50"]), "irc_p90": _r1(t["p90"]),
        "bins": [{"from": 10 * b, "to": 10 * b + 10, "n": bins.get(b, 0)} for b in range(10)],
        "by_families_evaluable": [{"families": k, "n": fam.get(k, 0)} for k in range(7)],
        "by_year": [{"year": r["y"], "processes": r["n"], "calculable": r["c"], "with_signal": r["with_signal"],
                     "signals": int(r["signals"]), "coverage_ok": r["coverage_ok"], "irc_mean": _r1(r["mean"]), "irc_p50": _r1(r["p50"]),
                     "indicators": by_year_ind[r["y"]]} for r in years],
        "indicators": indicators,
        "contributions": contributions, "irc_points_total": round(irc_sum, 1),
        "by_type": [{"is_minor": r["is_minor"], "contract_type": r["contract_type"], "processes": r["n"], "calculable": r["c"],
                     "with_signal": r["with_signal"], "signals": int(r["signals"]), "irc_mean": _r1(r["mean"]),
                     "activations": tmap.get((r["is_minor"], r["contract_type"]), {})} for r in types],
        "notes": {
            "volume": "El número de expedientes mide volumen de actividad registrada, no riesgo. Los importes no se agregan: no son sumables entre fuentes.",
            "no_ranking": "Estas cifras describen señales estadísticas en los expedientes de este órgano. No son una clasificación de órganos ni indican irregularidad.",
            "contribution": "Contribución: en cada expediente, dentro de cada familia solo cuenta la señal más intensa; sus puntos son 100 × intensidad ÷ familias evaluables. La suma de los puntos de todos los indicadores es la suma de los IRC del órgano.",
            "years": "Año de la fecha de referencia del expediente. Las fechas no plausibles se agrupan como «sin fecha».",
        },
    }
