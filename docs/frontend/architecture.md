# Arquitectura del portal LO PÚBLICO v0.1

> **Estado vigente (2026-12-09, fase de estabilización):** el portal funciona **solo en local** y lee la capa pública multiterritorio **`lp_public_v2`** (3.564.858 procesos de 25 fuentes y 13 territorios; las tablas de política siguen en `lp_public`). PLACSP está cargado internamente para toda España, pero **no está autorizado** para publicación. El IRC es **experimental** y está en **VISTA_PREVIA_INTERNA**. **No se pueden sumar importes como gasto público.** La publicación externa sigue **desactivada**. Detalle: `docs/stabilization/00-stabilization-report.md`.

```
 navegador ──► Next.js (127.0.0.1:3000, app/frontend)  ──/api/v1/* (proxy)──►  FastAPI (127.0.0.1:8765, app/backend)
                                                                                   │ rol lopublico_app (solo lectura)
                                                                                   ▼ socket Unix local (sin TCP)
                                    PostgreSQL 17 · base lopublico_v3 · esquema lp_public_v2 (vistas materializadas; política en lp_public)
                                                                                   │ construidas por el administrador local
                                                                                   ▼
                     lp_r2026_12_v3 (release) · lp_mirror_v3 · lp_meta · lp_restricted · lp_ext_*   ← CAPA INTERNA (nunca expuesta)
```

## Capas
| Capa | Qué contiene | Quién accede |
|---|---|---|
| Interna | RAW (`data/raw`), clave de seudonimización, `lp_mirror_v3`, `lp_r2026_12_v3`, `lp_meta` (procedencia, ejecuciones), `lp_restricted` (personas físicas), extensiones TED/DIR3, auditoría | Administrador local (peer). **Nunca** la aplicación |
| Pública | Esquema `lp_public_v2` (antes `lp_public`, que conserva las tablas de política): vistas materializadas filtradas por la política (`policy_source`), DNI/NIE enmascarados, sin personas físicas, sin rutas | Rol `lopublico_app`: `CONNECT` + `USAGE lp_public` + `SELECT` sobre las vistas públicas; transacciones solo lectura; `statement_timeout` 8 s |
| API | FastAPI: valida parámetros (listas cerradas), consultas parametrizadas, **proyección por política** de cada respuesta, saneado de texto, límites de paginación (100 por página, 10.000 de desplazamiento), exportación ≤ 1.000 filas, solo `GET` | Next.js (servidor) y el navegador a través del proxy |
| Web | Next.js (App Router, TypeScript, Tailwind, ECharts, MapLibre sin teselas externas). Datos solo desde la API | Usuario |

## Decisiones
- **La aplicación nunca usa el administrador de PostgreSQL.** `pg_hba.conf` mapea el usuario del sistema al rol `lopublico_app` solo para la base
  `lopublico_v3` (`peer map=lpapp`), sin contraseña ni TCP. Copias de los ficheros originales: `pg_hba.conf.bak-20261208`, `pg_ident.conf.bak-20261208`.
- **Doble barrera de publicación.** Primero, las vistas `lp_public_v2.mv_*` solo contienen fuentes `AUTORIZADO`. Después, la API proyecta cada
  respuesta sobre la lista de campos `AUTORIZADO` de `config/publication-policy.yaml`. Un campo que no está en la lista no sale. Ver `publication-policy.md`.
- **Sin cambios en el modelo existente.** Todo lo nuevo vive en `lp_public` mediante migraciones versionadas (`app/db/migrations`, registradas con
  sha256 en `lp_public.schema_migration`; una migración aplicada no se puede editar). Los índices se crean solo sobre vistas de `lp_public`.
- **Sin agregados monetarios.** Los indicadores son recuentos con definición, denominador, periodo, fuente, limitaciones y fecha. Los
  importes individuales solo se muestran cuando `amount_scope = 'resultado'` y el resultado no es un duplicado.
- **Rendimiento.** Vistas materializadas e índices GIN (texto completo en español y trigramas), y un cubo precalculado para los indicadores
  (`performance.md`). Refresco: `.venv/bin/python -I app/db/migrate.py --refresh` y después `app/db/build_methodology.py`.
- **Escalado a otras comunidades.** La capa pública se define por fuente (`policy_source`). Una comunidad nueva aporta su conector, su
  release y su entrada en la política. Las vistas filtran por política, no por Andalucía (hoy hay 13 territorios publicados); el mapa y la etiqueta de provincia ya son
  específicos (NUTS3 ES61x).

## Arranque / parada
`scripts/app.sh start | stop | status | logs` (arranca PostgreSQL si hace falta, la API y la web).
