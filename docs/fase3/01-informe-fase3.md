# Fase 3 — PostgreSQL local, auditoría repetida, histórico TED y DIR3 (2026-12-08)

Clasificación de cada afirmación: **V** verificado · **VP** verificado parcialmente · **NV** no verificado · **PA** pendiente de
autorización externa. Todo se ha ejecutado en este equipo. PostgreSQL 17.12 (Homebrew) escucha solo en un socket Unix
(`data/pg/run`, permisos 700, sin TCP, autenticación peer, sin contraseñas). No se ha usado AWS ni ninguna base de datos remota.
Reproducir: `scripts/run_phase3.sh` (`NET=1` para actualizar descargas).

## Resumen

| # | Afirmación | Estado | Evidencia |
|---|---|---|---|
| 1 | La versión v3 está cargada 1:1 en PostgreSQL (`lopublico_v3.lp_mirror_v3`): 17 tablas, **27.460.165 filas**, idénticas fila a fila (multiconjunto exacto, todas las columnas; 3 columnas JSON muy largas se comparan por md5) | V | `audit/out/PG-CMP-02_v3.json`, `pg/verify_mirror.py` |
| 2 | Las 49 comprobaciones SQL de la auditoría se ejecutan **de forma nativa en PostgreSQL**. **49/49 dan valores idénticos** a DuckDB/Parquet; en 3 solo cambia el nombre de una columna (sin alias, o PostgreSQL pasa a minúsculas) | V | `audit/out/pg_v3/`, `audit/out/PG-CMP-01_v3.json` |
| 3 | La traducción del SQL es automática (sqlglot), salvo 10 consultas traducidas a mano (6 sustituciones y 4 PIVOT) (listas, PIVOT, JSON, ANTI JOIN). Cada consulta PG se guarda junto a su resultado (`sql_pg`) para revisarla | V | `audit/pgdialect.py`, `audit/pg_overrides.py` |
| 4 | Las comprobaciones en Python (ENT-01..03, COV-11, TED-07, PRV-02) siguen leyendo Parquet. Su entrada es idéntica a la de PostgreSQL (fila 1) y ahora son deterministas, pero **no se han portado** | VP | — |
| 5 | Release modelada `lp_r2026_12_v3` (estado `candidata`) con claves primarias, claves foráneas y CHECK. Recuentos iguales a v3: 1.563.950 procesos · 1.738.938 resultados · 886.011 contratos · 2.463.776 versiones · 1.681.561 adjudicatarios-resultado | V | `audit/out/PG-build_model_r2026-12-v3.log`; consultas en §3 |
| 6 | Trazabilidad: el 100 % de los procesos apunta a un fichero RAW catalogado (clave foránea `prov_raw_sha256 → lp_meta.raw_file` **validada**). Cada release registra la huella del código, el manifiesto de entrada y el inventario RAW | V | `lp_meta.release`, `lp_meta.code_snapshot` |
| 7 | Histórico TED 2016–2023: **96/96 paquetes mensuales** descargados (16 GB, 1 descarga a la vez) con procedencia; **37.991 anuncios** andaluces extraídos, 0 errores de análisis | V | `data/metadata/logs/ted_bulk_*`, `data/derived/ext/ted_bulk/ted-bulk-0.1.1/*/_SUMMARY.json` |
| 8 | Enlace histórico por regla sólida (NIF del poder adjudicador + nº de expediente, sin nombres): **16.037 pares** anuncio–proceso, **8.107 procesos** (15.755 de confianza alta = anuncio con un único proceso) | V | `lp_ext_ted_hist_ted_bulk_0_1_1.ted_link_hist` |
| 9 | Precisión del enlace histórico: el 97,6 % tiene título muy similar (Jaccard ≥ 0,5), el 1,7 % medio y el **0,8 % bajo (124)**. En una muestra de 15 de similitud baja hay falsos positivos claros (≈ 4–6/15). Estimación: ~0,3 % de falsos positivos, **sin cuantificar con exactitud** | VP | `audit/out/TED-10.json` |
| 10 | Cobertura del enlace histórico por año: 2016 0,2 % · 2017 7,4 % · 2018 30,6 % · 2019 45,1 % · 2020 53,4 % · 2021 52,6 % · 2022 55,7 % · 2023 52,2 %. En 2016 los anuncios casi nunca traen el NIF del comprador (750/2.843) | V | §4 |
| 11 | DIR3 oficial (instantánea 2026-12-08, 74.048 unidades, 5 listados): 1.231 de 1.503 códigos DIR3 declarados en PLACSP existen hoy en el directorio (**81,9 %**; el **92,8 %** de los procesos con DIR3) | V | `lp_ext_dir3_2026_12_08.entity_official` |
| 12 | Modelo de dos niveles **por código**: 388 códigos declarados son subunidades cuya unidad principal (entidad) es otra. **4.151 órganos de contratación** quedan asignados a una entidad oficial por código único; 2 tienen conflicto y no se asignan | V | `…body_entity_official` |
| 13 | Órganos sin DIR3 (sobre todo agregación anterior a 2024 y Junta, identificados solo por nombre): **no se vinculan** a DIR3, porque la única vía sería el nombre y eso no se hace automáticamente | V (decisión) | — |
| 14 | Licencia de los listados DIR3: el catálogo de datos.gob.es (e05251701) no devuelve el campo de licencia por la API. Hasta comprobarlo, se aplica la condición general de la Ley 37/2007 | NV | `connector_es_andalucia/dir3.py` |
| 15 | Privacidad en PostgreSQL (261 columnas de texto o array de la release y las extensiones): 0 DNI/NIE en campos de identificador de parte y texto libre de las extensiones vigentes. Quedan coincidencias en **campos de código** (nº de expediente, nº de contrato, referencias), conforme a la política de v3 (solo se enmascaran si el valor completo es un DNI/NIE; PRV-02) | VP | `audit/out/PRV-03.json` |
| 16 | **Error propio detectado y corregido:** el parser TED 0.1.0 dejaba un DNI/NIE en 4 identificadores de adjudicatario que traían varios ID en el mismo campo. Se corrigió en 0.1.1 (con test) y se reconstruyó la extensión con otro nombre. La 0.1.0 queda pendiente de borrado (B5) | V | `tests/test_ted_bulk.py`, PRV-03 |
| 17 | **Error propio detectado y corregido:** el escaneo de DNI de la limpieza usaba mal `classify_nif` (devuelve una tupla) y daba siempre 0. Corregido y con autocomprobación: **444 ficheros temporales tienen DNI/NIE** (no 0) | V | `audit/housekeeping/scratch_inventory.py`, HK-03 v2 |
| 18 | **Error de la fase 2 detectado y corregido:** la clasificación ENT-01 no era determinista (empates). 203 proveedores (0,6 %) cambiaban de clase entre ejecuciones. Corregido y documentado | V | `docs/audit/04-…` |
| 19 | Importes: la release marca `amounts_additive = false` en **2.961 procesos** (igual que SEM-06) y `amount_scope = 'total_repetido'` en 14.342 resultados. **No se publica ni se presenta ningún total de importes como gasto** | V | `procurement_process`, `tender_result` |
| 20 | Resultados duplicados en origen: 6.534 marcados `is_exact_duplicate`. DUP-04 contaba 6.535 filas: la diferencia es un resultado que lista dos veces el mismo adjudicatario (fila repetida de proveedor, no resultado duplicado) | V | consulta en §3 |
| 21 | Enlaces TED por UUID reproducidos en la release: 7.977 procesos de placsp_licitaciones, 819 + 2.762 de agregación (igual que TED-01) | V | `lp_r2026_12_v3.ted_link` |
| 22 | Redistribución: `lp_meta.source.redistribution_allowed = false` para todas las fuentes y `reuse_status = 'sin_licencia_explicita'` para PLACSP. No se ha redistribuido nada | V / PA | `pg/sql/10_meta_catalog.sql` |

