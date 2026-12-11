# 02 — Ciclo de vida del portal (arranque, parada y procesos)

## 1. Diagnóstico del fallo (verificado el 2026-12-09)

`scripts/app.sh` (versión anterior) lanzaba:

```bash
(cd app/backend && nohup .venv/bin/python -m uvicorn … & echo $! > data/app-run/api.pid)
(cd app/frontend && nohup node node_modules/next/dist/bin/next start … & echo $! > data/app-run/web.pid)
```

`$!` es el PID del primer proceso lanzado, pero en los dos casos ese proceso **no es el servidor**:
- **API:** `.venv/bin/python` apunta al Python *framework* de Homebrew, que relanza el binario `Python.app/Contents/MacOS/Python` como proceso nuevo. El servidor real (21764) quedó huérfano (PPID 1) y el PID guardado (21761) murió.
- **Web:** `next start` arranca un proceso hijo `next-server (v15.5.29)` (21765); el CLI (21763) terminó.

Consecuencias observadas:
- `status` respondía "detenida" con el portal en marcha.
- `stop` no detenía nada.
- `start` intentaba lanzar una segunda copia, que moría con "address already in use".
- **Riesgo:** si macOS reutilizaba los PIDs 21761/21763 para otro programa, `stop` le habría enviado `kill`.

## 2. Diseño propuesto (documentado antes de modificar el script)

Un proceso solo se considera **de LO PÚBLICO** si cumple las tres condiciones:

| Servicio | Escucha en | Directorio de trabajo (`lsof -d cwd`) | Línea de órdenes contiene |
|---|---|---|---|
| API | `127.0.0.1:8765` (`LOPUBLICO_API_PORT`) | `<raíz>/app/backend` | `uvicorn lopublico_api.main:app` |
| Web | `127.0.0.1:3000` (`LOPUBLICO_WEB_PORT`) | `<raíz>/app/frontend` | `next-server` o `next start` |

Reglas:
- **El fichero PID no es una fuente de verdad.** Solo se usa como pista y se vuelve a validar. Tras arrancar se guarda el PID real del proceso en escucha.
- **`start`:**
  - si el puerto tiene un proceso nuestro → "ya en marcha" (no duplica);
  - si lo tiene un proceso ajeno → error, no se arranca y no se toca el proceso ajeno;
  - si está libre → arranca y espera a la comprobación de salud (API: `/api/v1/health`; web: `GET /`) hasta 60 s.
- **`stop`:**
  - solo envía `SIGTERM` a procesos que cumplen las tres condiciones;
  - espera hasta 15 s a que liberen el puerto;
  - si no lo liberan, avisa sin escalar a `SIGKILL` (decisión manual);
  - un proceso ajeno en el puerto se informa y no se toca;
  - **PostgreSQL nunca se detiene** desde `app.sh`.
- **`status`:** estado de cada servicio (nuestro / ajeno / libre), su PID, la salud HTTP y el estado de PostgreSQL. Código de salida 0 si los dos servicios responden; 3 si no.
- Si falta `app/frontend/.next/BUILD_ID`, `start` construye la web como antes. Nueva orden `build`, que exige tener la web detenida (reconstruir debajo de un servidor en marcha lo rompe).
- Puertos configurables (`LOPUBLICO_API_PORT`, `LOPUBLICO_WEB_PORT`) para poder probar el ciclo de vida en puertos alternativos sin tocar la instancia principal.

## 3. Implementación (hecha el 2026-12-09)

- `scripts/app.sh` reescrito; el original se conserva en `scripts/app.sh.orig-20261209`.
- Órdenes: `start | stop | restart | status | build | logs`.
- Identificación: `lsof -iTCP:<puerto> -sTCP:LISTEN` (proceso en escucha), `lsof -d cwd` (directorio de trabajo) y `ps -o args`, que debe contener `uvicorn lopublico_api.main:app` o `next-server`/`next start`.
- Los ficheros `data/app-run/{api,web}.pid` guardan ahora el **PID real del servidor**, pero solo como información: `stop` vuelve a validar antes de enviar `SIGTERM`.
- `build` se niega si hay **cualquier** servidor Next de este proyecto en marcha, en cualquier puerto, porque comparten `.next`.
- Si la API no arranca, la web no se arranca.
- `umask 077`: logs y PID nuevos solo legibles por el propietario.
- Puertos alternativos: `LOPUBLICO_API_PORT` / `LOPUBLICO_WEB_PORT`. Sus logs y PID llevan el sufijo `-<api>-<web>`.

```bash
scripts/app.sh start     # arranca lo que falte; no duplica
scripts/app.sh status    # código 0 = API y web responden; 3 = no
scripts/app.sh stop      # solo procesos verificados de LO PÚBLICO; PostgreSQL sigue
scripts/app.sh restart
scripts/app.sh build     # reconstruye la web (exige tenerla parada)
```

## 4. Pruebas realizadas (2026-12-09)

| # | Prueba | Resultado |
|---|---|---|
| 1 | `status` con el portal original en marcha (PIDs 21764/21765, que el script anterior no veía) | ✅ "en marcha (pid 21764 / 21765, responde)", código 0 |
| 2 | `start` con el portal ya en marcha en 3000/8765 | ✅ "ya en marcha, no se arranca otra copia"; no se lanzó ningún proceso |
| 3 | Puertos alternativos 8766/3001: `status` → `start` → `start` → `status` | ✅ detenida (código 3) → arrancada y sana → sin duplicar → en marcha (código 0) |
| 4 | `build` con una web del proyecto en marcha | ✅ se niega (código 1) |
| 5 | `stop` en 8766/3001, y `stop` de nuevo | ✅ detenidas; la segunda vez, "no estaba en marcha" |
| 6 | **Proceso ajeno** (`python -m http.server` en 8767, otro directorio) con `LOPUBLICO_API_PORT=8767`: `start`, `status` y `stop` | ✅ `start` se niega ("NO es de LO PÚBLICO… No se toca"); `status` lo marca como AJENO; `stop` no lo toca; el proceso ajeno siguió vivo y lo detuvo después quien lo lanzó |
| 7 | Instancia principal durante las pruebas 3–6 | ✅ intacta (mismos PIDs) |
| 8 | `stop` de la instancia principal, tras comprobar que sus procesos eran de LO PÚBLICO (puerto + directorio + orden) | ✅ detenida en < 2 s; PostgreSQL siguió en marcha (PID 89640 durante toda la fase) |
| 9 | `build` → `start` (tres veces durante la fase) y `restart` final | ✅ arranca, PID real guardado, `status` código 0 |

**No probado:** un servidor que no responda a `SIGTERM` en 15 s (el script avisa y no fuerza); el arranque desde una sesión de terminal distinta, porque todas las pruebas se hicieron desde la misma.

Durante las pruebas se crearon en `data/app-run/` cinco logs de prueba: `api-test.log`, `api-8766-3001.log`, `web-8766-3001.log`, `api-8767-3001.log` y `web-8767-3001.log`. Los `.pid` de prueba ya los retiró `stop`. No se han borrado los logs; puedes eliminarlos cuando quieras. Los `api.pid`/`web.pid` vigentes ya se crean en 600.
