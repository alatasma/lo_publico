# 01 — Repositorio y arquitectura

## 1. Estado de Git (V, 2026-12-09)

- Repositorio inicializado en la raíz, rama `main`, **sin ningún commit** (`fatal: your current branch 'main' does not have any commits yet`).
- Todo el contenido aparece como no seguido: `.gitignore`, `README.md`, `app/`, `audit/`, `config/`, `connectors/`, `docs/`, `pg/`, `requirements.txt`, `risk/`, `scripts/`.
- No hay remoto que inspeccionar ni historial: **no es posible distinguir por Git qué código es de cada fase**. La distinción por fase se hace abajo a partir de las fechas de los documentos y del `README.md`.
- No hay CI, ni `LICENSE` (el README dice Apache-2.0 y reconoce que "falta añadir el fichero").

### Ignorados (`git status --ignored`)
`data/` (todos los datos, la clave, la BD, logs), `**/.pseudonym_key`, `*.enc`, `audit/out/`, `.venv/`, `__pycache__/`, `.pytest_cache/`,
`app/frontend/node_modules/`, `.next/`, `public/maplibre/`, `tsconfig.tsbuildinfo`, `next-env.d.ts`.

⚠️ **Efecto colateral detectado:** el patrón `data/` también ignora **`app/backend/data/`**, que contiene ficheros que la API necesita
(`espana_provincias.geojson`, `andalucia_provincias.geojson`, `methodology.json`). Un clon del repositorio no los tendría. `methodology.json`
es regenerable (`app/db/build_methodology.py`); los GeoJSON del IGN no tienen script de regeneración localizado (NV).

## 2. Árbol resumido (sin `data/`, `node_modules`, `.venv`)

```
lo publico/
├── README.md                     visión, fases 1–3, portal, IRC, CCAA (parcialmente desfasado: ver HANDOFF §6)
├── requirements.txt              pipeline de datos (duckdb, polars, pyarrow, lxml, requests, pydantic, pytest…)
├── config/
│   ├── publication-policy.yaml   FUENTE ÚNICA DE VERDAD de qué se publica (v. 2026-12-08.13)
│   └── risk-methodology.yaml     metodología IRC (irc-0.3.0-experimental)
├── connectors/
│   ├── connector-es-andalucia/   fase 1–3: acquire, codice, junta, junta_csv, ted, ted_bulk(_stage), dir3, stage, normalize, profile, report, locate… + tests/ (30)
│   └── connector-es-ccaa/        fase CCAA: marco genérico (acquire/stage/normalize/config) + sources/*.yaml (29 fuentes) + tests/ (11)
├── pg/                           PostgreSQL: load_mirror, verify_mirror, build_model, build_ext, build_ccaa, build_rel, common + sql/
├── app/
│   ├── db/                       migrate.py, build_methodology.py, migrations/0001…0009 (capa pública)
│   ├── backend/                  FastAPI: lopublico_api/{main,services,policy,risk,db,config}.py, tests/ (31 funciones → 60 casos), perf_report.py, data/ (ignorado)
│   └── frontend/                 Next.js 15 / React 19 / Tailwind / ECharts / MapLibre: src/app (13 rutas), src/components (19), src/lib
├── risk/                         IRC: run.py, publish.py, report.py, sql/R001…R010, 90_score.sql, tests/
├── audit/                        49 comprobaciones (run_audit.py), privacidad, TED, entidades, housekeeping/ (borrados autorizados)
├── scripts/                      pg.sh, app.sh, run_all.sh, run_audit.sh, run_phase3.sh, rebuild_national.sh, rebuild_ccaa.sh, pseudonym_key_backup.sh
└── docs/
    ├── *.md                      fase 1: source-inventory, data-dictionary, data-quality-report, acquisition-report, architecture-decisions (ADR-001…010)
    ├── audit/                    fase 2: informe final + 01…09 + cartas/ + evidencias-v3.md
    ├── fase3/                    PostgreSQL, borrado B1–B5, FileVault/clave
    ├── frontend/                 portal v0.1 (escrito para la versión solo-Andalucía)
    ├── risk/                     IRC 00…06 + capturas
    ├── ccaa/                     descubrimiento por comunidad, guía de conector, estado, licencias
    ├── generated/                informes regenerados por el pipeline
    └── project-handoff/          ESTE paquete de traspaso
```

Volumen de código propio (aprox.): backend 937 líneas Python; frontend ~5.400 líneas TS/TSX; conectores, `pg/`, `risk/`, `audit/` del orden de miles de líneas (no contado con precisión).

## 3. Fases y procedencia del código

Todas las fases están fechadas entre el **2026-12-07 y el 2026-12-09** según los documentos. Orden reconstruido:

