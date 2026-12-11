# LO PÚBLICO — El dinero público, a la vista de todos

Infraestructura abierta para adquirir, conservar, entender, normalizar y mostrar datos de contratación pública española, con
trazabilidad hasta el fichero original. Empezó por Andalucía (fase 1, abajo) y hoy incluye un portal local multiterritorio.

## Estado actual (verificado el 2026-12-09)

| Pieza | Estado |
|---|---|
| Portal web | **Funciona solo en local** (Next.js 127.0.0.1:3000 + FastAPI 127.0.0.1:8765). La publicación externa está **desactivada** |
| Capa pública | `lp_public_v2`: **3.564.858 procesos** de 25 fuentes y **13 territorios** con datos (Cataluña, Andalucía, Asturias, C. Valenciana, Murcia, Castilla y León, Canarias, Ayto. de Madrid, Illes Balears, Aragón, Melilla, Navarra, La Rioja) |
| PLACSP nacional | Cargado **internamente** (release `lp_r2026_12_v4`, ≈ 5,38 M procesos). **No autorizado** para publicación |
| IRC | Implementado en versión **experimental** (`irc-0.3.0-experimental`) y visible solo como **vista previa interna** (`VISTA_PREVIA_INTERNA`). No validado ni autorizado para publicación |
| Importes | **No se pueden sumar como gasto público** (acuerdos marco, lotes, importes repetidos e IVA distinto por fuente) |
| Git | Repositorio sin commits |

Documentos de referencia: `docs/project-handoff/HANDOFF.md` (auditoría del 2026-12-09) y `docs/stabilization/00-stabilization-report.md`
(fase de estabilización). Las secciones siguientes describen cada fase tal como se construyó; donde el estado cambió se indica.

## Fase 1 — Data Discovery & Data Acquisition (Andalucía)

Datos reales de **Andalucía** descargados de fuentes oficiales, con trazabilidad completa y un primer modelo común. (La fase 1 no incluía
dashboard, API ni frontend: llegaron después.)

## Qué hay aquí

```
lo publico/
├── connectors/connector-es-andalucia/    conector reproducible (Python) + tests
│   ├── connector_es_andalucia/           acquire · junta · ted · codelists · stage · junta_csv · normalize · profile · report · locate
│   └── tests/                            pytest (fixtures sintéticas con la estructura CODICE real)
├── data/
│   ├── raw/          originales intactos: placsp/ junta-andalucia/ ted/ registro-contratos/ perfiles-contratante/ otros/
│   ├── staging/      Parquet por fichero RAW (codice/, junta_menores/, ted/)
│   ├── processed/    modelo común (andalucia/<tabla>/), codelists.parquet
│   └── metadata/     downloads.jsonl (procedencia por descarga), runs/, logs/, profile/, raw_inventory.csv
├── docs/
│   ├── source-inventory.md        inventario de fuentes, licencias, estado de validación
│   ├── data-dictionary.md         campos observados y correspondencias entre fuentes
│   ├── data-quality-report.md     métricas reales de calidad
│   ├── acquisition-report.md      qué se descargó, volúmenes, hashes, problemas, pendientes
│   ├── architecture-decisions.md  ADR-001…009
│   └── generated/                 profile.md y acquisition.md (regenerados por el pipeline)
├── scripts/run_all.sh             pipeline completo
└── requirements.txt
```

## Reproducir desde cero

Requisitos: Python 3.12 (probado con 3.12.16 en macOS), unos 25 GB libres y conexión a Internet. No hacen falta credenciales.

```bash
cd "lo publico"
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt

# todo: descarga incremental + staging + modelo + perfilado + informes
scripts/run_all.sh

# solo reprocesar lo ya descargado
SKIP_DOWNLOAD=1 scripts/run_all.sh

# tests
cd connectors/connector-es-andalucia && ../../.venv/bin/python -m pytest -q tests
```

Una primera ejecución completa descarga unos 13 GB, la mayor parte de PLACSP. A unos 2–3 MB/s, que es lo observado
desde los servidores de Hacienda, tarda 1–2 h. Las siguientes ejecuciones solo bajan lo que ha cambiado:
el servidor responde 304 o con el mismo ETag para lo que no ha cambiado (ADR-003).

## Explorar los datos

