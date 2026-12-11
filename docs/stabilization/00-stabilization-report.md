# 00 — Informe de estabilización del portal (2026-12-09)

**Alcance:** consolidar el portal local existente (Next.js + FastAPI + PostgreSQL 17) sin reconstruirlo, sin cambiar la arquitectura y sin tocar datos.
**Referencia de partida:** auditoría del 2026-12-09 (`docs/project-handoff/`).
**Respetado:** sin nube, sin Git, sin descargas ni cargas, **sin escrituras en PostgreSQL** (solo `SELECT`/`EXPLAIN`), sin migraciones ni refrescos de vistas, sin cambios en RAW, Parquet, la clave, la política de publicación ni el estado del IRC. No se ha borrado ningún fichero, tabla ni esquema.

Leyenda: **VERIFICADO** · **CORREGIDO Y PROBADO** · **CORREGIDO, NO PROBADO** · **PENDIENTE** · **BLOQUEADO POR AUTORIZACIÓN**.

## 1. Resumen ejecutivo

- **El portal sigue funcionando en local** con datos reales: 3.564.858 procesos de 25 fuentes y 13 territorios en `lp_public_v2`. Ahora está en marcha con el código nuevo (API PID 88609, web PID 88649).
- **Cuatro defectos reales corregidos y probados:**
  1. el ciclo de vida de `scripts/app.sh`, que podía enviar `kill` a un PID ajeno;
  2. la atribución del CSV, que ahora es por fuente presente;
  3. las licencias corruptas de la política que se mostraban como licencias;
  4. las fechas imposibles que encabezaban los listados y contaminaban filtros y gráficos.
- **14 defectos de interfaz y texto corregidos:** la página de metodología describía aún la versión solo-Andalucía, desbordamientos en móvil e identificadores internos de fuente visibles.
- **Documentación alineada con la realidad:** `README.md`, `docs/frontend/`, `docs/risk/` y `docs/ccaa/`.
- **Pruebas:** conectores 41/41; backend 76 pasan + 1 omitida (17 casos nuevos); 18 rutas web y 24 peticiones a la API con la respuesta esperada; 9 escenarios de arranque y parada, incluido uno con un proceso ajeno.
- **Siguen bloqueados por ti:** FileVault (sigue desactivado), copia de la clave, primer commit, decisión sobre 6 licencias de la política, revisión jurídica e IRC.

## 2. Tabla de tareas

| Tarea | Estado anterior | Acción realizada | Prueba | Resultado |
|---|---|---|---|---|
| A. FileVault | Desactivado | Ninguna (acción tuya); procedimiento en `01` | `fdesetup status` | **BLOQUEADO POR AUTORIZACIÓN** (sigue "Off") |
| A. Permisos `data/`, PostgreSQL, rol de la app, clave, secretos | Correctos (auditoría) | Comprobados; `umask 077` en `app.sh` | `stat`, `SHOW`, privilegios, `grep`, test de seguridad | **VERIFICADO** (14 logs/PID en 644 dentro de `data/` 700; `chmod` propuesto, no aplicado) |
| A. Copia de la clave | Sin copia (VD) | Procedimiento exacto en `01` | — | **BLOQUEADO POR AUTORIZACIÓN** |
| B. `app.sh` status/stop/start | PID de subshell; `status` falso; `stop` inoperante y con riesgo de matar PIDs ajenos | Reescrito: identificación por puerto + directorio de trabajo + orden; sin duplicados; detecta puertos ajenos; espera la salud HTTP; no toca PostgreSQL; `build`/`restart`; puertos configurables | 9 escenarios (`02` §4), incluido un proceso ajeno | **CORREGIDO Y PROBADO** |
| C. Atribución del CSV | "Fuente: Junta de Andalucía, CC BY 4.0" siempre | Pie con las fuentes presentes: atribución literal, licencia estándar o "condiciones del publicador", ficha, filas y fechas de descarga, política y filtros; columnas `region_code` y `original_url`; 403 si una fuente no es atribuible | 4 tests + 4 exportaciones manuales (AN, CT, IB, nacional) | **CORREGIDO Y PROBADO** |
| C. Licencias mostradas | Texto interno truncado de 6 fuentes en portada, metodología, fichas, `/policy` y CSV | `policy.license_display`: solo identificadores `CC BY x.y`; el resto, "condiciones propias del publicador" | 2 tests + barrido de 17 URLs | **CORREGIDO Y PROBADO** (la corrección de la política queda **BLOQUEADA POR AUTORIZACIÓN**) |
| D. Fechas imposibles | Encabezaban los listados (5384, 2042…; 19, 201…); filtros y gráficos contaminados; 3 reglas distintas | Regla única ya existente (2000-01-01 → hoy + 366 días) aplicada en orden, filtros, gráficos de órgano y empresa, cronología, CSV y frontend; valores originales intactos | 7 tests (2 estrategias de paginación, sin pérdidas ni duplicados) + revisión visual | **CORREGIDO Y PROBADO** |
| D. Fecha de referencia derivada de una fecha imposible | Se usa igualmente | Documentado | — | **PENDIENTE** (requiere migración: **BLOQUEADO POR AUTORIZACIÓN**) |
| E. Metodología desactualizada | `methodology.json` construido sobre v1 (825.243 procesos, "solo Junta") | `build_methodology.py` adaptado a `lp_public_v2`/`lp_rel`; JSON regenerado (lecturas; copia del anterior) | Test + revisión visual | **CORREGIDO Y PROBADO** |
| E. Textos "solo Andalucía" en la API (menores, CPV, cobertura, territorio) | Visibles con `region=CT` | Textos multirregión | Test + barrido | **CORREGIDO Y PROBADO** |
| E. Identificadores internos de fuente | `ct_pscp_publicacions` visible en organismos y metodología | `source_labels` en la API; uso en la web | Test + barrido | **CORREGIDO Y PROBADO** |
| E. Responsive | Scroll horizontal de página en `/contratos` (1.549 px) y `/comunidades` (803 px) a 360 px | `position: relative` en contenedores con scroll; `min-w-0` y contenedor en metodología | Medición en 12 páginas a 375 px | **CORREGIDO Y PROBADO** (360/360) |
| E. Textos de licencias y fuentes (`/datos`, nota metodológica, portada, buscador) | "Junta, CC BY 4.0" / "autonómicas con licencia abierta" | Textos correctos | Barrido | **CORREGIDO Y PROBADO** |
| E. Procedimientos sin normalizar; órganos con un NIF como nombre | — | Documentado | — | **PENDIENTE** (datos) |
| E. 404 con HTTP 200 en fichas inexistentes | — | Documentado | — | **PENDIENTE** (código, bajo) |
| E. Accesibilidad | Sin auditoría | — | — | **PENDIENTE** |
| F. README, `docs/frontend`, `docs/risk`, `docs/ccaa` | Afirmaban "solo Andalucía", "IRC PENDIENTE/vistas vacías", "irc-0.2.0", 825.243 procesos y contradicciones de licencias | Actualizados con nota de estado; las contradicciones de `ccaa/02` resueltas | Búsqueda de frases desfasadas | **CORREGIDO** (documental) |
| F. `docs/risk/01, 02, 04` y `docs/frontend/performance.md` (generados) | De la versión anterior | Aviso añadido; no regenerados (los scripts sobrescriben) | — | **BLOQUEADO POR AUTORIZACIÓN** |
| G. Pruebas | Backend 59 + 1 omitida | +17 casos; smoke tests; ciclo de vida | `06-tests.md` | **VERIFICADO**: 41/41, 76 + 1 omitida |
| G. Tests del IRC, auditoría y `perf_report` | — | No ejecutados (escriben en PostgreSQL o en documentos) | — | **BLOQUEADO POR AUTORIZACIÓN** |

