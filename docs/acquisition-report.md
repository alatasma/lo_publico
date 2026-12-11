# Informe de adquisición — Fase 1 (2026-12-08)

> **Fase 2 (2026-12-08):** la auditoría corrige afirmaciones de este informe. **Las sumas de importes no son válidas** (SEM-06/07); la afirmación de que no quedaban DNI/NIE fuera de RAW era falsa en v1 (PRV-01). Ver `docs/audit/00-informe-final.md`.


Todo lo que aparece aquí como "descargado" está en `data/raw/` y tiene registro en `data/metadata/downloads.jsonl`
(un registro por intento, con URL, ETag/Last-Modified, SHA-256, tamaño, nº de registros, licencia, estado de validación,
errores y `run_id`). Tabla por fichero con hashes: `docs/generated/acquisition.md`. CSV completo: `data/metadata/raw_inventory.csv`.

## 1. Resumen

| | |
|---|---|
| Ficheros RAW descargados por el conector | **413** (112 ficheros PLACSP/Junta/código + 301 páginas TED) |
| Volumen RAW | **14,82 GB** |
| Descargas fallidas | **0** |
| Validación | 397 válidos (ZIP con CRC comprobado y recuento de entradas; CSV con recuento de líneas; PDF/XLSX abiertos), 16 sin validar (listas Genericode, que sí se parsean después) |
| Coherencia | El recuento de entradas al descargar (escaneo de líneas) **coincide exactamente** con el del parser XML en staging en todos los ficheros PLACSP (p. ej. 4.287.362 = 4.287.362 en licitaciones) |
| Re-ejecución incremental (probada contra los servidores reales) | 12 ficheros comprobados → 12 `skipped_unchanged` en segundos (304 / mismo ETag). PLACSP y Junta CKAN |
| Ejecuciones registradas | `data/metadata/runs/*.json` (PLACSP completo `20261207T233639Z-f0de5c`, Junta `…234533Z-fe8aed`, TED `…234625Z-954e78`, incrementales `20261208T0116*`) |

## 2. Qué se ha descargado, por fuente

| source_id | Ficheros | MB | Registros (adquisición) | Registros (staging) | Periodos descargados | Estado |
|---|---|---|---|---|---|---|
| placsp_licitaciones | 26 | 10.789,2 | 4.287.362 entradas | 4.287.362 | 2012…2025 anual + 2026-01…2026-12 mensual | histórico completo publicado |
| placsp_menores | 20 | 1.696,9 | 3.765.376 | 3.765.376 | 2018…2025 + 2026-01…12 | histórico completo publicado |
| placsp_agregacion | 22 | 864,9 | 1.983.679 | 1.983.679 | 2016…2025 + 2026-01…12 | histórico completo publicado |
| placsp_encargos | 5 | 9,3 | 18.361 | 18.361 | 2022…2026 (anual) | histórico completo publicado |
| placsp_cpm | 5 | 3,0 | 4.160 | 4.160 | 2022…2026 (anual) | histórico completo publicado |
| placsp_organos | 1 | 1,5 | 23.559 órganos | — | foto 2026-12-07 | descargado |
| placsp_doc_resumen / doc_sindicacion | 2 | 2,7 | — | — | — | documentación oficial |
| placsp_codelists | 16 | 0,1 | 203 códigos | — | — | parseado a `processed/codelists.parquet` |
| junta_menores | 9 | 577,5 | — (CSV) | 797.701 filas | 2018…2026 | histórico completo publicado |
| junta_licitaciones | 6 | 240,7 | — | 144.595 entradas | 2018…2023 (conjunto discontinuado) | histórico completo publicado |
| ted_es61 | 301 páginas | 632,5 | 71.211 anuncios | 71.211 | 2016…2026 | completo vía API (cada año = `totalNoticeCount` de la API) |
| Muestras exploratorias (no reproducibles) | 7 | < 1 | — | — | — | `data/raw/{registro-contratos,perfiles-contratante,otros,junta-andalucia/ckan_metadata_*}/` con `PROVENANCE.json` |

En "histórico completo publicado" se han descargado **todos** los ficheros que el editor enlaza en su página oficial a día de
hoy. Eso no implica que la fuente contenga toda la contratación (§4).

## 3. Cobertura temporal real (medida)

