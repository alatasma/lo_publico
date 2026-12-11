#!/usr/bin/env bash
# Clúster PostgreSQL LOCAL de LO PÚBLICO (ADR-010). Sin TCP: solo socket Unix dentro de data/pg/run, autenticación peer.
#   scripts/pg.sh init | start | stop | status | psql [args]
# Locale builtin C.UTF-8 (PG17): orden por punto de código y mayúsculas/minúsculas Unicode (igual que DuckDB).
# No se usa ninguna base de datos remota. No se guardan contraseñas: el acceso es por usuario del sistema (peer).
set -euo pipefail
umask 077
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PGBIN="${PGBIN:-/opt/homebrew/opt/postgresql@17/bin}"
PGDATA="$ROOT/data/pg/cluster17"; SOCK="$ROOT/data/pg/run"; LOG="$ROOT/data/pg/log/server.log"
DB="${LOPUBLICO_PGDATABASE:-lopublico_v3}"
export PGHOST="$SOCK" PGDATABASE="$DB"
case "${1:-status}" in
  init)
    [ -e "$PGDATA/PG_VERSION" ] && { echo "ya inicializado: $PGDATA"; exit 0; }
    mkdir -p "$PGDATA" "$SOCK" "$(dirname "$LOG")"; chmod 700 "$ROOT/data/pg" "$PGDATA" "$SOCK"
    "$PGBIN/initdb" -D "$PGDATA" --data-checksums --encoding=UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C --auth-local=peer --auth-host=reject -U "$(whoami)" >/dev/null
    cat >> "$PGDATA/postgresql.conf" <<CONF
# --- LO PÚBLICO ---
listen_addresses = ''
unix_socket_directories = '$SOCK'
unix_socket_permissions = 0700
password_encryption = scram-sha-256
log_line_prefix = '%m [%p] %u@%d '
log_statement = 'ddl'
log_min_error_statement = error
log_parameter_max_length = 0
log_parameter_max_length_on_error = 0
shared_buffers = '1GB'
work_mem = '128MB'
maintenance_work_mem = '1GB'
max_wal_size = '8GB'
CONF
    "$PGBIN/pg_ctl" -D "$PGDATA" -l "$LOG" -w start >/dev/null
    "$PGBIN/createdb" -h "$SOCK" -T template0 --locale-provider=builtin --builtin-locale=C.UTF-8 "$DB"
    echo "inicializado y arrancado: $PGDATA (socket $SOCK, sin TCP)";;
  start)  "$PGBIN/pg_ctl" -D "$PGDATA" -l "$LOG" -w start;;
  stop)   "$PGBIN/pg_ctl" -D "$PGDATA" -w stop;;
  status) "$PGBIN/pg_ctl" -D "$PGDATA" status || true;;
  psql)   shift; exec "$PGBIN/psql" -h "$SOCK" -d "$DB" -v ON_ERROR_STOP=1 "$@";;
  *) echo "uso: $0 init|start|stop|status|psql"; exit 2;;
esac
