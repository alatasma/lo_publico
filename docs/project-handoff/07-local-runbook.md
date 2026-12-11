# 07 — Cómo ejecutar el proyecto en local

Todos los comandos se han tomado de los scripts existentes (`scripts/*.sh`, `README.md`, `app/frontend/README.md`). Se ejecutan desde la raíz
`/Users/andres/Documents/lo publico` (la ruta tiene un espacio: usar comillas).

## 1. Requisitos

| Requisito | Valor esperado | Comprobado |
|---|---|---|
| macOS (Apple Silicon) | — | V |
| PostgreSQL 17 Homebrew | `/opt/homebrew/opt/postgresql@17/bin` (sobrescribible con `PGBIN`) | V (17.12) |
| Python 3.12 en `.venv` | `.venv/bin/python` | V |
| Node 20+ y `npm` | `app/frontend/node_modules` ya instalado | V (instalado); versión de Node NV |
| Disco | `data/` ocupa 314 GB; hay 256 GB libres | V |
| Red | Solo para descargas (`NET=1`, `run_all.sh` sin `SKIP_DOWNLOAD`) | — |

Primera instalación (ya hecha en este equipo; **no repetir salvo en un equipo nuevo**):
```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install -r app/backend/requirements.txt
(cd app/frontend && npm install)
```

## 2. PostgreSQL

```bash
scripts/pg.sh status      # estado
scripts/pg.sh start       # arranca (socket en data/pg/run, sin TCP)
scripts/pg.sh stop        # detiene
scripts/pg.sh psql        # consola como administrador local (base lopublico_v3)
```
`scripts/pg.sh init` solo inicializa un clúster nuevo (no hace nada si ya existe). Log del servidor: `data/pg/log/server.log`.

## 3. Portal (API + web)

```bash
scripts/app.sh start      # PostgreSQL si hace falta + API 127.0.0.1:8765 + web 127.0.0.1:3000
scripts/app.sh status
scripts/app.sh logs
scripts/app.sh stop       # detiene API y web; PostgreSQL sigue (scripts/pg.sh stop)
```

- URLs: web **http://127.0.0.1:3000** · API **http://127.0.0.1:8765/api/v1/** · OpenAPI **http://127.0.0.1:8765/api/docs**. Next reenvía `/api/*` a la API, así que también funciona `http://127.0.0.1:3000/api/docs`.
- `app.sh start` ejecuta `npm run build` **solo si** no existe `app/frontend/.next/BUILD_ID`. Si se cambia el frontend hay que reconstruir a mano: `(cd app/frontend && npm run build)`.
- Variables: `LOPUBLICO_API_URL` (lo fija `app.sh`), `LOPUBLICO_EXTERNAL_PUBLICATION` (no definir; por defecto 0). No hay secretos que configurar.

⚠️ **Fallo conocido:** `app.sh` guarda en `data/app-run/*.pid` el PID de un subshell, no el del servidor. Consecuencias: `status` dice "detenida" con el portal en marcha, `stop` no lo detiene y `start` intentará arrancar otra copia (fallará con "address already in use"). Hasta corregirlo:
```bash
lsof -nP -iTCP:3000 -iTCP:8765 -sTCP:LISTEN     # ver qué está escuchando realmente
# detener a mano los PIDs que muestre lsof (python … uvicorn y next-server)
```
En el momento de esta auditoría el portal **estaba en marcha** (PIDs 21764 y 21765, desde las 06:09 del 2026-12-09) y se ha dejado así.

## 4. Comprobaciones de funcionamiento

```bash
curl -s http://127.0.0.1:8765/api/v1/health
# esperado: {"status":"ok","db_role":"lopublico_app","read_only":true,"policy_version":"2026-12-08.13","external_publication_enabled":false}
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:3000/
```

Pruebas seguras (no escriben en la BD):
```bash
(cd connectors/connector-es-andalucia && ../../.venv/bin/python -m pytest -q tests)
(cd connectors/connector-es-ccaa && PYTHONPATH=. ../../.venv/bin/python -m pytest -q tests)
(cd app/backend && ../../.venv/bin/python -m pytest -q tests)      # requiere PostgreSQL en marcha
```
Pruebas que **escriben** (usarlas sabiendo lo que hacen): `.venv/bin/python -m pytest -q risk/tests` (escribe `lp_risk_synth` y `lp_risk.run`).

## 5. Pipelines (escriben datos; no ejecutar sin decidirlo)

| Script | Qué hace |
|---|---|
| `scripts/run_all.sh` (`SKIP_DOWNLOAD=1` para no descargar) | Fase 1: adquisición incremental Andalucía → staging → modelo → perfilado → informes |
| `scripts/run_audit.sh v3` (`NET=1` consulta TED y páginas legales) | Auditoría de 49 comprobaciones → `audit/out/v3/`, `docs/audit/evidencias-v3.md` |
| `scripts/run_phase3.sh` (`NET=1` descarga TED/DIR3) | Espejo v3, verificación, auditoría en PG, release, extensiones |
| `scripts/rebuild_national.sh` | Espejo v4 (PLACSP nacional) → release v4 → `lp_rel` |
| `scripts/rebuild_ccaa.sh` | Normalizar CCAA → release CCAA nueva → `lp_rel` → refrescar `lp_public_v2` |
| `.venv/bin/python -I app/db/migrate.py --refresh` / `--refresh-v2` | Migraciones de la capa pública, sincronizar política, refrescar vistas |
| `.venv/bin/python -I app/db/build_methodology.py` | Regenera `app/backend/data/methodology.json` |
| `.venv/bin/python -I risk/run.py real` → `risk/report.py` → `risk/publish.py` | Nueva ejecución del IRC (esquema nuevo de ~53 GB) → informes → apuntar la capa pública |
| `scripts/pseudonym_key_backup.sh export|verify-backup|fingerprint|restore` | Copia cifrada de la clave (interactivo, pide frase de paso) |

Los constructores no sobrescriben: si el esquema de destino existe, se detienen o se saltan.

## 6. Parada completa

```bash
scripts/app.sh stop          # (ver fallo conocido en §3)
scripts/pg.sh stop
```