```python
import duckdb
P = "data/processed/andalucia"
duckdb.sql(f"""
  SELECT p.source_id, year(a.award_date) y, count(*) n, round(sum(a.awarded_tax_exclusive)/1e6,1) meur
  FROM '{P}/awards/*.parquet' a JOIN '{P}/processes/*.parquet' p USING (process_id)
  WHERE p.scope_class <> 'execution_only'
  GROUP BY ALL ORDER BY 1, 2
""").show()
```

Para obtener el XML original de un proceso:
`python -m connector_es_andalucia.locate --process-id <process_id>` (ejecutar desde `connectors/connector-es-andalucia`).

## Principios aplicados

- RAW nunca se modifica. Cada descarga registra la URL, el ETag/Last-Modified, el SHA-256, el tamaño, el nº de registros, la licencia,
  el estado de validación, los errores y el `run_id` (`data/metadata/downloads.jsonl`).
- Cada fila procesada apunta al fichero, miembro y posición de su original. Los duplicados no se borran: se enlazan (`entry_versions`).
- No se fusionan entidades por nombre (ADR-006). Los datos personales se minimizan: los contactos solo quedan en RAW y los DNI/NIE
  se sustituyen por un seudónimo HMAC (ADR-007).
- TLS siempre verificado (ADR-008). Las APIs internas sin licencia no se raspan en masa (ADR-009).

## Licencias

El código de LO PÚBLICO es Apache-2.0 (falta añadir el fichero `LICENSE`). **Esa licencia no cubre los datos.** Cada fuente
tiene sus condiciones (ver `docs/source-inventory.md` § Licencias). `data/` está en `.gitignore`: los datos se regeneran
desde las fuentes oficiales y RAW no debe redistribuirse tal cual.

## Fase 2 — auditoría (2026-12-08)

Informe de decisión: **`docs/audit/00-informe-final.md`**. Reproducir: `scripts/run_audit.sh v3`.
Datos derivados vigentes (candidata): `data/derived/v3/` (`LOPUBLICO_DERIVED_VERSION`, por defecto v3). La v1 (`data/staging`,
`data/processed`) está retirada: contiene DNI/NIE fuera de RAW y espera aprobación para borrarse. **No usar sumas de importes**
hasta la migración (ver `docs/audit/01-integridad.md`).

## Fase 3 — PostgreSQL local, histórico TED y DIR3 (2026-12-08)

Informe: **`docs/fase3/01-informe-fase3.md`**. Reproducir: `scripts/run_phase3.sh` (`NET=1` para actualizar descargas).
- PostgreSQL 17 **local y sin TCP**: `scripts/pg.sh start|stop|status|psql`. Base `lopublico_v3`.
- Esquemas: `lp_mirror_v3` (copia exacta de v3), `lp_r2026_12_v3` (release modelada, candidata), `lp_ext_ted_hist_ted_bulk_0_1_1`,
  `lp_ext_dir3_2026_12_08`, `lp_restricted`, `lp_meta`.
- Borrados pendientes de autorización: `docs/fase3/00-solicitud-de-borrado.md`.
- FileVault y copia de la clave: `docs/fase3/02-filevault-y-copia-de-clave.md`.
- **No usar sumas de importes como gasto** (acuerdos marco, lotes y duplicidades sin resolver). **No redistribuir** datos de PLACSP ni
  del Registro de Contratos.

## Portal público v0.1 (local) — 2026-12-08

Aplicación web: Next.js en `app/frontend` + FastAPI en `app/backend`, sobre la capa pública `lp_public` de PostgreSQL. Todo local.

```bash
# primera vez
.venv/bin/pip install -r app/backend/requirements.txt
(cd app/frontend && npm install)
.venv/bin/python -I app/db/migrate.py --refresh      # capa pública: migraciones, política y vistas materializadas
.venv/bin/python -I app/db/build_methodology.py      # metodología publicable (agregados)

# arrancar / detener / estado
scripts/app.sh start      # PostgreSQL (si hace falta) + API 127.0.0.1:8765 + web 127.0.0.1:3000; no duplica instancias
scripts/app.sh stop       # detiene SOLO procesos verificados como de LO PÚBLICO (PostgreSQL sigue: scripts/pg.sh stop)
scripts/app.sh status     # estado real por puerto + salud HTTP (código 0 si ambos responden)
scripts/app.sh build      # reconstruye la web (exige tenerla detenida)
# detalle del ciclo de vida: docs/stabilization/02-app-lifecycle.md

# pruebas
(cd app/backend && ../../.venv/bin/python -m pytest -q tests)   # seguridad/publicación, funcionales, rendimiento, estabilización
(cd app/backend && ../../.venv/bin/python -I perf_report.py)    # docs/frontend/performance.md
```