## 3. Ficheros modificados

| Fichero | Cambio |
|---|---|
| `scripts/app.sh` | Reescrito (original: `scripts/app.sh.orig-20261209`) |
| `app/backend/lopublico_api/policy.py` | `license_display`, `license_text`, `PUBLISHER_TERMS`; `public_summary` sin licencias internas |
| `app/backend/lopublico_api/services.py` | Regla de fechas, `_page` (orden en dos estrategias), filtros, gráficos por año, cronología, textos, `source_labels`, `export_attribution` |
| `app/backend/lopublico_api/main.py` | `export_processes` (atribución por fuente, 403), `/methodology` (licencias, etiquetas, regla) |
| `app/backend/tests/test_stabilization.py` | **Nuevo** (17 casos) |
| `app/db/build_methodology.py` | Capa `lp_public_v2`/`lp_rel` y textos actuales (original: `.orig-20261209`) |
| `app/backend/data/methodology.json` | Regenerado (anterior: `.bak-20261209`) |
| `app/frontend/src/lib/format.ts`, `lib/types.ts` | Regla de fechas, `fmtDatePlain`, `PUBLISHER_TERMS_SHORT`, tipos |
| `app/frontend/src/app/page.tsx`, `metodologia/page.tsx`, `metodologia/riesgo/page.tsx`, `organismos/page.tsx`, `organismos/[id]/page.tsx`, `datos/page.tsx`, `contratos/page.tsx`, `components/MethodNote.tsx`, `app/globals.css` | Textos, licencias, etiquetas, fechas y responsive |
| `README.md`, `docs/frontend/{architecture,database-integration,limitations,performance,publication-policy,api}.md`, `docs/risk/{00,01,02,03,04,06}`, `docs/ccaa/02-estado.md` | Actualización documental |
| `docs/stabilization/*` | **Nuevo** (este informe y 01–07, más 2 capturas) |

Originales del código y de los documentos: `.stabilization-backup-20261209/` (léase su `LEEME.md`). La única excepción es `policy.py`, cuya diferencia se describe allí.
Artefactos regenerados: `app/frontend/.next/` y `app/frontend/public/maplibre/`. Logs y PID en `data/app-run/`.

## 4. Estado en que queda el entorno

- PostgreSQL: en marcha, sin cambios (PID 89640 durante toda la fase).
- Portal: en marcha con el código nuevo; `scripts/app.sh status` → código 0.
- Ninguna escritura en la base de datos, RAW, Parquet, la clave ni la política.

## 5. Siguiente fase recomendada (no iniciada)

Fase de **cierre de seguridad y validación de los datos publicados**: tus acciones manuales (FileVault, copia de la clave, primer commit), la decisión sobre las 6 licencias junto con una migración pequeña para las fechas derivadas (D-01/D-02), y la auditoría de las 49 comprobaciones portada a la capa publicada. Detalle y orden: `07-remaining-issues.md` §4.
