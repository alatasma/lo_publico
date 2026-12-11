# Fase 6 — Entrega 4: exportación de resultados del IRC

Fecha: 2026-12-10. Material interno.

## Qué se puede exportar

| Origen en la aplicación | Endpoint | Formatos |
|---|---|---|
| Ficha del expediente: «Informe PDF del expediente» | `/api/v1/risk/export/process/{id}.pdf` | PDF |
| Barra de selección del explorador | `/api/v1/risk/export/selection.{fmt}?id=…` | CSV, XLSX, PDF |
| Página de comparación | `…/selection.{fmt}?origin=comparacion&id=…` | CSV, XLSX, PDF |
| Explorador: «Exportar estos resultados» (con los filtros y el orden aplicados) | `/api/v1/risk/export/search.{fmt}?…` | CSV, XLSX, PDF |
| Análisis por órgano, con periodo opcional | `/api/v1/risk/export/body/{id}.{fmt}?year_from&year_to` | CSV, XLSX, PDF |

### Contenido

**Informe de expediente (PDF):**
- portada;
- identificación del procedimiento;
- IRC y composición por familias, con la fórmula aplicada;
- indicadores con señal, con explicación y evidencias;
- indicadores sin señal y no evaluables, con sus motivos;
- limitaciones de interpretación;
- trazabilidad: ejecución, versión, huellas, integridad y ficheros de cada regla.

**Selección y búsqueda:**
- *XLSX*: hojas Resumen, Expedientes (con filtros, panel fijo y enlaces a la ficha), Indicadores por expediente, Metodología, Indicadores (definición), Fuentes y atribución, y Exportación.
- *PDF*: portada, resumen, frecuencia por indicador, tabla de expedientes, metodología y atribución.
- *CSV*: UTF-8 con BOM, separador punto y coma y coma decimal; al final, notas con el identificador, los filtros y la atribución.

**Órgano:**
- *Contenido*: identificación, periodo, resumen con volumen, señales, cobertura e IRC, distribución, cobertura, evolución anual, indicadores con frecuencia, datos ausentes y contribución, indicadores por año, tipos de expediente y tabla de expedientes.
- *XLSX*: una hoja por bloque, más metodología, fuentes y exportación.

## Privacidad y seguridad

- **Sin datos de proveedores:** ni nombres, ni NIF, ni claves, ni referencias.
  - Solo expedientes publicados y campos autorizados por `policy.project("process")`.
  - Antes de generar cada fichero se comprueba que no haya claves ni campos de proveedor; si los hubiera, la API responde 403.
- **Atribución obligatoria:** se incluye la de cada fuente presente (`export_attribution`, la misma que en la exportación de búsqueda existente). Una fuente no atribuible bloquea la exportación.
- **Límites:**
  - búsqueda y tabla de órgano: 1.000 expedientes (`EXPORT_MAX_ROWS`; la política mantiene deshabilitadas las descargas masivas);
  - selección: 100 expedientes;
  - tablas en PDF: 200 filas;
  - 30 exportaciones por minuto (429);
  - sin paginación de exportaciones: no se puede recorrer el conjunto completo.
- **Control de publicación:** el mismo que el resto del IRC. Responde 422 si no está autorizado y 403 con publicación externa. Todos los documentos llevan el aviso «Vista previa interna — no publicable».
- **Registro:** `data/app-run/exports.jsonl`, con permisos 0600. Cada línea guarda:
  - identificador, fecha, tipo, formato y filtros;
  - número de expedientes, si se recortó y sus identificadores;
  - SHA-256 y tamaño del fichero;
  - ejecución, metodología, política y estado de publicación.

  El identificador aparece en el documento, en el nombre del fichero y en la cabecera `X-Export-Id`.
- **Política sin cambios.** No hizo falta ampliar permisos.

## Decisiones técnicas

- **Bibliotecas:**
  - `openpyxl` 3.1.5, ya instalada, para XLSX;
  - `reportlab` 5.1.3, nueva, para PDF, con fuentes estándar (Helvetica) y sin ficheros de fuente.
- **Dependencias:** ambas se añaden a `requirements.txt`. `pypdf` se añade solo para pruebas en `requirements-dev.txt`.
- **Periodo del análisis por órgano:** `/risk/bodies/{id}/analysis` acepta ahora `year_from` y `year_to`. Sin ellos, el resultado es el mismo que antes.
- **Años vacíos:** la exportación por órgano los acepta y los trata como sin límite.
- **Sin recálculo:** no se recalcula nada. Las cifras salen de la ejecución vigente y las pruebas las contrastan con la base.

## Rendimiento

| Exportación | Tiempo |
|---|---|
| Búsqueda, 1.000 expedientes en CSV | unos 1 s |
| Búsqueda, 1.000 expedientes en XLSX | unos 0,5 s |
| Búsqueda en PDF | unos 0,2 s |
| Expediente en PDF | unos 0,04–0,13 s |
| Órgano en PDF (6.500 expedientes en el periodo) | unos 0,9 s |
| Órgano más grande en XLSX | menos de 25 s, comprobado en una prueba |

## Pruebas

- **API** (`tests/test_phase6_d4.py`, 17 pruebas):
  - contenido de cada formato y valores iguales a los de la API y la base;
  - hojas, filtros y panel fijo del XLSX, y BOM y separador del CSV;
  - orden y límite de la búsqueda, filtros por región e indicador, recorte del PDF;
  - informe de órgano coherente con el análisis del mismo periodo;
  - registro completo y privado, límite por minuto y control de publicación;
  - expedientes no publicados, protección frente a fugas y rendimiento.
- **Interfaz:** 4 pruebas nuevas, con descargas reales desde la ficha, el explorador, la barra de selección, la comparación y el órgano. 29 en total.
- **Resultado:** backend con 159 pruebas superadas y 1 omitida.
