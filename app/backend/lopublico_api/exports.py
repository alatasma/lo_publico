"""Exportación de resultados del IRC (fase 6, entrega 4): expediente individual (PDF), selección o búsqueda (CSV, XLSX, PDF) y
análisis por órgano (CSV, XLSX, PDF).

Privacidad y seguridad:
- Solo expedientes publicados (vistas mv_*) y solo campos autorizados por la política (policy.project 'process').
- Ningún dato de proveedor: ni nombres, ni NIF, ni claves internas, ni referencias. Las evidencias del IRC no contienen datos de
  proveedores (comprobado en la entrega 2) y además se filtran.
- Límites: selección ≤ MAX_IDS expedientes; búsqueda y tabla de órgano ≤ config.EXPORT_MAX_ROWS (descargas masivas deshabilitadas
  por la política); PDF de tablas ≤ MAX_PDF_ROWS filas; ≤ RATE_MAX exportaciones por minuto.
- Registro: cada exportación se anota en data/app-run/exports.jsonl (0600) con su identificador, fecha, tipo, formato, filtros,
  expedientes, huella SHA-256 del fichero, ejecución, versión de metodología y de política. El identificador figura en el documento.
- Mismo control de publicación que el resto del IRC (lo aplica main.py) y aviso de vista previa interna en todos los documentos.
No recalcula el IRC: todo procede de la ejecución vigente."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import secrets
import threading
import time
from datetime import datetime, timezone
from typing import Any

from . import config, policy
from . import risk as RISK
from . import risk_explain as X
from .db import fetch_all, fetch_one
from .services import export_attribution, source_label

MAX_IDS = 100
MAX_PDF_ROWS = 200
RATE_MAX, RATE_WINDOW = 30, 60.0
from .auth import STATE_DIR
LOG_FILE = STATE_DIR / "app-run" / "exports.jsonl"
_rate: dict[str, list[float]] = {}
_lock = threading.Lock()
# Claves internas de proveedor o campos de proveedor. Los DNI/NIE en texto libre ya los enmascara la política (policy.mask_text).
SUPPLIER_PAT = re.compile(r"sup:(nif|name|pseudo)|\"(tax_id|supplier_id|suppliers_links|suppliers_preview)\"")
STATUS_ES = {"activada": "Señal", "no_activada": "Sin señal", "no_evaluable": "No evaluable"}
PRIVACY_NOTE = ("Sin datos de proveedores: la exportación no incluye nombres, NIF ni identificadores de adjudicatarios. Solo contiene "
                "expedientes y campos autorizados por la política de publicación.")
INTERPRETATION = ("El IRC mide concentración de señales estadísticas observables en un expediente. No es una probabilidad, no determina "
                  "ilegalidad, fraude ni corrupción y no sustituye una investigación, una auditoría ni una resolución judicial. Todas las "
                  "reglas son experimentales. Un indicador no evaluable no cuenta como cero.")


class RateLimited(Exception):
    pass


class TooLarge(ValueError):
    pass


# ---------------------------------------------------------------- control y registro

def check_rate(user: str = "anon") -> None:
    """Límite por usuario: RATE_MAX exportaciones por RATE_WINDOW segundos."""
    now = time.time()
    with _lock:
        q = _rate.setdefault(user, [])
        while q and now - q[0] > RATE_WINDOW:
            q.pop(0)
        if len(q) >= RATE_MAX:
            raise RateLimited(f"Máximo {RATE_MAX} exportaciones por minuto.")
        q.append(now)


def new_export_id() -> str:
    return "EXP-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(3).upper()


def context(preview: bool) -> dict:
    m = RISK.methodology()
    run = fetch_one("SELECT run_id, methodology_version, finished_at FROM mv_risk_run")
    return {"run": run, "methodology": m, "methodology_version": m["methodology_version"],
            "traceability": X.traceability(run, m, preview), "policy_version": policy.load()["version"],
            "publication_status": RISK.feature_status(), "preview": preview,
            "generated_at": datetime.now(timezone.utc).astimezone().strftime("%d/%m/%Y %H:%M"),
            "generated_iso": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def log_export(entry: dict) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(LOG_FILE, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")


def finish(payload: bytes, *, export_id: str, kind: str, fmt: str, filters: dict, ids: list[str], truncated: bool,
           ctx: dict) -> bytes:
    from . import audit
    from .auth import CURRENT
    user = (CURRENT.get() or {}).get("username")
    audit.record("exportacion", user=user, export_id=export_id, kind=kind, format=fmt, n_rows=len(ids), truncated=truncated)
    log_export({"export_id": export_id, "at": ctx["generated_iso"], "user": user, "kind": kind, "format": fmt, "filters": filters,
                "n_rows": len(ids), "truncated": truncated, "process_ids": ids[: config.EXPORT_MAX_ROWS],
                "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload),
                "run_id": (ctx["run"] or {}).get("run_id"), "methodology_version": ctx["methodology_version"],
                "policy_version": ctx["policy_version"], "publication_status": ctx["publication_status"]})
    return payload


# ---------------------------------------------------------------- datos

PROC_COLS = "p.id, p.source, p.region_code, p.file_number, p.title, p.contracting_body_id, p.contracting_body_name, p.contract_type, " \
            "p.procedure, p.status, p.is_minor, p.reference_date, p.reference_date_basis, p.original_url, p.budget_tax_exclusive"


def rows_for_ids(ids: list[str]) -> list[dict]:
    """Filas de expediente con su resultado del IRC, en el orden de `ids`. Solo expedientes publicados con resultado."""
    if not ids:
        return []
    base = fetch_all(f"""SELECT {PROC_COLS}, s.calculable, s.irc, s.families_evaluable, s.n_activated, s.n_not_activated,
                                s.n_not_evaluable, s.data_quality, s.activated, s.not_evaluable_data, s.not_applicable
                         FROM mv_risk_summary s JOIN mv_process p ON p.id = s.process_id WHERE s.process_id = ANY(%(ids)s)""",
                     {"ids": ids})
    sig: dict[str, dict] = {}
    for r in fetch_all("""SELECT process_id, indicator, status, intensity, reason FROM mv_risk_signal
                          WHERE process_id = ANY(%(ids)s)""", {"ids": ids}):
        sig.setdefault(r["process_id"], {})[r["indicator"]] = r
    by = {}
    for r in base:
        proc = policy.project("process", {k: r[k] for k in ("id", "source", "region_code", "file_number", "title", "contracting_body_id",
                                                             "contracting_body_name", "contract_type", "procedure", "status", "is_minor",
                                                             "reference_date", "reference_date_basis", "original_url",
                                                             "budget_tax_exclusive")})
        cov = bool(r["calculable"] and (r["families_evaluable"] or 0) >= 3 and float(r["data_quality"] or 0) >= 0.5)
        by[r["id"]] = {**proc, "source_label": source_label(r["source"], r["source"]),
                       "irc": float(r["irc"]) if r["calculable"] and r["irc"] is not None else None, "calculable": r["calculable"],
                       "reliability": None if not r["calculable"] else ("media" if cov else "baja"),
                       "families_evaluable": r["families_evaluable"], "coverage_ok": cov,
                       "data_quality": float(r["data_quality"]) if r["data_quality"] is not None else None,
                       "n_activated": r["n_activated"], "n_not_activated": r["n_not_activated"], "n_not_evaluable": r["n_not_evaluable"],
                       "activated": list(r["activated"] or []), "not_evaluable_data": list(r["not_evaluable_data"] or []),
                       "not_applicable": list(r["not_applicable"] or []), "signals": sig.get(r["id"], {})}
    return [by[i] for i in ids if i in by]


def ids_for_filters(where: str, params: dict, order: str, limit: int) -> tuple[list[str], int]:
    total = fetch_one(f"SELECT count(*) n FROM mv_risk_summary s WHERE {where}", params)["n"]
    ids = [r["process_id"] for r in fetch_all(f"SELECT s.process_id FROM mv_risk_summary s WHERE {where} ORDER BY {order} LIMIT %(lim)s",
                                              {**params, "lim": limit})]
    return ids, total


def assert_no_supplier_data(obj: Any) -> None:
    """Defensa en profundidad: ningún texto exportado puede contener claves de proveedor ni patrones de NIF."""
    txt = json.dumps(obj, ensure_ascii=False, default=str)
    if SUPPLIER_PAT.search(txt):
        raise PermissionError("la exportación contendría datos de proveedor")


# ---------------------------------------------------------------- formato común

def _num(v, d=1):
    if v is None:
        return ""
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _bool(v):
    return "" if v is None else ("Sí" if v else "No")


def _date(v):
    return v.strftime("%d/%m/%Y") if hasattr(v, "strftime") else (v or "")


def ficha_url(pid: str) -> str:
    from urllib.parse import quote
    return f"http://127.0.0.1:3000/contratos/{quote(pid, safe='')}"


def process_columns(ind_ids: list[str]) -> list[tuple[str, str]]:
    cols = [("id", "Identificador del expediente"), ("file_number", "Nº de expediente"), ("title", "Objeto"),
            ("contracting_body_name", "Órgano de contratación"), ("tipo", "Tipo de expediente"), ("contract_type", "Tipo de contrato"),
            ("procedure", "Procedimiento"), ("reference_date", "Fecha de referencia"), ("reference_date_basis", "Base de la fecha"),
            ("source_label", "Fuente"), ("irc", "IRC (0-100)"), ("calculable", "Índice calculable"), ("reliability", "Fiabilidad"),
            ("families_evaluable", "Familias evaluables (de 6)"), ("coverage_ok", "Cobertura suficiente"), ("data_quality", "Calidad de datos"),
            ("n_activated", "Indicadores con señal"), ("n_not_activated", "Indicadores sin señal"),
            ("n_not_evaluable", "Indicadores no evaluables"), ("activated", "Señales"), ("not_evaluable_data", "No evaluables por falta de datos"),
            ("not_applicable", "No aplica")]
    for i in ind_ids:
        cols += [(f"{i}_status", f"{i} estado"), (f"{i}_intensity", f"{i} intensidad")]
    cols += [("ficha", "Ficha en LO PÚBLICO"), ("original_url", "Registro en la fuente")]
    return [c for c in cols if c[0] not in ("original_url",) or "original_url" in policy.allowed_fields("process")]


def flat_row(r: dict, ind_ids: list[str]) -> dict:
    out = {**r, "tipo": "Contrato menor" if r.get("is_minor") else ("Licitación" if r.get("is_minor") is False else ""),
           "activated": ", ".join(r["activated"]), "not_evaluable_data": ", ".join(r["not_evaluable_data"]),
           "not_applicable": ", ".join(r["not_applicable"]), "ficha": ficha_url(r["id"])}
    for i in ind_ids:
        s = r["signals"].get(i) or {}
        out[f"{i}_status"] = STATUS_ES.get(s.get("status"), "")
        out[f"{i}_intensity"] = s.get("intensity")
    return out


# ---------------------------------------------------------------- CSV (Excel en español: UTF-8 con BOM, ';' y coma decimal)

def to_csv(rows: list[dict], cols: list[tuple[str, str]], meta_lines: list[str]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
    w.writerow([label for _, label in cols])
    for r in rows:
        line = []
        for k, _ in cols:
            v = r.get(k)
            if isinstance(v, bool):
                v = _bool(v)
            elif isinstance(v, float):
                v = _num(v, 3 if k.endswith("_intensity") or k == "data_quality" else 1).replace(".", "")
            elif hasattr(v, "strftime"):
                v = _date(v)
            line.append("" if v is None else v)
        w.writerow(line)
    w.writerow([])
    for m in meta_lines:
        w.writerow([f"# {m}"])
    return ("﻿" + buf.getvalue()).encode("utf-8")


# ---------------------------------------------------------------- XLSX

def _xlsx():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    return Workbook, Alignment, Font, PatternFill, get_column_letter


def xlsx_sheet(wb, title: str, header: list[str], rows: list[list], widths: list[int] | None = None, number_formats: dict | None = None,
               links: dict | None = None):
    _, Alignment, Font, PatternFill, gcl = _xlsx()
    ws = wb.create_sheet(title=title[:31])
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3A33")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append([_xcell(v) for v in r])
    ws.freeze_panes = "A2"
    if rows:
        ws.auto_filter.ref = f"A1:{gcl(len(header))}{len(rows) + 1}"
    for i, w in enumerate(widths or [], 1):
        ws.column_dimensions[gcl(i)].width = w
    for col, fmt in (number_formats or {}).items():
        for cell in ws[gcl(col)][1:]:
            cell.number_format = fmt
    for col in (links or {}):
        for cell in ws[gcl(col)][1:]:
            if cell.value:
                cell.hyperlink = cell.value
                cell.font = Font(color="0B6E4F", underline="single")
    return ws


def _xcell(v):
    if isinstance(v, datetime):
        return v.astimezone().strftime("%d/%m/%Y %H:%M") if v.tzinfo else v
    if isinstance(v, bool):
        return _bool(v)
    if isinstance(v, (list, tuple)):
        return ", ".join(map(str, v))
    if isinstance(v, dict):
        return json.dumps(v, ensure_ascii=False, default=str)
    return v


def xlsx_text_sheet(wb, title: str, pairs: list[tuple[str, Any]]):
    _, Alignment, Font, _, _ = _xlsx()
    ws = wb.create_sheet(title=title[:31])
    for k, v in pairs:
        ws.append([k, _xcell(v)])
        ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
        ws.cell(row=ws.max_row, column=2).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 110
    return ws


def methodology_sheet(wb, ctx: dict):
    m, t = ctx["methodology"], ctx["traceability"]
    mt = X.maturity()
    xlsx_text_sheet(wb, "Metodología", [
        ("Índice", "Índice de Riesgo en la Contratación (IRC)"), ("Versión de la metodología", ctx["methodology_version"]),
        ("Estado", "Experimental: todas las reglas son experimentales. " + (mt.get("composite") or {}).get("note", "")),
        ("Interpretación", INTERPRETATION), ("Cálculo", m["composite"]["score"]),
        ("Agregación por familia", "Cuenta la señal más intensa de cada familia; pesos iguales; un indicador no evaluable no cuenta como cero."),
        ("Mínimo de familias evaluables", m["composite"]["min_evaluable_families"]),
        ("Cobertura suficiente", "Índice calculable, ≥ 3 familias evaluables y calidad de datos ≥ 0,5."),
        ("Ejecución", (ctx["run"] or {}).get("run_id")), ("Calculada el", (ctx["run"] or {}).get("finished_at")),
        ("Huella de la metodología", t["methodology_sha256_current"]), ("Huella del código de reglas", t["code_sha256_current"]),
        ("Integridad frente a la ejecución", "correcta" if t["integrity_ok"] else "CON DISCREPANCIAS"),
    ])
    rows = []
    for k, d in m["indicators"].items():
        e = X.indicator_explanation(k, m)
        fam = next((f for f, inds in m["composite"]["families"].items() if k in inds), "")
        rows.append([k, d["name"], fam, e["level_label"], d["definition"], d["activation_threshold"], d["comparison_group"],
                     d["limitations"], e["validation_note"]])
    xlsx_sheet(wb, "Indicadores (definición)", ["Indicador", "Nombre", "Familia", "Nivel", "Qué mide", "Cuándo se activa",
                                                 "Con qué se compara", "Limitaciones", "Estado de validación"], rows,
               widths=[10, 30, 16, 16, 60, 40, 40, 60, 60])


def attribution_sheet(wb, att: list[dict]):
    xlsx_sheet(wb, "Fuentes y atribución", ["Fuente", "Filas", "Atribución obligatoria", "Licencia", "Ficha de origen", "Descargado desde",
                                            "Descargado hasta"],
               [[a["label"], a["rows"], a["attribution"], a["license"], a["landing"], a["acquired_from"], a["acquired_to"]] for a in att],
               widths=[40, 8, 80, 40, 50, 14, 14])


def export_sheet(wb, export_id: str, ctx: dict, kind: str, filters: dict, n: int, total: int | None, truncated: bool, limit_note: str):
    xlsx_text_sheet(wb, "Exportación", [
        ("Identificador de exportación", export_id), ("Generada", ctx["generated_at"]), ("Tipo", kind),
        ("Filtros", ", ".join(f"{k}={v}" for k, v in filters.items() if v not in (None, "", [])) or "ninguno"),
        ("Expedientes exportados", n), ("Expedientes que cumplen los filtros", total if total is not None else n),
        ("Recortada", "Sí: " + limit_note if truncated else "No"),
        ("Estado de publicación del IRC", ctx["publication_status"] + (" — VISTA PREVIA INTERNA, NO PUBLICABLE" if ctx["preview"] else "")),
        ("Política de publicación", ctx["policy_version"]), ("Privacidad", PRIVACY_NOTE),
        ("Registro", "Esta exportación queda registrada (identificador, fecha, filtros, expedientes y huella del fichero)."),
    ])


def save_xlsx(wb) -> bytes:
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------- constructores

def meta_lines(export_id: str, ctx: dict, kind: str, filters_text: str, n: int, total: int, truncated_note: str | None,
               att: list[dict]) -> list[str]:
    lines = [f"LO PÚBLICO — {kind}. Identificador de exportación: {export_id}. Generada: {ctx['generated_at']}.",
             f"Filtros o selección: {filters_text}. Expedientes exportados: {n} de {total}." + (f" {truncated_note}" if truncated_note else ""),
             f"IRC: metodología {ctx['methodology_version']} (todas las reglas experimentales); ejecución {(ctx['run'] or {}).get('run_id')}; "
             f"política de publicación {ctx['policy_version']}; estado {ctx['publication_status']}"
             + (" — VISTA PREVIA INTERNA, NO PUBLICABLE." if ctx["preview"] else "."),
             INTERPRETATION, PRIVACY_NOTE,
             "Formato: separador punto y coma, coma decimal, UTF-8. Estados por indicador: Señal / Sin señal / No evaluable.",
             "Fuentes y atribución obligatoria:"]
    lines += [f"- {a['label']} ({a['rows']} expedientes): {a['attribution']} | Licencia: {a['license']} | Ficha: {a['landing'] or 'no indicada'}"
              for a in att]
    return lines


def selection_payload(fmt: str, rows: list[dict], *, export_id: str, ctx: dict, kind: str, title: str, filters: dict, filters_text: str,
                      total: int, truncated_note: str | None) -> bytes:
    ind_ids = list(ctx["methodology"]["indicators"])
    att = export_attribution(rows)
    assert_no_supplier_data([{k: v for k, v in r.items() if k != "signals"} for r in rows])
    flat = [flat_row(r, ind_ids) for r in rows]
    cols = process_columns(ind_ids)
    if fmt == "csv":
        return to_csv(flat, cols, meta_lines(export_id, ctx, kind, filters_text, len(rows), total, truncated_note, att))
    if fmt == "xlsx":
        Workbook = _xlsx()[0]
        wb = Workbook()
        wb.remove(wb.active)
        keys = [k for k, _ in cols]
        widths = {"id": 30, "file_number": 22, "title": 60, "contracting_body_name": 40, "ficha": 40, "original_url": 40}
        xlsx_sheet(wb, "Expedientes", [l for _, l in cols], [[_xcell(r.get(k)) if not hasattr(r.get(k), "strftime") else r.get(k) for k in keys] for r in flat],
                   widths=[widths.get(k, 14) for k in keys],
                   number_formats={keys.index("irc") + 1: "0.0", keys.index("data_quality") + 1: "0.0%",
                                   **{keys.index(f"{i}_intensity") + 1: "0.000" for i in ind_ids},
                                   keys.index("reference_date") + 1: "dd/mm/yyyy"},
                   links={keys.index("ficha") + 1: True})
        names = {k: d["name"] for k, d in ctx["methodology"]["indicators"].items()}
        long = [[r["id"], r.get("file_number"), i, names[i], STATUS_ES.get((r["signals"].get(i) or {}).get("status"), ""),
                 (r["signals"].get(i) or {}).get("intensity"), (r["signals"].get(i) or {}).get("reason")] for r in rows for i in ind_ids]
        xlsx_sheet(wb, "Indicadores por expediente", ["Identificador", "Nº de expediente", "Indicador", "Nombre", "Estado", "Intensidad", "Motivo"],
                   long, widths=[30, 22, 10, 30, 14, 11, 90], number_formats={6: "0.000"})
        calc = [r["irc"] for r in rows if r["irc"] is not None]
        summ = [["Expedientes", len(rows)], ["Que cumplen los filtros", total], ["Con índice calculable", len(calc)],
                ["Con al menos una señal", sum(1 for r in rows if r["n_activated"])], ["Con varias señales", sum(1 for r in rows if r["n_activated"] >= 2)],
                ["Con cobertura suficiente", sum(1 for r in rows if r["coverage_ok"])],
                ["IRC medio (calculables)", round(sum(calc) / len(calc), 1) if calc else None]]
        summ += [[f"{i} {names[i]} · con señal", sum(1 for r in rows if (r["signals"].get(i) or {}).get("status") == "activada")] for i in ind_ids]
        xlsx_sheet(wb, "Resumen", ["Medida", "Valor"], summ, widths=[50, 16])
        methodology_sheet(wb, ctx)
        attribution_sheet(wb, att)
        export_sheet(wb, export_id, ctx, kind, filters, len(rows), total, bool(truncated_note), truncated_note or "")
        wb.move_sheet("Resumen", offset=-2)
        return save_xlsx(wb)
    from . import exports_pdf
    pdf_rows = rows[:MAX_PDF_ROWS]
    note = truncated_note
    if len(rows) > MAX_PDF_ROWS:
        note = (note + " " if note else "") + f"El PDF muestra los primeros {MAX_PDF_ROWS} expedientes; use CSV o XLSX para la lista completa ({len(rows)})."
    return exports_pdf.selection_report(title, kind, pdf_rows, ctx, export_id, filters_text, total, note, att, ind_ids)


def body_payload(fmt: str, body: dict, a: dict, rows: list[dict], *, export_id: str, ctx: dict, period_text: str, total_rows: int,
                 truncated_note: str | None, filters: dict) -> bytes:
    ind_ids = list(ctx["methodology"]["indicators"])
    names = {k: d["name"] for k, d in ctx["methodology"]["indicators"].items()}
    att = export_attribution(rows) if rows else []
    assert_no_supplier_data([a, [{k: v for k, v in r.items() if k != "signals"} for r in rows]])
    kind = f"Análisis por órgano: {body['name']}"
    if fmt == "csv":
        flat = [flat_row(r, ind_ids) for r in rows]
        lines = meta_lines(export_id, ctx, kind, f"órgano {body['name']}; periodo {period_text}", len(rows), total_rows, truncated_note, att)
        lines.insert(2, f"Resumen del órgano: {a['processes']} expedientes (volumen, no riesgo); {a['signals']} señales; {a['with_signal']} con señal; "
                        f"IRC medio {_num(a['irc_mean'])} y mediano {_num(a['irc_p50'])}; {a['not_calculable']} no calculables; "
                        f"indicadores evaluables {_num(100 * a['evaluable_indicator_share'])} %. No es una clasificación de órganos.")
        return to_csv(flat, process_columns(ind_ids), lines)
    if fmt == "xlsx":
        Workbook = _xlsx()[0]
        wb = Workbook()
        wb.remove(wb.active)
        xlsx_text_sheet(wb, "Resumen", [
            ("Órgano", body["name"]), ("Fuentes", ", ".join(body.get("source_labels") or [])), ("Periodo analizado", period_text),
            ("Interpretación", "No es una clasificación de órganos. " + a["notes"]["no_ranking"] + " " + a["notes"]["volume"]),
            ("Expedientes (volumen; no indica riesgo)", a["processes"]), ("Señales", a["signals"]), ("Expedientes con señal", a["with_signal"]),
            ("Expedientes sin señal", a["without_signal"]), ("Expedientes con varias señales", a["with_multiple_signals"]),
            ("Indicadores evaluables (%)", round(100 * a["evaluable_indicator_share"], 1)), ("Expedientes con cobertura suficiente", a["coverage_ok"]),
            ("IRC medio (calculables)", a["irc_mean"]), ("IRC mediano (calculables)", a["irc_p50"]), ("IRC percentil 90", a["irc_p90"]),
            ("Expedientes con IRC no calculable", a["not_calculable"]), ("Contribución", a["notes"]["contribution"])])
        xlsx_sheet(wb, "Distribución IRC", ["Desde", "Hasta", "Expedientes"], [[b["from"], b["to"], b["n"]] for b in a["bins"]], widths=[10, 10, 14])
        xlsx_sheet(wb, "Cobertura", ["Familias evaluables (de 6)", "Expedientes"], [[b["families"], b["n"]] for b in a["by_families_evaluable"]], widths=[26, 14])
        xlsx_sheet(wb, "Evolución anual", ["Año", "Expedientes", "Con señal", "Señales", "Cobertura suficiente", "IRC medio", "IRC mediano", "No calculables"],
                   [[y["year"] or "sin fecha", y["processes"], y["with_signal"], y["signals"], y["coverage_ok"], y["irc_mean"], y["irc_p50"],
                     y["processes"] - y["calculable"]] for y in a["by_year"]], widths=[10, 12, 12, 10, 18, 11, 12, 14])
        contrib = {c["id"]: c for c in a["contributions"]}
        xlsx_sheet(wb, "Indicadores", ["Indicador", "Nombre", "Con señal", "Evaluados", "Frecuencia", "Faltan datos", "% faltan datos", "No aplica",
                                       "Determina su familia", "Puntos de IRC", "% de los puntos"],
                   [[i["id"], names[i["id"]], i["activated"], i["evaluated"], i["activation_rate"], i["not_evaluable_data"], i["missing_data_rate"],
                     i["not_applicable"], contrib[i["id"]]["n_determines_family"], contrib[i["id"]]["points"], contrib[i["id"]]["share_of_points"]]
                    for i in a["indicators"]], widths=[10, 30, 11, 11, 11, 12, 13, 11, 18, 13, 14],
                   number_formats={5: "0.0%", 7: "0.0%", 11: "0.0%"})
        yrows = [[y["year"] or "sin fecha", i["id"], i["activated"], i["evaluated"], i["activation_rate"], i["not_evaluable_data"]]
                 for y in a["by_year"] for i in y["indicators"]]
        xlsx_sheet(wb, "Indicadores por año", ["Año", "Indicador", "Con señal", "Evaluados", "Frecuencia", "Faltan datos"], yrows,
                   widths=[10, 10, 11, 11, 11, 12], number_formats={5: "0.0%"})
        xlsx_sheet(wb, "Por tipo de expediente", ["Tipo de expediente", "Tipo de contrato", "Expedientes", "Con señal", "Señales", "IRC medio",
                                                  "Señales por indicador"],
                   [["Contrato menor" if t["is_minor"] else "Licitación" if t["is_minor"] is False else "Sin clasificar", t["contract_type"],
                     t["processes"], t["with_signal"], t["signals"], t["irc_mean"], t["activations"]] for t in a["by_type"]],
                   widths=[18, 26, 12, 11, 10, 10, 60])
        flat = [flat_row(r, ind_ids) for r in rows]
        cols = process_columns(ind_ids)
        keys = [k for k, _ in cols]
        xlsx_sheet(wb, "Expedientes", [l for _, l in cols], [[_xcell(r.get(k)) if not hasattr(r.get(k), "strftime") else r.get(k) for k in keys] for r in flat],
                   widths=[{"id": 30, "title": 60, "contracting_body_name": 40, "ficha": 40}.get(k, 14) for k in keys],
                   number_formats={keys.index("irc") + 1: "0.0", keys.index("reference_date") + 1: "dd/mm/yyyy"}, links={keys.index("ficha") + 1: True})
        methodology_sheet(wb, ctx)
        attribution_sheet(wb, att)
        export_sheet(wb, export_id, ctx, kind, filters, len(rows), total_rows, bool(truncated_note), truncated_note or "")
        return save_xlsx(wb)
    from . import exports_pdf
    pdf_rows = rows[:MAX_PDF_ROWS]
    note = truncated_note
    if len(rows) > MAX_PDF_ROWS:
        note = (note + " " if note else "") + f"El PDF muestra los primeros {MAX_PDF_ROWS} expedientes; use CSV o XLSX para la lista completa."
    return exports_pdf.body_report(body, a, pdf_rows, ctx, export_id, period_text, total_rows, note, att, names)
