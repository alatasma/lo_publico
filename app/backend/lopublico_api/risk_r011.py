"""R011 v2 en la API: novedad de proveedor en emergencia con cobertura histórica explícita.

Diagnóstico independiente y candidato (candidate_only): NO interviene en la fórmula, los componentes ni la puntuación del IRC.
Lee SOLO las vistas públicas mv_risk_r011_v2* (migración 0013), calculadas por risk/r011_v2/publish.py con la regla oficial de
identidad del comprador (DIR3 estricto, risk/r011_v2/classify.buyer_key). Mismo control de publicación que el IRC (features.irc).
Las claves internas y los NIF de proveedor no salen: solo la referencia opaca y el nombre de los proveedores publicados."""
from __future__ import annotations

import re
from datetime import date

from . import config, policy, refs
from . import risk as RISK
from .db import fetch_all, fetch_one

INDICATOR = "R011"
NAME = "Novedad de proveedor en emergencia (R011 v2)"
VERSION = "r011-v2-irc-0.4.2"

DISCLAIMER = ("R011 v2 es un diagnóstico experimental e independiente: no forma parte del Índice de Riesgo en la Contratación, no "
              "modifica su puntuación y no determina irregularidad alguna. Describe si se han observado adjudicaciones previas del "
              "proveedor en las fuentes disponibles y con qué cobertura.")
INDEPENDENCE = ("Fuera del IRC compuesto: R011 no interviene en la fórmula, en las familias ni en la puntuación del índice "
                "(indicador candidato).")
INTERPRETATION = ("«Sin trayectoria observada» significa que no se ha encontrado ninguna adjudicación previa en las fuentes disponibles, "
                  "no que el proveedor carezca de antecedentes reales: la cobertura de las fuentes es parcial y no está acreditada.")

# Tipo visual de cada estado (la interfaz los distingue por color, borde Y símbolo).
STATES: dict[str, dict] = {
    "con_antecedentes": {
        "label": "Antecedentes encontrados", "kind": "antecedentes",
        "summary": "Se han observado adjudicaciones previas del proveedor al mismo comprador o en la misma división CPV durante los "
                   "tres años anteriores. Basta una observación para concluirlo, aunque la cobertura de las fuentes sea parcial."},
    "sin_antecedentes_observados": {
        "label": "Sin trayectoria observada en las fuentes disponibles", "kind": "ausencia_observada",
        "summary": "No se ha observado ninguna adjudicación previa del proveedor al mismo comprador ni en la misma división CPV en los "
                   "tres años anteriores, con cobertura al menos parcial de las fuentes. No es una ausencia real de antecedentes: las "
                   "fuentes pueden no recoger todas las adjudicaciones."},
    "no_evaluable_cobertura": {
        "label": "Cobertura insuficiente", "kind": "falta_cobertura",
        "summary": "No se han observado antecedentes, pero la cobertura histórica de las fuentes no permite distinguir una ausencia "
                   "real de una falta de datos (por ejemplo, el comprador aparece en las fuentes después del inicio de la ventana o "
                   "falta ingesta de algún año)."},
    "datos_insuficientes": {
        "label": "Datos insuficientes", "kind": "datos_insuficientes",
        "summary": "Falta un dato esencial del expediente o del proveedor (tramitación, fecha de adjudicación, órgano, CPV o un "
                   "proveedor identificado por CIF), así que no se puede buscar trayectoria."},
    "no_aplica": {
        "label": "No aplica", "kind": "no_aplica",
        "summary": "R011 solo evalúa expedientes tramitados por emergencia."},
    "sin_antecedentes_cobertura_verificada": {
        "label": "Sin antecedentes con cobertura verificada", "kind": "verificada",
        "summary": "Ausencia de antecedentes con cobertura de las fuentes acreditada por evidencia externa."},
}
# El estado verificado existe en la metodología pero no se produce: no hay ninguna atestación de cobertura.
VERIFIED = "sin_antecedentes_cobertura_verificada"
VERIFIED_NOTE = ("El estado «sin antecedentes con cobertura verificada» está definido en la metodología, pero no se produce actualmente: "
                 "no hay ninguna atestación externa de cobertura de las fuentes, así que ningún expediente puede alcanzarlo.")
