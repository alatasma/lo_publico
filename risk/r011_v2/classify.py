"""R011 v2: classification of supplier novelty with explicit historical coverage.

Pure functions (no database access) so that every rule is unit-tested. The
SQL in ``risk/r011_v2/sql`` only gathers features; all decisions live here.

R011 v2 never marks absence of observed awards as absence of real activity
unless coverage of the whole retrospective window is attested by external
evidence (an entry in the coverage attestation registry). Old records in a
source are not, by themselves, evidence of complete coverage.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date

VERSION = "r011-v2-irc-0.4.2"
WINDOW_YEARS = 3
MIN_REF_DATE = date(2015, 1, 1)
AWARD_BASES = ("adjudicacion", "formalizacion")

# Process / supplier states.
DATOS_INSUFICIENTES = "datos_insuficientes"
NO_APLICA = "no_aplica"
CON_ANTECEDENTES = "con_antecedentes"
NO_EVALUABLE_COBERTURA = "no_evaluable_cobertura"
SIN_ANTECEDENTES_OBSERVADOS = "sin_antecedentes_observados"
SIN_ANTECEDENTES_VERIFICADA = "sin_antecedentes_cobertura_verificada"

# Coverage levels of one component.
COV_VERIFICADA = "verificada"
COV_PARCIAL = "parcial"
COV_DESCONOCIDA = "desconocida"

# Order used to aggregate supplier states into a process state: the process
# takes the state of its most review-relevant supplier.
PROCESS_PRIORITY = (
    SIN_ANTECEDENTES_VERIFICADA,
    SIN_ANTECEDENTES_OBSERVADOS,
    NO_EVALUABLE_COBERTURA,
    DATOS_INSUFICIENTES,
    CON_ANTECEDENTES,
)

_CIF = re.compile(r"^[A-HJ-NP-SUVW][0-9]{7}[0-9A-J]$")


def normalize_nif(raw: str | None) -> str | None:
    """Uppercase, strip separators and an ``ES`` VAT prefix; None if not a CIF."""
    if not raw:
        return None
    value = re.sub(r"[^A-Za-z0-9]", "", raw).upper()
    if value.startswith("ES") and len(value) == 11:
        value = value[2:]
    return value if _CIF.match(value) else None


DIR3_SOURCE_BASIS = "fuente_dir3_unico"


def buyer_key(body_key: str | None, body_nifs: set[str] | frozenset[str],
              dir3_entity: str | None, link_basis: str | None) -> tuple[str | None, str]:
    """Normalized buyer key under the official R011 v2 rule (DIR3 estricto).

    Two contracting bodies share a buyer only when both declare exactly one
    valid NIF, the same NIF, and the same DIR3 entity linked from the source
    (``lp_rel.contracting_body.entity_link_basis = 'fuente_dir3_unico'``).
    Bodies are never merged by NIF alone, by name, or by an entity derived
    from the NIF itself (``ent:nif:...``). Without that accreditation the body
    keeps its own ``body_key`` and history.
    """
    valid = {n for n in (normalize_nif(x) for x in body_nifs) if n}
    if len(valid) > 1:
        return body_key, "body_key_nif_multiple"
    if not valid:
        return body_key, "body_key_sin_nif"
    if (not dir3_entity or link_basis != DIR3_SOURCE_BASIS
            or not dir3_entity.startswith("ent:dir3:")):
        return body_key, "body_key_sin_dir3_acreditado"
    return f"buyer:nif:{next(iter(valid))}|{dir3_entity}", "nif_y_dir3_acreditado"


def buyer_key_nif_entidad_unica(body_key: str | None, body_nifs: set[str] | frozenset[str],
                                nif_entities: set[str] | frozenset[str]) -> tuple[str | None, str]:
    """Superseded buyer rule of PR #10, kept only as a historical reference and
    sensitivity analysis (``population.py --buyer-rule nif_entidad_unica``).

    The NIF replaced ``body_key`` when the body declared exactly one valid NIF
    and that NIF mapped to at most one entity. It accepted entities derived
    from the NIF itself and ignored bodies without entity, so it merged bodies
    that DIR3 does not accredit as the same buyer.
    """
    valid = {n for n in (normalize_nif(x) for x in body_nifs) if n}
    if len(valid) == 1 and len(set(nif_entities)) <= 1:
        return "buyer:nif:" + next(iter(valid)), "nif_unico_entidad_unica"
    if len(valid) > 1:
        return body_key, "body_key_nif_multiple"
    if len(valid) == 1:
        return body_key, "body_key_nif_compartido_multientidad"
    return body_key, "body_key_sin_nif"


def window_start(ref_date: date) -> date:
    try:
        return ref_date.replace(year=ref_date.year - WINDOW_YEARS)
    except ValueError:  # 29 February
        return ref_date.replace(year=ref_date.year - WINDOW_YEARS, day=28)


def window_years(ref_date: date) -> list[int]:
    """Calendar years overlapped by [window_start, ref_date)."""
    start = window_start(ref_date)
    last = ref_date.year if (ref_date.month, ref_date.day) != (1, 1) else ref_date.year - 1
    return list(range(start.year, last + 1))


@dataclass(frozen=True)
class Channel:
    """A source in which the buyer publishes."""
    source_id: str
    ingested_years: frozenset[int]  # validated raw files (lp_meta.raw_file)
    period_basis: str  # 'periodos' | 'fichero_unico' | 'paginas' | 'sin_registro'
    buyer_first_observed: date | None
    is_process_source: bool = False


@dataclass(frozen=True)
class Attestation:
    """External evidence that a scope publishes all awards in ingested channels."""
    scope: str  # 'comprador' | 'nacional'
    key: str  # buyer key or 'ES'
    valid_from: date
    valid_to: date
    evidence: str


def load_attestations(path) -> list[Attestation]:
    """Read the attestation registry (TSV). Rows without evidence are rejected.

    An attestation states, with a documentary reference, that every award of
    a scope ('comprador' + buyer key, or 'nacional' + 'ES') in the period was
    published in an ingested channel. Legal publication duties alone are not
    attestations: they say what should be published, not what was.
    """
    import csv
    from pathlib import Path

    out = []
    with Path(path).open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row["scope"] not in ("comprador", "nacional"):
                raise ValueError(f"ámbito de atestación no válido: {row['scope']}")
            if not (row.get("evidence") or "").strip():
                raise ValueError(f"atestación sin evidencia: {row}")
            out.append(Attestation(row["scope"], row["key"], date.fromisoformat(row["valid_from"]),
                                   date.fromisoformat(row["valid_to"]), row["evidence"].strip()))
    return out


@dataclass
class Coverage:
    level: str
    reasons: list[str] = field(default_factory=list)


def _attested(attestations, scope: str, key: str, start: date, end: date) -> Attestation | None:
    for a in attestations or ():
        if a.scope == scope and a.key == key and a.valid_from <= start and a.valid_to >= end and a.evidence:
            return a
    return None


def channel_covers(channel: Channel, years: list[int]) -> bool | None:
    """True/False when ingestion periods are known; None when they are not."""
    if channel.period_basis != "periodos":
        return None
    return all(y in channel.ingested_years for y in years)


def buyer_coverage(ref_date: date, buyer: str | None, channels: list[Channel],
                   attestations=()) -> Coverage:
    """Coverage of the buyer's own channels over the window."""
    start = window_start(ref_date)
    if buyer is None:
        return Coverage(COV_DESCONOCIDA, ["comprador_no_identificado"])
    main = [c for c in channels if c.is_process_source]
    if not main:
        return Coverage(COV_DESCONOCIDA, ["canal_del_expediente_desconocido"])
    years = window_years(ref_date)
    reasons: list[str] = []
    main_cov = channel_covers(main[0], years)
    if main_cov is None:
        return Coverage(COV_DESCONOCIDA, [f"periodos_no_acreditados:{main[0].source_id}"])
    if not main_cov:
        missing = sorted(set(years) - main[0].ingested_years)
        return Coverage(COV_DESCONOCIDA, [f"ingesta_incompleta:{main[0].source_id}:{missing}"])
    first = min((c.buyer_first_observed for c in channels if c.buyer_first_observed), default=None)
    if first is None or first > start:
        return Coverage(COV_DESCONOCIDA, [f"comprador_observado_desde:{first}"])
    for c in channels:
        if c.is_process_source:
            continue
        cov = channel_covers(c, years)
        if cov is None:
            reasons.append(f"periodos_no_acreditados:{c.source_id}")
        elif not cov:
            reasons.append(f"ingesta_incompleta:{c.source_id}:{sorted(set(years) - c.ingested_years)}")
    if _attested(attestations, "comprador", buyer, start, ref_date):
        return Coverage(COV_VERIFICADA, ["atestacion_externa"] + reasons)
    return Coverage(COV_PARCIAL, ["sin_atestacion_de_publicacion_completa"] + reasons)


