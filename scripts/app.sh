#!/usr/bin/env bash
# LO PÚBLICO — portal local. Arranca/detiene la API (127.0.0.1:8765) y la web (127.0.0.1:3000). Sin servicios cloud.
#   scripts/app.sh start | stop | restart | status | build | logs
# Un proceso solo se considera de LO PÚBLICO si: escucha en el puerto del servicio, su directorio de trabajo es
# app/backend o app/frontend de ESTE proyecto y su línea de órdenes es la del servidor (uvicorn lopublico_api / next).
# El fichero PID es solo una pista: nunca se envía una señal a un PID que no supere esas tres comprobaciones.
# PostgreSQL no se detiene desde aquí (scripts/pg.sh stop). Puertos: LOPUBLICO_API_PORT, LOPUBLICO_WEB_PORT.
# Detalle: docs/stabilization/02-app-lifecycle.md
set -euo pipefail
umask 077   # logs y PID solo legibles por el propietario
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_PORT="${LOPUBLICO_API_PORT:-8765}"; WEB_PORT="${LOPUBLICO_WEB_PORT:-3000}"
RUN="$ROOT/data/app-run"; mkdir -p "$RUN"; chmod 700 "$RUN"
[[ "$API_PORT" == 8765 && "$WEB_PORT" == 3000 ]] && SUF="" || SUF="-$API_PORT-$WEB_PORT"
API_DIR="$ROOT/app/backend"; WEB_DIR="$ROOT/app/frontend"
API_PAT='uvicorn lopublico_api\.main:app'; WEB_PAT='next-server|next/dist/bin/next start|next start'
API_URL="http://127.0.0.1:$API_PORT/api/v1/health"; WEB_URL="http://127.0.0.1:$WEB_PORT/"

listeners() { lsof -nP -t -iTCP:"$1" -sTCP:LISTEN 2>/dev/null | sort -u || true; }
proc_cwd()  { lsof -a -p "$1" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p' | head -1; }
proc_args() { ps -ww -o args= -p "$1" 2>/dev/null || true; }
is_ours()   { [[ "$(proc_cwd "$1")" == "$2" ]] && proc_args "$1" | grep -Eq "$3"; }

# state <port> <dir> <pattern>  ->  "ours <pid…>" | "foreign <pid…>" | "free"
state() {
  local pids ours="" foreign="" p
  pids="$(listeners "$1")"
  [[ -z "$pids" ]] && { echo free; return; }
  for p in $pids; do if is_ours "$p" "$2" "$3"; then ours+=" $p"; else foreign+=" $p"; fi; done
  [[ -n "$foreign" ]] && { echo "foreign$foreign"; return; }
  echo "ours$ours"
}
healthy() { curl -sf -o /dev/null --max-time 5 "$1"; }

launch_api() {
  (cd "$API_DIR" && exec nohup "$ROOT/.venv/bin/python" -m uvicorn lopublico_api.main:app --host 127.0.0.1 --port "$API_PORT" \
     > "$RUN/api$SUF.log" 2>&1 < /dev/null 3>&- 4>&- 5>&- 255>&-) &
}
launch_web() {
  [[ -f "$WEB_DIR/.next/BUILD_ID" ]] || { echo "web: no hay build; construyendo (npm run build)…"; (cd "$WEB_DIR" && npm run build > "$RUN/build.log" 2>&1 < /dev/null); }
  (cd "$WEB_DIR" && LOPUBLICO_API_URL="http://127.0.0.1:$API_PORT" exec nohup node node_modules/next/dist/bin/next start -H 127.0.0.1 -p "$WEB_PORT" \
     > "$RUN/web$SUF.log" 2>&1 < /dev/null 3>&- 4>&- 5>&- 255>&-) &
}

# start_one <name> <port> <dir> <pattern> <health-url> <launcher>
start_one() {
  local name=$1 port=$2 dir=$3 pat=$4 url=$5 launcher=$6 st i
  st="$(state "$port" "$dir" "$pat")"
  case "$st" in
    ours*)    echo "$name: ya en marcha (pid ${st#ours }), no se arranca otra copia"; echo "${st#ours }" | awk '{print $1}' > "$RUN/$name$SUF.pid"; return 0;;
    foreign*) echo "$name: ERROR: el puerto $port está ocupado por un proceso que NO es de LO PÚBLICO (pid ${st#foreign }). No se toca." >&2; return 1;;
  esac
  "$launcher"
  for i in $(seq 1 60); do
    st="$(state "$port" "$dir" "$pat")"
    if [[ "$st" == ours* ]] && healthy "$url"; then
      echo "${st#ours }" | awk '{print $1}' > "$RUN/$name$SUF.pid"
      echo "$name: en marcha (pid ${st#ours }) en $url"; return 0
    fi
    sleep 1
  done
  echo "$name: ERROR: no respondió en 60 s (ver $RUN/$name$SUF.log)" >&2; return 1
}

