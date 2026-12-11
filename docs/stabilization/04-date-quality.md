# 04 — Tratamiento de fechas no verificables

## 1. Diagnóstico (2026-12-09, sobre `lp_public_v2.mv_process`, 3.564.858 procesos)

| Situación | Procesos |
|---|---|
| Fecha de referencia anterior al 01/01/2000 | 13 (años 19, 201, 202, 1936, 1946, 1996…) |
| Fecha de referencia posterior a la fecha de consulta + 366 días | 4 (años 2028, 2029, 2042, 5384) |
| Sin fecha de referencia | 302.727 |

Antes de esta fase:
- El listado por defecto (`fecha_desc`) **empezaba** por 04/01/5384, 29/11/2042, 25/11/2029 y 14/12/2028; el ascendente, por los años 19, 201 y 202.
- `year`, `date_from` y `date_to` comparaban sin validar: `date_to=1999-12-31` devolvía fechas imposibles.
- Los gráficos por año de órgano y de empresa tenían límite inferior (2012), pero no superior (podían mostrar 2028 o 2042).
- La cronología ordenaba por fecha, de modo que un evento de 5384 iba al final por azar y uno del año 19 iba primero.
- **Tres reglas distintas:** capa pública (`reference_date_plausible`: 2000-01-01 → hoy + 366 días), frontend (años 1990–2100, que dejaba pasar 2028 y 2042) y series (2012 → año actual).
- Los listados de órganos y empresas muestran `first_year`/`last_year`, calculados en la vista con todas las fechas.

## 2. Regla única adoptada

Se adopta la regla que **ya existía** en la capa pública (migraciones 0007/0009, `mv_process_extra.reference_date_plausible`), sin crear una nueva:

> **Fecha verificable:** entre el 01/01/2000 y la fecha de consulta más 366 días.

- Fuera de ese intervalo la fecha se considera un **error de la fuente**: se muestra con su **valor original**, marcada "(fecha no verificable en la fuente)", y **nunca se corrige** (no se supone que falte un dígito ni se recalcula).
- Las capas internas no cambian: RAW, Parquet, releases y vistas conservan el valor; la trazabilidad (`prov_raw_sha256`, `original_url`) sigue igual.
- La ventana de las **series** (2012 → año actual) es otra cosa: un rango de visualización, que no cambia.

## 3. Dónde se aplica (solo consulta y presentación; PostgreSQL sin cambios)

| Lugar | Antes | Ahora | Código |
|---|---|---|---|
| Buscador, orden por fecha | Fechas imposibles en cabeza | Primero las verificables (en orden), después las no verificables y al final las vacías. Ningún proceso se oculta (`total` igual) | `services._page`: conjuntos ≤ 20.000 procesos, una consulta con clave de orden; mayores, dos fases sobre el índice `(reference_date DESC, id)` |
| Filtros `year`, `date_from`, `date_to` | Incluían fechas imposibles | Solo consideran fechas verificables (`year=2042` → 0) | `services._filters` |
| Portada y series (`mv_cube`) | Ventana 2012 → año actual | Sin cambios (las 17 fechas imposibles ya quedaban fuera) | — |
| Gráficos por año de órgano y empresa | Sin límite superior | `reference_date ≤ fecha de consulta + 366 días` | `body_detail`, `supplier_detail` |
| Ficha: fecha de referencia y fechas de resultados | Marca para años < 1990 o > 2100 | Marca con la regla única | `format.ts: fmtDate / isPlausibleDate` |
| Cronología | Orden por fecha | Verificables (cronológico), después no verificables y al final sin fecha; cada evento lleva `date_verifiable` y una nota explica la regla | `services._timeline` |
| Listados de órganos y empresas (`first_year`–`last_year`) | Marca para años < 1990 o > 2100 | Marca con la regla única ("año no verificable en la fuente"). El valor sigue siendo el de la vista | `format.ts: fmtYear` |
| Tabla "órganos más activos" de la portada | Años sin marca | Marcados con `fmtYear` | `app/page.tsx` |
| CSV | Sin aviso | `reference_date` sin corregir; el pie explica la regla y cuenta las filas no verificables | `main.export_processes` |
| Metodología | Calidad: "fecha imposible (p. ej. año 201 o 5384)", 0 procesos en v1 | 17 procesos en v2, con la regla explícita | `build_methodology.py` |
| Fechas que no proceden de fuentes (umbrales legales del IRC, fecha de edición) | `fmtDate` (podía marcarlas) | `fmtDatePlain`, sin marca de validez | `metodologia/*` |

Evidencia visual: `docs/stabilization/screenshots/01-ficha-fecha-no-verificable.png` (ficha del proceso con adjudicación del año 5384).

## 4. Pruebas (todas pasan)

- `test_first_page_has_no_unverifiable_dates[fecha_desc|fecha_asc]`: la primera página (50 procesos) no contiene fechas no verificables.
- `test_unverifiable_dates_are_kept_and_go_last[una_consulta|dos_fases]`: recorre las 8.818 filas de `mc_registro_contratos` (con fechas de 1936, 1946 y 2042) con **las dos estrategias de paginación**. Comprueba que no se pierde ni se repite ningún proceso, que el orden es verificables → no verificables → sin fecha y que las no verificables siguen apareciendo.
- `test_date_filters_ignore_unverifiable_dates`: `year=2042`, `date_to=1999-12-31` y `date_from=2030-01-01` → 0.
- `test_timeline_marks_and_orders_unverifiable_dates`: la adjudicación de 5384 va después de la formalización de 2021, marcada, con nota.
- `test_body_years_have_no_future_years` y `test_series_stay_in_window`.
- Rendimiento: el listado por defecto tarda ~0,4 s (dominado por el recuento total, como antes); la búsqueda aproximada sigue por debajo del presupuesto de 1,5 s (la primera versión del cambio lo superaba, 2,06 s, y se corrigió).

## 5. Limitaciones que quedan (no se corrigen sin recargar datos)

- **La fecha de referencia de un proceso no se recalcula.** Si la adjudicación tiene una fecha imposible, la vista la toma igualmente como fecha de referencia (`coalesce(primera adjudicación, formalización, anuncio)`) aunque haya una formalización válida. Elegir la siguiente fecha válida es un cambio de la regla de derivación de la capa pública: requiere migración y refresco de vistas (pendiente de autorización).
- `mv_cube` agrupa por año: dentro del año en curso cuenta fechas posteriores a hoy (hasta el 31/12). Efecto mínimo; para corregirlo hay que refrescar la vista.
- `first_year`/`last_year` de órganos y empresas se calculan en la vista con todas las fechas: se marcan, pero no se recalculan.
- Fechas de eventos (`mv_event`) y de resultados: se marcan y se ordenan, pero no se cuentan en ningún indicador.
- 302.727 procesos sin fecha: aparecen al final de los listados ordenados por fecha y no entran en series ni filtros por fecha.
