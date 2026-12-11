# Informe de calidad de datos — Fase 1

> **Fase 2 (2026-12-08):** la auditoría corrige afirmaciones de este informe. **Las sumas de importes no son válidas** (SEM-06/07); la afirmación de que no quedaban DNI/NIE fuera de RAW era falsa en v1 (PRV-01). Ver `docs/audit/00-informe-final.md`.


Todas las cifras salen de `python -m connector_es_andalucia.profile` sobre los datos descargados el 2026-12-08
(tablas completas: `docs/generated/profile.md`, JSON: `data/metadata/profile/profile.json`) o de consultas DuckDB
documentadas aquí. **Ámbito:** procesos con `scope_class ∈ {andalusian_buyer, junta_platform}` salvo que se diga lo contrario.

## 1. Volumen y deduplicación

### 1.1 Índice nacional PLACSP (toda España, staging)

| Fuente | Versiones de entrada | Entradas únicas | Lápidas (`deleted-entry`) | Únicas en ámbito Andalucía |
|---|---|---|---|---|
| placsp_licitaciones (643) | 4.287.362 | 1.232.870 | 86.884 | 193.930 |
| placsp_agregacion (1044) | 1.983.679 | 490.985 | 357.043 | 61.816 |
| placsp_menores (1143) | 3.765.376 | 3.639.084 | 41.214 | 481.340 |
| placsp_encargos (1383) | 18.361 | 15.326 | 102 | 1.158 |
| placsp_cpm (1403) | 4.160 | 2.349 | 26 | 463 |
| junta_licitaciones (XML Junta) | 144.595 | 27.639 | 0 | 27.639 |
| junta_menores (CSV Junta) | 797.701 filas (95 malformadas) | 797.604 procesos | — | 797.604 |
| ted_es61 (API TED) | 71.211 anuncios | 71.211 | — | 71.211 |

- **Una "entrada" PLACSP es una versión del expediente, no un contrato.** En agregación cada expediente tiene de media
  4,64 versiones. Sumar entradas sin deduplicar multiplica los recuentos por 2 a 5.
- La deduplicación conserva el linaje completo. `entry_versions` guarda **todas** las apariciones con su
  localizador RAW, `is_latest` marca la versión vigente y `is_repeat_of_same_version` marca las apariciones idénticas
  (mismo `updated`) en ficheros distintos. Ejemplos: agregación 4.060, menores 11.132, CPM 316 (el 39 %).
- **Lápidas.** En agregación hay 357.043 (las plataformas autonómicas retiran y republican entradas). Los procesos
  afectados se conservan con `is_deleted = true` y un evento `deleted_from_feed`.

### 1.2 Junta CSV: el identificador no es único
- `ID_EXPEDIENTE` **se reutiliza**. Hay 12.591 pares (año, id) repetidos dentro del mismo fichero, casi todos
  colisiones entre contratos distintos de órganos distintos (p. ej. id 400014: "MENOR-SERV-TR-7-2021" de una Delegación de
  Fomento y "Sistemas de revelado" del SAS). Hay 5.801 ids en más de un fichero anual.
- Solución aplicada: clave de proceso = (ID_EXPEDIENTE, NUM_EXPEDIENTE, ORGANO_CONTRATACION). De la última versión anual de
  cada clave, cada fila es una adjudicación. Solo hay 1 expediente con 3 filas (3 adjudicatarios) y 35 filas son duplicados
  exactos, que se marcan en el linaje y no se cuentan dos veces.

## 2. Nulos y completitud (procesos en ámbito)

| Fuente | n procesos | órgano solo por nombre | presupuesto nulo | CPV nulo | NUTS nulo | fecha publicación nula |
|---|---|---|---|---|---|---|
| placsp_licitaciones | 171.837 | 0,3 % | 0 % | 2,0 % | 0,1 % | 0,5 % |
| placsp_agregacion | 61.804 | 48,6 % | 0 % | 0 % | 0,1 % | 0 % |
| placsp_menores | 393.666 | 1,6 % | 0 % | 57,4 % | 0 % | 0 % |
| placsp_encargos | 873 | 0 % | 0 % | 59,0 % | 4,6 % | 0 % |
| placsp_cpm | 463 | 0 % | 100 % (no aplica) | 34,3 % | 100 % | 0 % |
| junta_licitaciones | 27.639 | 100 % | 0 % | 0 % | 0,2 % | 0 % |
| junta_menores | 797.604 | 100 % | 100 % (no publicado) | 100 % (no publicado) | 34,0 % | 100 % (no publicado) |

