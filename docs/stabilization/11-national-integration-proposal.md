# 11 — Propuesta: buscador nacional de adjudicaciones e integración en LO PÚBLICO

**Fecha:** 2026-12-09. **Solo propuesta: no se ha implementado nada.** Se basa en `08` (inventario), `09` (jurídico) y `10` (calidad). Respeta las decisiones vigentes:
- núcleo común y conectores independientes;
- RAW inmutable y releases versionadas e inmutables;
- trazabilidad por fila;
- separación interna/pública;
- política como fuente de verdad;
- no fusionar por nombre;
- no sumar importes;
- no publicar personas físicas.

## 1. Comparación entre los conjuntos oficiales y nuestro espejo (bloque D)

| Conjunto oficial (Hacienda / datos.gob.es) | Ficheros locales | Tablas locales | Coinciden | Tenemos y no está en el oficial | Está en el oficial y no lo tenemos |
|---|---|---|---|---|---|
| Licitaciones en perfiles alojados en PLACSP, sin menores (643) | 26 ZIP 2012–2026-12 | `lp_mirror_v4.*` y `lp_r2026_12_v4.*` (`source_id = placsp_licitaciones`) | Entradas 1:1 por `entry_id`; última versión. Parseo verificado al 100 % en la parte andaluza (JXC-01…05, VD); para el resto **NV** | Campos derivados: región, flags de importe, seudónimos, tipo de resultado normalizado | Actualizaciones posteriores al 2026-12-07; el contenido de los documentos (solo URI); elementos CODICE que el parser no extrae (recuperables desde `lp_mirror_v4.stg`, que guarda el registro completo; **NV** cuáles) |
| Licitaciones agregadas de otras plataformas, sin menores (1044) | 22 ZIP 2016–2026-12 | ídem (`placsp_agregacion`) | ídem | ídem | ídem. Las plataformas autonómicas **no** envían sus menores ni la fecha de adjudicación |
| Contratos menores (1143) | 20 ZIP 2018–2026-12 | ídem (`placsp_menores`) | ídem | ídem | Menores anteriores a 2018 (el conjunto no los ofrece) |
| Encargos a medios propios (1383) | 5 ZIP 2022–2026 | ídem (`placsp_encargos`) | ídem | — | Importes (la fuente no los trae en lo parseado; **NV** si existen en el XML) |
| Consultas preliminares de mercado (1403) | 5 ZIP 2022–2026 | ídem (`placsp_cpm`) | ídem | — | — |
| Órganos de contratación (XLSX) | 1 XLSX (foto 2026-12-07) | Usado en el conector; no hay tabla propia publicada | — | — | Histórico del directorio (solo foto actual) |
| CODICE (listas de códigos) | 16 ficheros | `codelist` (203 códigos) | Sí | — | Etiquetas de versiones de código no descargadas (**NV**) |
| OpenPLACSP (herramienta oficial) | No usada | — | — | — | Es una herramienta de conversión, no un conjunto de datos distinto |

**Diferencias de estructura:**
- El oficial es Atom/XML CODICE anidado: una entrada por expediente con lotes, resultados y anuncios dentro. El nuestro es relacional: un registro por expediente, resultado, lote, adjudicatario y evento, con procedencia por fila.
- **Actualización:** el oficial es diario (Atom) o mensual (ZIP); el nuestro es una foto del 2026-12-08. No hay pipeline incremental programado.
- **Cobertura temporal:** idéntica a la de los ficheros oficiales descargados.

**Datos a excluir por falta de autorización** (aunque los tengamos):
- personas físicas (`lp_restricted`);
- copias de documentos adjuntos (no las tenemos);
- cualquier dato de servicios de consulta (no los tenemos).

## 2. Qué puede ofrecer el buscador con los datos reales