LEGEND = ["con_antecedentes", "sin_antecedentes_observados", "no_evaluable_cobertura", "datos_insuficientes", "no_aplica"]

COVERAGE = {"verificada": "verificada", "parcial": "parcial (sin acreditar)", "desconocida": "desconocida"}
BUYER_BASIS = {
    "nif_y_dir3_acreditado": "Comprador identificado por NIF y entidad DIR3 acreditada en la fuente (se agrupan sus órganos)",
    "body_key_sin_dir3_acreditado": "Sin entidad DIR3 acreditada en la fuente: se usa solo el órgano de contratación",
    "body_key_sin_nif": "Sin NIF de comprador válido: se usa solo el órgano de contratación",
    "body_key_nif_multiple": "El órgano declara varios NIF: se usa solo el órgano de contratación",
}
REASONS = {
    "sin_tipo_de_tramitacion": "La fuente no informa del tipo de tramitación.",
    "no_es_emergencia": "El expediente no se tramitó por emergencia.",
    "tramitacion_no_reconocida": "El código de tramitación no es reconocible.",
    "sin_fecha_valida_de_adjudicacion_o_formalizacion": "No hay fecha válida de adjudicación o formalización.",
    "fecha_anterior_a_2015": "La fecha de referencia es anterior a 2015 (sin ventana histórica utilizable).",
    "sin_organo": "La fuente no identifica el órgano de contratación.",
    "sin_cpv": "La fuente no informa del CPV principal.",
    "sin_adjudicatario": "El expediente no tiene adjudicatario.",
    "proveedor_no_identificado": "El proveedor no está identificado por un CIF válido.",
    "ute_sin_nif_ni_integrantes_identificados": "UTE sin NIF propio ni integrantes identificados.",
    "ute_sin_integrantes_identificados": "UTE sin integrantes identificados: su historial propio no cubre el de sus integrantes.",
    "antecedente_mismo_comprador": "Hay adjudicaciones previas al mismo comprador.",
    "antecedente_misma_division_cpv": "Hay adjudicaciones previas en la misma división CPV (cualquier comprador).",
    "historial_previo_sin_cpv": "Parte del historial previo del proveedor no tiene CPV: no se puede descartar un antecedente sectorial.",
    "comprador_no_identificado": "El comprador no está identificado.",
    "canal_del_expediente_desconocido": "No consta el canal de publicación del expediente.",
    "sin_atestacion_de_publicacion_completa": "No hay evidencia externa de que el comprador publique todas sus adjudicaciones.",
    "sin_atestacion_nacional": "No hay evidencia externa de cobertura nacional completa.",
    "atestacion_externa": "Cobertura acreditada por evidencia externa.",
    "sin_fuente_troncal": "No hay fuente troncal nacional en la ejecución.",
}


# Fuentes sin etiqueta en la política (PLACSP no está autorizada para publicación, pero se nombra como canal de origen).
SOURCE_FALLBACK = {"placsp_licitaciones": "PLACSP — licitaciones", "placsp_menores": "PLACSP — contratos menores",
                   "placsp_agregacion": "PLACSP — agregación de plataformas autonómicas", "placsp_encargos": "PLACSP — encargos a medios propios",
                   "placsp_cpm": "PLACSP — consultas preliminares de mercado"}


def _source_label(sid: str | None) -> str:
    src = (policy.load()["sources"].get(sid or "") or {})
    return src.get("label") or SOURCE_FALLBACK.get(sid or "") or sid or "fuente desconocida"


def _years(txt: str) -> str:
    ys = re.findall(r"\d{4}", txt)
    return ", ".join(ys) if ys else txt


