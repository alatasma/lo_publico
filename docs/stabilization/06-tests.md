# 06 — Pruebas y resultados (2026-12-09, estado final)

Todas son de solo lectura sobre los datos: las pruebas del backend usan el rol `lopublico_app` (solo lectura) y los conectores, directorios temporales. Se ejecutaron con `PYTHONDONTWRITEBYTECODE=1` y `-p no:cacheprovider`.

## 1. Suites automáticas

| Suite | Comando | Resultado |
|---|---|---|
| Conector Andalucía | `cd connectors/connector-es-andalucia && ../../.venv/bin/python -m pytest -q tests` | **30 passed** |
| Conector CCAA | `cd connectors/connector-es-ccaa && PYTHONPATH=. ../../.venv/bin/python -m pytest -q tests` | **11 passed** |
| Backend (seguridad, funcionales, IRC API, rendimiento, **estabilización**) | `cd app/backend && ../../.venv/bin/python -m pytest -q tests` | **76 passed, 1 skipped** (90 s) |
| Frontend: lint y tipos | `scripts/app.sh build` (`next build`: compila, lint y comprobación de tipos) | ✅ sin errores (3 compilaciones durante la fase) |

- **Omitida:** `test_risk_api.py:24` ("la política no está en PENDIENTE en este entorno"). Comprueba las vistas del IRC vacías con `features.irc: PENDIENTE`; hoy está en `VISTA_PREVIA_INTERNA`. Es correcto que se omita.
- **Nuevas:** `app/backend/tests/test_stabilization.py`, 15 funciones (17 casos con los parámetros: 59 + 17 = 76), que cubren fechas, CSV, licencias, textos y etiquetas (detalle en `03` y `04`).
- **Antes de la fase:** backend 59 passed + 1 skipped. Ninguna prueba anterior se ha modificado.
- **Regresión detectada y corregida durante la fase:** `test_performance.py::test_latency[buscador_aproximado]` falló dos veces (2,06 s y 1,55 s frente a 1,5 s) con la primera versión del orden por fecha; pasa con la versión final.
- Avisos: 3 `DeprecationWarning` (FastAPI `on_event`, alias de anyio), preexistentes.

## 2. Smoke tests HTTP (instancia final, 127.0.0.1)

**Web (18 rutas):** `/`, `/?region=CT`, `/contratos`, `/contratos?q=limpieza`, `/contratos?region=IB&sort=fecha_asc`, ficha de contrato, `/empresas`, ficha de empresa, `/organismos`, ficha de organismo (Cataluña), `/territorio`, `/territorio?region=CT`, `/comunidades`, `/metodologia`, `/metodologia/riesgo`, `/datos` y `/api/docs` → **200**; `/noexiste` → **404**.

**API (24 peticiones):** `health`, `policy`, `methodology`, `regions`, `stats/overview`, `stats/timeseries`, `stats/distribution`, `stats/cpv`, `stats/top-bodies`, `stats/risk-distribution`, `risk/methodology`, `processes`, `processes/{id}`, `processes/{id}/risk`, `bodies`, `bodies/{id}`, `suppliers`, `suppliers/{id}`, `territory/provinces`, `territory/geometry?region=AN` y `processes/export.csv?region=CT&q=neteja` → **200**; `processes?region=XX` → **422**; `processes?page=500&page_size=100` → **422** (límite de paginación); `processes/no:existe` → **404**.

`/health`: `{"db_role":"lopublico_app","read_only":true,"policy_version":"2026-12-08.13","external_publication_enabled":false}`.

## 3. Comprobaciones específicas

| Comprobación | Resultado |
|---|---|
| Exportaciones CSV: Andalucía, Cataluña, Illes Balears y nacional | ✅ atribución solo de las fuentes presentes (`03-data-attribution.md` §4) |
| Fechas: orden, filtros, cronología y gráficos | ✅ (`04-date-quality.md` §4) |
| Arranque y parada: 9 escenarios, incluido un proceso ajeno | ✅ (`02-app-lifecycle.md` §4) |
| Revisión visual a 1280 y 375 px; barrido de textos en 17 URLs | ✅ (`05-interface-review.md`) |
| PostgreSQL no se detuvo ni se modificó | ✅ mismo PID (89640) durante toda la fase; ninguna sentencia DDL ni DML; solo `SELECT`/`EXPLAIN` |

## 4. No ejecutado (y por qué)

| Prueba | Motivo |
|---|---|
| `risk/tests` (IRC sintético) | Escribe en `lp_risk_synth` y `lp_risk.run` (PostgreSQL). Requiere autorización |
| `scripts/run_audit.sh` (49 comprobaciones) | Escribe en `audit/out/` y en `docs/audit/evidencias-*.md` |
| `app/backend/perf_report.py` | Sobrescribe `docs/frontend/performance.md` |
| `risk/report.py` | Sobrescribe `docs/risk/01`, `02` y `04` |
| Pruebas de accesibilidad automáticas | No existen en el repositorio |

## 5. Operaciones con efecto fuera del código

- `app/db/build_methodology.py`: **lecturas** sobre PostgreSQL (rol administrador local, solo `SELECT`); escribió `app/backend/data/methodology.json` (copia del anterior en `methodology.json.bak-20261209`).
- `next build` (×3): regenera `app/frontend/.next/` (artefacto de compilación) y `app/frontend/public/maplibre/` (copia del worker).
- `scripts/app.sh`: escribió PID y logs en `data/app-run/` (ver `02-app-lifecycle.md`).