- Web: http://127.0.0.1:3000 · API: http://127.0.0.1:8765/api/docs
- Documentación: `docs/frontend/` (`architecture.md`, `database-integration.md`, `publication-policy.md`, `api.md`, `ui-system.md`,
  `performance.md`, `limitations.md`). Capturas: `docs/frontend/screenshots/`.
- **Política de publicación:** `config/publication-policy.yaml`. *(Actualizado 2026-12-09)* Se publican la Junta de Andalucía y 23 fuentes
  autonómicas y municipales AUTORIZADO; PLACSP, TED, DIR3 y 6 fuentes autonómicas están PENDIENTE; el Registro de Contratos y SiREC son
  NO_PUBLICABLE. La aplicación usa el rol de solo lectura `lopublico_app`, que solo ve `lp_public_v2`, `lp_public` (política) y `lp_ref`.
- Licencias mostradas: solo identificadores estándar (`CC BY x.y`); las fuentes sin licencia estándar en la política se muestran con
  "condiciones propias del publicador". El CSV exportado atribuye cada fuente presente (`docs/stabilization/03-data-attribution.md`).

## Índice de Riesgo en la Contratación (IRC) — experimental, NO publicado (2026-12-08)

Señales estadísticas explicables por procedimiento: R001–R010. R005 y R007 están definidos pero no se pueden calcular con los datos
actuales. **No determina ilegalidad, fraude ni corrupción.** Documentación en `docs/risk/` y metodología versionada en
`config/risk-methodology.yaml` (`irc-0.3.0-experimental`).

```bash
.venv/bin/python -m pytest -q risk/tests        # conjunto sintético (normales, anómalos, incompletos, límite)
.venv/bin/python -I risk/run.py real            # cálculo interno -> esquema nuevo lp_risk_run_<id> (no sobrescribe)
.venv/bin/python -I risk/report.py              # docs/risk/01, 02, 04
.venv/bin/python -I risk/publish.py             # apunta la capa pública a la última ejecución (NO cambia el estado de publicación)
```
Estado de publicación *(actualizado 2026-12-09)*: `features.irc: VISTA_PREVIA_INTERNA` en `config/publication-policy.yaml`. El portal local
muestra el IRC con el aviso "vista previa interna — no publicable"; con publicación externa la API respondería 403. Metodología vigente:
`irc-0.3.0-experimental`; la ejecución vigente (`20261209T032937Z`) se calculó sobre `lp_rel` (9,48 M procesos). Requisitos para publicar:
`docs/risk/06-estado-y-publicacion.md`.

## Comunidades autónomas (2026-12-08)
Estado y arquitectura: `docs/ccaa/02-estado.md`. Descubrimiento de fuentes: `docs/ccaa/00-resumen-descubrimiento.md`. Guía para añadir fuentes:
`docs/ccaa/01-guia-conector.md`. Publicadas *(2026-12-09)*: 13 territorios (Cataluña, Andalucía, Asturias, C. Valenciana, Murcia, Castilla y León, Canarias, Ayto. de Madrid, Illes Balears, Aragón, Melilla, Navarra, La Rioja). Selector de ámbito en la web y página `/comunidades`.
```bash
cd connectors/connector-es-ccaa && PYTHONPATH=. ../../.venv/bin/python -m connector_es_ccaa.acquire && PYTHONPATH=. ../../.venv/bin/python -m connector_es_ccaa.stage \
  && PYTHONPATH=. ../../.venv/bin/python -m connector_es_ccaa.normalize && cd ../.. && .venv/bin/python -I pg/build_ccaa.py && .venv/bin/python -I app/db/migrate.py --refresh-v2
```

## Piloto controlado (2026-12-10)
Acceso con usuario y contraseña, solo desde este equipo. Hay tres perfiles: Consulta, Analista y Administrador. Se registran auditoría y exportaciones, y las copias de seguridad van cifradas.
Guía de operación: **`docs/operacion/README.md`** (instalación con `scripts/install.sh`, usuarios con `scripts/users.py`, copias con `scripts/backup.py`,
salud con `scripts/healthcheck.py`). Detalle técnico: `docs/risk/17-fase6-preparacion-operativa.md`.
