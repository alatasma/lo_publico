# 03 — Estado de la aplicación web

## 1. Cómo se ha comprobado

- Código inspeccionado: `app/backend/lopublico_api/*.py`, `app/frontend/src/**`, `app/db/migrations/*.sql`.
- **El portal ya estaba en marcha** al empezar la auditoría (API PID 21764 y web PID 21765, arrancados hoy a las 06:09 con el build `.next` de las 06:09). Se intentó arrancar una copia temporal y falló por puerto ocupado, así que todas las pruebas HTTP se hicieron **contra la instancia ya en marcha**, que se ha dejado como estaba.
- ⚠️ `scripts/app.sh status` responde "API: detenida / Web: detenida" aunque ambos procesos escuchan en 3000 y 8765. El fichero PID (`data/app-run/*.pid`) guarda el PID del subshell (21761/21763, ya muerto) y no el del servidor. Es un fallo del script: `app.sh stop` tampoco los detendría.
- Pruebas HTTP: todas las rutas de la web y los endpoints de la API devolvieron 200 (404 en una ruta inexistente). Se comprobó que el HTML contiene datos reales (p. ej. "3.564.858" procesos en la portada; cronología real en una ficha).
- Sin navegador: no se ha verificado visualmente la interfaz hoy; existen capturas previas en `docs/frontend/screenshots/` (portal solo-Andalucía), `docs/ccaa/screenshots/` y `docs/risk/screenshots/`.

## 2. Funcionalidades

| Funcionalidad | Estado | Ruta(s) / componentes | Datos | Notas |
|---|---|---|---|---|
| Portada / Observatorio | **IMPLEMENTADA Y PROBADA** | `/` · `src/app/page.tsx`, `IndicatorStrip`, `YearChart`, `RiskHistogram` | Reales (`/stats/overview`, `/stats/timeseries`, `/stats/cpv`, `/stats/top-bodies`) | Solo recuentos; sin importes agregados por diseño |
| Navegación | **IMPLEMENTADA Y PROBADA** | `Header`, `NavLinks`, `Breadcrumbs`, `Footer`, `RegionSelect` | — | Selector de ámbito con 19 comunidades; marca con ● las 13 con datos |
| Buscador de contratos | **IMPLEMENTADA Y PROBADA** | `/contratos` · `SearchBar`, `FilterForm` | Reales (`/processes`) | Texto completo español + trigramas; búsqueda aproximada solo si la exacta no da resultados |
| Filtros | **IMPLEMENTADA Y PROBADA** | `FilterForm` | Reales | Año, fechas, provincia, tipo, procedimiento, estado, menor, fuente, órgano, proveedor, región, rango IRC |
| Paginación | **IMPLEMENTADA Y PROBADA** | `/contratos` | Reales | 100/página máx.; desplazamiento máx. 10.000 (422 si se supera) |
| Fichas individuales | **IMPLEMENTADA Y PROBADA** | `/contratos/[id]` · `RiskPanel`, `MethodNote` | Reales (`/processes/{id}`, `/processes/{id}/risk`) | Procedencia, licencia y enlace original incluidos |
| Cronología de expedientes | **IMPLEMENTADA Y PROBADA** (limitada) | dentro de la ficha | Reales (`mv_event`) | Muestra "fecha no válida en la fuente" y "no disponible en la fuente". Sin modificaciones ni prórrogas (las fuentes publicadas no las traen) |
| Empresas | **IMPLEMENTADA Y PROBADA** | `/empresas`, `/empresas/[id]` | Reales | Personas físicas: "dato no publicado". Sin fusión por nombre |
| Organismos | **IMPLEMENTADA Y PROBADA** | `/organismos`, `/organismos/[id]` | Reales | Por nombre/clave de fuente; nivel DIR3 no publicado (PENDIENTE). Ficha del mayor órgano ~0,7 s (medido sobre v1) |
| Territorio | **IMPLEMENTADA Y PROBADA** | `/territorio`, `/comunidades` · `TerritoryExplorer`, `CommunityMap` | Reales (`/territory/*`, `/regions`) | Solo nivel provincial; comunidades uniprovinciales sin provincia inferida |
| Mapas | **IMPLEMENTADA PERO NO PROBADA HOY** visualmente | MapLibre, GeoJSON IGN local (`app/backend/data/`) | Reales | Sin teselas externas. Los GeoJSON están en una carpeta ignorada por Git |
| Gráficos | **IMPLEMENTADA PERO NO PROBADA HOY** visualmente | `Chart`, `YearChart`, `RiskHistogram` (ECharts) | Reales | Alternativa en tabla ("Ver los datos como tabla") |
| Transparencia y metodología | **IMPLEMENTADA Y PROBADA** | `/metodologia`, `/metodologia/riesgo` | `methodology.json` (generado 2026-12-09 05:09 UTC) + `/risk/methodology` | |
| Datos abiertos | **PARCIALMENTE IMPLEMENTADA** | `/datos` | Reales | Documenta la API y ofrece CSV de búsqueda ≤ 1.000 filas. **Descargas masivas deshabilitadas.** El pie del CSV dice siempre "Fuente: Junta de Andalucía, CC BY 4.0", también para otras comunidades (error de atribución, comprobado con `region=CT`) |
| API | **IMPLEMENTADA Y PROBADA** | `app/backend` · `/api/docs` | Reales | 21 endpoints GET; ver §3 |
| Autenticación | **NO IMPLEMENTADA** (por diseño: portal público de solo lectura) | — | — | No hay usuarios ni sesiones |
| IRC en la ficha y filtros | **IMPLEMENTADA Y PROBADA — VISTA PREVIA INTERNA** | `RiskPanel`, `RiskHistogram`, filtros `irc_min/max` | Reales (`lp_public_v2.mv_risk_*`, 3,56 M filas) | La API responde `available: true, preview: true` con aviso. **BLOQUEADA para publicación externa** por validación y revisión jurídica |
| Responsive | **IMPLEMENTADA PERO NO PROBADA HOY** | Tailwind | — | Capturas de ancho estrecho previas (`docs/frontend/screenshots/09-*`, `10-*`) |
| Accesibilidad | **PARCIALMENTE IMPLEMENTADA** | "Saltar al contenido", tablas alternativas, `aria-label` | — | No hay auditoría WCAG ni pruebas automáticas (axe/Lighthouse) en el repositorio |
| PLACSP en el portal | **BLOQUEADA POR AUTORIZACIONES** | — | Cargado internamente (5,38 M procesos) | Solo recuentos agregados internos por región (`/regions`) |
| Publicación en Internet | **NO IMPLEMENTADA / BLOQUEADA** | — | — | Solo 127.0.0.1; `LOPUBLICO_EXTERNAL_PUBLICATION=0` |

