# 05 — Revisión funcional y visual del portal

**Método (2026-12-09):** navegador real (pestaña de vista previa) a 1280 px y a 375 px (iPhone SE). Barrido automático del texto de 17 URLs buscando patrones problemáticos ("Junta de Andalucía" fuera de sus fuentes, identificadores internos `xx_*`, textos de licencia internos, años imposibles, `undefined`/`NaN`). Medida del ancho de página en móvil (`scrollWidth`) en 11 páginas, y revisión del código de `app/frontend/src`.

## 1. Defectos encontrados y corregidos

| # | Página / elemento | Defecto | Corrección | Verificado |
|---|---|---|---|---|
| I-01 | Portada, Metodología (nota metodológica), fichas | Licencia mostrada con el texto interno de la política ("…-> PENDIENTE… recargar 2025 y 2026…", "campo Socrata…", "versión NO especificada…") | Regla de licencia mostrable (`03-data-attribution.md`) | ✅ barrido sin coincidencias |
| I-02 | Portada (limitaciones) y `/?region=CT` | "Los contratos menores publicados son solo los de la Junta de Andalucía" (también en Cataluña) | Texto de la API y de `methodology.json` | ✅ |
| I-03 | Portada (CPV) | Denominador "solo licitaciones de la Junta" | Texto genérico | ✅ |
| I-04 | `/contratos?region=CT` | Nota de cobertura "Junta de Andalucía, CC BY 4.0" | Nota con la versión de la política y PLACSP no publicado | ✅ |
| I-05 | `/territorio?region=CT` | Limitación "lo declara solo como 'Andalucía'" | Texto válido para cualquier comunidad | ✅ |
| I-06 | `/metodologia` | Toda la página describía la capa v1: 825.243 procesos, "cobertura limitada a la Junta", 7 fuentes internas, calidad de v1 | `build_methodology.py` adaptado a `lp_public_v2` y `lp_rel`; `methodology.json` regenerado (3.564.858 procesos, 6.452 órganos, 35 fuentes internas, calidad real) | ✅ |
| I-07 | `/organismos`, ficha de organismo, `/metodologia` | Fuentes autonómicas con su identificador interno (`ct_pscp_publicacions`) | La API devuelve `source_labels`; la metodología usa `source_labels` | ✅ |
| I-08 | `/contratos`, `/comunidades` en móvil | Scroll horizontal de toda la página (1.549 px y 803 px sobre 360 px): los `sr-only` (absolutos) de las tablas escapaban del contenedor con scroll | `.overflow-x-auto { position: relative; }` en `globals.css` | ✅ 360/360 |
| I-09 | `/metodologia` en móvil | Desbordamiento nuevo (447 px), aparecido al pasar de 7 a 35 fuentes internas: tabla sin contenedor con scroll dentro de una rejilla | Contenedor `overflow-x-auto` y `min-w-0` en las columnas | ✅ 360/360 |
| I-10 | `/contratos` (orden por defecto) | Primeras filas con fechas 5384, 2042, 2029 y 2028 | `04-date-quality.md` | ✅ primera fila 04/12/2026 |
| I-11 | Ficha (cronología) | Evento del año 5384 sin explicación y orden arbitrario | Marcado, al final y con nota | ✅ captura `01` |
| I-12 | `/datos` (licencias) | "Los datos de la Junta de Andalucía se publican bajo CC BY 4.0" como si fuera la única fuente | Texto por fuente con enlace a la metodología | ✅ |
| I-13 | Nota metodológica, portada y buscador vacío | "fuentes autonómicas con licencia abierta": hay fuentes municipales (Ayto. de Madrid) y fuentes con condiciones propias | "fuentes autonómicas y municipales autorizadas" | ✅ |
| I-14 | Portada, tabla de órganos | `first_year`–`last_year` sin marcar | `fmtYear` | ✅ |

Ancho en móvil tras las correcciones (375 px, `scrollWidth`/`clientWidth`): `/`, `/contratos`, `/comunidades`, `/territorio`, `/metodologia`, `/metodologia/riesgo`, `/datos`, `/empresas`, `/organismos`, ficha de contrato, ficha de empresa y ficha de organismo → **360/360** en todas.

## 2. Revisado sin defectos claros

- **Navegación:** 8 enlaces principales, migas de pan, "Saltar al contenido", selector de ámbito con las 13 comunidades con datos marcadas con ●; el 404 propio funciona.
- **Buscador y filtros:** texto, búsqueda aproximada con aviso, filtros avanzados, paginación (límite de 10.000 con mensaje) y botón CSV.
- **Fichas:** procedencia, licencia, enlace original, resultados por lote, personas físicas como "dato no publicado".
- **Empresas y organismos:** listados y fichas con gráficos por año.
- **Territorio y mapa:** mapa provincial (MapLibre sin teselas externas).
- **IRC:** aviso permanente, rótulo "VISTA PREVIA INTERNA — NO PUBLICABLE", "Índice no calculable" con calidad y cobertura separadas (captura `01`).
- **Identidad visual:** sin cambios de diseño.

## 3. Detectado y NO corregido (fuera del alcance o requiere datos)

| # | Elemento | Problema | Motivo |
|---|---|---|---|
| N-01 | Filtro "Procedimiento" | Valores sin normalizar entre fuentes: "Abierto simplificado" / "Abierto Simplificado" / "Obert Simplificat" / "Procedimiento Abierto Simplificado"… | Normalización de datos: requiere nueva release |
| N-02 | Listado y fichas (Murcia) | Algunos órganos tienen un NIF como nombre (p. ej. "B46149555") | Error de la fuente o del mapeo: requiere recarga |
| N-03 | Ficha inexistente | Muestra la página "no encontrado", pero con HTTP 200 (streaming de Next.js con `loading.tsx`) | Limitación conocida del framework; la API sí devuelve 404 |
| N-04 | Portada, CPV, distribución de IRC | Primera carga lenta: `/stats/overview` 2,9 s, `/stats/risk-distribution` 2,3 s, `/stats/cpv` 1,1 s en la API (después, caché de Next 30–120 s) | Optimizarlo requiere un cubo o vista precalculada nueva, es decir, una migración |
| N-05 | Caché de Next | Tras cambiar la API, la primera petición de cada URL puede servir una respuesta antigua (*stale-while-revalidate*, hasta 120 s) | Comportamiento esperado; se documenta en el runbook |
| N-06 | `docs/frontend/screenshots/` | Capturas de la época solo-Andalucía | Regenerarlas no aporta a la estabilidad; pendiente |
| N-07 | Accesibilidad | Sin auditoría WCAG ni pruebas automáticas | Fuera del alcance de esta fase |
| N-08 | Ficha con fecha de referencia no verificable | Muestra la fecha imposible como "fecha de referencia" aunque exista otra fecha válida | Ver `04-date-quality.md` §5 |
