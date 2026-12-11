"""TED-08: ¿existen en TED los UUID de PLACSP sin coincidencia en la descarga ES61? Consulta la API pública
(solo lectura, 1 petición/s, muy por debajo de la política de uso justo) y guarda respuestas en audit/out."""
import json, sys, time
from pathlib import Path
import duckdb
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "connectors/connector-es-andalucia"))
from connector_es_andalucia.acquire import make_session  # noqa: E402
ROOT = Path(__file__).resolve().parents[1]; import os
VER = os.environ.get("AUDIT_VERSION", "v3")
P = (ROOT / "data/processed/andalucia") if VER == "v1" else (ROOT / f"data/derived/{VER}/processed/andalucia")
uu = [r[0] for r in duckdb.sql(f"""
  WITH t AS (SELECT DISTINCT lower(unnest(procedure_ids)) pid FROM read_parquet('{(ROOT / ('data/staging/ted/notices.parquet' if VER == 'v1' else f'data/derived/{VER}/staging/ted/notices.parquet'))}'))
  SELECT DISTINCT ted_uuid FROM read_parquet('{P}/processes/*.parquet', union_by_name=true)
  WHERE source_id='placsp_licitaciones' AND ted_uuid IS NOT NULL AND ted_uuid NOT IN (SELECT pid FROM t)""").fetchall()]
s = make_session(); res = []
for u in uu:
    body = {"query": f"procedure-identifier={u}", "fields": ["publication-number", "publication-date", "notice-type",
            "place-of-performance", "buyer-country-sub", "buyer-name"], "limit": 20, "scope": "ALL"}
    r = s.post("https://api.ted.europa.eu/v3/notices/search", json=body, timeout=60)
    d = r.json() if r.status_code == 200 else {"error": r.status_code, "text": r.text[:300]}
    res.append({"uuid": u, "http": r.status_code, "total": d.get("totalNoticeCount"),
                "notices": [{k: n.get(k) for k in ("publication-number", "publication-date", "notice-type", "place-of-performance", "buyer-country-sub")} for n in d.get("notices", [])]})
    time.sleep(1)
found = [x for x in res if (x["total"] or 0) > 0]
pops = {}
for x in found:
    es61 = any(p and str(p).startswith("ES61") for n in x["notices"] for p in (n.get("place-of-performance") or []) + (n.get("buyer-country-sub") or []))
    pops["con_ES61" if es61 else "sin_ES61"] = pops.get("con_ES61" if es61 else "sin_ES61", 0) + 1
summary = {"uuids_sin_match": len(uu), "encontrados_en_TED": len(found), "no_encontrados": len(uu) - len(found),
           "encontrados_por_ambito": pops, "errores_http": sum(1 for x in res if x["http"] != 200)}
(ROOT / "audit/out/TED-08.json").write_text(json.dumps({"summary": summary, "results": res}, ensure_ascii=False, indent=1))
print(summary)