| Criterio pedido | Campo disponible | Cobertura | ¿Viable desde el principio? |
|---|---|---|---|
| Objeto del contrato | `procurement_process.title` | 100 % | Sí (texto completo + trigramas, como hoy) |
| Número de expediente | `folder_id` | 100 % | Sí (no es único: mostrar con el órgano) |
| Órgano de contratación | `contracting_body` (`body_key`, nombre preferido) | 100 % | Sí, por clave; sin fusión por nombre |
| Administración (entidad) | `public_entity` / DIR3 por código (`lp_ext_dir3`) | Parcial (DIR3 en 72 %; la agregación casi nunca) | Parcial. Publicar DIR3 depende de su licencia (PENDIENTE) |
| Comunidad autónoma | `region_code` derivado | 99,6 % | Sí, explicando cómo se asigna (sede del comprador o lugar de ejecución) |
| Provincia | `region_province_ine` | 77,4 % (4.164.600) | Sí, con "sin provincia" |
| **Municipio** | **No existe** | — | **No** (requiere un cruce DIR3/INE o por código postal no construido) |
| Empresa adjudicataria | `supplier` + denominaciones | 82,8 % con CIF válido | Sí (solo personas jurídicas) |
| NIF de la empresa | `supplier.nif` (`tax_id` AUTORIZADO en la política) | 4,77 M filas | Sí (personas jurídicas). **Nunca** DNI/NIE |
| Fecha de licitación | `process_event` `notice:DOC_CN` (fecha de publicación del anuncio) | 1,95 M expedientes | Sí, etiquetada "publicación del anuncio" |
| Fecha de adjudicación | `tender_result.award_date` | Licitaciones y menores; **0 en agregación** | Sí, con el aviso de la agregación |
| Fecha de formalización | `contract_issue_date` | 1,63 M | Sí |
| Importe adjudicado | `awarded_tax_exclusive` (+ `awarded_payable`) | 97,5 % | Sí, **solo por resultado**, sin totales ni rankings por importe |
| Tipo de contrato | `contract_type_code` → CODICE | 100 % | Sí |
| Procedimiento | `procedure_code` → CODICE | 99,7 % | Sí (CODICE da códigos homogéneos, mejor que en las fuentes autonómicas) |
| Lotes | `lot` + `tender_result.lot_id` | 749 k lotes | Sí, con el aviso de 167 k resultados con un lote no catalogado |
| Estado del expediente | `status_code` → CODICE | 100 % | Sí |
| Nº de ofertas | `received_tender_quantity` | Licitaciones y menores | Sí, como dato informativo (en la agregación, **NV**) |

## 3. Presentación propuesta

**Ficha del expediente** (una por `source_id` + `entry_id`):
1. **Cabecera:** objeto, nº de expediente, órgano (con enlace a su ficha), entidad y DIR3 cuando sea publicable, tipo, procedimiento, estado, CPV, lugar de ejecución, presupuesto base sin IVA y con IVA, y valor estimado (rotulados por separado).
2. **Cronología de hitos** desde `process_event`, cada uno con su tipo de fecha: anuncio previo → anuncio de licitación → (modificación del anuncio) → anuncio de adjudicación → adjudicación (fecha del resultado) → anuncio de formalización → formalización. También desistimiento, renuncia, anulación y "retirado del feed por la fuente". Fechas no verificables marcadas (regla de `04-date-quality.md`).
3. **Lotes y resultados:** una fila por resultado, con lote, tipo (adjudicado, formalizado, desierto…), adjudicatario (empresa o "persona física: dato no publicado"), importe sin IVA y con IVA cuando exista, fechas, nº de contrato y nº de ofertas. Los importes `total_repetido` y los duplicados exactos se muestran **sin importe**, con una nota.
4. **Documentos:** lista de referencias (tipo, nombre) con **enlace a la URL oficial**. Ninguna copia.
5. **Procedencia:** "Origen de los datos: Ministerio de Hacienda — Plataforma de Contratación del Sector Público", conjunto (643/1044/1143/1383/1403), fichero, sha256, `Last-Modified` del fichero (fecha de última actualización), fecha de descarga, nº de versiones del registro y enlace a la ficha original (`link`).
6. **Avisos de calidad:** agregación sin fecha de adjudicación, menor por encima del umbral legal, importe repetido, expediente retirado del feed.

**Resultados de búsqueda:** una fila por expediente, con su primera adjudicación y el nº de adjudicaciones. Una vista alternativa "por adjudicación" (una fila por resultado) permitiría buscar por empresa e importe.

