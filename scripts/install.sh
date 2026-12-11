#!/usr/bin/env bash
# Instalación reproducible de la aplicación LO PÚBLICO (piloto controlado, solo este equipo).
#   scripts/install.sh --check     # solo comprueba requisitos y estado; no cambia nada (código 0 si todo está listo)
#   scripts/install.sh             # instala dependencias fijadas, construye la web, prepara directorios y aplica migraciones
#   scripts/install.sh --dev       # además, dependencias de pruebas (pytest, pypdf, playwright)
#
# Requisitos del sistema: macOS o Linux; Python 3.12; Node.js >= 20 (con npm); OpenSSL; PostgreSQL 17 (PGBIN) con el clúster de
# datos ya construido (scripts/run_phase3.sh y siguientes: la base NO se reconstruye aquí). Navegador para la interfaz.
# Nada se publica fuera del equipo: API y web escuchan solo en 127.0.0.1.
set -euo pipefail
umask 077
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CHECK=0; DEV=0
for a in "$@"; do case "$a" in --check) CHECK=1;; --dev) DEV=1;; *) echo "uso: $0 [--check] [--dev]"; exit 2;; esac; done
PY="${PYTHON:-python3.12}"; PGBIN="${PGBIN:-/opt/homebrew/opt/postgresql@17/bin}"
fail=0; ok() { echo "  [ok]    $*"; }; ko() { echo "  [falta] $*"; fail=1; }; warn() { echo "  [aviso] $*"; }

echo "1. Requisitos del sistema"
command -v "$PY" >/dev/null && [[ "$("$PY" -c 'import sys;print(sys.version_info[:2]>=(3,12))')" == True ]] && ok "Python $("$PY" --version 2>&1)" || ko "Python 3.12 ($PY)"
if command -v node >/dev/null; then nv="$(node -p 'process.versions.node.split(".")[0]')"; [[ "$nv" -ge 20 ]] && ok "Node.js $(node --version)" || ko "Node.js >= 20 (hay $(node --version))"; else ko "Node.js >= 20"; fi
command -v npm >/dev/null && ok "npm $(npm --version)" || ko "npm"
command -v openssl >/dev/null && ok "$(openssl version | cut -d' ' -f1-2)" || ko "OpenSSL (copias cifradas)"
[[ -x "$PGBIN/pg_ctl" && -x "$PGBIN/pg_dump" ]] && ok "PostgreSQL $("$PGBIN/postgres" --version | awk '{print $3}') en $PGBIN" || ko "PostgreSQL 17 en \$PGBIN ($PGBIN)"

echo "2. Datos"
[[ -f "$ROOT/data/pg/cluster17/PG_VERSION" ]] && ok "clúster de datos en data/pg/cluster17" || ko "clúster de datos (constrúyalo con los scripts de datos; ver README)"
if "$ROOT/scripts/pg.sh" status >/dev/null 2>&1 && "$ROOT/scripts/pg.sh" status | grep -q "server is running"; then ok "PostgreSQL en marcha (socket local, sin TCP)"; else warn "PostgreSQL detenido: scripts/pg.sh start"; fi

echo "3. Entorno de la aplicación"
[[ -x "$ROOT/.venv/bin/python" ]] && ok "entorno Python .venv" || { [[ $CHECK == 1 ]] && ko "entorno .venv (se crea al instalar)"; }
[[ -d "$ROOT/app/frontend/node_modules" ]] && ok "dependencias de la web" || { [[ $CHECK == 1 ]] && ko "dependencias de la web (se instalan al instalar)"; }
[[ -f "$ROOT/app/frontend/.next/BUILD_ID" ]] && ok "web construida" || { [[ $CHECK == 1 ]] && ko "web sin construir (se construye al instalar)"; }
for d in data/secrets data/app-run data/backups; do
  if [[ -d "$ROOT/$d" ]]; then perm="$(stat -f %Lp "$ROOT/$d" 2>/dev/null || stat -c %a "$ROOT/$d")"; [[ "$perm" == 700 ]] && ok "$d (0700)" || warn "$d con permisos $perm (se corrigen a 0700 al instalar)"; else [[ $CHECK == 1 ]] && warn "$d no existe (se crea al instalar)"; fi
done
[[ -f "$ROOT/data/secrets/supplier-ref.key" ]] && ok "clave de identificadores opacos presente" || warn "sin clave de identificadores opacos: si viene de otro equipo, RESTAURE la copia antes de arrancar (scripts/backup.py restore --apply-state); si no, se generará una nueva al primer uso"

if [[ $CHECK == 1 ]]; then
  if [[ -x "$ROOT/.venv/bin/python" ]]; then
    n="$("$ROOT/.venv/bin/python" -I -c "import sys;sys.path.insert(0,'$ROOT/app/backend');from lopublico_api import auth;print(sum(1 for u in auth.list_users() if u['role']=='admin' and u['active']))" 2>/dev/null || echo 0)"
    [[ "$n" -ge 1 ]] && ok "$n administrador(es) activo(s)" || warn "ningún administrador: .venv/bin/python -I scripts/users.py add <usuario> --role admin"
  fi
  echo; [[ $fail == 0 ]] && echo "Listo para instalar o ya instalado." || echo "Faltan requisitos (marcados [falta])."
  exit $fail
fi
[[ $fail == 0 ]] || { echo "Corrija los requisitos marcados [falta] y vuelva a ejecutar."; exit 1; }

echo "4. Instalación"
[[ -x "$ROOT/.venv/bin/python" ]] || "$PY" -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/pip" install -q --disable-pip-version-check -r "$ROOT/requirements.txt" -r "$ROOT/app/backend/requirements.txt"
[[ $DEV == 1 ]] && "$ROOT/.venv/bin/pip" install -q --disable-pip-version-check pytest -r "$ROOT/app/backend/requirements-dev.txt"
(cd "$ROOT/app/frontend" && npm ci --no-audit --no-fund --loglevel=error)
mkdir -p "$ROOT/data/secrets" "$ROOT/data/app-run" "$ROOT/data/backups"
chmod 700 "$ROOT/data/secrets" "$ROOT/data/app-run" "$ROOT/data/backups"
find "$ROOT/data/secrets" -type f -exec chmod 600 {} +
if "$ROOT/scripts/pg.sh" status | grep -q "server is running"; then
  "$ROOT/.venv/bin/python" -I "$ROOT/app/db/migrate.py"            # migraciones pendientes + sincronización de la política (desde el YAML)
else
  warn "PostgreSQL detenido: migraciones no aplicadas (scripts/pg.sh start y vuelva a ejecutar)"
fi
"$ROOT/scripts/app.sh" stop >/dev/null 2>&1 || true
"$ROOT/scripts/app.sh" build
echo
echo "Instalado. Siguientes pasos:"
echo "  - primer administrador:   .venv/bin/python -I scripts/users.py add <usuario> --role admin"
echo "  - arrancar:               scripts/app.sh start   ->  http://127.0.0.1:3000"
echo "  - comprobar:              .venv/bin/python -I scripts/healthcheck.py"
echo "  - copia de seguridad:     .venv/bin/python -I scripts/backup.py create"
