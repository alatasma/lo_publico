"""Pruebas de rendimiento (presupuesto por petición, en caliente, sobre 825.243 procesos publicados)."""
import time

import pytest

CASES = {
    "buscador_texto": ("/api/v1/processes", {"q": "mantenimiento"}),
    "buscador_aproximado": ("/api/v1/processes", {"q": "limpiesa colegio"}),
    "buscador_filtros_combinados": ("/api/v1/processes", {"q": "obras", "province": "29", "contract_type": "Obras", "year": 2023}),
    "buscador_sin_texto_pagina_50": ("/api/v1/processes", {"page": 50, "page_size": 100}),
    "buscador_por_empresa": ("/api/v1/processes", {"supplier": "limpiezas"}),
    "buscador_por_organismo": ("/api/v1/processes", {"body": "servicio andaluz de salud"}),
    "agregacion_temporal": ("/api/v1/stats/timeseries", {"split": "contract_type"}),
    "distribucion": ("/api/v1/stats/distribution", {"dim": "procedure"}),
    "organismos_busqueda": ("/api/v1/bodies", {"q": "delegación"}),
    "empresas_busqueda": ("/api/v1/suppliers", {"q": "construcciones"}),
    "territorio": ("/api/v1/territory/provinces", {"year_from": 2018, "year_to": 2025}),
}
BUDGET_S = 1.5


@pytest.mark.parametrize("name", sorted(CASES))
def test_latency(client, name):
    url, params = CASES[name]
    client.get(url, params=params)            # calentamiento
    t0 = time.perf_counter(); r = client.get(url, params=params); dt = time.perf_counter() - t0
    assert r.status_code == 200
    assert dt < BUDGET_S, f"{name}: {dt:.2f}s"


def test_detail_pages_latency(client):
    ids = [i["id"] for i in client.get("/api/v1/processes", params={"page_size": 50}).json()["items"]]
    b = client.get("/api/v1/bodies", params={"page_size": 5}).json()["items"]
    s = client.get("/api/v1/suppliers", params={"page_size": 5}).json()["items"]
    worst = 0.0
    for u in [f"/api/v1/processes/{i}" for i in ids] + [f"/api/v1/bodies/{x['id']}" for x in b] + [f"/api/v1/suppliers/{x['id']}" for x in s]:
        t0 = time.perf_counter(); assert client.get(u).status_code == 200; worst = max(worst, time.perf_counter() - t0)
    assert worst < BUDGET_S, f"ficha más lenta {worst:.2f}s"