def sector_coverage(ref_date: date, backbone: Channel | None, gaps: list[str],
                    attestations=()) -> Coverage:
    """Coverage of the supplier's sector history across all buyers (national)."""
    start = window_start(ref_date)
    if backbone is None:
        return Coverage(COV_DESCONOCIDA, ["sin_fuente_troncal"])
    cov = channel_covers(backbone, window_years(ref_date))
    if not cov:
        return Coverage(COV_DESCONOCIDA, [f"ingesta_incompleta:{backbone.source_id}"])
    if _attested(attestations, "nacional", "ES", start, ref_date) and not gaps:
        return Coverage(COV_VERIFICADA, ["atestacion_externa"])
    return Coverage(COV_PARCIAL, ["sin_atestacion_nacional"] + [f"hueco:{g}" for g in gaps])


@dataclass(frozen=True)
class SupplierHistory:
    supplier_key: str | None
    identified: bool
    is_ute: bool = False
    ute_members: tuple[str, ...] = ()  # confirmed member supplier keys
    prior_total: int = 0
    prior_cpv_known: int = 0
    prior_same_body: int = 0
    prior_same_buyer_key: int = 0
    prior_same_cpv: int = 0


@dataclass(frozen=True)
class ProcessFacts:
    process_id: str
    urgency_code: str | None
    date_ok: bool
    ref_date: date | None
    ref_date_basis: str | None
    body_key: str | None
    cpv_main: str | None