## 4. Duplicidades y diferenciación de hitos

1. **Versiones:** solo se usa la última versión (`is_latest`). El historial se ve en la procedencia.
2. **Duplicados exactos de resultado:** se muestran marcados, pero no cuentan ni muestran importe.
3. **Mismo expediente en varias entradas o fuentes PLACSP** (1.221 claves entre fuentes y 4.458 dentro de una fuente): no se fusionan. Se detectan con una regla determinista (`folder_id` + NIF o DIR3 del órgano, nunca el nombre) y se muestra "Este expediente también aparece en…".
4. **PLACSP ⇄ fuentes autonómicas** (solape fuerte en Cataluña-agregación y apreciable en Valencia y Madrid): no se fusionan ni se suman. Se ofrece la vista por fuente y un vínculo "posible mismo expediente en <fuente autonómica>" cuando coincidan el nº de expediente y el identificador del órgano. En los recuentos por comunidad, **no** se suman PLACSP y la fuente autonómica: se presentan por separado.
5. **PLACSP Andalucía (v3 ⇄ v4):** ya lo resuelve `lp_rel`. Hay que decidir cuál es la versión de referencia: hoy prevalece v3, que es más antigua.
6. **Hitos:** cada fecha conserva su tipo (`event_type`). Nunca se mezclan publicación, adjudicación y formalización en un campo sin etiqueta.

## 5. Arquitectura de integración (sin cambiar la actual)

```
data/raw/placsp (inmutable, sha256) ──► connector-es-andalucia (renombrar en el futuro a un conector PLACSP nacional; hoy ya es nacional)
   └► data/derived/v4 (Parquet) ──► lp_mirror_v4 ──► lp_r2026_12_v4 (candidata → auditada → definitiva)
                                                   └► lp_rel (vigente: v3 + CCAA + v4)
   lp_restricted.natural_person_supplier_v4 (nunca expuesto)
   publication-policy.yaml: placsp_* PENDIENTE → (decisión) AUTORIZADO
        └► migración NUEVA de la capa pública: lp_public_v3 (nuevo esquema) construida desde lp_rel filtrada por política
             └► el rol lopublico_app cambia de search_path cuando se valide (marcha atrás = volver a lp_public_v2)
```

**Tablas, transformaciones y relaciones nuevas** (todas en esquemas nuevos y por migración autorizada):

| Elemento | Propósito |
|---|---|
| `lp_public_v3.mv_process` (+ `region_code`, provincia, `source_family = placsp/ccaa/junta`) | Expediente público (≈ 8,2 M si se publica PLACSP: 3,56 M actuales + ~4,6 M) |
| `lp_public_v3.mv_award` | **Nueva**: una fila por resultado adjudicado o formalizado, con lote, fechas tipadas, importe por resultado, `amount_scope`, flags de calidad y adjudicatario publicable. Base de la vista "por adjudicación" |
| `lp_public_v3.mv_event` | Hitos con tipo de fecha |
| `lp_public_v3.mv_document_ref` | Referencias a documentos (solo URI oficial, tipo y nombre) |
| `lp_public_v3.mv_cross_ref` | **Nueva**: "posible mismo expediente" entre fuentes (regla determinista; sin fusión) |
| `lp_public_v3.mv_provenance` | Añadir `dataset_code` (643/1044/…), `file_last_modified` y la atribución de Hacienda |
| Flags de calidad | `date_kind`, `date_verifiable`, `minor_over_threshold`, `withdrawn_by_source`, `amount_publishable` |

**Validaciones necesarias antes de publicar:**
1. Portar la auditoría de 49 comprobaciones a `lp_r2026_12_v4` (hoy solo existe sobre v3).
2. Escaneo de privacidad PRV-03 sobre v4 (no hecho).
3. Validar la FK de procedencia de v4 (`procurement_process_prov_fk` no validada) y dar clave primaria a `lot`.
4. Explicar los 167.384 resultados con un lote no catalogado y los 2.954 procesos perdidos en `lp_rel`.
5. Muestra revisada a mano (≥ 300 expedientes, estratificada por fuente) contra la ficha oficial.
6. Pruebas de rendimiento sobre ~8,2 M procesos (hoy el límite de consulta es de 8 s).
7. Pruebas de publicación: 0 personas físicas, 0 DNI/NIE y 0 fuentes no autorizadas en la capa pública.

