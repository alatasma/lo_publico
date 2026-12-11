"""LIC-01: comprueba que las citas literales usadas en el informe de licencias aparecen en las páginas guardadas."""
import glob, html, json, re, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def text(src):
    fs = sorted(glob.glob(str(ROOT / f"data/raw/legal/legal_{src}/*/*/*")))
    if not fs: return None
    t = html.unescape(re.sub(r"<[^>]+>", " ", Path(fs[-1]).read_text(encoding="utf-8", errors="ignore")))
    t = unicodedata.normalize("NFC", t)
    return " ".join(t.split())
Q = [
 ("hacienda_aviso_legal", "permiten la reutilización de los documentos sometidos a ellas para fines comerciales y no comerciales"),
 ("hacienda_aviso_legal", "Está prohibido desnaturalizar el sentido de la información"),
 ("hacienda_aviso_legal", "Origen de los datos: Ministerio de Hacienda"),
 ("hacienda_aviso_legal", "queda totalmente prohibida salvo que medie expresa autorización"),
 ("hacienda_datos_abiertos", "modalidad básica de puesta a disposición de los datos sin sujeción a condiciones específicas"),
 ("datosgob_placsp_643", "license"),
 ("junta_ckan_menores_2025", "CC-BY-4.0"),
 ("junta_ckan_licitaciones_2022", "CC-BY-4.0"),
 ("junta_aviso_legal", "Creative Commons Reconocimiento 3.0"),
 ("junta_aviso_legal", "sobrecargue"),
 ("robots_placsp_gob", "Disallow: /"),
 ("robots_placsp_estado", "Disallow: /"),
 ("robots_junta", "haciendayadministracionpublica"),
 ("ted_legal_notice_wayback", "can be freely reused, for commercial or non-commercial purposes"),
 ("ted_legal_notice_wayback", "Commission Decision of 12 December 2011"),
 ("ted_fair_usage_wayback", "3 concurrent downloads"),
 ("boe_ley_37_2007", "sin sujeción a condiciones"),
 ("boe_rd_1495_2011", "No desnaturalizar el sentido de la información"),
 ("boe_lcsp_9_2017", "El acceso a la información del perfil de contratante será libre"),
 ("boe_lcsp_9_2017", "formatos abiertos y reutilizables"),
 ("boe_lcsp_9_2017", "El Registro de Contratos del Sector Público constituye el sistema oficial central de información"),
 ("boe_ley_1_2014_andalucia", "derecho de acceso"),
]
res = []
for src, q in Q:
    t = text(src)
    res.append({"source": src, "quote": q, "found": (t is not None and q in t), "file_present": t is not None})
(ROOT / "audit/out/LIC-01.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
for r in res: print("OK " if r["found"] else "NO ", r["source"], "|", r["quote"][:70])