@dataclass
class SupplierResult:
    supplier_key: str | None
    state: str
    reasons: list[str]


def process_precheck(p: ProcessFacts) -> tuple[str, str] | None:
    """State when the process cannot be evaluated at all, else None."""
    if p.urgency_code is None:
        return DATOS_INSUFICIENTES, "sin_tipo_de_tramitacion"
    if p.urgency_code in ("1", "2"):
        return NO_APLICA, "no_es_emergencia"
    if p.urgency_code != "3":
        return DATOS_INSUFICIENTES, "tramitacion_no_reconocida"
    if not p.date_ok or p.ref_date is None or p.ref_date_basis not in AWARD_BASES:
        return DATOS_INSUFICIENTES, "sin_fecha_valida_de_adjudicacion_o_formalizacion"
    if p.ref_date < MIN_REF_DATE:
        return DATOS_INSUFICIENTES, "fecha_anterior_a_2015"
    if not p.body_key:
        return DATOS_INSUFICIENTES, "sin_organo"
    if not p.cpv_main or not re.match(r"^[0-9]{2}", p.cpv_main):
        return DATOS_INSUFICIENTES, "sin_cpv"
    return None


def classify_supplier(h: SupplierHistory, buyer_cov: Coverage, sector_cov: Coverage) -> SupplierResult:
    if not h.identified or not h.supplier_key:
        if h.is_ute:
            return SupplierResult(h.supplier_key, DATOS_INSUFICIENTES, ["ute_sin_nif_ni_integrantes_identificados"])
        return SupplierResult(h.supplier_key, DATOS_INSUFICIENTES, ["proveedor_no_identificado"])
    if h.prior_same_body > 0 or h.prior_same_buyer_key > 0 or h.prior_same_cpv > 0:
        reasons = []
        if h.prior_same_body or h.prior_same_buyer_key:
            reasons.append("antecedente_mismo_comprador")
        if h.prior_same_cpv:
            reasons.append("antecedente_misma_division_cpv")
        return SupplierResult(h.supplier_key, CON_ANTECEDENTES, reasons)
    if h.prior_total > h.prior_cpv_known:
        return SupplierResult(h.supplier_key, NO_EVALUABLE_COBERTURA, ["historial_previo_sin_cpv"])
    levels = (buyer_cov.level, sector_cov.level)
    reasons = [f"cobertura_comprador:{buyer_cov.level}", f"cobertura_sectorial:{sector_cov.level}"]
    if h.is_ute and not h.ute_members:
        # Members' own history is not observable: identity coverage is partial.
        reasons.append("ute_sin_integrantes_identificados")
        levels = tuple(COV_PARCIAL if lv == COV_VERIFICADA else lv for lv in levels)
    if COV_DESCONOCIDA in levels:
        return SupplierResult(h.supplier_key, NO_EVALUABLE_COBERTURA, reasons)
    if levels == (COV_VERIFICADA, COV_VERIFICADA):
        return SupplierResult(h.supplier_key, SIN_ANTECEDENTES_VERIFICADA, reasons)
    return SupplierResult(h.supplier_key, SIN_ANTECEDENTES_OBSERVADOS, reasons)