## 1. Arquitectura (ADR-010)

- **Instancia:** PostgreSQL 17 local. Datos en `data/pg/cluster17` con sumas de comprobación de página activadas y permisos 700.
- **Bases y locale:** base `lopublico_v3` con locale *builtin* `C.UTF-8`, que da orden por punto de código y mayúsculas/minúsculas
  Unicode, como DuckDB. La primera base (`lopublico`, locale C) dio un resultado distinto en DUP-01 porque con locale C
  `upper('ñ')` no cambia; queda propuesta para borrado (B4).
- **Esquemas:**
  - `lp_mirror_v3`: copia 1:1 e inmutable de la versión Parquet. Sirve para auditar y comparar.
  - `lp_r2026_12_v3`: release modelada, construida solo con SQL desde el espejo.
  - `lp_ext_ted_hist_<parser>` y `lp_ext_dir3_<instantánea>`: extensiones que referencian la release base sin modificarla.
  - `lp_restricted`: proveedores persona física, separados del resto.
  - `lp_meta`: fuentes, ficheros RAW, ejecuciones, releases, extensiones, instantáneas de código y registro de cargas.
  - `lp_audit`: funciones auxiliares.
- **Inmutabilidad:** todos los constructores se detienen si el esquema de destino ya existe. Una corrección produce un esquema
  con otro nombre (p. ej. TED 0.1.0 → 0.1.1); nunca se sobrescribe.
