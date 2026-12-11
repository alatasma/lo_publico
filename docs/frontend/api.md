# API pública local (v1)

Base: `http://127.0.0.1:8765/api/v1`. Documentación interactiva: `http://127.0.0.1:8765/api/docs` (OpenAPI en `/api/openapi.json`).
- Solo `GET` y solo campos autorizados (ver `publication-policy.md`).
- Errores en JSON `{"error": "…"}`:
  - 404 no publicado;
  - 422 parámetros no válidos o paginación excesiva;
  - 503 base de datos no disponible o consulta demasiado amplia;
  - 500 genérico (se registra sin datos personales).

| Endpoint | Descripción |
|---|---|
| `/health` | Estado, rol de BD (`lopublico_app`, solo lectura), versión de la política, publicación externa |
| `/policy` | Resumen de la política de publicación (fuentes, estados, licencias, campos) |
| `/stats/overview` | Indicadores. Cada uno con `definition`, `denominator`, `period`, `source`, `limitations`, `updated_at` |
| `/stats/timeseries?split=&year_from=&year_to=` | Procesos, resultados y procesos formalizados por año (desglose opcional: `source`, `is_minor`, `contract_type`, `procedure`, `province`) |
| `/stats/distribution?dim=&year_from=&year_to=&contract_type=` | Distribución de procesos por `contract_type`, `procedure`, `status`, `source`, `province`, `is_minor`, `execution_place_scope`, con denominador |
| `/stats/cpv?limit=` | Divisiones CPV (2 dígitos). Solo licitaciones |
| `/stats/top-bodies?limit=` | Órganos ordenados por **número de procesos** (no por importe) |
| `/processes` | Buscador. Parámetros: `q` (texto completo en español; si no hay coincidencias, búsqueda aproximada por trigramas → `match_mode: "aproximada"`), `file_number` (prefijo), `body` / `body_id`, `supplier` (nombre o CIF) / `supplier_id`, `year`, `date_from`, `date_to`, `province` (ES611–ES618), `contract_type`, `procedure`, `status`, `is_minor`, `source`, `sort` (`fecha_desc`, `fecha_asc`, `objeto`, `expediente`, `importe_desc`, `importe_asc`: importe adjudicado sin IVA solo si hay un único resultado con importe publicable y ≥ 1 €; sin importe al final), `page`, `page_size` ≤ 100 |
| `/processes/export.csv` | Los mismos filtros. Máximo 1.000 filas. Solo campos autorizados |
| `/processes/{id}` | Ficha: proceso, resultados con adjudicatarios, cronología (`events`, `not_available`), procedencia y notas |
| `/bodies`, `/bodies/{id}` | Órganos de contratación: búsqueda; ficha con serie anual, tipos y proveedores por nº de procesos |
| `/suppliers`, `/suppliers/{id}` | Proveedores persona jurídica: búsqueda por nombre o CIF; ficha con denominaciones publicadas por separado, serie anual, órganos y procedimientos |
| `/territory/provinces?year_from=&year_to=&contract_type=` | Procesos por provincia de ejecución, más `without_province` |
| `/territory/geometry` | GeoJSON de las provincias de España (IGN, CC BY 4.0, simplificado); con `?region=XX`, solo las de esa comunidad |
| `/methodology` | Metodología, fuentes, capas de datos, cobertura, calidad, campos ausentes y limitaciones |

## Ejemplos
```bash
curl -s 'http://127.0.0.1:8765/api/v1/processes?q=limpieza&province=ES618&is_minor=true&year=2024&page_size=5'
curl -s 'http://127.0.0.1:8765/api/v1/processes/junta_licitaciones:2985b9154b66355b'
curl -s 'http://127.0.0.1:8765/api/v1/suppliers?q=B41372459'
curl -s 'http://127.0.0.1:8765/api/v1/stats/distribution?dim=procedure&year_from=2020&year_to=2024'
```

## IRC (señales de riesgo)
| Endpoint | Descripción |
|---|---|
| `/risk/methodology` | Metodología pública y versionada del IRC: 10 indicadores con todos sus campos, índice compuesto, umbrales por fecha y aviso |
| `/processes/{id}/risk` | Estado de publicación y aviso. Solo con `features.irc` en AUTORIZADO, o en VISTA_PREVIA_INTERNA con la publicación externa desactivada, devuelve:<br>- puntuación (o "no calculable") y fiabilidad;<br>- calidad y cobertura por separado;<br>- desglose por familias;<br>- señales activadas, no activadas y no evaluables, con motivo, evidencia y comparación.<br>Hoy: **PENDIENTE** (sin resultados) |

## Cambios de la fase de estabilización (2026-12-09)
- Todos los endpoints admiten `?region=XX` (código de comunidad).
- **Fechas:** regla única de fecha verificable (01/01/2000 → fecha de consulta + 366 días). En los órdenes `fecha_desc`/`fecha_asc` las fechas
  no verificables y las ausentes van al final; `year`, `date_from` y `date_to` solo consideran fechas verificables; la respuesta de
  `/processes` incluye `date_rule`; la cronología de `/processes/{id}` marca cada evento con `date_verifiable`.
- **Licencias:** el campo `license` solo contiene un identificador estándar (`CC BY x.y`); si la política no lo declara, el texto indica
  las condiciones propias del publicador. `/policy` añade `license_standard`, `license_note`, `label` y `landing`.
- **`/processes/export.csv`:** columnas `region_code` y `original_url` añadidas; el pie lista **solo las fuentes presentes** con su
  atribución, licencia (regla anterior), ficha de origen, nº de filas y fechas de descarga, además de la versión de la política, los filtros
  y la regla de fechas. Responde **403** si alguna fuente presente no está autorizada o no tiene texto de atribución.
- `/bodies` y `/bodies/{id}` devuelven `source_labels`; `/methodology` devuelve `source_labels` y `date_rule`.
