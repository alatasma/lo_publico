"""Reference data for the audit, downloaded with the connector's provenance machinery.

- INE: Relación de municipios y sus códigos (diccionario 2026) -> municipality universe.
- TED bulk XML: one daily package of 2020 (pre-eForms) to assess historical recovery.
Run: .venv/bin/python -I audit/fetch_reference.py
"""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "connectors" / "connector-es-andalucia"))
from connector_es_andalucia.acquire import download_one, make_session, read_downloads, utcnow  # noqa: E402

ITEMS = [
    dict(source_id="ine_municipios", source_name="INE - Relación de municipios y sus códigos (diccionario 2026)",
         landing_url="https://www.ine.es/daco/daco42/codmun/codmun00i.htm",
         url="https://www.ine.es/daco/daco42/codmun/diccionario26.xlsx", raw_dir="otros", period="2026",
         license_="INE - aviso legal: reutilización permitida citando la fuente (https://www.ine.es/aviso_legal)"),
    dict(source_id="ted_bulk_daily", source_name="TED - paquete XML diario (OJ S 2020/100)",
         landing_url="https://ted.europa.eu/en/simap/xml-bulk", url="https://ted.europa.eu/packages/daily/202000100",
         raw_dir="ted", period="202000100",
         license_="EU Publications Office - Decision 2011/833/EU (reuse with acknowledgement)"),
]

if __name__ == "__main__":
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    s, hist = make_session(), read_downloads()
    # www.ine.es omits the FNMT intermediate "AC Componentes Informáticos"; it was fetched from the
    # official AIA URL, verified against the FNMT root in certifi (openssl verify: OK) and appended to a
    # local bundle. Verification is never disabled.
    ine_bundle = Path(__file__).resolve().parents[1] / "data/metadata/ca/bundle_certifi_plus_fnmt_accomp.pem"
    for it in ITEMS:
        s.verify = str(ine_bundle) if "ine.es" in it["url"] else __import__("certifi").where()
        r = download_one(s, run_id=run_id, history=hist, **it)
        print(it["source_id"], r["status"], r.get("local_path") or r.get("previous_path"), r.get("size_bytes"), r.get("errors"))
