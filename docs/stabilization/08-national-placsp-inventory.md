# 08 — Inventario técnico de los datos nacionales de PLACSP

**Fecha:** 2026-12-09. **Modo:** solo lectura. Todas las consultas se hicieron con `default_transaction_read_only=on` forzado en la sesión: PostgreSQL rechaza cualquier escritura. No se ha modificado código, datos, esquemas ni ficheros. Las cifras son **recuentos exactos** (`count(*)`) salvo que se indique otra cosa.

Leyenda: **V** = verificado con consulta hoy · **VD** = tomado de un documento del proyecto · **NV** = no verificado.

## 1. Resumen

| Pregunta | Respuesta | Estado |
|---|---|---|
| ¿Hay datos nacionales? | Sí: los 5 conjuntos de datos abiertos de PLACSP para **toda España**, descargados el 2026-12-08, con datos hasta el 2026-12-07 | V |
| Procedimientos (expedientes) | **5.380.614** en `lp_r2026_12_v4` (la cifra de referencia de 5.382.161 era una estimación del planificador) | V |
| Resultados de licitación | 6.009.036, de los cuales **5.766.817** son adjudicaciones o formalizaciones (incluidos 15.326 encargos a medios propios) | V |
| ¿Está publicado? | **No.** `lp_public_v2` no contiene ningún proceso `placsp_*`; la política tiene las 5 fuentes en `PENDIENTE` | V |
| Estado de la release | `r2026-12-v4`, **candidata** (no definitiva) | V |

## 2. Ficheros originales (RAW) y procedencia

Fuente: `lp_meta.raw_file` (sha256, URL, `Last-Modified`, tamaño, nº de registros, validación). Todos se descargaron el **2026-12-08** desde `contrataciondelsectorpublico.gob.es/sindicacion/…`, que son los enlaces de las páginas oficiales de datos abiertos de Hacienda (V).

| `source_id` | Conjunto oficial (nº de sindicación) | Ficheros | Periodos | Tamaño | Entradas Atom | Último fichero (`Last-Modified`) |
|---|---|---|---|---|---|---|
| `placsp_licitaciones` | Licitaciones en perfiles alojados en PLACSP, sin menores (643) | 26 ZIP | 2012–2025 anuales + 2026-01…2026-12 mensuales | 10 GB | 4.287.362 | 2026-12-07 |
| `placsp_agregacion` | Licitaciones de plataformas autonómicas agregadas, sin menores (1044) | 22 ZIP | 2016–2025 + mensuales de 2026 | 825 MB | 1.983.679 | 2026-12-07 |
| `placsp_menores` | Contratos menores en perfiles alojados en PLACSP (1143) | 20 ZIP | 2018–2025 + mensuales de 2026 | 1,6 GB | 3.765.376 | 2026-12-07 |
| `placsp_encargos` | Encargos a medios propios (1383) | 5 ZIP | 2022–2026 | 9 MB | 18.361 | 2026-12-07 |
| `placsp_cpm` | Consultas preliminares de mercado (1403) | 5 ZIP | 2022–2026 | 3 MB | 4.160 | 2026-12-07 |
| `placsp_organos` | Órganos de contratación (XLSX) | 1 | foto 2026-12-07 | 1,5 MB | — | 2026-12-07 |
| `placsp_codelists` | Listas de códigos CODICE | 16 | versiones 1.04–2.11 | 84 kB | — | — |
| `placsp_doc_resumen`, `placsp_doc_sindicacion` | Documentación oficial (PDF) | 2 | — | 2,6 MB | — | — |

