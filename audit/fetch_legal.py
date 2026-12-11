"""LIC-*: copia con procedencia de las páginas legales que sustentan el informe de licencias (solo lectura)."""
import sys, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "connectors/connector-es-andalucia"))
from connector_es_andalucia.acquire import download_one, make_session, read_downloads, utcnow  # noqa: E402
J = "https://www.juntadeandalucia.es/datosabiertos/portal/api/3/action/package_show?id="
PAGES = {
 "hacienda_aviso_legal": "https://www.hacienda.gob.es/es-ES/Paginas/Avisolegal.aspx",
 "hacienda_datos_abiertos": "https://www.hacienda.gob.es/es-ES/GobiernoAbierto/Datos%20Abiertos/Paginas/Datosabiertos.aspx",
 "datosgob_aviso_legal": "https://datos.gob.es/es/aviso-legal",
 "datosgob_placsp_643": "https://datos.gob.es/apidata/catalog/dataset/e05250001-licitaciones-publicadas-en-los-perfiles-del-contratante-ubicados-en-la-plataforma-de-contratacion-del-sector-publico-excluyendo-los-contratos-menores.json",
 "junta_aviso_legal": "https://www.juntadeandalucia.es/informacion/legal.html",
 "junta_ckan_menores_2025": J + "contratacion-menor-plataforma-de-contratacion-andalucia-2025",
 "junta_ckan_licitaciones_2022": J + "licitaciones-publicadas-2022",
 "robots_junta": "https://www.juntadeandalucia.es/robots.txt",
 "robots_placsp_gob": "https://contrataciondelsectorpublico.gob.es/robots.txt",
 "robots_placsp_estado": "https://contrataciondelestado.es/robots.txt",
 "ted_legal_notice_wayback": "https://web.archive.org/web/2025/https://ted.europa.eu/en/legal-notice",
 "ted_fair_usage_wayback": "https://web.archive.org/web/2025/https://ted.europa.eu/en/fair-usage-policy-on-ted",
 "boe_ley_37_2007": "https://www.boe.es/buscar/act.php?id=BOE-A-2007-19814",
 "boe_rd_1495_2011": "https://www.boe.es/buscar/act.php?id=BOE-A-2011-17560",
 "boe_lcsp_9_2017": "https://www.boe.es/buscar/act.php?id=BOE-A-2017-12902",
 "boe_ley_1_2014_andalucia": "https://www.boe.es/buscar/act.php?id=BOE-A-2014-7534",
}
if __name__ == "__main__":
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    s, hist = make_session(), read_downloads()
    s.headers["User-Agent"] = "Mozilla/5.0 (LO-PUBLICO legal-terms evidence; read-only)"
    for k, u in PAGES.items():
        r = download_one(s, run_id=run_id, source_id=f"legal_{k}", source_name=f"Evidencia legal: {k}", landing_url=u,
                         url=u, raw_dir="legal", period="20261208", license_="(página legal/terminos)", history=hist, pause=1.0,
                         allow_html=True)
        print(k, r["status"], r.get("http_status"), r.get("size_bytes"), (r.get("errors") or [""])[0][:80])