- **Versionado:**
  - los datos derivados se versionan por la ruta (`data/derived/v3`, `data/derived/ext/<producto>/<versión-parser>/<periodo>`);
  - las releases, por esquema;
  - el código, por huella sha256 de cada fichero (`lp_meta.code_snapshot`), mientras el repositorio no tenga commits.
- **Preparado para otras comunidades:** el espejo y la release se parametrizan por versión (`LOPUBLICO_DERIVED_VERSION`) y el
  modelo no tiene nada específico de Andalucía salvo las marcas de ámbito. Añadir una comunidad requiere su conector y sus
  marcas de ámbito; no se ha probado aún con una segunda comunidad (NV).

## 2. Auditoría sobre PostgreSQL

`AUDIT_ENGINE=pg scripts/…` usa el mismo `audit/run_audit.py`: misma definición de cada comprobación, motor distinto.

| Resultado | Nº |
|---|---|
| Idéntico (columnas, filas y estado) | 46 |
| Idéntico en valores; cambia solo el nombre de la cabecera (INT-02, TMP-04 sin alias; SEM-01 `gt_1000M` → `gt_1000m`) | 3 |
| Diferente | 0 |

Durante el proceso salió y se corrigió una diferencia real de motor: el locale (punto 1). La comparación fila a fila del espejo
detectó además que una ejecución en memoria no cabía (stg, 1,67 M JSON). Se resolvió comparando esas columnas por md5 en ambos
motores; no se omitió ninguna tabla.

## 3. Comparación release ⇄ v3

| Medida | v3 (auditoría) | Release PostgreSQL |
|---|---|---|
| Procesos / resultados / contratos | 1.563.950 / 1.738.938 / 886.011 | igual |
| Resultados sin adjudicación (CNT-06) | 56.967 | 56.967 (`result_kind` desierto + desistimiento + renuncia + otro) |
| Procesos con el mismo importe repetido (SEM-06) | 2.961 | 2.961 `amounts_additive = false` |
| Proveedores | 131.771 | 79.003 persona jurídica + 52.768 persona física (restringido) |
| Enlaces UUID (TED-01) | 7.977 / 819 / 2.762 | igual |
| Duplicados de resultado (DUP-04) | 6.535 filas | 6.534 resultados (explicado en el punto 20) |
| Órganos | 4.048 `organizations` (mezcla de niveles) | 7.274 órganos de contratación + 1.954 entidades declaradas; 5.370 órganos con entidad única declarada por la fuente |

## 4. Histórico TED: limitaciones

- Ámbito del filtro: NUTS ES61* en cualquier campo, o país ES con código postal andaluz del comprador. Un anuncio de un comprador
  andaluz con dirección postal fuera de Andalucía y sin NUTS ES61 no entra.
- El enlace exige NIF del comprador en TED. Antes de 2018 casi nunca viene: esto explica la cobertura de 2016–2017.
- Confianza "alta" significa que el anuncio casa con un único proceso, no que el enlace esté verificado. Los ~124 enlaces de
  similitud baja deben revisarse antes de usarse en análisis individuales.
- Los anuncios de planes anuales (anuncios previos que cubren muchos contratos) generan enlaces plausibles pero de semántica
  distinta ("anuncio previo", no "licitación").
- Datos personales: no se extraen contactos. Los adjudicatarios persona física se seudonimizan; sus nombres se conservan
  saneados, igual que en v3.

## 5. Pendiente

- Portar a PostgreSQL las comprobaciones en Python (punto 4).
- Revisión humana de los enlaces TED de similitud baja.
- Licencia de DIR3 (punto 14).
- Borrados B1–B5: requieren autorización (`00-solicitud-de-borrado.md`).
- FileVault y copia de la clave: requieren tu intervención (`02-filevault-y-copia-de-clave.md`).
- Cartas a la Junta y a PLACSP: siguen pendientes de revisión legal; no se han enviado.