- Cobertura de **descarga**: incluye el mes de diciembre de 2026 hasta el día 7. No hay descargas incrementales posteriores (V).
- Trazabilidad: los 5.380.614 procesos apuntan a un fichero catalogado en `lp_meta.raw_file` (0 sin catalogar, V). La clave foránea `procurement_process_prov_fk` existe pero **no está validada** formalmente en v4 (`convalidated = false`; en v3 sí lo está). La comprobación manual da 0 incumplimientos.
- Cada fila conserva `prov_raw_sha256`, `prov_member` (miembro del ZIP) y `prov_position` (posición de la entrada).
- Parquet: `data/derived/v4/staging/codice/<fuente>/<año>/` (6,0 GB) y `data/derived/v4/processed/` (1,8 GB). La carpeta del modelo se llama `processed/andalucia/`, pero contiene **datos nacionales**: el nombre es heredado de la fase 1 y es engañoso.
- No hay documentos adjuntos (pliegos, actas) descargados: `document_ref.downloaded = false` en las 8.878.165 referencias (V).

## 3. Esquemas y tablas

### 3.1 `lp_mirror_v4` (espejo 1:1 de los Parquet v4, 52 GB)

| Tabla | Filas | Qué representa |
|---|---|---|
| `stg` | 10.058.938 | Una fila por entrada Atom leída (todas las versiones), con el registro original serializado |
| `entry_versions` | 10.058.938 | Versión de cada entrada (`updated`), fichero y posición |
| `idx` | 10.544.207 | Índice técnico de entradas (incluye las borradas) |
| `processes` | 5.380.614 | Última versión de cada entrada = procedimiento; añade `region_code`, `region_province_ine`, `region_basis` y `buyer_name_raw` |
| `awards` | 6.009.036 | `TenderResult` CODICE (por lote cuando lo hay) |
| `award_suppliers` | 5.767.029 | Adjudicatario de cada resultado (identificador y nombre en origen) |
| `lots` | 748.763 | Lotes (`ProcurementProjectLot`) |
| `contract_events` | 17.468.203 | Hitos fechados (anuncios, adjudicación, formalización, borrado) |
| `contracts` | 1.632.431 | Resultados con número o fecha de formalización |
| `documents` | 8.878.165 | Referencias a documentos (URI, hash, tipo) |
| `organizations` | 25.763 | Órganos tal como aparecen |
| `suppliers` | 543.374 | Proveedores tal como aparecen |
| `entity_identifiers` | 454.551 | Identificadores (NIF, DIR3, ID de plataforma) por entidad |
| `codelists` | 203 | Códigos CODICE |
| `jm`, `ted_notices`, `ted_stg` | 0 | Vacías en v4 (Junta y TED solo existen en v3) |

### 3.2 `lp_r2026_12_v4` (release modelada, 20 GB, PK/FK/CHECK)

| Tabla | Filas | Qué representa | Claves |
|---|---|---|---|
| `procurement_process` | 5.380.614 | **Expediente/procedimiento** (última versión) | PK `process_id`; único `(source_id, entry_id)`; FK `body_key` |
| `tender_result` | 6.009.036 | **Resultado** por lote: adjudicado, formalizado, desierto, desistimiento, renuncia | PK `result_id`; FK `process_id` |
| `result_supplier` | 5.767.029 | **Adjudicatario** de un resultado | PK `(result_id, position)`; FK `supplier_key` |
| `contract` (vista) | 1.632.431 | **Contrato** = resultado con nº o fecha de formalización | — |
| `lot` | 748.763 | **Lote** (presupuesto, CPV, NUTS) | FK `process_id`; **sin PK** |
| `process_event` | 17.468.203 | **Anuncios e hitos** fechados | FK `process_id` |
| `document_ref` | 8.878.165 | **Pliegos y documentación** (solo referencias) | FK `process_id` |
| `record_version` | 10.058.938 | Historial de versiones por entrada | PK |
| `supplier` / `supplier_name` | 336.491 / 1.052.449 | Proveedores persona jurídica (clave por NIF) y sus denominaciones | PK |
| `contracting_body` | 42.316 | Órganos de contratación | PK `body_key` |
| `public_entity` | 11.546 | Entidades declaradas (DIR3/NIF) | PK |
| `body_entity_observation` | 35.225 | Relación órgano → entidad observada | PK |
| `entity_identifier` | 454.551 | Identificadores | — |
| `codelist` | 203 | CODICE | PK |
| `ted_link` / `ted_notice` | **0** / **0** | El enlace con TED **no se construyó** para la release nacional | — |