No se ha encontrado ningún endpoint que devuelva datos de ejemplo ni datos simulados. Los únicos datos sintéticos están en pruebas (`risk/tests/synthetic.py`, fixtures de conectores) y en el esquema `lp_risk_synth`, que la API no consulta.

## 3. Conexión frontend ⇄ backend ⇄ PostgreSQL

- **Frontend** (Next.js App Router, renderizado en servidor): `src/lib/api.ts` llama a `LOPUBLICO_API_URL` (por defecto `http://127.0.0.1:8765`) con `fetch` y `revalidate` (30–120 s). El navegador no habla con PostgreSQL. Errores → `ApiError` y `src/app/error.tsx`; carga → `loading.tsx`; 404 → `not-found.tsx`.
- **Backend** (FastAPI): pool `psycopg_pool` (1–8 conexiones) por socket Unix como `lopublico_app`, `autocommit`, consultas siempre parametrizadas; dimensiones y órdenes de listas cerradas.
- **Seguridad API:** CORS solo `http://127.0.0.1:3000` y solo `GET`; cabeceras `nosniff` y `no-referrer`; log de acceso con plantilla de ruta (sin parámetros); errores sin detalle (500 genérico, 503 por timeout o BD caída, 403 por contenido no autorizado); proyección de cada respuesta sobre los campos `AUTORIZADO` de `config/publication-policy.yaml` (que se lee en caliente).
- **Endpoints** (`/api/v1`): `health`, `policy`, `methodology`, `regions`, `stats/overview`, `stats/timeseries`, `stats/distribution`, `stats/cpv`, `stats/top-bodies`, `stats/risk-distribution`, `processes`, `processes/export.csv`, `processes/{id}`, `processes/{id}/risk`, `risk/methodology`, `bodies`, `bodies/{id}`, `suppliers`, `suppliers/{id}`, `territory/provinces`, `territory/geometry`. Todos admiten `?region=XX`.
- **Vistas consultadas:** `mv_process`, `mv_process_extra`, `mv_process_amount`, `mv_result`, `mv_result_supplier`, `mv_supplier`, `mv_supplier_name`, `mv_body`, `mv_event`, `mv_provenance`, `mv_cube`, `mv_region_summary(2)`, `mv_risk_run/score/signal` (todas en `lp_public_v2`), `policy_*` (`lp_public`), `lp_ref.province`.
- **Rendimiento:** `docs/frontend/performance.md` mide 1–739 ms por caso **sobre 825.243 procesos (v1)**. Con v2 (3,56 M) no hay medición documentada; hoy `stats/risk-distribution` tardó 2,3 s y la exportación CSV 0,26 s; el resto < 0,2 s. Los tests de rendimiento (presupuesto 1,5 s) pasaron hoy.
- **Pendiente:** sumas de importes (bloqueadas por calidad), descargas masivas, ranking híbrido de búsqueda, nivel DIR3 de entidad, medición de rendimiento sobre v2.
