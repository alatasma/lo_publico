# 07 — Problemas pendientes y recomendaciones

Clasificación: **[AUT]** bloqueado por autorización tuya · **[DATOS]** requiere cambiar datos persistentes (migración, refresco o recarga) · **[CÓDIGO]** se puede hacer solo con código · **[EXT]** depende de terceros.

## 1. Bloqueado por autorización (no se ha tocado)

| # | Asunto | Tipo | Por qué importa | Qué hacer |
|---|---|---|---|---|
| R-01 | FileVault desactivado; clave de seudonimización sin copia verificada | [AUT] | Riesgo alto de exposición o pérdida | `01-security-checklist.md` §3 |
| R-02 | Sin commits en Git | [AUT] | Riesgo alto de pérdida; no hay historial de esta fase (respaldo manual en `.stabilization-backup-20261209/`) | Primer commit local, revisando antes `.gitignore` (`app/backend/data/` queda excluido por `data/`) |
| R-03 | Campo `license` corrupto en 6 fuentes AUTORIZADO de la política | [AUT] | Hoy se muestran como "condiciones propias del publicador"; la decisión sobre su licencia real sigue abierta | Corregir `config/publication-policy.yaml` o reclasificarlas, y después `app/db/migrate.py` (`03-data-attribution.md` §5) |
| R-04 | Revisión jurídica de Cataluña, Murcia, Valencia, Baleares y La Rioja; cartas a la DGPE y a la Junta | [AUT]/[EXT] | Requisito antes de cualquier publicación externa | `docs/project-handoff/04-security-and-legal.md` §4 |
| R-05 | IRC en `VISTA_PREVIA_INTERNA` sin validar | [AUT] | No se puede publicar sin validación con casos y revisión jurídica | `docs/risk/06-estado-y-publicacion.md` |
| R-06 | `docs/risk/01`, `02`, `04` describen la ejecución 0.2.0 | [AUT] | Los resultados vigentes (0.3.0) no están documentados en detalle | `risk/report.py` (sobrescribe esos documentos) |
| R-07 | `docs/frontend/performance.md` mide la capa v1 | [AUT] | Sin cifras de rendimiento publicadas sobre v2 | `app/backend/perf_report.py` (sobrescribe el documento) |
| R-08 | Auditoría de 49 comprobaciones solo sobre v3 | [AUT] | Lo publicado es sobre todo autonómico y no tiene auditoría equivalente | Adaptar `audit/run_audit.py` a `lp_rel` (escribe en `audit/out/`) |
| R-09 | Esquemas superados (~80 GB) y logs de prueba en `data/app-run/` | [AUT] | Disco: 256 GB libres | Borrado por bloques (`audit/housekeeping/delete_blocks.py`) |

## 2. Requiere cambiar datos persistentes (migración o refresco)

| # | Asunto | Detalle |
|---|---|---|
| D-01 | La fecha de referencia se deriva aunque la primera fecha sea imposible | Elegir la siguiente fecha verificable en la derivación de `mv_process` (`04-date-quality.md` §5) |
| D-02 | `first_year`/`last_year` de órganos y empresas incluyen años imposibles | Calcularlos solo con fechas verificables en `mv_body`/`mv_supplier` |
| D-03 | Indicadores lentos en primera carga (`/stats/overview` 2,9 s, `/stats/risk-distribution` 2,3 s, `/stats/cpv` 1,1 s) | Ampliar el cubo precalculado o crear vistas de resumen |
| D-04 | Procedimientos y estados sin normalizar entre fuentes; órganos con un NIF como nombre (Murcia) | Diccionario de normalización en una nueva release autonómica |
| D-05 | `lp_public.policy_version` en la BD = `2026-12-08.9` y el YAML = `.13` (los estados de fuente coinciden) | Se resuelve con el próximo `migrate.py` |

## 3. Mejoras solo de código (no hechas por alcance; sin riesgo para los datos)

| # | Asunto |
|---|---|
| C-01 | Neutralizar la inyección de fórmulas en el CSV (valores que empiezan por `=`, `+`, `-`, `@`). Hay que decidir antes si se acepta alterar el valor visible |
| C-02 | Pruebas de frontend y de accesibilidad (axe/Lighthouse); CI local que ejecute las suites seguras |
| C-03 | Ficha inexistente con HTTP 200 (streaming de Next.js): devolver 404 real moviendo la comprobación fuera del `Suspense` |
| C-04 | Diccionario de etiquetas del frontend (`SOURCE_LABELS`): obtenerlas siempre de la API (ya lo hacen organismos y metodología) |
| C-05 | Sustituir `@app.on_event` por *lifespan* (aviso de obsolescencia de FastAPI) |
| C-06 | Regenerar las capturas de `docs/frontend/screenshots/` |
| C-07 | Opción de `app.sh` para vaciar la caché de datos de Next tras cambios de la API (hoy la primera petición puede servir una respuesta antigua) |

## 4. Recomendación de la siguiente fase (no iniciada)

**"Fase de cierre de seguridad y validación de datos publicados"**, en este orden:
1. **Tus acciones manuales:** FileVault, copia de la clave y primer commit (R-01, R-02). Coste bajo; elimina el mayor riesgo actual.
2. **Decisiones de política:** corregir o reclasificar las 6 licencias (R-03), sincronizar con `migrate.py` y, con la misma autorización, aplicar D-01 y D-02 en una migración pequeña de la capa pública.
3. **Auditoría de los datos publicados** (R-08): portar las 49 comprobaciones a `lp_rel`/`lp_public_v2` y regenerar los informes del IRC y de rendimiento (R-06, R-07) con tu permiso para sobrescribir esos documentos.
4. **Revisión jurídica** (R-04) en paralelo, porque no depende del código.

Solo después tendría sentido plantear la validación del IRC con casos conocidos (R-05) o cualquier preparación para la publicación externa.