Personas físicas adjudicatarias: **fuera de la release**, en `lp_restricted.natural_person_supplier_v4` (206.883 filas), con seudónimo HMAC.

### 3.3 `lp_rel` (vistas vigentes que alimentan el IRC y, filtradas, la capa pública)

Vistas: `procurement_process`, `tender_result`, `result_supplier`, `supplier`, `contracting_body`, `process_event`, `codelist`, `award_suppliers_raw`. Unen tres releases:

| Componente | Procesos en `lp_rel` | Origen |
|---|---|---|
| PLACSP Andalucía (+ Junta) | 738.707 PLACSP + 825.243 Junta | `lp_r2026_12_v3` |
| PLACSP resto de España | 4.618.845 con región + 23.062 sin región = 4.641.907 | `lp_r2026_12_v4` **excluyendo** los procesos que ya están en v3 |
| Fuentes autonómicas | 3.273.996 | `lp_r_ccaa_20261208t205902z` unida a su espejo. La release tiene 3.276.950: **2.954 procesos se pierden en ese cruce** (NV la causa) |
| **Total** | **9.479.853** | Coincide con la entrada de la ejecución vigente del IRC |

- **Solape v3 ⇄ v4:** los 738.707 procesos PLACSP andaluces están en **ambas** releases. La v4 es posterior: 20 resultados más y 21 procesos con `last_updated` distinto (V).
- `lp_ref.placsp_region_summary`: recuentos agregados por comunidad para `/comunidades` (solo cifras, no registros).

## 4. Composición de la release nacional

| Fuente | Procesos | Retirados del feed (`is_deleted`) | Primera/última versión vista | Tipo raíz |
|---|---|---|---|---|
| `placsp_menores` | 3.639.084 | 39.454 | 2018-01 → 2026-12 | ContractFolderStatus |
| `placsp_licitaciones` | 1.232.870 | 79.124 | 2012-01 → 2026-11 | ContractFolderStatus |
| `placsp_agregacion` | 490.985 | 86.217 | 2015-12 → 2026-12 | ContractFolderStatus |
| `placsp_encargos` | 15.326 | 94 | 2021-07 → 2026-12 | ContractFolderStatus |
| `placsp_cpm` | 2.349 | 15 | 2022-04 → 2026-12 | PreliminaryMarketConsultationStatus |

Estado del expediente (`status_code`): Resuelta 4.890.137 · Adjudicada 321.680 · En plazo 80.806 · Pendiente de adjudicación 70.911 · Anulada 8.629 · Anuncio previo 8.222 · otros 229.

Versiones: 4.052.194 procesos con 1 versión, 1.328.420 con 2 o más (máximo 316). Hay 95.194 entradas cuya última versión repite exactamente una anterior.

## 5. Qué elementos existen realmente

