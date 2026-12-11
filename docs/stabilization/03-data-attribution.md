# 03 — Atribución de datos y exportaciones

## 1. Problema (verificado el 2026-12-09)

1. `export_processes` (`app/backend/lopublico_api/main.py`) escribía siempre al pie del CSV: *"Fuente: Junta de Andalucía, CC BY 4.0"*, también en una exportación de Cataluña (`region=CT`).
2. Cada fila del CSV, cada ficha y el resumen `/policy` mostraban como **licencia** el campo `license` de `config/publication-policy.yaml`. En seis fuentes AUTORIZADO ese campo no es una licencia, sino texto truncado con notas internas del proceso de descubrimiento:

| Fuente | Contenido actual del campo `license` (resumido) |
|---|---|
| `ct_pscp_publicacions`, `ct_pscp_publicacions_2019_2022` | `Llicència oberta d'ús d'informació - Catalunya (campo Socrata licenseId=SEE_TERM` (truncado) |
| `ib_contratos_caib` | `Creative Commons Attribution (cc-by), versión NO especificada. Leído en la ficha'all'). No incluye CPV. Los menores < 5.000 EUR…` |
| `mc_contratos_menores_2014_2022`, `mc_contratos_menores_2023_2025`, `mc_registro_contratos` | `Aviso legal del portal de Datos Abiertos de la Región de Murcia (https://datosab` (truncado) |
| `mc_registro_contratos_2014_2018` | lo anterior + notas de codificación ("'À'=Ó… número de serie Excel… Un CS") |
| `vc_roc_contratos` | `Creative Commons Attribution (cc-by, sin versión) … -> PENDIENTE. Un dataset CKAN por año… recargar 2025 y 2026 en cada ciclo…` |

Ese texto aparecía literalmente en la portada (nota metodológica), en `/metodologia`, en las fichas y en el CSV.

## 2. Cómo se identifica la fuente de cada registro

- Cada proceso de `lp_public_v2.mv_process` tiene `source` (identificador de la fuente de la política) y `region_code`.
- `lp_public_v2.mv_provenance` guarda por proceso: fichero original, sha256, periodo, URL de descarga, `acquired_at` y nº de versiones.
- La política aporta por fuente `status`, `attribution`, `license`, `landing` y `label`.
- La API proyecta cada registro con `policy.project()`, que lanza `PermissionError` (→ 403) si la fuente no está AUTORIZADO.

## 3. Diseño aplicado

**Regla de licencia mostrable** (`policy.license_display`): solo se presenta como licencia un identificador estándar que encaje con `^CC BY(-SA)? x.y( ES)?$`. En cualquier otro caso se muestra:

> "Condiciones de reutilización propias del publicador (sin licencia estándar verificada en la política): consulte la ficha de origen"

y la URL de `landing`. **No se inventa ninguna licencia**: no se reescribe "CC BY 3.0 ES" para Baleares ni "CC BY 4.0" para Valencia, aunque `license_evidence` lo sugiera, porque el campo `license` de la política no lo declara así. **La política no se ha modificado.**

**CSV** (`GET /api/v1/processes/export.csv`):
- Columnas: los campos `AUTORIZADO` de `EXPORT_FIELDS`. Se añaden `region_code` y `original_url` (trazabilidad: enlace al registro de la fuente). `license` y `attribution` por fila siguen la regla anterior.
- Pie (`#`), construido **solo con las fuentes presentes en las filas exportadas** (`services.export_attribution`):
  - fecha de generación (UTC), versión de la política, filas exportadas frente al total que cumple los filtros, orden;
  - filtros aplicados (texto saneado de DNI/NIE y rutas);
  - aviso de que no hay importes agregados ni datos de personas físicas;
  - regla de fechas y nº de filas con fecha no verificable;
  - por cada fuente presente: etiqueta, identificador, nº de filas, **texto de atribución de la política (literal)**, licencia (regla anterior), ficha de origen y rango de fechas de descarga (`acquired_at`). Esto cubre además a Murcia, cuya atribución exige citar la fecha de actualización.
- **Bloqueo:** si una fuente presente no está `AUTORIZADO` o no tiene texto de atribución, la exportación completa responde **403**. Hoy ninguna fuente autorizada carece de atribución, así que el bloqueo no se activa con los datos reales; un test lo provoca simulando una política sin atribución para `junta_menores`.
- Sin cambios: máximo 1.000 filas, descargas masivas deshabilitadas y solo fuentes AUTORIZADO (doble barrera: vistas + proyección).

**Resto de la API y de la web:**
- `/policy`: `license` (estándar o `null`), `license_standard`, `license_note`, `label`, `landing`.
- `/methodology`: la licencia de cada fuente sigue la misma regla; se añaden `label` por fuente y `source_labels`.
- Fichas y búsqueda: `license` sigue la regla (CC BY 4.0, o el texto de condiciones del publicador).
- Portada y metodología: "(condiciones de reutilización propias del publicador)" en lugar del texto interno.
- `/datos`: el párrafo de licencias ya no dice que todo es "Junta de Andalucía, CC BY 4.0"; explica que cada fuente tiene sus condiciones y que el CSV incluye la atribución de las fuentes que contiene.

## 4. Pruebas (todas pasan; `app/backend/tests/test_stabilization.py`)

| Prueba | Qué comprueba |
|---|---|
| `test_csv_andalucia_attribution` | `region=AN&q=limpieza`: solo fuentes de la Junta; pie con su atribución literal y "Licencia: CC BY 4.0" |
| `test_csv_other_region_is_not_attributed_to_junta` | `region=CT&q=neteja`: solo fuentes `ct_*`; el pie **no** menciona a la Junta; sí a la Generalitat; la licencia es "condiciones propias del publicador" y no aparece "Socrata" |
| `test_csv_lists_exactly_the_sources_present` | Búsqueda nacional `q=limpieza`: el conjunto de fuentes del pie es **exactamente** el de las filas (13 fuentes) y el recuento por fuente coincide; incluye filtros y regla de fechas |
| `test_csv_blocked_when_a_source_has_no_attribution` | Con la atribución de `junta_menores` vaciada (simulada): Andalucía → 403; Cataluña → 200 |
| `test_license_display_only_standard_identifiers` | CC BY 4.0 se conserva; Cataluña, Baleares, Valencia y Murcia → `None` / texto de condiciones |
| `test_policy_endpoint_does_not_leak_internal_license_notes` | `/policy` sin "PENDIENTE", "->" ni "recargar" en `license` |

Exportaciones manuales comprobadas: `region=AN&q=limpieza` (1.000 de 9.539, una fuente), `region=CT&q=neteja` (1.000 de 15.531), `region=IB` (1.000 de 31.954, Baleares con "condiciones propias") y `q=limpieza` (1.000 de 22.761, 13 fuentes).

## 5. Pendiente de decisión del responsable

1. **Corregir el campo `license` de las seis fuentes** en `config/publication-policy.yaml`, cuando se confirme cuál es la licencia, o reclasificarlas. Es un cambio de la política y no se ha hecho. Mientras tanto se muestran como "condiciones propias del publicador".
2. Revisión jurídica de esas fuentes antes de cualquier publicación externa (`docs/project-handoff/04-security-and-legal.md` §4).
3. Exportación: los valores que empiezan por `=`, `+`, `-` o `@` no se neutralizan (riesgo de inyección de fórmulas al abrir el CSV en una hoja de cálculo). Neutralizarlos alteraría el valor de la fuente: es una decisión pendiente.
