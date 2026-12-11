"""IRC en la API pública. Estado de publicación según la política (features.irc):
- PENDIENTE / NO_PUBLICABLE: no se devuelve ningún resultado, solo la explicación (las vistas públicas están vacías de todos modos);
- VISTA_PREVIA_INTERNA: resultados con aviso 'no publicable', y SOLO si la publicación externa está desactivada;
- AUTORIZADO: resultados publicables.
Lenguaje neutral y aviso obligatorio en toda respuesta."""
from __future__ import annotations

from functools import lru_cache

import yaml

from . import config, policy
from . import risk_explain as X
from .db import fetch_all, fetch_one

DISCLAIMER = ("El Índice de Riesgo en la Contratación (IRC) señala concentraciones de SEÑALES ESTADÍSTICAS observables que pueden justificar "
              "una revisión adicional. No determina ilegalidad, fraude ni corrupción, no es una probabilidad y no sustituye una "
              "investigación, una auditoría ni una resolución judicial.")
METHODOLOGY = config.ROOT / "config" / "risk-methodology.yaml"


@lru_cache(maxsize=1)
def methodology() -> dict:
    return yaml.safe_load(METHODOLOGY.read_text())


def feature_status() -> str:
    r = fetch_one("SELECT status FROM policy_feature WHERE feature = 'irc'")
    return r["status"] if r else "PENDIENTE"


def public_methodology() -> dict:
    m = methodology()
    return {"name": "Índice de Riesgo en la Contratación (IRC)", "methodology_version": m["methodology_version"], "status": m["status"],
            "publication_status": feature_status(), "disclaimer": DISCLAIMER, "unit": m["unit"],
            "indicators": [{"id": k, **v, "level": X.indicator_explanation(k, m)["level"],
                            "validation_note": X.indicator_explanation(k, m)["validation_note"]} for k, v in m["indicators"].items()],
            "composite": m["composite"], "composite_level": (X.maturity().get("composite") or {}).get("level", "experimental"),
            "minor_thresholds": m["minor_thresholds"]}


def process_risk(pid: str) -> dict:
    st = feature_status()
    m = methodology()
    base = {"publication_status": st, "methodology_version": m["methodology_version"], "disclaimer": DISCLAIMER}
    if st not in ("AUTORIZADO", "VISTA_PREVIA_INTERNA"):
        return {**base, "available": False,
                "message": "El análisis de señales de riesgo está en fase experimental y no se publica hasta superar la validación "
                           "metodológica y jurídica. La metodología sí es pública."}
    if st == "VISTA_PREVIA_INTERNA" and config.EXTERNAL_PUBLICATION:
        raise PermissionError("vista previa interna no disponible con publicación externa")
    run = fetch_one("SELECT run_id, methodology_version, finished_at FROM mv_risk_run")
    if run and run["methodology_version"] != m["methodology_version"]:
        return {**base, "available": False,
                "message": "La ejecución almacenada corresponde a otra versión metodológica; no se muestran resultados hasta recalcularla con la metodología vigente."}
    sc = fetch_one("SELECT * FROM mv_risk_score WHERE process_id = %(id)s", {"id": pid})
    sig = fetch_all("SELECT * FROM mv_risk_signal WHERE process_id = %(id)s ORDER BY indicator", {"id": pid})
    if not sc:
        return {**base, "available": False, "message": "No hay análisis para este proceso en la ejecución vigente."}
    ind = m["indicators"]
    composite_indicators = {i for inds in m["composite"]["families"].values() for i in inds}
    fam_of = {i: f for f, inds in m["composite"]["families"].items() for i in inds}
    fam_of.update({k: v.get("family") for k, v in ind.items() if k not in fam_of})
    signals = []
    for s in sig:
        ev = s["evidence"] or {}
        if "ids_relacionados" in ev and ev["ids_relacionados"]:
            ok = {r["id"] for r in fetch_all("SELECT id FROM mv_process WHERE id = ANY(%(ids)s)", {"ids": ev["ids_relacionados"]})}
            ev = {**ev, "ids_relacionados": [i for i in ev["ids_relacionados"] if i in ok]}   # solo procesos publicables
        row = policy.project("risk_signal", {**s, "evidence": ev, "name": ind[s["indicator"]]["name"],
                                             "family": fam_of.get(s["indicator"])})
        # campos derivados de la metodología pública (no de la base): explicación, nivel de madurez y ficheros de la regla
        row["explanation"] = X.indicator_explanation(s["indicator"], m)
        row["included_in_composite"] = s["indicator"] in composite_indicators
        row["candidate_only"] = bool(ind[s["indicator"]].get("candidate_only", False))
        row["rule_files"] = X.rule_files(s["indicator"])
        if row["status"] == "no_evaluable":
            k = X.classify_not_evaluable(row.get("reason"))
            row["not_evaluable_kind"], row["not_evaluable_kind_label"] = k, X.NOT_EVALUABLE_KINDS[k]
        signals.append(row)
    groups = {k: [x for x in signals if x["status"] == v] for k, v in
              (("activated", "activada"), ("not_activated", "no_activada"),
               ("not_applicable", "no_aplica"), ("not_evaluable", "no_evaluable"))}
    breakdown = X.score_breakdown(signals, m, sc)
    ne_groups = [{"kind": k, "label": lbl, "indicators": [x["indicator"] for x in signals
                                                          if x.get("not_evaluable_kind") == k]} for k, lbl in X.NOT_EVALUABLE_KINDS.items()]
    ne_groups = [g for g in ne_groups if g["indicators"]]
    score = policy.project("risk_score", sc)
    composite_signals = [s for s in signals if s["indicator"] in composite_indicators]
    score["signals_not_applicable"] = sum(s["status"] == "no_aplica" for s in composite_signals)
    score["applicability"] = round(
        sum(s["status"] != "no_aplica" for s in composite_signals) / len(composite_indicators), 3
    ) if composite_indicators else None
    if not score["calculable"]:
        score["irc"] = None
        score["message"] = "Índice no calculable: información insuficiente."
    else:
        # nunca 'alta' mientras no exista validación externa con casos conocidos
        low = (score.get("families_evaluable") or 0) < 3 or float(score.get("data_quality") or 0) < 0.5
        score["reliability"] = "baja" if low else "media"
        score["reliability_note"] = ("Resultado orientativo: solo se han podido evaluar "
                                     f"{score.get('families_evaluable')} familias de señales o los datos son incompletos." if low else
                                     "Fiabilidad media: metodología experimental sin validación externa con casos conocidos.")
    return {**base, "available": True, "preview": st == "VISTA_PREVIA_INTERNA", "run_id": run and run["run_id"],
            "calculated_at": run and run["finished_at"], "score": score, **groups,
            "not_evaluable_groups": ne_groups, "breakdown": breakdown,
            "traceability": X.traceability(run, m, st == "VISTA_PREVIA_INTERNA"),
            "interpretation": "Un valor alto indica más señales estadísticas observables, no una mayor probabilidad demostrada de irregularidad."}