# stop_one <name> <port> <dir> <pattern>
stop_one() {
  local name=$1 port=$2 dir=$3 pat=$4 st p i
  st="$(state "$port" "$dir" "$pat")"
  case "$st" in
    free)     echo "$name: no estaba en marcha"; rm -f "$RUN/$name$SUF.pid"; return 0;;
    foreign*) echo "$name: el puerto $port lo usa un proceso ajeno (pid ${st#foreign }); no se toca" >&2; return 1;;
  esac
  for p in ${st#ours }; do is_ours "$p" "$dir" "$pat" && kill -TERM "$p" 2>/dev/null || true; done
  for i in $(seq 1 15); do [[ "$(state "$port" "$dir" "$pat")" == free ]] && { echo "$name: detenida (pid ${st#ours })"; rm -f "$RUN/$name$SUF.pid"; return 0; }; sleep 1; done
  echo "$name: AVISO: sigue escuchando tras 15 s (pid ${st#ours }); no se fuerza. Revisar a mano." >&2; return 1
}

status_one() {
  local name=$1 port=$2 dir=$3 pat=$4 url=$5 st h
  st="$(state "$port" "$dir" "$pat")"
  healthy "$url" && h="responde" || h="no responde"
  case "$st" in
    ours*)    echo "$name: en marcha (pid ${st#ours }, 127.0.0.1:$port, $h)";;
    foreign*) echo "$name: puerto $port ocupado por un proceso AJENO (pid ${st#foreign })";;
    free)     echo "$name: detenida (puerto $port libre)";;
  esac
  [[ "$st" == ours* && "$h" == responde ]]
}

case "${1:-status}" in
  start)
    "$ROOT/scripts/pg.sh" status >/dev/null 2>&1 || "$ROOT/scripts/pg.sh" start
    rc=0
    if start_one api "$API_PORT" "$API_DIR" "$API_PAT" "$API_URL" launch_api; then
      start_one web "$WEB_PORT" "$WEB_DIR" "$WEB_PAT" "$WEB_URL" launch_web || rc=1
    else
      rc=1; echo "web: no se arranca porque la API no está disponible" >&2
    fi
    [[ $rc == 0 ]] && echo "LO PÚBLICO en http://127.0.0.1:$WEB_PORT  (API: http://127.0.0.1:$API_PORT/api/docs)"
    exit $rc;;
  stop)
    rc=0
    stop_one web "$WEB_PORT" "$WEB_DIR" "$WEB_PAT" || rc=1
    stop_one api "$API_PORT" "$API_DIR" "$API_PAT" || rc=1
    echo "(PostgreSQL sigue en marcha; detenerlo con scripts/pg.sh stop)"
    exit $rc;;
  restart) "$0" stop && "$0" start;;
  status)
    rc=0
    status_one api "$API_PORT" "$API_DIR" "$API_PAT" "$API_URL" || rc=3
    status_one web "$WEB_PORT" "$WEB_DIR" "$WEB_PAT" "$WEB_URL" || rc=3
    "$ROOT/scripts/pg.sh" status | head -1
    exit $rc;;
  build)
    # cualquier servidor Next de ESTE proyecto (en cualquier puerto) usa .next: no reconstruir debajo de él
    for p in $(pgrep -f 'next-server|next start' || true); do
      is_ours "$p" "$WEB_DIR" "$WEB_PAT" && { echo "build: hay una web de LO PÚBLICO en marcha (pid $p); detenerla antes (scripts/app.sh stop)" >&2; exit 1; }
    done
    (cd "$WEB_DIR" && npm run build);;
  logs) tail -n 50 "$RUN/api$SUF.log" "$RUN/web$SUF.log" 2>/dev/null || true;;
  *) echo "uso: $0 start|stop|restart|status|build|logs"; exit 2;;
esac