def _fmt_date(s: str) -> str:
    try:
        return date.fromisoformat(s[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return s


def explain_reason(code: str) -> dict:
    """Código de motivo (de classify.py) -> {code, label} en lenguaje llano. Los códigos con parámetros se desglosan."""
    if code in REASONS:
        return {"code": code, "label": REASONS[code]}
    head, _, rest = code.partition(":")
    if head in ("cobertura_comprador", "cobertura_sectorial"):
        who = "del comprador" if head == "cobertura_comprador" else "sectorial (nacional)"
        return {"code": code, "label": f"Cobertura {who}: {COVERAGE.get(rest, rest)}."}
    if head == "comprador_observado_desde":
        return {"code": code, "label": f"El comprador solo aparece en las fuentes desde el {_fmt_date(rest)}, después del inicio de la ventana de tres años."}
    if head == "periodos_no_acreditados":
        return {"code": code, "label": f"Los periodos ingeridos de «{_source_label(rest)}» no están acreditados."}
    if head == "ingesta_incompleta":
        src, _, yrs = rest.partition(":")
        if yrs:
            return {"code": code, "label": f"Falta ingesta de «{_source_label(src)}» en {_years(yrs)}."}
        return {"code": code, "label": f"La fuente troncal «{_source_label(src)}» no está ingerida en toda la ventana."}
    if head == "hueco":
        src, _, more = rest.partition(":")
        kind, _, yrs = more.partition(":")
        what = ("sin historial sectorial utilizable" if kind == "sin_historial_sectorial_utilizable"
                else "historial sectorial parcial (menos de la mitad utilizable)")
        return {"code": code, "label": f"«{_source_label(src)}»: {what} en {_years(yrs)}."}
    return {"code": code, "label": code.replace("_", " ").capitalize() + "."}


def state_info(state: str | None) -> dict:
    s = STATES.get(state or "", {"label": state or "sin estado", "kind": "desconocido", "summary": ""})
    return {"state": state, "state_label": s["label"], "state_kind": s["kind"], "summary": s["summary"]}


def legend() -> list[dict]:
    return [{"state": k, "label": STATES[k]["label"], "kind": STATES[k]["kind"], "summary": STATES[k]["summary"]} for k in LEGEND]


def in_composite(m: dict | None = None) -> bool:
    m = m or RISK.methodology()
    return any(INDICATOR in inds for inds in m["composite"]["families"].values())


def published() -> bool:
    """True si la migración 0013 está aplicada y las vistas públicas de R011 v2 están pobladas."""
    r = fetch_one("SELECT c.relispopulated AS ok FROM pg_class c WHERE c.oid = to_regclass('mv_risk_r011_v2_run')")
    return bool(r and r["ok"])


def _coverage(level: str | None, reasons: list[str] | None) -> dict:
    return {"level": level, "label": COVERAGE.get(level or "", "no evaluada"), "reasons": [explain_reason(x) for x in reasons or []]}


def _supplier_names(keys: list[str]) -> dict[str, str | None]:
    """Proveedores publicados (mv_supplier) y su nombre más frecuente. Los no publicados no se nombran."""
    if not keys:
        return {}
    rows = fetch_all("""SELECT s.id, (SELECT n.name FROM mv_supplier_name n WHERE n.supplier_id = s.id ORDER BY n.n DESC, n.name LIMIT 1) AS name
                        FROM mv_supplier s WHERE s.id = ANY(%(k)s)""", {"k": keys})
    return {r["id"]: r["name"] for r in rows}


def _antecedents(items: list[dict] | None) -> list[dict]:
    items = items or []
    ids = [a["process_id"] for a in items if a.get("process_id")]
    pub = {r["id"] for r in fetch_all("SELECT id FROM mv_process WHERE id = ANY(%(ids)s)", {"ids": ids})} if ids else set()
    out = []
    for a in items:
        ok = a.get("process_id") in pub
        out.append(policy.project("risk_r011_v2_antecedent", {
            "ref_date": a.get("ref_date"), "same_buyer": bool(a.get("same_buyer")), "same_cpv": bool(a.get("same_cpv")),
            "published": ok, "process_id": a["process_id"] if ok else None,     # solo procesos publicables
            "source_label": _source_label(a.get("source_id")) if ok else None}))
    return out


def supplier_view(row: dict, names: dict[str, str | None]) -> dict:
    key = row.get("supplier_key")
    is_pub = bool(row.get("identified")) and key in names
    hist = None
    if row.get("identified"):
        hist = {"prior_total": row.get("prior_total"), "prior_same_buyer": max(row.get("prior_same_body") or 0, row.get("prior_same_buyer") or 0),
                "prior_same_cpv": row.get("prior_same_cpv"), "prior_without_cpv": (row.get("prior_total") or 0) - (row.get("prior_cpv_known") or 0)}
    ants = _antecedents(row.get("antecedents"))
    return policy.project("risk_r011_v2_supplier", {
        "position": row.get("ord"), "supplier_id": refs.to_ref(key) if is_pub else None, "name": names.get(key) if is_pub else None,
        "published": is_pub, "identified": bool(row.get("identified")), "is_ute": bool(row.get("is_ute")),
        **state_info(row.get("state")), "reasons": [explain_reason(x) for x in row.get("reasons") or []],
        "history": hist, "antecedents": ants, "antecedents_total": row.get("antecedents_total"), "antecedents_shown": len(ants)})


def process_r011(pid: str) -> dict:
    st = RISK.feature_status()
    m = RISK.methodology()
    ind = m["indicators"].get(INDICATOR, {})
    base = {"indicator": INDICATOR, "name": NAME, "version": VERSION, "publication_status": st, "disclaimer": DISCLAIMER,
            "candidate_only": bool(ind.get("candidate_only", False)), "included_in_composite": in_composite(m),
            "independence_note": INDEPENDENCE, "interpretation": INTERPRETATION, "legend": legend(),
            "verified_available": False, "verified_note": VERIFIED_NOTE}
    if st not in ("AUTORIZADO", "VISTA_PREVIA_INTERNA"):
        return {**base, "available": False, "message": "El análisis de señales de riesgo no se publica hasta superar la validación metodológica y jurídica."}
    if st == "VISTA_PREVIA_INTERNA" and config.EXTERNAL_PUBLICATION:
        raise PermissionError("vista previa interna no disponible con publicación externa")
    if not published():
        return {**base, "available": False,
                "message": "R011 v2 todavía no se ha publicado en la capa de consulta (pendiente de ejecutar risk/r011_v2/publish.py)."}
    run = fetch_one("SELECT run_id AS id, version, buyer_rule, fingerprint, computed_at, attestations FROM mv_risk_r011_v2_run")
    row = fetch_one("SELECT * FROM mv_risk_r011_v2 WHERE process_id = %(id)s", {"id": pid})
    if not run or not row:
        return {**base, "available": False, "run": run, "message": "Este expediente no figura en la ejecución de R011 v2 publicada."}
    sups = fetch_all("SELECT * FROM mv_risk_r011_v2_supplier WHERE process_id = %(id)s ORDER BY ord", {"id": pid})
    names = _supplier_names([s["supplier_key"] for s in sups if s["identified"] and s["supplier_key"]])
    proc = policy.project("risk_r011_v2", {
        **state_info(row["state"]), "reasons": [explain_reason(x) for x in row["reasons"] or []], "v1_status": row["v1_status"],
        "ref_date": row["ref_date"], "window": {"start": row["window_start"], "end": row["ref_date"]} if row["window_start"] else None,
        "buyer": {"basis": row["buyer_basis"], "basis_label": BUYER_BASIS.get(row["buyer_basis"] or ""),
                  "coverage": _coverage(row["buyer_coverage"], row["buyer_coverage_reasons"])} if row["buyer_coverage"] else None,
        "sector": {"coverage": _coverage(row["sector_coverage"], row["sector_coverage_reasons"])} if row["sector_coverage"] else None,
        "n_suppliers": row["n_suppliers"], "n_identified": row["n_identified"]})
    return {**base, "available": True, "preview": st == "VISTA_PREVIA_INTERNA",
            "run": {**run, "buyer_rule_label": "DIR3 estricto: mismo NIF y misma entidad DIR3 acreditada en la fuente"},
            "process": proc, "suppliers": [supplier_view(s, names) for s in sups]}