def merge_ute_history(ute: SupplierHistory, members: list[SupplierHistory]) -> SupplierHistory:
    """History of a UTE extended with its confirmed members (sum of counts).

    Only call with members confirmed by an identifier-level source (UTE deed,
    AEAT/registry); never with members inferred from the UTE's name.
    """
    return SupplierHistory(
        supplier_key=ute.supplier_key,
        identified=ute.identified,
        is_ute=True,
        ute_members=tuple(m.supplier_key for m in members if m.supplier_key),
        prior_total=ute.prior_total + sum(m.prior_total for m in members),
        prior_cpv_known=ute.prior_cpv_known + sum(m.prior_cpv_known for m in members),
        prior_same_body=ute.prior_same_body + sum(m.prior_same_body for m in members),
        prior_same_buyer_key=ute.prior_same_buyer_key + sum(m.prior_same_buyer_key for m in members),
        prior_same_cpv=ute.prior_same_cpv + sum(m.prior_same_cpv for m in members),
    )


def classify_process(p: ProcessFacts, suppliers: list[SupplierHistory],
                     buyer_cov: Coverage, sector_cov: Coverage) -> dict:
    pre = process_precheck(p)
    if pre:
        return {"process_id": p.process_id, "state": pre[0], "reasons": [pre[1]], "suppliers": []}
    results = [classify_supplier(h, buyer_cov, sector_cov) for h in suppliers]
    if not results:
        return {"process_id": p.process_id, "state": DATOS_INSUFICIENTES,
                "reasons": ["sin_adjudicatario"], "suppliers": []}
    if all(r.state == DATOS_INSUFICIENTES for r in results):
        state = DATOS_INSUFICIENTES
    else:
        evaluable = [r for r in results if r.state != DATOS_INSUFICIENTES]
        state = min((r.state for r in evaluable), key=PROCESS_PRIORITY.index)
    return {
        "process_id": p.process_id,
        "state": state,
        "reasons": sorted({x for r in results if r.state == state for x in r.reasons}),
        "suppliers": [r.__dict__ for r in results],
        "buyer_coverage": buyer_cov.__dict__,
        "sector_coverage": sector_cov.__dict__,
    }


def log_ratio(control_amount: float, positive_amount: float) -> float:
    return abs(math.log(control_amount / positive_amount))