| Fase | Qué produjo | Dónde |
|---|---|---|
| 1 — Descubrimiento y adquisición (Andalucía) | Conector, RAW, Parquet v1, modelo común, ADR-001…009 | `connectors/connector-es-andalucia`, `docs/*.md` |
| 2 — Auditoría | 49 comprobaciones, minimización de DNI/NIE, derivados v2/v3, cartas | `audit/`, `docs/audit/` |
| 3 — PostgreSQL local | Espejo v3, release modelada, TED 2016–2023, DIR3, ADR-010, borrados B1–B5 | `pg/`, `scripts/pg.sh`, `docs/fase3/` |
| Portal v0.1 | Capa pública `lp_public`, API, web | `app/`, `docs/frontend/` |
| IRC | Indicadores R001–R010, índice compuesto, vista previa | `risk/`, `config/risk-methodology.yaml`, `docs/risk/` |
| CCAA + nacional | Marco genérico autonómico, PLACSP nacional (v4), capa `lp_public_v2`, `lp_rel` | `connectors/connector-es-ccaa`, `pg/build_ccaa.py`, `pg/build_rel.py`, migraciones 0007–0009, `docs/ccaa/` |

Los documentos declaran que el trabajo lo ha realizado un sistema de IA (Claude) y que las revisiones de muestras deben confirmarse por una persona (`docs/audit/00-informe-final.md`).

## 4. Arquitectura de datos (V contra la BD)

```
fuentes oficiales ──► data/raw (inmutable, sha256, downloads.jsonl)
                         │  connectors (stage → Parquet versionado: data/derived/v3, v4, ext/ccaa, ext/ted_bulk, ext/dir3)
                         ▼
PostgreSQL lopublico_v3 (socket Unix, sin TCP)
  lp_mirror_v3 / lp_mirror_v4 / lp_mirror_ccaa_<ts>   copia 1:1 de los Parquet
  lp_r2026_12_v3 / lp_r2026_12_v4 / lp_r_ccaa_<ts>    releases modeladas (PK/FK/CHECK), estado "candidata"
  lp_ext_ted_hist_ted_bulk_0_1_1, lp_ext_dir3_2026_12_08   extensiones
  lp_restricted                                        personas físicas adjudicatarias (separadas)
  lp_meta                                              fuentes, ficheros RAW, ejecuciones, releases, instantáneas de código
  lp_rel  (vistas)                                     unión vigente: v3 Andalucía ∪ CCAA vigente ∪ v4 (sin duplicar v3)
  lp_risk, lp_risk_run_<ts>, lp_risk_synth             IRC
  lp_ref                                               CCAA, provincias, recuentos PLACSP por región
  lp_public (v1, Andalucía) / lp_public_v2 (multirregión)   capa pública: vistas materializadas filtradas por política
                         ▼  rol lopublico_app (solo lectura, search_path = lp_public_v2, lp_public, statement_timeout 8 s)
FastAPI 127.0.0.1:8765  ──►  Next.js 127.0.0.1:3000 (renderizado en servidor; el navegador no habla con la BD)
```

Principios de diseño aplicados (documentados en ADR y comprobables en el código): núcleo común + conectores independientes; RAW inmutable;
releases inmutables (un constructor se detiene si el esquema existe); procedencia por fila (`prov_raw_sha256`, `prov_member`, `prov_position`);
no fusionar entidades por nombre; separación interna/pública.

## 5. Dependencias

- **Pipeline** (`requirements.txt`): certifi, duckdb 2.0.1, lxml, openpyxl, polars 2.2.0, pyarrow 26, pydantic 2.14, pytest 9.2, requests, urllib3. `PyYAML` y `psycopg` se usan en `pg/` y `risk/` y vienen de `app/backend/requirements.txt` (no están en el `requirements.txt` raíz: el entorno solo funciona porque comparten `.venv`).
- **Backend** (`app/backend/requirements.txt`): fastapi 0.115, uvicorn, psycopg 3.2 + pool, pydantic, PyYAML, httpx (tests).
- **Frontend** (`app/frontend/package.json`): next ^15.5, react ^19.3, echarts ^6, maplibre-gl ^6, tailwind 3, typescript ^6, fuentes IBM Plex/Source Serif autoalojadas.
- **Sistema**: PostgreSQL 17 de Homebrew (`/opt/homebrew/opt/postgresql@17/bin`), Python 3.12 (`.venv`), Node (versión NV), openssl (copia de clave).

## 6. Configuración

- Variables de entorno reconocidas (sin secretos): `LOPUBLICO_DERIVED_VERSION`, `LOPUBLICO_PGDATABASE`, `LOPUBLICO_PG_SOCKET`, `LOPUBLICO_PG_DB`,
  `LOPUBLICO_EXTERNAL_PUBLICATION` (debe seguir en 0), `LOPUBLICO_API_URL` (frontend), `LOPUBLICO_KEY_PATH`, `LOPUBLICO_PSEUDONYM_KEY` (tests), `AUDIT_ENGINE`, `AUDIT_VERSION`, `NET`, `SKIP_DOWNLOAD`, `PGBIN`.
- No hay `.env` con secretos: la BD usa autenticación *peer* por socket; el frontend solo tiene `.env.example` con la URL de la API.
- `pg_hba.conf`/`pg_ident.conf` del clúster tienen un mapa `lpapp` usuario-del-sistema → `lopublico_app` (VD, `docs/frontend/architecture.md`; copias `*.bak-20261208`).
