"""TED-10: validación de los enlaces del histórico TED (regla órgano + expediente) por similitud de títulos.

Corroboración independiente de la regla (no se usa para crear enlaces): Jaccard de tokens normalizados entre el título del
proceso PLACSP y el título del anuncio TED. Salida: audit/out/TED-10.json (distribución + muestra de 15 casos de similitud baja,
solo con identificadores de proceso/anuncio y los títulos saneados de contratos públicos).
"""
import json, random, re, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pg"))
from common import ROOT, connect  # noqa: E402

STOP = set("de la el los las y en para del al por con a o un una su sus servicio servicios suministro suministros obra obras contrato".split())


def toks(s):
    s = unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode()
    return {t for t in re.findall(r"[a-z0-9]{3,}", s) if t not in STOP}


X = sys.argv[1] if len(sys.argv) > 1 else "lp_ext_ted_hist_ted_bulk_0_1_1"
with connect() as pg:
    rows = pg.execute(f"""SELECT l.process_id, l.doc_id, l.confidence, p.title, t.title, left(t.publication_date,4)
        FROM {X}.ted_link_hist l JOIN lp_r2026_12_v3.procurement_process p USING (process_id)
        JOIN {X}.ted_notice_hist t USING (doc_id)""").fetchall()
bins = {"alta(>=0.5)": 0, "media(0.2-0.5)": 0, "baja(<0.2)": 0, "sin_titulo": 0}
low = []
for pid, did, conf, a, b, y in rows:
    A, B = toks(a), toks(b)
    if not A or not B:
        bins["sin_titulo"] += 1; continue
    j = len(A & B) / len(A | B)
    k = "alta(>=0.5)" if j >= .5 else "media(0.2-0.5)" if j >= .2 else "baja(<0.2)"
    bins[k] += 1
    if k == "baja(<0.2)":
        low.append({"process_id": pid, "doc_id": did, "year": y, "jaccard": round(j, 3), "title_placsp": a[:160], "title_ted": (b or "")[:160]})
random.seed(20261208)
out = {"pairs": len(rows), "bins": bins, "low_sample": random.sample(low, min(15, len(low)))}
json.dump(out, open(ROOT / "audit/out/TED-10.json", "w"), ensure_ascii=False, indent=1)
print(out["pairs"], bins)
