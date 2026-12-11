"""Informes PDF del IRC (fase 6, entrega 4) con reportlab: portada, aviso de vista previa, metodología, tablas legibles, notas,
pie con identificador de exportación y paginación. Fuentes estándar (Helvetica, WinAnsi): sin dependencias de ficheros de fuente."""
from __future__ import annotations

import io
import re
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (KeepTogether, LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

from . import risk_explain as X
from .exports import INTERPRETATION, PRIVACY_NOTE, STATUS_ES, _date, _num

INK = colors.HexColor("#1A1A1A")
ACCENT = colors.HexColor("#0B5D4B")
WARN = colors.HexColor("#9A3412")
SOFT = colors.HexColor("#F2EFE8")
RULE = colors.HexColor("#C9C4B8")
GREY = colors.HexColor("#5F5B53")

_ss = getSampleStyleSheet()
S = {
    "cover_title": ParagraphStyle("ct", parent=_ss["Title"], fontName="Helvetica-Bold", fontSize=24, leading=29, alignment=TA_LEFT, textColor=INK),
    "cover_sub": ParagraphStyle("cs", parent=_ss["Normal"], fontName="Helvetica", fontSize=13, leading=17, textColor=GREY),
    "h1": ParagraphStyle("h1", parent=_ss["Heading1"], fontName="Helvetica-Bold", fontSize=15, leading=19, spaceBefore=10, spaceAfter=6, textColor=INK,
                         keepWithNext=1),
    "h2": ParagraphStyle("h2", parent=_ss["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, leading=15, spaceBefore=8, spaceAfter=4, textColor=INK,
                         keepWithNext=1),
    "note": ParagraphStyle("n", parent=_ss["Normal"], fontName="Helvetica", fontSize=8, leading=10.5, textColor=GREY, keepWithNext=1),
    "body": ParagraphStyle("b", parent=_ss["Normal"], fontName="Helvetica", fontSize=9.5, leading=13, textColor=INK),
    "small": ParagraphStyle("s", parent=_ss["Normal"], fontName="Helvetica", fontSize=8, leading=10.5, textColor=GREY),
    "cell": ParagraphStyle("c", parent=_ss["Normal"], fontName="Helvetica", fontSize=7.6, leading=9.4, textColor=INK),
    "cellb": ParagraphStyle("cb", parent=_ss["Normal"], fontName="Helvetica-Bold", fontSize=7.6, leading=9.4, textColor=colors.white),
    "warn": ParagraphStyle("w", parent=_ss["Normal"], fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=WARN),
    "big": ParagraphStyle("big", parent=_ss["Normal"], fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=INK),
}


# Campos de importe en evidencias y comparaciones: euros con dos decimales y formato español (igual que en pantalla).
AMOUNT_KEY = re.compile(r"importe|suma|umbral|presupuesto|amount|budget", re.I)

FAMILY_ES = {"competencia": "Competencia", "concentracion": "Concentración", "importe_umbral": "Importe y umbrales",
             "temporal": "Patrón temporal", "modificaciones": "Modificaciones", "precio": "Precio"}


def _fmt(v: Any) -> str:
    """Texto de celda: booleanos en castellano; enteros de 5 o más cifras con separador de miles (convención española)."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "Sí" if v else "No"
    if isinstance(v, int) and abs(v) >= 10000:
        return _num(v, 0)
    return str(v)


def P(text: Any, style: str = "body") -> Paragraph:
    return Paragraph(escape("" if text is None else str(text)).replace("\n", "<br/>"), S[style])


def _clean(s: str) -> str:
    """Caracteres fuera de WinAnsi que Helvetica no dibuja."""
    return (s or "").replace("≥", ">=").replace("≤", "<=").replace("▲", "").replace("○", "").replace("→", "->").replace("↓", "")


def table(header: list[str], rows: list[list[Any]], widths: list[float], zebra: bool = True, align_right: set[int] | None = None) -> LongTable:
    data = [[Paragraph(escape(_clean(h)), S["cellb"]) for h in header]]
    for r in rows:
        data.append([Paragraph(escape(_clean(_fmt(v))), S["cell"]) for v in r])
    t = LongTable(data, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A33")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LINEBELOW", (0, 0), (-1, -1), 0.3, RULE), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if zebra:
        for i in range(1, len(data)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), SOFT))
    t.setStyle(TableStyle(st))
    return t


def kv(pairs: list[tuple[str, Any]], widths=(5.2 * cm, 11.8 * cm)) -> Table:
    data = [[Paragraph(f"<b>{escape(_clean(k))}</b>", S["cell"]), Paragraph(escape(_clean(_fmt(v))), S["cell"])] for k, v in pairs]
    t = Table(data, colWidths=list(widths))
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.3, RULE),
                           ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    return t


def box(text: str, style: str = "body", color=INK, bg=colors.white) -> Table:
    t = Table([[Paragraph(escape(_clean(text)), S[style])]], colWidths=["100%"])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.2, color), ("BACKGROUND", (0, 0), (-1, -1), bg),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def _decorate(title: str, export_id: str, preview: bool):
    def on_page(canvas, doc):
        canvas.saveState()
        w, h = doc.pagesize
        if preview:
            canvas.setFillColor(WARN)
            canvas.setFont("Helvetica-Bold", 8)
            canvas.drawString(doc.leftMargin, h - 1.1 * cm, "VISTA PREVIA INTERNA — NO PUBLICABLE · Índice experimental: no determina irregularidad")
        canvas.setStrokeColor(RULE)
        canvas.line(doc.leftMargin, 1.35 * cm, w - doc.rightMargin, 1.35 * cm)
        canvas.setFillColor(GREY)
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(doc.leftMargin, 0.9 * cm, _clean(f"LO PÚBLICO · {title} · {export_id}"))
        canvas.drawRightString(w - doc.rightMargin, 0.9 * cm, f"Página {doc.page}")
        canvas.restoreState()
    return on_page


def build(story: list, *, title: str, export_id: str, preview: bool, landscape_mode: bool = False) -> bytes:
    buf = io.BytesIO()
    size = landscape(A4) if landscape_mode else A4
    doc = SimpleDocTemplate(buf, pagesize=size, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.7 * cm, bottomMargin=1.8 * cm,
                            title=_clean(title), author="LO PÚBLICO", subject="Índice de Riesgo en la Contratación (experimental)",
                            creator="LO PÚBLICO · exportación " + export_id)
    deco = _decorate(title, export_id, preview)
    doc.build(story, onFirstPage=deco, onLaterPages=deco)
    return buf.getvalue()


def cover(title: str, subtitle: str, ctx: dict, export_id: str, extra: list[tuple[str, Any]] | None = None) -> list:
    out = [Spacer(1, 2.2 * cm), P("LO PÚBLICO · Índice de Riesgo en la Contratación", "small"), Spacer(1, 0.3 * cm),
           Paragraph(escape(_clean(title)), S["cover_title"]), Spacer(1, 0.25 * cm), Paragraph(escape(_clean(subtitle)), S["cover_sub"]),
           Spacer(1, 1.0 * cm)]
    if ctx["preview"]:
        out += [box("VISTA PREVIA INTERNA — NO PUBLICABLE. El IRC está en fase experimental y su publicación no está autorizada.", "warn", WARN,
                    colors.HexColor("#FBEDE6")), Spacer(1, 0.5 * cm)]
    out += [kv([("Generado", ctx["generated_at"]), ("Identificador de exportación", export_id),
                ("Metodología", ctx["methodology_version"] + " (todas las reglas son experimentales)"),
                ("Ejecución del cálculo", (ctx["run"] or {}).get("run_id")), ("Política de publicación", ctx["policy_version"]),
                *(extra or [])]), Spacer(1, 0.6 * cm), box(INTERPRETATION, "body"), Spacer(1, 0.3 * cm), P(PRIVACY_NOTE, "small"),
            PageBreak()]
    return out


def methodology_section(ctx: dict) -> list:
    m, t = ctx["methodology"], ctx["traceability"]
    out = [P("Metodología y trazabilidad", "h1"),
           P("El IRC agrupa los indicadores en seis familias. En cada familia cuenta solo la señal más intensa (las señales de una familia "
             "están correlacionadas y no se suman); todas las familias pesan igual. IRC = 100 × suma de las puntuaciones de las familias "
             "evaluables ÷ número de familias evaluables. Con menos de 2 familias evaluables el índice no se calcula. Un indicador no "
             "evaluable no cuenta como cero. R005 y R007 no están implementados."),
           Spacer(1, 0.2 * cm),
           kv([("Versión de la metodología", ctx["methodology_version"]), ("Ejecución", (ctx["run"] or {}).get("run_id")),
               ("Calculada el", (ctx["run"] or {}).get("finished_at")), ("Huella de la metodología", t["methodology_sha256_current"]),
               ("Huella del código de reglas", t["code_sha256_current"]),
               ("Integridad frente a la ejecución", "correcta (metodología y código idénticos a los del cálculo)" if t["integrity_ok"] else "CON DISCREPANCIAS"),
               ("Estado de publicación", ctx["publication_status"])]),
           Spacer(1, 0.3 * cm), P("Indicadores", "h2")]
    rows = []
    for k, d in m["indicators"].items():
        e = X.indicator_explanation(k, m)
        rows.append([k, d["name"], e["level_label"], d["definition"], e["validation_note"]])
    out.append(table(["Id", "Indicador", "Nivel", "Qué mide", "Estado de validación"], rows, [1.1 * cm, 3.2 * cm, 2.2 * cm, 6 * cm, 5 * cm]))
    return out


def attribution_section(att: list[dict]) -> list:
    if not att:
        return []
    return [P("Fuentes y atribución", "h2"),
            table(["Fuente", "Exp.", "Atribución obligatoria", "Licencia"],
                  [[a["label"], a["rows"], a["attribution"], a["license"]] for a in att], [4.5 * cm, 1.2 * cm, 7.5 * cm, 3.8 * cm], zebra=False)]


# ---------------------------------------------------------------- informe de expediente

def _flat(d: dict | None, prefix: str = "") -> list[tuple[str, str]]:
    out = []
    for k, v in (d or {}).items():
        label = (prefix + k.replace("_", " ")).capitalize()
        if isinstance(v, dict):
            out += _flat(v, prefix + k.replace("_", " ") + " · ")
        elif isinstance(v, list):
            out.append((label, f"{len(v)}: " + ", ".join(map(str, v[:30])) + (" …" if len(v) > 30 else "")))
        elif isinstance(v, bool):
            out.append((label, "Sí" if v else "No"))
        elif isinstance(v, (int, float)) and AMOUNT_KEY.search(k):
            out.append((label, _num(float(v), 2) + " €"))
        elif isinstance(v, float):
            out.append((label, _num(v, 3)))
        else:
            out.append((label, "" if v is None else str(v)))
    return out


def process_report(proc: dict, risk: dict, ctx: dict, export_id: str) -> bytes:
    title = proc.get("title") or "(Sin objeto)"
    story = cover("Informe del expediente", title, ctx, export_id,
                  [("Nº de expediente", proc.get("file_number")), ("Identificador", proc.get("id"))])
    story += [P("1. Identificación del procedimiento", "h1"),
              kv([("Objeto", title), ("Nº de expediente", proc.get("file_number")), ("Órgano de contratación", proc.get("contracting_body_name")),
                  ("Tipo de expediente", "Contrato menor" if proc.get("is_minor") else "Licitación"), ("Tipo de contrato", proc.get("contract_type")),
                  ("Procedimiento", proc.get("procedure")), ("Estado", proc.get("status")),
                  ("Fecha de referencia", f"{_date(proc.get('reference_date'))} ({proc.get('reference_date_basis') or 'base no indicada'})"),
                  ("Presupuesto base sin IVA", (_num(proc["budget_tax_exclusive"], 2) + " €") if proc.get("budget_tax_exclusive") is not None else "No disponible en la fuente"),
                  ("Fuente", proc.get("source_label")), ("Registro en la fuente", proc.get("original_url") or "No disponible"),
                  ("Identificador en LO PÚBLICO", proc.get("id"))])]
    sc, b = risk["score"], risk.get("breakdown") or {}
    story += [P("2. IRC y composición de la puntuación", "h1")]
    irc_txt = _num(sc["irc"], 1) + " / 100" if sc.get("calculable") and sc.get("irc") is not None else "No calculable: información insuficiente"
    story += [Paragraph(escape(irc_txt), S["big"]),
              P(f"{sc.get('reliability_note') or ''} Familias evaluables: {sc['families_evaluable']} de 6 · "
                f"calidad de los datos: {_num(100 * float(sc['data_quality'] or 0), 1)} % · cobertura: {_num(100 * float(sc['coverage'] or 0), 1)} %.", "small"),
              Spacer(1, 0.2 * cm)]
    names = {s["indicator"]: s["name"] for s in risk["activated"] + risk["not_activated"] + risk["not_evaluable"]}
    rows = []
    for f in b.get("families", []):
        inds = "; ".join(f"{i['indicator']} {names.get(i['indicator'], '')}: {STATUS_ES.get(i['status'], i['status'])}"
                         + (f" ({_num(i['value'], 3)})" if i["value"] is not None else "") for i in f["indicators"])
        rows.append([FAMILY_ES.get(f["family"], f["family"]), inds, _num(f["score"], 3) if f["evaluable"] else "no evaluable",
                     f["determined_by"] or "—", (_num(f["points"], 2) + " pt") if f["points"] is not None else "no cuenta"])
    story.append(table(["Familia", "Indicadores y resultado", "Puntuación (0-1)", "Determina", "Aporta"], rows,
                       [2.6 * cm, 8.3 * cm, 2.2 * cm, 1.9 * cm, 2 * cm]))
    if b.get("calculable"):
        story.append(P(f"IRC = 100 × {_num(b['sum_of_family_scores'], 3)} ÷ {b['families_evaluable']} familias evaluables = {_num(b['irc_recomputed'], 1)}. "
                       f"Reconstrucción {'coincidente' if b.get('consistent_with_stored') else 'NO coincidente'} con la puntuación almacenada.", "small"))
    else:
        story.append(P(f"Solo {b.get('families_evaluable')} familias evaluables; hacen falta al menos {b.get('min_evaluable_families')}.", "small"))

    heading = P("3. Indicadores con señal", "h1")
    if not risk["activated"]:
        story += [heading, P("No se ha detectado ninguna señal estadística.")]
    for k, s in enumerate(risk["activated"]):
        e = s.get("explanation") or {}
        block = ([heading] if k == 0 else []) + [P(f"{s['indicator']} · {s['name']}  —  intensidad {_num(s['intensity'], 3)} (0-1) · regla {e.get('level_label', '').lower()}", "h2"),
                 kv([("Resultado", s["reason"]), ("Qué mide", e.get("what_it_measures")), ("Cuándo se activa", e.get("activation_threshold")),
                     ("Con qué se compara", e.get("comparison_group")), ("Limitaciones", e.get("limitations")),
                     ("Estado de validación", e.get("validation_note"))])]
        ev = _flat(s.get("evidence")) + _flat(s.get("comparison"), "comparación · ")
        if ev:
            block += [Spacer(1, 0.1 * cm), P("Evidencia disponible", "note"), kv(ev)]
        story.append(KeepTogether(block))
        story.append(Spacer(1, 0.2 * cm))

    story += [P("4. Indicadores sin señal y no evaluables", "h1")]
    if risk["not_activated"]:
        story.append(P("Evaluados sin señal: " + ", ".join(f"{s['indicator']} {s['name']}" for s in risk["not_activated"]) + "."))
    rows = [[g["label"], s["indicator"], s["name"], s["reason"]] for g in risk.get("not_evaluable_groups", [])
            for s in risk["not_evaluable"] if s["indicator"] in g["indicators"]]
    if rows:
        story += [Spacer(1, 0.15 * cm), table(["Categoría", "Id", "Indicador", "Motivo"], rows, [4 * cm, 1.2 * cm, 3.8 * cm, 8 * cm])]
    story.append(P("Un indicador no evaluable no cuenta como cero: queda fuera del cálculo.", "small"))

    story += [P("5. Limitaciones de interpretación", "h1"), P(risk["disclaimer"]), Spacer(1, 0.1 * cm), P(risk["interpretation"]),
              Spacer(1, 0.1 * cm),
              P("Las fases 4 y 5 de validación no constituyen una validación general del IRC: todas las reglas son experimentales. "
                "Una señal puede tener explicaciones legítimas y debe valorarse con la documentación del expediente.")]

    t = risk.get("traceability") or {}
    story += [P("6. Trazabilidad", "h1"),
              kv([("Ejecución", t.get("run_id")), ("Esquema de la ejecución", t.get("run_schema") or "—"), ("Calculada el", t.get("calculated_at")),
                  ("Versión de las reglas", t.get("methodology_version")), ("Datos de entrada", t.get("input_release")),
                  ("Huella de la metodología", t.get("methodology_sha256_current")), ("Huella del código de reglas", t.get("code_sha256_current")),
                  ("Comprobaciones de integridad", "todas correctas" if t.get("integrity_ok") else "con discrepancias"),
                  ("Ejecución congelada", "sí (no se recalcula)" if t.get("frozen") else "no")])]
    files = [[s["indicator"], f["path"], f["sha256"]] for s in risk["activated"] + risk["not_activated"] + risk["not_evaluable"]
             for f in (s.get("rule_files") or [])]
    if files:
        story += [Spacer(1, 0.2 * cm), table(["Id", "Fichero de la regla", "SHA-256"], sorted(files), [1.2 * cm, 5.3 * cm, 10.5 * cm])]
    return build(story, title=f"Informe del expediente {proc.get('file_number') or proc.get('id')}", export_id=export_id, preview=ctx["preview"])


# ---------------------------------------------------------------- informe de selección o búsqueda

def selection_report(title: str, subtitle: str, rows: list[dict], ctx: dict, export_id: str, filters_text: str, total: int,
                     truncated_note: str | None, att: list[dict], ind_ids: list[str]) -> bytes:
    story = cover(title, subtitle, ctx, export_id, [("Filtros o selección", filters_text), ("Expedientes en el informe", len(rows)),
                                                    ("Expedientes que cumplen los filtros", total)])
    if truncated_note:
        story += [box(truncated_note, "body", WARN), Spacer(1, 0.3 * cm)]
    calc = [r["irc"] for r in rows if r["irc"] is not None]
    story += [P("Resumen", "h1"),
              kv([("Expedientes", len(rows)), ("Con índice calculable", len(calc)), ("Con al menos una señal", sum(1 for r in rows if r["n_activated"])),
                  ("Con varias señales", sum(1 for r in rows if r["n_activated"] >= 2)),
                  ("Con cobertura suficiente", sum(1 for r in rows if r["coverage_ok"])),
                  ("IRC medio (calculables)", _num(sum(calc) / len(calc), 1) if calc else "—")], widths=(7 * cm, 18 * cm)),
              Spacer(1, 0.2 * cm), P("Frecuencia de señal por indicador en los expedientes del informe", "h2")]
    irows = []
    for i in ind_ids:
        st = [r["signals"].get(i, {}).get("status") for r in rows]
        irows.append([i, st.count("activada"), st.count("no_activada"), st.count("no_evaluable")])
    story += [table(["Indicador", "Con señal", "Sin señal", "No evaluable"], irows, [4 * cm, 4 * cm, 4 * cm, 4 * cm]), PageBreak(),
              P("Expedientes", "h1"), P("Orden según la exportación. Fiabilidad baja (*): menos de 3 familias evaluables o datos incompletos.", "note")]
    trows = [[r.get("file_number") or "", r.get("title") or "", r.get("contracting_body_name") or "", _date(r.get("reference_date")),
              ("no calc." if r["irc"] is None else _num(r["irc"], 1) + ("*" if r["reliability"] == "baja" else "")),
              f"{r['families_evaluable']}/6", ", ".join(r["activated"]) or "—", ", ".join(r["not_evaluable_data"]) or "—"] for r in rows]
    story.append(table(["Nº expediente", "Objeto", "Órgano", "Fecha", "IRC", "Familias", "Señales", "Faltan datos"], trows,
                       [3.2 * cm, 7.5 * cm, 5.2 * cm, 1.9 * cm, 1.4 * cm, 1.5 * cm, 2.6 * cm, 2.6 * cm]))
    story += [PageBreak()] + methodology_section(ctx) + attribution_section(att)
    return build(story, title=title, export_id=export_id, preview=ctx["preview"], landscape_mode=True)


# ---------------------------------------------------------------- informe de órgano

def body_report(body: dict, a: dict, rows: list[dict], ctx: dict, export_id: str, period_text: str, total_rows: int,
                truncated_note: str | None, att: list[dict], names: dict) -> bytes:
    story = cover("Análisis por órgano de contratación", body["name"], ctx, export_id,
                  [("Órgano", body["name"]), ("Fuentes", ", ".join(body.get("source_labels") or [])), ("Periodo analizado", period_text)])
    story += [box(a["notes"]["no_ranking"] + " " + a["notes"]["volume"], "body"),
              P("1. Resumen", "h1"),
              kv([("Expedientes (volumen; no indica riesgo)", a["processes"]),
                  ("Señales (indicadores con señal, sumados)", a["signals"]),
                  ("Expedientes con señal / sin señal / con varias", f"{a['with_signal']} / {a['without_signal']} / {a['with_multiple_signals']}"),
                  ("Indicadores evaluables (pares expediente × indicador)", _num(100 * a["evaluable_indicator_share"], 1) + " %"),
                  ("Expedientes con cobertura suficiente", a["coverage_ok"]),
                  ("IRC medio · mediano · percentil 90 (calculables)", f"{_num(a['irc_mean'])} · {_num(a['irc_p50'])} · {_num(a['irc_p90'])}"),
                  ("Expedientes con IRC no calculable", a["not_calculable"])], widths=(9 * cm, 8 * cm)),
              P("2. Distribución del IRC y cobertura", "h1"),
              table(["Tramo de IRC", "Expedientes"], [[f"{b['from']}-{b['to']}", b["n"]] for b in a["bins"]], [5 * cm, 4 * cm]),
              Spacer(1, 0.3 * cm),
              table(["Familias evaluables (de 6)", "Expedientes"], [[b["families"], b["n"]] for b in a["by_families_evaluable"]], [5 * cm, 4 * cm]),
              P("3. Evolución anual", "h1"), P(a["notes"]["years"] + " Volumen = número de expedientes; los importes no se suman.", "note"),
              table(["Año", "Expedientes", "Con señal", "Señales", "IRC medio", "IRC mediano", "No calculables"],
                    [[y["year"] or "sin fecha", y["processes"], y["with_signal"], y["signals"], _num(y["irc_mean"]), _num(y["irc_p50"]),
                      y["processes"] - y["calculable"]] for y in a["by_year"]], [2 * cm, 2.3 * cm, 2.3 * cm, 2.2 * cm, 2.4 * cm, 2.4 * cm, 2.6 * cm]),
              P("4. Indicadores: frecuencia, datos ausentes y contribución", "h1"), P(a["notes"]["contribution"], "note")]
    contrib = {c["id"]: c for c in a["contributions"]}
    irows = [[i["id"], names.get(i["id"], ""), i["activated"], _num(100 * i["activation_rate"], 1) + " %" if i["activation_rate"] is not None else "—",
              i["not_evaluable_data"], i["not_applicable"], contrib[i["id"]]["n_determines_family"], _num(contrib[i["id"]]["points"], 1),
              _num(100 * contrib[i["id"]]["share_of_points"], 1) + " %" if contrib[i["id"]]["share_of_points"] is not None else "—"]
             for i in a["indicators"]]
    story.append(table(["Id", "Indicador", "Con señal", "Frecuencia", "Faltan datos", "No aplica", "Determina familia", "Puntos", "% puntos"],
                       irows, [1.1 * cm, 3.6 * cm, 1.6 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm, 1.9 * cm, 1.6 * cm, 1.8 * cm]))
    story += [P("5. Señales por tipo de expediente", "h1"),
              table(["Tipo", "Expedientes", "Con señal", "IRC medio", "Señales por indicador"],
                    [[("Contrato menor" if t["is_minor"] else "Licitación" if t["is_minor"] is False else "Sin clasificar") + " · " + (t["contract_type"] or "no informado"),
                      t["processes"], t["with_signal"], _num(t["irc_mean"]), ", ".join(f"{k}: {v}" for k, v in sorted(t["activations"].items(), key=lambda x: -x[1]))]
                     for t in a["by_type"]], [5 * cm, 2.2 * cm, 2.2 * cm, 2 * cm, 5.6 * cm]),
              PageBreak(), P("6. Expedientes que componen el análisis", "h1"),
              P(f"{len(rows)} de {total_rows} expedientes, ordenados por IRC con cobertura suficiente primero.", "small")]
    if truncated_note:
        story.append(box(truncated_note, "small", WARN))
    story.append(table(["Nº expediente", "Objeto", "Fecha", "IRC", "Familias", "Señales"],
                       [[r.get("file_number") or "", r.get("title") or "", _date(r.get("reference_date")),
                         "no calc." if r["irc"] is None else _num(r["irc"], 1) + ("*" if r["reliability"] == "baja" else ""),
                         f"{r['families_evaluable']}/6", ", ".join(r["activated"]) or "—"] for r in rows],
                       [3 * cm, 7.4 * cm, 1.9 * cm, 1.4 * cm, 1.4 * cm, 1.9 * cm]))
    story += [PageBreak()] + methodology_section(ctx) + attribution_section(att)
    return build(story, title=f"Análisis por órgano · {body['name'][:60]}", export_id=export_id, preview=ctx["preview"])