Adjudicaciones:

| Fuente | n | fecha adjudicación nula | importe nulo | sin adjudicatario | sin fecha formalización |
|---|---|---|---|---|---|
| placsp_licitaciones | 234.421 | 1,7 % | 11,9 % | 11,9 % | 27,1 % |
| placsp_agregacion | 122.244 | **100 %** | 11,2 % | 10,3 % | 60,6 % |
| placsp_menores | 400.400 | 0 % | 0,8 % | 0,8 % | 92,8 % |
| junta_licitaciones | 61.619 | **100 %** | 13,4 % | 12,1 % | **100 %** |
| junta_menores | 797.606 | 27,5 % | 0 % | 0,1 % | 24,1 % |
| placsp_encargos | 873 | 0 % | **100 %** | 0 % | 100 % |

- **Agregación y XML de la Junta no publican fecha de adjudicación**, y la XML tampoco la de formalización. Para la plataforma
  autonómica, la fecha de adjudicación no existe en abierto: solo está en SiREC o en el Registro de Contratos.
- **Cambio de esquema en agregación (Junta):** el DIR3 del órgano aparece en 312 entradas de 2023 y en el 100 % desde 2024
  (31.660, 35.667 y 44.949 entradas). Hasta 2022 solo hay nombre. Ni NIF ni dirección en ningún año.
- **Junta CSV, cobertura de fechas cambiante.** `FECHA_ADJUDICACION` es nula en el 48–73 % de los ficheros 2018–2021 y
  en el 0 % desde 2023. `FECHA_FORMALIZACION` es nula en el 81 % (2022) y el 71 % (2023), y en ~0 % desde 2024.

## 3. Identificadores

### 3.1 Órganos de contratación
| Fuente | DIR3 | NIF | ID plataforma | solo nombre |
|---|---|---|---|---|
| placsp_licitaciones | 140.800 procesos (1.036 órganos) | 30.487 (371) | 35 (5) | 515 (72) |
| placsp_menores | 357.778 procesos (761 órganos) | 29.669 (191) | — | 6.219 (101) |
| placsp_agregacion | 31.782 (226) — solo 2024+ | — | — | 30.022 (628) |
| junta_licitaciones / junta_menores | — | — | — | 100 % (616 / 610 nombres) |

- En la Junta, el mismo órgano aparece con un nombre por fuente y con variantes ("Agencia Pública Andaluza de Educación"
  tiene la clave `org:dir3:A01017496` en agregación 2024+ y una clave por nombre en agregación ≤2023 y en menores). **No se fusionan
  automáticamente** (ADR-006). El DIR3 que trae agregación desde 2024 permite proponer el vínculo nombre → DIR3 con
  confianza media (mismo nombre exacto + misma fuente) en la fase 2.

### 3.2 Adjudicatarios (NIF)
Distribución de `nif_kind` por fila adjudicataria:

| Fuente | CIF válido | DNI/NIE válido (persona física) | enmascarado por la fuente (`***1234**`) | dígito de control erróneo | extranjero/otro | vacío |
|---|---|---|---|---|---|---|
| placsp_licitaciones | 181.815 (88,1 %) | 18.460 (8,9 %) | 3.598 | 266 | 2.269 | 3 |
| placsp_menores | 289.327 (72,3 %) | 94.439 (23,6 %) | 7.379 | 593 | 5.351 | 2 |
| placsp_agregacion | 102.105 (93,1 %) | 5.587 | 207 | 165 | 1.033 | 564 |
| junta_licitaciones | 49.902 (92,7 %) | 2.678 | 134 | 158 | 794 | 497 |
| junta_menores (tokens) | 742.938 (93,2 %) | 42.302 | 4.014 | 322 | 7.534 | 7 |

- **Defecto de origen (Junta CSV 2021–2024):** el NIF se publica con un `;` final (`A28925899;`) y a veces con varios
  NIF separados por `;` (UTE o varios adjudicatarios). Las razones sociales vienen igual. Con un parseo ingenuo, el 38 % de los
  NIF parecían inválidos y **se filtraban DNIs** en claro. Corregido con `split_nifs()`: las personas físicas se sustituyen por
  `[PERSONA_FISICA]` en staging y por un seudónimo con clave HMAC.
