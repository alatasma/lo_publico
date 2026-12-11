"""Explicación, desglose y trazabilidad del IRC de un procedimiento (fase 6, entrega 1).

Funciones puras sobre las filas ya calculadas por la ejecución vigente: NO recalculan ni modifican el IRC. El desglose reconstruye la
puntuación a partir de las señales almacenadas solo para mostrarla y para comprobar que coincide con la puntuación guardada.
Reglas de agregación (config/risk-methodology.yaml, composite): por familia cuenta la señal más intensa (activada = intensidad,
no activada = 0; no aplica y no evaluable no cuentan); IRC = 100 × Σ familias evaluables / nº de familias evaluables; con menos de
`min_evaluable_families` familias evaluables el índice no es calculable.
"""
from __future__ import annotations

import hashlib
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path

import yaml

from . import config

MATURITY_FILE = config.ROOT / "config" / "risk-rule-maturity.yaml"
METHODOLOGY_FILE = config.ROOT / "config" / "risk-methodology.yaml"
RISK_DIR = config.ROOT / "risk"
SQL_DIR = RISK_DIR / "sql"

LEVEL_LABELS = {"estable": "Estable", "experimental": "Experimental", "no_implementado": "No implementado"}

# Motivo de "no evaluable" -> categoría. Los textos los genera el SQL de cada regla con prefijos fijos.
NOT_EVALUABLE_KINDS = {
    "no_aplica": "No aplica a este tipo de expediente",
    "datos_insuficientes": "Faltan datos o no son comparables",
    "no_implementado": "Indicador no implementado en esta versión",
    "otro": "Otro motivo",
}

WHAT_IT_DOES_NOT_MEAN = ("Una señal es un patrón estadístico que puede justificar una revisión adicional. No prueba fraccionamiento, "
                         "colusión, fraude ni ninguna otra irregularidad, y puede tener explicaciones legítimas.")


def classify_not_evaluable(reason: str | None) -> str:
    r = (reason or "").strip().lower()
    if "no implementado" in r:
        return "no_implementado"
    if r.startswith("no aplica"):
        return "no_aplica"
    if r.startswith("información insuficiente"):
        return "datos_insuficientes"
    return "otro"


@lru_cache(maxsize=1)
def maturity() -> dict:
    return yaml.safe_load(MATURITY_FILE.read_text())


def indicator_explanation(ind_id: str, methodology: dict) -> dict:
    d = methodology["indicators"].get(ind_id, {})
    mt = (maturity().get("indicators") or {}).get(ind_id, {})
    level = mt.get("level", "experimental")
    return {
        "what_it_measures": d.get("definition"),
        "why_it_matters": d.get("hypothesis"),
        "activation_threshold": d.get("activation_threshold"),
        "comparison_group": d.get("comparison_group"),
        "reference_period": d.get("reference_period"),
        "formula": d.get("formula"),
        "limitations": d.get("limitations"),
        "what_it_does_not_mean": WHAT_IT_DOES_NOT_MEAN,
        "level": level,
        "level_label": LEVEL_LABELS.get(level, level),
        "included_in_composite": any(ind_id in inds for inds in methodology["composite"]["families"].values()),
        "candidate_only": bool(d.get("candidate_only", False)),
        "validation_note": mt.get("validation_note"),
    }