| Fuente | Primer dato | Último dato | Observaciones |
|---|---|---|---|
| placsp_licitaciones | entradas desde 2012-01-02 (expedientes publicados desde 2008) | 2026-11-30 | Años 2012–2017 con muy pocos órganos andaluces (≈750–3.300 procesos/año). Desde 2018, 9–25 mil procesos/año. |
| placsp_agregacion | 2015-12-29 | 2026-12-03 | **La plataforma de la Junta aparece desde 2018** (16.590 entradas). 2016–2017 contienen otras CCAA. DIR3 del órgano solo desde 2024. |
| placsp_menores | 2018-01-02 | 2026-12-07 | El volumen andaluz sube a partir de 2021 (2.654 → 38.844 procesos/año): más órganos publicando en PLACSP, no necesariamente más contratos. |
| placsp_encargos | 2021-07-26 | 2026-12-04 | |
| placsp_cpm | 2022-04-08 | 2026-12-04 | |
| junta_menores | adjudicaciones 2017 (42) / 2018 | 2026-09-30 | Fichero 2026 publicado el 2026-10-15. Julio–septiembre 2026 incompletos (≈1–1,6 mil/mes frente a 9–11 mil). |
| junta_licitaciones | 2018-02-08 | 2023-04-14 | Discontinuado. 100 % contenido en placsp_agregacion. |
| ted_es61 | 2016-12-07 (API) | 2026-12 | Antes de nov. 2016 la API no devuelve nada para ES61. Los paquetes XML llegan a 2006 (no descargados). |

**Periodos sin información en abierto:**
- **Plataforma de la Junta antes de 2018**: ni agregación ni el XML de la Junta lo cubren. SiREC tiene `idExpediente` desde 15.273
  (fechas no verificadas) y solo es accesible por su backend no documentado.
- **Contratos menores de la Junta antes de 2018**: no publicados en el portal.
- Órganos andaluces que publican en plataformas propias distintas de PLACSP y de la Junta: **no medido**. No se puede
  afirmar que PLACSP + Junta cubran toda Andalucía. El XLSX de órganos de PLACSP lista 3.131 órganos con CP andaluz (2.290
  locales); el universo real de poderes adjudicadores andaluces no se ha contrastado.

## 4. Cambios de formato y de esquema detectados

| Fuente | Cambio | Desde |
|---|---|---|
| placsp_agregacion (Junta) | Aparece el DIR3 del órgano (antes solo nombre) | 312 entradas en 2023; 100 % desde 2024 |
| PLACSP (todas) | Versiones de listas de códigos en `listURI` (CODICE 1.04 → 2.11) y NUTS-2016 → NUTS-2021 | progresivo |
| placsp_cpm | Raíz `PreliminaryMarketConsultationStatus` en lugar de `ContractFolderStatus` | siempre (feed distinto) |
| junta_menores | Fechas ISO+zona (2018) → `dd/mm/aaaa` (2026); NIF con `;` final y multivalor | 2021–2024 con `;`; formatos de fecha según año |
| junta_menores | Estado `Resuelta` → `Resuelto` | según año |
| junta_licitaciones | Un fichero XML por entrada (no feed Atom) | siempre |
| TED | Anuncios eForms con identificadores de órgano, expediente y adjudicatario | nov. 2023 |

## 5. Problemas encontrados y cómo se resolvieron

| Problema | Impacto | Resolución |
|---|---|---|
| curl y el bundle del sistema rechazan el TLS de PLACSP (raíz FNMT no incluida) | sin acceso | bundle `certifi`. Verificación siempre activa (ADR-008) |
| Las URL de sindicación del portal de PLACSP que suponía de memoria eran incorrectas (1044 y 1143 intercambiados) y una ruta inexistente devuelve **HTTP 200 con HTML de error** | descargas basura silenciosas | URLs descubiertas en las páginas de Hacienda en cada ejecución; las respuestas HTML se tratan como fallo (test incluido) |
| HEAD con *connection reset*; sin `Range` ni `Content-Length` (chunked) | no se conoce el tamaño a priori | tamaño estimado por ETag (formato Apache) y validación tras descargar |
| Velocidad del servidor de PLACSP ≈ 1,5–4 MB/s | 1 h 30 min para el histórico | descarga secuencial (sin paralelizar contra el servidor) e incremental en adelante |
| Host interno en los metadatos CKAN de la Junta (no resuelve) | recursos inaccesibles tal cual | reescritura a `www.juntadeandalucia.es/datosabiertos/portal/` (las dos URL quedan registradas) |
| Validador por líneas: los XML de la Junta tienen `<entry` en la misma línea que la declaración XML | recuento 0 en la adquisición de junta_licitaciones | validador corregido (cuenta en cualquier posición); para esos 6 ficheros el recuento real (144.595) está en staging |
| Dos descargas en el mismo segundo compartían ruta | posible sobrescritura de RAW | detectado por test; ahora se crea `<stamp>-N` y nunca se sobrescribe |
| Columnas totalmente nulas en un Parquet → tipo `null` → lecturas multi-fichero fallaban | errores al consultar | tipado explícito de columnas nulas (`arrowutil.py`) y `union_by_name` |
| **NIF de la Junta con `;` y DNIs filtrándose a staging** | datos personales fuera de RAW | `split_nifs` + seudónimo HMAC; staging regenerado; comprobado que quedan 0 cadenas con forma de DNI/NIE |
| DNIs de adjudicatarios en el JSON de staging CODICE | datos personales fuera de RAW | depuración en staging (`scrub_party_ids`), test incluido |
| `ID_EXPEDIENTE` de la Junta reutilizado entre contratos | fusión errónea de contratos | clave compuesta (id + nº expediente + órgano) |
| Cambio de API de DuckDB 2.0 (`fetchone` eliminado en relaciones) | fallo en tests/`locate` | adaptado |