- **Un CIF válido no garantiza identidad.** De 69.986 adjudicatarios con CIF válido, 32.850 aparecen con más de un nombre.
  Lo normal son variantes ortográficas (CORREOS Y TELEGRAFOS S.A.S.M.E. / Correos…), pero también hay CIF compartidos por empresas
  claramente distintas: `B14404065` aparece como "GRUAS PEREZ DOMINGUEZ SL" y como "PAPELERIA VISTALEGRE S.L.", y `A28141935`
  (Mapfre) tiene 153 variantes, entre ellas "AXA SEGUROS GENERALES" y otras aseguradoras. Son errores de tecleo o de
  selección en origen. **Agrupar por NIF sin revisar los nombres atribuye importes a quien no corresponde.**
- 24.417 adjudicatarios con CIF aparecen en más de una fuente. Es la mejor llave de cruce entre plataformas.

### 3.3 Expediente, licitación, contrato y lote
- `folder_id` (nº de expediente) no es único entre órganos. Solo es clave junto con el órgano.
- En PLACSP, `Contract/ID` (nº de contrato) aparece en las adjudicaciones formalizadas. En agregación y en la Junta es raro.
- Los lotes vienen como `ProcurementProjectLot` (145.470 lotes en ámbito). La adjudicación por lote usa
  `ProcurementProjectLotID`.

## 4. Fechas: rangos y anomalías

| Fuente | 1.ª publicación mín. | máx. | anomalías |
|---|---|---|---|
| placsp_licitaciones | 2008-07-31 | 2026-11-30 | 53 adjudicaciones con año < 2000; 1.526 formalizaciones anteriores a la adjudicación; 27.431 adjudicaciones anteriores a la 1.ª publicación registrada en la versión vigente (causa no verificada) |
| placsp_agregacion | 2016-02-11 | 2026-12-03 | — |
| placsp_menores | 2017-07-11 | 2026-12-06 | 1.084 adjudicaciones con año < 2000 (años de 2 dígitos: 0022, 0020, 0021…), 316 formalizaciones anteriores a la adjudicación |
| junta_menores | (no publica) | — | fechas de adjudicación 0201-11-22, 0218-…, 1492-10-13, 5384-01-04; 31 formalizaciones anteriores a la adjudicación |

- En los contratos menores, **la publicación es posterior a la adjudicación** por diseño (se publican a posteriori):
  la mediana entre adjudicación y primera publicación en PLACSP es de 28 días y el p90 de 184. En la tabla de calidad
  esto aparece como "award_before_publication" (349.746), pero **no es una anomalía**.
- Hueco en Junta menores 2026: 9–11 mil adjudicaciones al mes entre enero y junio y 1.641, 965 y 1.575 entre julio y septiembre.
  El fichero se publicó el 2026-10-15 con datos "hasta 202603" según su nombre (`menores_202603_v1_20261015.csv`).
  **Es un retraso de publicación, no una caída de actividad.**

## 5. Importes

| Fuente | n con importe | p50 | p90 | p99 | máx. | suma (M€) |
|---|---|---|---|---|---|---|
| placsp_licitaciones | 206.432 | 19.384 | 196.734 | 1.853.537 | 196.228.678 | 28.104,0 |
| placsp_agregacion | 108.579 | 50.000 | 1.203.417 | 16.407.200 | 1.196.061.824 | 212.572,9 |
| junta_licitaciones | 53.335 | 71.500 | 1.517.811 | 18.709.629 | 1.196.061.824 | 150.448,4 |
| placsp_menores | 397.091 | 1.420 | 12.450 | 35.800 | 71.540.000 | 1.704,7 |
| junta_menores | 797.377 | 7.795 | 14.702 | 16.645 | 488.173 | 6.560,8 |

- **No sumar entre fuentes:** la XML de la Junta está contenida al 100 % en agregación (§6).
- La suma de agregación incluye acuerdos marco cuyo "importe adjudicado" es el valor total del acuerdo, y
  adjudicaciones repetidas por lote. Hay que tratar `procedure_code = 7` (derivado de acuerdo marco) y los acuerdos marco por separado.
- Menores por encima del umbral legal (15.000 € en servicios y suministros, 40.000 € en obras, sin IVA):
  - Junta: 477 suministros y 636 servicios > 15 k€; 122 obras > 40 k€.
  - PLACSP menores: 1.125 suministros y 1.183 servicios > 15 k€; 157 obras > 40 k€; un máximo de 71,5 M€ que es claramente un error de origen.
  - **Son indicadores de calidad que hay que revisar, no hallazgos de irregularidad.** El umbral cambió con la LCSP 9/2017 y
    algunos importes pueden incluir IVA.
- **11.091 adjudicaciones de placsp_licitaciones con importe ≤ 0**, casi todas con `ResultCode` 8 (adjudicado) o 9 (formalizado).
  Probablemente sean acuerdos marco o contratos por precios unitarios sin importe total (no verificado caso a caso). No deben
  tratarse como importe cero real.
