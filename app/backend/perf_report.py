"""Informe de rendimiento: latencia de la API (mediana y peor de 5) + plan de ejecución de las consultas SQL principales.
    ../../.venv/bin/python -I perf_report.py  ->  docs/frontend/performance.md"""
import statistics, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fastapi.testclient import TestClient
from lopublico_api import services as S
from lopublico_api.db import fetch_all
from lopublico_api.main import app

CASES = [("Buscador: texto", "/api/v1/processes", {"q": "mantenimiento"}),
         ("Buscador: aproximado (sin coincidencia exacta)", "/api/v1/processes", {"q": "limpiesa colegio"}),
         ("Buscador: 4 filtros combinados", "/api/v1/processes", {"q": "obras", "province": "29", "contract_type": "Obras", "year": 2024}),
         ("Buscador: sin filtros, página 50", "/api/v1/processes", {"page": 50, "page_size": 100}),
         ("Buscador: por empresa (texto)", "/api/v1/processes", {"supplier": "limpiezas"}),
         ("Buscador: por organismo (texto)", "/api/v1/processes", {"body": "servicio andaluz de salud"}),
         ("Buscador: organismo grande por id", "/api/v1/processes", {"body_id": None}),
         ("Agregación temporal", "/api/v1/stats/timeseries", {"split": "contract_type"}),
         ("Indicadores de portada", "/api/v1/stats/overview", {}),
         ("Organismos: búsqueda", "/api/v1/bodies", {"q": "delegación"}),
         ("Empresas: búsqueda", "/api/v1/suppliers", {"q": "construcciones"}),
         ("Territorio", "/api/v1/territory/provinces", {"year_from": 2018, "year_to": 2025})]
out = ["# Rendimiento de la API (medido en local)", "",
       "Base: 825.243 procesos publicados (vistas materializadas de `lp_public`). Cada caso: 1 calentamiento + 5 mediciones.",
       "Presupuesto de las pruebas automáticas: 1,5 s por petición. Límite de tiempo por consulta en el rol de la aplicación: 8 s.", "",
       "| Caso | Mediana | Peor |", "|---|---|---|"]
with TestClient(app) as c:
    big = c.get("/api/v1/bodies", params={"page_size": 1}).json()["items"][0]["id"]
    det = {"Ficha de proceso": f"/api/v1/processes/{c.get('/api/v1/processes', params={'page_size': 1}).json()['items'][0]['id']}",
           "Ficha de organismo (el mayor)": f"/api/v1/bodies/{big}",
           "Ficha de empresa (la mayor)": f"/api/v1/suppliers/{c.get('/api/v1/suppliers', params={'page_size': 1}).json()['items'][0]['id']}"}
    rows = [(n, u, {**p, "body_id": big} if "body_id" in p else p) for n, u, p in CASES] + [(n, u, {}) for n, u in det.items()]
    slow = []
    for name, url, params in rows:
        c.get(url, params=params); ts = []
        for _ in range(5):
            t0 = time.perf_counter(); assert c.get(url, params=params).status_code == 200; ts.append(time.perf_counter() - t0)
        med, worst = statistics.median(ts), max(ts)
        out.append(f"| {name} | {med*1000:.0f} ms | {worst*1000:.0f} ms |")
        if worst > 0.5:
            slow.append((name, worst))
out += ["", "## Consultas lentas (> 500 ms)", ""] + ([f"- {n}: {w*1000:.0f} ms" for n, w in slow] or ["- Ninguna en esta medición."])
where, prm = S._filters({"q": "obras", "province": "29", "contract_type": "Obras", "year": 2024})
prm.update(lim=25, off=0)
plan = fetch_all("EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + S._LIST_SQL.format(where=where, order=S.SORTS["fecha_desc"]), prm)
out += ["", "## Plan de la consulta principal del buscador (texto + 3 filtros)", "", "```", *[r["QUERY PLAN"] for r in plan][:40], "```", "",
        "## Índices (solo sobre vistas materializadas de `lp_public`; ningún índice nuevo en los esquemas originales)", "",
        "- `mv_process`: GIN de texto completo (español) sobre objeto + expediente; GIN de trigramas sobre el objeto (búsqueda aproximada);",
        "  B-tree por fecha, por organismo + fecha, por filtros (fuente, tipo, procedimiento, provincia) y por expediente (prefijo).",
        "- `mv_result_supplier`: por proveedor + proceso y por proceso. `mv_supplier_name` y `mv_body`: trigramas sobre el nombre.",
        "- Indicadores y series: cubo precalculado `mv_cube` (2.541 filas), sin recorrer los 825 k procesos en cada petición."]
Path(__file__).resolve().parents[2].joinpath("docs/frontend/performance.md").write_text("\n".join(out) + "\n")
print("\n".join(out[:25]))