## 6. Lo que NO se ha descargado y por qué

| Recurso | Motivo | Alternativa / lo que haría falta |
|---|---|---|
| **Registro de Contratos de la Junta** (contratos inscritos desde 2023, con **modificaciones y prórrogas**) | Solo existe el backend JSON del buscador (`rc-front-publico/contratos/contratos-filtrados`), sin documentación, licencia ni exportación. Los filtros por fecha devuelven HTTP 500 | Pedir a la Consejería de Economía, Hacienda y Fondos Europeos (DG Patrimonio) una exportación periódica o permiso de uso del endpoint, con condiciones de licencia |
| **SiREC / perfil de contratante de la Junta** (957.093 expedientes, adjudicaciones con NIF, lotes, anuncios, histórico anterior a 2018) | Proxy Elasticsearch interno sin licencia. La paginación profunda falla (HTTP 500 en `from=20000`). Los filtros `range` parecen ignorarse | Ídem: petición formal al Servicio de Coordinación y Contratación Electrónica. Si se autoriza: `search_after` y particionado por `idExpediente` |
| Pliegos y documentos adjuntos (1,65 M referencias en `documents`) | Volumen, datos personales (firmas) y licencias de terceros | Solo URL + hash. Descarga selectiva en fases posteriores |
| TED paquetes XML mensuales (2006–2026) | Varios GB por año de toda la UE. La API ya cubre 2016+, pero sin identificadores antes de eForms | Fase 2: procesar 2016–2023 para recuperar adjudicatarios y órganos de los anuncios anteriores a eForms |
| Málaga, Sevilla y otros municipios | Formatos heterogéneos (XLSX/PDF) y cobertura que en parte se solapa con PLACSP | Conectores municipales en fase 2, después de medir el solapamiento con PLACSP |
| Junta B3/B4 (CTPDA, encomiendas de gestión API) | Marginal o no probado | Probar la API `datos.juntadeandalucia.es/api/v0/concessions-own-entities` |

**Credenciales necesarias:** ninguna para lo que se ha descargado. Para C1 y D1 hace falta **autorización**, no credenciales técnicas.

## 7. Siguiente paso técnico recomendado

1. **Vincular las entidades de la Junta** (fase 2, sin fusionar a ciegas):
   - usar el DIR3 que agregación publica desde 2024 para proponer DIR3 → nombre en ≤2023 y en `junta_menores` (confianza media), con revisión;
   - cargar el XLSX de órganos de PLACSP como tabla de referencia de ID_PLATAFORMA, NIF y DIR3. Resuelve los 22.713 identificadores de 14 dígitos de TED.
2. **Petición formal de datos a la Junta** (Registro de Contratos + SiREC). Es la única vía para tener fechas de adjudicación de la
   plataforma autonómica, modificaciones, prórrogas y el histórico anterior a 2018.
3. **Cargar `processed/` en PostgreSQL** (DDL derivado de `models.py`), con claves e índices, y añadir etiquetas desde `codelists.parquet`.
4. **Usar `processes.ted_uuid` como enlace principal PLACSP ⇄ TED** (exacto, 98 % en 643). Antes de eForms habrá que
   recurrir a reglas de órgano + nº expediente.
5. **TED XML 2016–2023** para completar órganos y adjudicatarios de los anuncios anteriores a eForms.
6. **Programar la ejecución incremental diaria** (`scripts/run_all.sh`). Hoy re-normaliza todo (≈1–2 min); cuando crezca, hacerla incremental por fichero.
7. **Generalizar a otras CCAA:** el conector ya indexa toda España (índice nacional en staging). Para una nueva CCAA basta con
   otro filtro territorial y sus fuentes autonómicas.
