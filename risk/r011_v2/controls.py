"""Hierarchical control matching for R011 (protocol v2).

Implements ``docs/risk/validacion/protocolo_controles_R011_v2.md``. Pure
functions over candidate rows; the candidate universe is read from input
tables only (never ``signal`` or ``score``).
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

SEED = "irc-r011-emergency-control-v2"
MAX_PER_POSITIVE = 20
MIN_PER_LEVEL = 5

LEVELS = {
    0: {"cpv": "division", "max_log_ratio": math.log(3),
        "relaxed": None, "label": "Nivel 0 (= protocolo v1)"},
    1: {"cpv": "first_digit", "max_log_ratio": math.log(3),
        "relaxed": "división CPV -> primer dígito CPV", "label": "Nivel 1"},
    2: {"cpv": "any", "max_log_ratio": math.log(3),
        "relaxed": "se elimina la condición CPV", "label": "Nivel 2"},
    3: {"cpv": "any", "max_log_ratio": math.log(10),
        "relaxed": "importe 1/3-3x -> 1/10-10x (|ln r| <= ln 10)", "label": "Nivel 3"},
}
_EPS = 1e-9


@dataclass(frozen=True)
class Candidate:
    process_id: str
    source_id: str
    year: int
    contract_type: str | None
    procedure_code: str | None
    cpv_main: str | None
    body_key: str | None
    buyer_key: str | None
    amount: float | None
    amount_complete: bool
    suppliers: frozenset[str]
    n_award_rows: int = 0
    urgency_code: str | None = "3"
    date_ok: bool = True
    ref_date_basis: str | None = "adjudicacion"
    ref_year_ok: bool = True  # ref_date >= 2015-01-01


def minimum_criteria(pos: Candidate, c: Candidate, known_ids: set[str], level: int) -> list[str]:
    """Names of the minimum (never relaxed) criteria the candidate fails."""
    fails = []
    if c.process_id == pos.process_id or c.process_id in known_ids:
        fails.append("positivo_conocido")
    if c.urgency_code != "3":
        fails.append("no_emergencia")
    if c.source_id != pos.source_id:
        fails.append("fuente_distinta")
    if c.year != pos.year:
        fails.append("anio_distinto")
    if c.contract_type != pos.contract_type:
        fails.append("tipo_contrato_distinto")
    if c.procedure_code != pos.procedure_code:
        fails.append("procedimiento_distinto")
    if not (c.date_ok and c.ref_year_ok and c.ref_date_basis in ("adjudicacion", "formalizacion")):
        fails.append("fecha_no_valida")
    if not c.cpv_main:
        fails.append("sin_cpv")
    if not (c.amount_complete and c.amount and c.amount > 0):
        fails.append("importe_incompleto")
    if not c.suppliers:
        fails.append("sin_proveedor_identificado")
    if not c.body_key or c.body_key == pos.body_key:
        fails.append("mismo_organo")
    if level >= 1 and c.buyer_key is not None and c.buyer_key == pos.buyer_key:
        fails.append("mismo_comprador_normalizado")
    if c.suppliers & pos.suppliers:
        fails.append("proveedor_compartido")
    return fails


def level_criteria(pos: Candidate, c: Candidate, level: int) -> list[str]:
    spec = LEVELS[level]
    fails = []
    if spec["cpv"] == "division" and (c.cpv_main or "")[:2] != (pos.cpv_main or "")[:2]:
        fails.append("division_cpv_distinta")
    if spec["cpv"] == "first_digit" and (c.cpv_main or "")[:1] != (pos.cpv_main or "")[:1]:
        fails.append("primer_digito_cpv_distinto")
    if c.amount and pos.amount and c.amount > 0 and pos.amount > 0:
        if abs(math.log(c.amount / pos.amount)) > spec["max_log_ratio"] + _EPS:
            fails.append("importe_fuera_de_intervalo")
    return fails


def eligible(pos: Candidate, candidates: list[Candidate], known_ids: set[str], level: int) -> list[Candidate]:
    return [c for c in candidates
            if not minimum_criteria(pos, c, known_ids, level) and not level_criteria(pos, c, level)]


def _tiebreak(process_id: str, case_id: str, seed: str) -> str:
    return hashlib.md5(f"{process_id}|{seed}|{case_id}".encode()).hexdigest()


def select(case_id: str, pos: Candidate, candidates: list[Candidate], known_ids: set[str],
           seed: str = SEED, max_per_positive: int = MAX_PER_POSITIVE,
           min_per_level: int = MIN_PER_LEVEL) -> dict:
    """Apply the stopping rule; return counts per level and the selection."""
    counts = {lvl: len(eligible(pos, candidates, known_ids, lvl)) for lvl in LEVELS}
    chosen_level = next((lvl for lvl in sorted(LEVELS) if counts[lvl] >= min_per_level), None)
    selection: list[dict] = []
    insufficient: list[dict] = []
    if chosen_level is not None:
        pool = eligible(pos, candidates, known_ids, chosen_level)
        pool.sort(key=lambda c: (abs(math.log(c.amount / pos.amount)), _tiebreak(c.process_id, case_id, seed)))
        selection = [describe(pos, c, chosen_level) for c in pool[:max_per_positive]]
    else:
        widest = max(LEVELS)
        insufficient = [describe(pos, c, widest) for c in eligible(pos, candidates, known_ids, widest)]
    return {
        "case_id": case_id,
        "counts_by_level": counts,
        "selected_level": chosen_level,
        "relaxed_condition": LEVELS[chosen_level]["relaxed"] if chosen_level is not None else None,
        "comparable_controls_constructible": chosen_level is not None,
        "controls": selection,
        "insufficient_candidates": insufficient,
    }


def describe(pos: Candidate, c: Candidate, level: int) -> dict:
    ratio = c.amount / pos.amount if c.amount and pos.amount else None
    return {
        "process_id": c.process_id,
        "level": level,
        "source_id": c.source_id,
        "year": c.year,
        "contract_type": c.contract_type,
        "procedure_code": c.procedure_code,
        "cpv_main": c.cpv_main,
        "same_cpv_division": (c.cpv_main or "")[:2] == (pos.cpv_main or "")[:2],
        "body_key": c.body_key,
        "buyer_key": c.buyer_key,
        "amount": c.amount,
        "amount_ratio": round(ratio, 4) if ratio else None,
        "abs_log_ratio": round(abs(math.log(ratio)), 4) if ratio else None,
        "within_v1_amount_interval": bool(ratio) and abs(math.log(ratio)) <= math.log(3) + _EPS,
        "n_identified_suppliers": len(c.suppliers),
        "n_award_rows": c.n_award_rows,
        "minimum_criteria_failed": minimum_criteria(pos, c, set(), level),
        "label": "control_not_reported",
    }