- 359 importes ≤ 0 en Junta menores y 515 en PLACSP menores. En 791 filas de Junta menores el importe con IVA es menor que sin IVA.

## 6. Solapamientos entre fuentes (medidos)

| Par | Regla | Resultado |
|---|---|---|
| Junta XML ⇄ PLACSP agregación | mismo `entry_id` (exacto) | **100 %** de las 27.639 entradas Junta XML están en agregación (todos los años 2016–2023). Al revés: agregación tiene 8.427 (2023), 5.989 (2024), 9.475 (2025) y 13.417 (2026) entradas Junta que **no** están en la XML (discontinuada). → B2 es redundante. |
| Junta menores ⇄ PLACSP | nº expediente + nombre de órgano | 13 (agregación), 1 (menores PLACSP): plataformas disjuntas, como se esperaba |
| TED ⇄ PLACSP (**exacto**) | `cbc:UUID schemeName="TED"` de PLACSP = `procedure-identifier` de TED | placsp_licitaciones: **7.977 de 8.126** procesos con UUID enlazan (98 %), lo que vincula **17.673 anuncios TED**. Agregación: 819 de 4.073 (en parte el UUID coincide con el `notice-identifier`; pendiente de analizar) |
| TED ⇄ procesos | alta: id. de órgano (NIF / ID_PLATAFORMA / DIR3) + nº expediente; media: nombre exacto + nº expediente | Anuncios eForms con nº de expediente vinculados con confianza **alta**: 579/679 (2023), 5.312/7.473 (2024, 71 %), 6.858/10.909 (2025, 63 %), 6.120/11.853 (2026, 52 %). Confianza **media** adicional: +43, +58 y +94. En total, unos 11.146 procesos vinculados |
| Adjudicatarios | CIF válido | 24.417 de 69.986 en ≥2 fuentes |
| placsp_licitaciones ⇄ placsp_menores / cpm / encargos | nº expediente + nombre de órgano | 30 / 23 / 6: feeds prácticamente disjuntos |

- TED: el 100 % de los anuncios de 2016–2022 **no** tienen ni identificador de órgano ni nº de expediente en la API
  (pre-eForms). Desde 2024 el 97–100 % los tienen. De esos identificadores, 22.713 son de 14 dígitos (el `ID_PLATAFORMA` de PLACSP).
- El nº de expediente sin el órgano **no** sirve para cruzar: produce miles de falsos positivos con los menores
  (p. ej. 4.207 anuncios TED "coinciden" con expedientes de menores PLACSP solo por número).

### 6.1 Por qué hacen falta varias señales de ámbito (placsp_licitaciones)
De las 193.930 entradas únicas en ámbito: 98.521 cumplen jerarquía + CP + NUTS, **72.799 cumplen CP + NUTS sin
"Andalucía" en la jerarquía** y 6.408 solo el CP. Las que no lo tienen en la jerarquía son sobre todo órganos con sede en
Andalucía cuyo árbol `ParentLocatedParty` no incluye el nodo autonómico: "Alcaldía…" (14.715), "Junta de Gobierno…" (13.863),
órganos estatales ("Jefatura…", "Intendente…"), "Rectorado…" (5.209) y Aena. Otras 22.093 son `execution_only`. Un filtro
basado solo en la jerarquía perdería alrededor del 44 % (79.207 de 178.507 entradas con señal de comprador andaluz) de la contratación de órganos andaluces alojados en PLACSP.

## 7. Inconsistencias y limitaciones conocidas

1. **CSV de la Junta sin escapado:** 95 filas tienen `|` dentro de un campo de texto (24 o 25 columnas). Se conservan como
   `malformed` con la línea original (sin DNIs) y no se cargan al modelo. No se han observado saltos de línea dentro de
   campos (0 casos, al contrario de lo que se suponía inicialmente).
2. **Literales distintos para un mismo estado:** `Resuelto` (488.015) y `Resuelta` (270.890), según el año, en Junta menores.
3. `TIPO_CONTRATO` en la Junta CSV es un literal; en CODICE es un código. No se mapea automáticamente.
4. `first_publication_date` se calcula con los anuncios presentes en la versión más reciente.
5. El ámbito "Andalucía" depende de cuatro señales (ADR-005). 110.064 procesos son `execution_only` (comprador de fuera,
   ejecución en ES61) y se excluyen de los análisis de "administración andaluza".
6. `cpv_main` es el primer CPV publicado; CODICE no marca cuál es el principal.