| Elemento | ¿Existe? | Dónde | Volumen |
|---|---|---|---|
| Expediente / procedimiento | **Sí** | `procurement_process` | 5.380.614 |
| Anuncio de licitación | **Sí** (como hito fechado, sin texto) | `process_event` `notice:DOC_CN` | 1.950.746 |
| Anuncio previo | Sí | `notice:DOC_PIN`, `DOC_PIN_RTL` | 99.783 |
| Anuncio de adjudicación | Sí | `notice:DOC_CAN_ADJ` | 5.519.657 |
| Anuncio de formalización | Sí | `notice:DOC_FORM` | 1.602.891 |
| Pliegos y documentación | **Solo referencias** (URI, tipo, hash); **0 descargados** | `document_ref` | 8.878.165 |
| Lotes | Sí | `lot` (presupuesto en 612.163) | 748.763 lotes en 206.935 procesos |
| Ofertas | **Solo el número de ofertas recibidas** (`received_tender_quantity`); no hay licitadores ni importes ofertados | `tender_result` | 1.423.286 resultados con valor > 0 en licitaciones |
| Adjudicación | **Sí** | `tender_result.result_kind = 'adjudicado'` | 4.643.949 |
| Adjudicatario | **Sí** | `result_supplier` (+ `lp_restricted` para personas físicas) | 5.767.029 filas |
| Formalización | Sí | `result_kind = 'formalizado'` (1.122.868) + `contract_issue_date` | — |
| Contrato | Sí (derivado) | vista `contract` | 1.632.431 |
| Modificaciones | **Solo el anuncio** (`notice:DOC_MOD`); sin importe ni detalle estructurado | `process_event` | 147.614 |
| Prórrogas | **No existen** como elemento propio en los datos | — | — |
| Desistimientos y renuncias | Sí (resultado + anuncio) | `result_kind`, `notice:DESISTIMIENTO`, `notice:RENUNCIA` | 38.359 + 6.315 resultados |
| Desiertos | Sí | `result_kind = 'desierto'` | 197.530 |
| Anulaciones | Sí (anuncios) | `notice:ANUL_*` | 4.970 |
| Contratos menores | **Sí** (de los perfiles alojados en PLACSP) | `placsp_menores` | 3.639.084 procesos |
| Encargos a medios propios | Sí (no son adjudicaciones por licitación) | `placsp_encargos` | 15.326 |
| Consultas preliminares de mercado | Sí (sin resultados) | `placsp_cpm` | 2.349 |
| Retirada del feed | Sí | `notice`/`deleted_from_feed`, `is_deleted` | 204.904 |
| Enlace con TED | **No** en v4 (sí en v3 para Andalucía) | — | 0 |

## 6. Completitud de campos del expediente (5.380.614 procesos)

| Campo | Con dato | Laguna destacada |
|---|---|---|
| Título / objeto | 5.380.613 | — |
| Número de expediente (`folder_id`) | 5.379.398 | — |
| Órgano (`body_key`) | 5.380.614 | — |
| NIF del órgano | 4.060.915 | **agregación: 0 de 490.985**; menores: 725.767 sin NIF |
| DIR3 del órgano | 3.890.977 | agregación: 414.223 sin DIR3; menores: 797.185 |
| Tipo de contrato | 5.379.850 | — |
| Procedimiento | 5.363.248 | encargos sin procedimiento (por naturaleza) |
| CPV principal | 3.220.323 | **menores: 2.138.726 sin CPV** |
| Lugar de ejecución (NUTS) | 5.370.636 | — |
| Presupuesto sin IVA | 5.376.670 | — |
| Presupuesto con IVA | 4.887.280 | — |
| Valor estimado | 3.433.634 | menores: 1.845.736 sin valor estimado |
| Enlace a la ficha original | 5.380.614 | — |

## 7. Identificadores que permiten relacionar registros

| Identificador | Uso | Fiabilidad |
|---|---|---|
| `process_id` (hash de fuente + `entry_id`) | Clave interna del expediente | Única (PK) |
| `entry_id` (URI Atom) | Identificador oficial de la entrada en PLACSP | Único por fuente (UNIQUE) |
| `folder_id` | Nº de expediente del órgano | **No único**: (`folder_id`, `body_key`) se repite en 4.458 casos dentro de una fuente y en 1.221 entre fuentes distintas |
| `link` | URL de la ficha en PLACSP | Presente en todos |
| `result_id` + `lot_id` | Resultado por lote | 167.384 resultados citan un `lot_id` que no está en `lot` |
| `supplier_key` | NIF válido (persona jurídica) o nombre en origen | Personas físicas: `person_key` seudónimo |
| `body_key` / DIR3 / NIF del órgano | Órgano y entidad | DIR3 enlazable por código con `lp_ext_dir3_2026_12_08` (VD) |
| `ted_uuid` | Enlace con TED | No explotado en v4 |
| Región (`lp_mirror_v4.processes.region_code`) | Comunidad (provincia del comprador o, si falta, lugar de ejecución) | 23.599 procesos sin región |

## 8. No verificado

- La causa de los 2.954 procesos autonómicos que se pierden en `lp_rel`.
- Si todas las versiones intermedias de un expediente están en los ZIP anuales: PLACSP publica la versión vigente al cierre de cada fichero (VD, `docs/source-inventory.md`).
- El contenido de los documentos referenciados (no descargados).