## 6. Clasificación de los datos

| Categoría | Contenido |
|---|---|
| **Conservar internamente** (ya se hace) | RAW completo, Parquet, espejo, release, `lp_restricted`, versiones, documentos de referencia |
| **Transformar** (interno, permitido) | Normalización relacional, códigos a etiquetas, región, flags de calidad, seudonimización, detección de posibles duplicados. *[Con la duda jurídica L-1: "no alterar el contenido"]* |
| **Publicable tras la decisión de política** | Expediente, hitos y fechas, lotes, resultados, adjudicatarios **persona jurídica** con NIF, importes por resultado, procedencia y enlace oficial, con la atribución "Origen de los datos: Ministerio de Hacienda" y la fecha de actualización |
| **Necesita autorización o aclaración** | Todo PLACSP mientras la política siga en PENDIENTE; el alcance de la transformación (L-1, L-2); DIR3 (licencia); el IRC sobre PLACSP (validación y revisión jurídica); los enlaces TED (pasan a ser publicables si PLACSP se autoriza) |
| **No publicable** | Personas físicas (nombre, DNI/NIE, seudónimo); copias de documentos adjuntos; datos de servicios de consulta; totales de importes como "gasto" |

## 7. Limitaciones del buscador

- **No es "toda la contratación pública de España":** faltan los menores de las plataformas autonómicas, las plataformas que no agregan y los contratos no publicados.
- **Agregación:** sin fecha de adjudicación, sin NIF del órgano y sin importe con IVA.
- **Sin municipio**, salvo que se construya un cruce.
- **Sin modificaciones ni prórrogas estructuradas** (solo el anuncio de modificación).
- **Sin totales ni rankings por importe.**
- La fecha de diciembre de 2026 está incompleta, y no hay actualización incremental: haría falta un pipeline programado y respetuoso con `robots.txt` y con la DGPE.
- Las personas físicas aparecen solo como "dato no publicado".

## 8. Pasos siguientes, por prioridad

| # | Paso | Por qué | Depende de | Riesgo | Esfuerzo | Desbloquea |
|---|---|---|---|---|---|---|
| 1 | Enviar la consulta a la DGPE (carta 02, ampliada con L-1…L-3) y leer a mano el aviso legal propio de PLACSP (L-4) | Cierra la incertidumbre jurídica | Responsable y revisión jurídica | Respuesta lenta | Bajo (semanas de espera) | Cambiar la política |
| 2 | Auditoría de v4 (49 comprobaciones + PRV-03) y validación de FK y PK | La release nacional nunca se ha auditado | Autorización para escribir en `audit/out/` | Hallazgos que obliguen a recargar | 2–4 días | Promover v4 a definitiva |
| 3 | Resolver la relación resultado → lote (167 k) y los 2.954 procesos de `lp_rel` | Integridad de las adjudicaciones por lote | 2 | Bajo | 1–2 días | Ficha fiable |
| 4 | Regla de cruce PLACSP ⇄ autonómicas (sin fusión) y medida del solape real | Evitar dobles contabilizaciones y confusión | 2 | Falsos vínculos | 2–3 días | Recuentos por comunidad correctos |
| 5 | Diseño y migración de `lp_public_v3` (esquema nuevo) con `mv_award` | Buscador por adjudicación | 1 (decisión), 2, 3 | Rendimiento con 8 M | 1 semana | Buscador nacional |
| 6 | API y web: vista por adjudicación, filtros nuevos y ficha con hitos | Funcionalidad | 5 | Bajo | 1 semana | Portal nacional local |
| 7 | Pipeline incremental diario (secuencial, mínimo) | Datos actualizados | 1 (y `robots.txt`) | Jurídico/operativo | 3–5 días | Actualización |
| 8 | Municipio (cruce DIR3/INE/CP) y enlace TED nacional | Mejores filtros | DIR3 (licencia) | Bajo | 1 semana | Filtro municipal |
