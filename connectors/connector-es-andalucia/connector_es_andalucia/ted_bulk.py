"""TED — histórico XML masivo (paquetes mensuales, esquemas R2.0.8/R2.0.9 anteriores a eForms).

Adquisición:  python -m connector_es_andalucia.ted_bulk acquire [--from 2016-01] [--to 2023-12]
  - 1 descarga a la vez (el uso justo de TED permite hasta 3 concurrentes), pausa entre paquetes;
  - cada paquete queda en data/raw/ted/ted_bulk_monthly/<YYYY-MM>/<stamp>/<YYYY-MM> con procedencia en downloads.jsonl;
  - incremental: si el paquete no ha cambiado (ETag/Last-Modified) no se vuelve a bajar. Nunca sobrescribe RAW.
Staging:      python -m connector_es_andalucia.ted_bulk stage
  - recorre cada tar.gz en flujo (sin extraer a disco) y conserva solo anuncios con algún NUTS ES61* o comprador en ES61;
  - minimiza datos personales: no extrae contactos (nombre, teléfono, email); NIF de persona física -> seudónimo HMAC.
"""
from __future__ import annotations

import argparse
import uuid

from .acquire import download_one, make_session, read_downloads, utcnow

LICENSE = "EU Publications Office - Decision 2011/833/EU (reuse with acknowledgement). Fair use: max. 3 concurrent package downloads."


def months(a: str, b: str) -> list[str]:
    y, m = map(int, a.split("-")); y2, m2 = map(int, b.split("-")); out = []
    while (y, m) <= (y2, m2):
        out.append(f"{y:04d}-{m:02d}"); m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def acquire(a: str, b: str) -> None:
    run_id = utcnow().strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    s, hist = make_session(), read_downloads()
    for mo in months(a, b):
        r = download_one(s, run_id=run_id, source_id="ted_bulk_monthly", source_name=f"TED - paquete XML mensual {mo}",
                         landing_url="https://ted.europa.eu/en/simap/xml-bulk", url=f"https://ted.europa.eu/packages/monthly/{mo}",
                         raw_dir="ted", period=mo, license_=LICENSE, history=hist, pause=3.0)
        print(mo, r["status"], r.get("size_bytes"), r.get("errors") or "", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["acquire", "stage"])
    ap.add_argument("--from", dest="a", default="2016-01")
    ap.add_argument("--to", dest="b", default="2023-12")
    x = ap.parse_args()
    if x.cmd == "acquire":
        acquire(x.a, x.b)
    else:
        from .ted_bulk_stage import stage
        stage()


if __name__ == "__main__":
    main()
