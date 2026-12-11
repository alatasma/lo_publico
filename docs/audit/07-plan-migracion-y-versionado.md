# Plan de migración a PostgreSQL (local) y estrategia de versionado de datos

**Restricciones del proyecto:** todo se ejecuta en local. No se usan servicios en la nube. No se escribe en ninguna
base de datos que no sea una instancia PostgreSQL **local** (localhost o un contenedor Docker local). No se destruyen
ni se sobrescriben datos existentes.

## 1. Estrategia de versionado (implementada en esta fase)

| Capa | Política | Dónde | Estado |
|---|---|---|---|
| RAW | Inmutable y solo se añade. Cada descarga se guarda en `<source>/<periodo>/<UTC-stamp>/` y nunca se sobrescribe. Validadores HTTP para el modo incremental | `data/raw/` | Implementado (fase 1) y verificado (INT-07; test `test_download_is_incremental_and_never_overwrites`) |
| Metadatos de adquisición | `downloads.jsonl` solo se añade (un registro por intento); `runs/<run_id>.json` | `data/metadata/` | Implementado |
| Derivados (staging + processed) | **Versión de derivados** `vN` (`LOPUBLICO_DERIVED_VERSION`). Cada versión es un árbol completo y separado. Una versión nueva nunca escribe en el árbol de otra | `data/staging`, `data/processed` (= v1); `data/derived/vN/` (N ≥ 2) | Implementado en esta fase (`paths.py`) |
| Versión del parser | `PARSER_VERSION` en cada `_SUCCESS.json`. Si cambia, se re-parsea, siempre dentro del árbol de la versión activa | marcadores de staging | Implementado |
| Release | Una versión de derivados auditada y aprobada pasa a ser *release* (`lp_meta.release`): versión, commit del código, versiones de parser, hash del inventario RAW, resumen de la auditoría | `docs/audit/`, `audit/out/<v>/` | Propuesto |
| Retirada | Una versión superada se marca como `retirada`. Su borrado requiere **aprobación explícita** (ver §4) | — | Propuesto |

Versiones existentes a 2026-12-08:

| Versión | Contenido | Estado |
|---|---|---|
| v1 | Fase 1. **Contiene DNI/NIE fuera de RAW** (PRV-01 v1) | **Retirada**, pendiente de aprobación para borrar. Permisos 700 |
| v2 | Minimización corregida (ADR-007 rev.). Residuos: 1 NIE en minúsculas, 4 ids TED con varios NIF | Superada por v3 |
| v3 | v2 + esos dos casos corregidos | **Candidata a release** (ver informe final) |

Cómo comparar versiones: `AUDIT_VERSION=vN .venv/bin/python -I audit/run_audit.py` → `audit/out/vN/results.json`. Los recuentos
de las tablas principales deben coincidir entre versiones salvo cambios explicados (CNT-01).

## 2. Migración a PostgreSQL local

### 2.1 Preparación (sin efectos fuera del equipo)
1. Instalar PostgreSQL 16 en local: Homebrew (`brew install postgresql@16`) o un contenedor local (`docker run -p 127.0.0.1:5432:5432 …`)
   que escuche **solo en 127.0.0.1**. El volumen de datos va dentro del disco local, con permisos 700.
2. Roles: `lp_owner` (DDL), `lp_loader` (escritura en la release candidata), `lp_reader` (solo lectura), `lp_privacy`
   (único con acceso a `lp_restricted`). Autenticación `scram-sha-256` y `listen_addresses = 'localhost'`.
3. Crear el esquema de `07-esquema-postgresql.sql`. La sintaxis está validada con el parser de PostgreSQL (`pglast`:
   33 sentencias). **No ejecutado todavía.**

### 2.2 Carga (por release, idempotente)
1. Crear el esquema `lp_r<fecha>_<vN>` vacío.
2. Cargar en orden de dependencias. Para cada tabla: Parquet → `COPY FROM STDIN (FORMAT csv)`, o DuckDB con la extensión
   `postgres` apuntando a localhost.
   - `lp_meta.source`, `raw_file`, `ingestion_run` (desde `downloads.jsonl` y `runs/`);
   - `codelist`;
   - `public_entity` y `contracting_body`: desdoblar `organizations` en entidad (DIR3/NIF) y órgano (ID_PLATAFORMA). El XLSX de
     órganos de PLACSP da la relación órgano → DIR3/NIF;
   - `supplier`, `supplier_name`, `lp_restricted.natural_person_supplier`;
   - `procurement_process`, `lot`, `tender_result`, `result_supplier`, `contract_modification`, `process_event`, `document_ref`;
   - `record_version`;
   - `ted_notice`, `ted_link` (`method` y `confidence` según `03-ted.md`).
3. Transformaciones que la migración **debe** aplicar (resultado de la auditoría):
   - `result_kind` desde `ResultCode` (3/4/5/6/7 → desierto, desistimiento, renuncia…) y los literales de la Junta (CNT-05/06);
   - `amounts_additive = false` y `amount_scope = 'total_repetido'` cuando todos los resultados de un proceso repiten importe (SEM-06);
   - `is_exact_duplicate` para TenderResult repetidos (DUP-04): se conservan y se marcan;
   - `first_notice_date` = mínimo de las fechas de anuncio en **todas** las versiones de `record_version` (corrige TMP-05);
   - nombres de personas físicas → solo `lp_restricted`.
4. Validación posterior a la carga (en SQL, sobre PostgreSQL): repetir los recuentos CNT-01/02 y la integridad INT-01..07. Las FK
   las garantiza el propio motor. Los recuentos deben ser **idénticos** a `audit/out/<vN>/results.json`.
5. Publicar internamente: vistas en el esquema `lp` → `lp_r…_vN`. `lp_meta.release.status = 'vigente'`.

### 2.3 Reversión
El esquema anterior se mantiene. Revertir = volver a apuntar las vistas de `lp` al esquema previo. No se borra ningún esquema sin aprobación.

### 2.4 Copias de seguridad
`pg_dump -Fc` del esquema de la release a un fichero local cifrado. La clave de seudonimización se respalda aparte (`scripts/pseudonym_key_backup.sh`).
No hay ningún destino en la nube.

## 3. Crecimiento al resto de España
- El índice nacional de PLACSP ya está en staging: 10,0 M versiones de entradas de toda España.
- Una nueva CCAA necesita: (a) su filtro territorial (equivalente a `andalucia_flags`) y (b) sus fuentes autonómicas.
- `scope_class` y las señales `and_*` pasan a ser columnas genéricas `territory_code` y `scope_signals jsonb` en `procurement_process`.

## 4. Acciones que requieren aprobación explícita
1. Borrar `data/staging` + `data/processed` (v1), que contienen DNI/NIE fuera de RAW.
2. Borrar `data/derived/v2` cuando v3 se apruebe.
3. Borrar las copias temporales del scratchpad de la sesión (254 MB de muestras y ZIPs de descubrimiento).
4. Hacer la copia de seguridad de la clave de seudonimización (requiere frase de paso y soporte offline del usuario).