def _round1(x: float) -> float:
    return float(Decimal(repr(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def score_breakdown(signals: list[dict], methodology: dict, stored: dict) -> dict:
    """Reconstruye la puntuación desde las señales. `signals`: filas con indicator, status, intensity.
    Devuelve las familias con sus indicadores, la familia que determina cada puntuación, la contribución en puntos de IRC y la
    comprobación de coherencia con la puntuación almacenada."""
    comp = methodology["composite"]
    by_ind = {s["indicator"]: s for s in signals}
    fams = []
    for fam, inds in comp["families"].items():
        rows, evaluable, best, best_ind = [], False, None, None
        for i in inds:
            s = by_ind.get(i)
            st = s["status"] if s else "sin_registro"
            val = None
            if st == "activada":
                val = float(s["intensity"] or 0.0)
            elif st == "no_activada":
                val = 0.0
            if val is not None:
                evaluable = True
                if best is None or val > best:
                    best, best_ind = val, i
            rows.append({"indicator": i, "status": st, "value": val})
        fams.append({"family": fam, "indicators": rows, "evaluable": evaluable, "score": best,
                     "determined_by": best_ind if evaluable and best and best > 0 else None})
    n_eval = sum(f["evaluable"] for f in fams)
    total = sum(f["score"] for f in fams if f["evaluable"])
    min_fam = int(comp.get("min_evaluable_families", 2))
    calculable = n_eval >= min_fam
    irc = _round1(100 * total / n_eval) if calculable else None
    for f in fams:
        f["points"] = round(100 * f["score"] / n_eval, 2) if (calculable and f["evaluable"]) else None
    stored_irc = stored.get("irc")
    stored_irc = float(stored_irc) if stored_irc is not None else None
    consistent = (calculable == bool(stored.get("calculable"))) and (
        (irc is None and stored_irc is None) or (irc is not None and stored_irc is not None and abs(irc - stored_irc) <= 0.05 + 1e-9))
    return {
        "families": fams,
        "families_evaluable": n_eval,
        "families_total": len(fams),
        "min_evaluable_families": min_fam,
        "sum_of_family_scores": round(total, 4),
        "calculable": calculable,
        "irc_recomputed": irc,
        "irc_stored": stored_irc,
        "consistent_with_stored": consistent,
        "formula": comp.get("score"),
        "family_aggregation": comp.get("family_aggregation"),
        "weights": comp.get("weights"),
        "missing_is_not_zero": bool(comp.get("missing_is_not_zero", True)),
    }


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def code_sha256() -> str:
    """Misma huella que risk/run.py:code_sha() (ficheros SQL + run.py, ordenados por ruta)."""
    h = hashlib.sha256()
    for f in sorted([*SQL_DIR.glob("*.sql"), RISK_DIR / "run.py"]):
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def rule_files(ind_id: str) -> list[dict]:
    f = SQL_DIR / f"{ind_id}.sql"
    files = [f] if f.exists() else [SQL_DIR / "R_not_implemented.sql"]
    return [{"path": str(p.relative_to(config.ROOT)), "sha256": _sha(p)} for p in files if p.exists()]


def traceability(run: dict | None, methodology: dict, preview: bool) -> dict:
    """Versión de reglas y ejecución usadas, con comprobación de integridad: la metodología y el código actuales deben ser los
    registrados para la ejecución; si no, la explicación mostrada podría no corresponder al cálculo."""
    run_id = run and run.get("run_id")
    reg = ((maturity().get("runs") or {}).get(run_id) or {}) if run_id else {}
    meth_now, code_now = _sha(METHODOLOGY_FILE), code_sha256()
    checks = {
        "run_registered": bool(reg),
        "methodology_version_matches": bool(reg) and reg.get("methodology_version") == methodology.get("methodology_version")
        and (run or {}).get("methodology_version") == methodology.get("methodology_version"),
        "methodology_sha256_matches": bool(reg) and reg.get("methodology_sha256") == meth_now,
        "code_sha256_matches": bool(reg) and reg.get("code_sha256") == code_now,
    }
    out = {
        "run_id": run_id,
        "calculated_at": run and run.get("finished_at"),
        "methodology_version": (run or {}).get("methodology_version"),
        "methodology_sha256_run": reg.get("methodology_sha256"),
        "methodology_sha256_current": meth_now,
        "code_sha256_run": reg.get("code_sha256"),
        "code_sha256_current": code_now,
        "input_release": reg.get("input_release"),
        "frozen": bool(reg.get("frozen")),
        "composite_level": (maturity().get("composite") or {}).get("level", "experimental"),
        "composite_note": (maturity().get("composite") or {}).get("note"),
        "checks": checks,
        "integrity_ok": all(checks.values()),
        "methodology_file": str(METHODOLOGY_FILE.relative_to(config.ROOT)),
    }
    if preview:
        out["run_schema"] = reg.get("schema")
    return out
