# Solicitud de autorización de borrado (2026-12-08)

**Actualización 2026-12-08: los bloques B1–B5 se ejecutaron con autorización expresa; ver `03-informe-borrado.md`.** Texto original:

**No se ha borrado nada.** Este documento enumera lo que propongo eliminar, por qué es seguro y qué queda para reconstruirlo
o auditarlo. Cada bloque se ejecutará solo con tu autorización expresa (puedes autorizar bloques sueltos).

## Comprobaciones previas realizadas

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Integridad de v3: auditoría completa repetida | 49/49 con el mismo estado. Los CSV coinciden salvo el orden de filas, excepto ENT-01: desempate no determinista, corregido (ver `docs/audit/04-…`) | `audit/out/run_audit_v3_20261208b.log`, `audit/out/v3_run20261208a/` (ejecución anterior conservada) |
| Pruebas | 30/30 | `pytest` en `connectors/connector-es-andalucia` |
| Dependencias de código respecto de v1/v2 | Ninguna obligatoria. Por defecto todo apunta a v3; v1/v2 solo son seleccionables por variable. La comparación de versiones lee `audit/out/v*/results.json`, no los datos | `grep` sobre `connectors/ scripts/ audit/`; scripts por defecto cambiados a v3 |
| Sustitución v2 → v3 | VER-01 v2 frente a v3: 49/49 comprobaciones idénticas; mismos esquemas Parquet (0 cambios); mismas filas por tabla | `audit/out/VER-01_v2_vs_v3.json`, manifiestos |
| Diferencias v1 → v3 | VER-01: 47/49 idénticas. Cambian `entity_identifiers` (99.839 → 99.837), `organizations` (4.047 → 4.048) y COV-04 2022 (41 → 40), por la retirada de NIF de persona física como clave de órgano. Además cambia el contenido (DNI/NIE enmascarados): ver `docs/audit/09-diccionario-cambios.md` §1 | `audit/out/VER-01_v1_vs_v3.json` |
| Manifiestos antes de borrar (ruta, bytes, sha256, filas, huella de esquema por fichero) | v1, v2 y v3: 461 ficheros cada una | `data/metadata/manifests/derived_v{1,2,3}_20261208.json` |
| Informes y evidencias conservados sin DNI/NIE | 0 ficheros con DNI/NIE válido en `audit/out`, `docs`, `data/metadata`. El detector se autocomprueba con un DNI sintético | ver PRV en `docs/fase3/01-informe-fase3.md` |
| Copias en PostgreSQL de v3 | El espejo `lp_mirror_v3` es idéntico fila a fila a los Parquet de v3 (17 tablas, 27.460.165 filas) | `audit/out/PG-CMP-02_v3.json` |

> Nota de reproducibilidad de v1: el código exacto de la v1 (parsers 0.3.0) no tiene historia en git (el repositorio no tiene
> commits). Tras el borrado, la v1 **no podrá regenerarse byte a byte**. Se conservan su manifiesto, sus resultados de auditoría
> (`audit/out/v1/`), su perfil (`data/metadata/profile/v1/`) y sus informes generados (`docs/generated/v1/`). Ninguno contiene
> DNI/NIE. Recomiendo además autorizar el **primer commit local** del código (sin datos; `data/` está en `.gitignore`) para que
> esto no vuelva a ocurrir. No se ha hecho porque no lo has pedido expresamente.

## Bloques propuestos

| # | Qué | Tamaño | Por qué | Qué se conserva |
|---|---|---|---|---|
| B1 | `data/staging/` y `data/processed/` (v1) | 1,3 GB + 430 MB | Contiene DNI/NIE fuera de RAW (PRV-01). Retirada desde la fase 2 | Manifiesto v1, `audit/out/v1/`, perfil e informes v1 |
| B2 | `data/derived/v2/` | 1,7 GB | Sustituida por v3 con resultados idénticos (VER-01) y mismos esquemas. Tiene residuos de DNI corregidos en v3 (PRV-02) | Manifiesto v2, `audit/out/v2/`, `docs/generated/v2/` |
| B3a | Ficheros temporales del scratchpad reproducibles desde RAW: 16.262 ficheros (13 idénticos a un fichero RAW por sha256 y 16.249 idénticos a un miembro de un ZIP RAW por nombre, tamaño y CRC32) | 184 MB | Reproducibles. **444 contienen DNI/NIE** (XML de PLACSP), así que borrarlos reduce copias de datos personales fuera de RAW | Inventario `audit/out/HK-03_scratch_inventory_v2.csv` |
| B3b | Ficheros temporales del scratchpad no reproducibles: 83 descargas públicas sin registro y 5 scripts de exploración | 31 MB | **Ya copiados y verificados por sha256** en `data/raw/otros/descubrimiento-fase1/20261207/` con `_MANIFEST.json` (88 ficheros). Seis tienen DNI/NIE (muestras de API de TED y SiREC y un fragmento del CSV de menores); ahora están en RAW, que es donde la política los admite | La copia en RAW |
| B3c | Temporales propios del 2026-12-08 en el scratchpad (`ent01_run*.csv`, `ent02_run*.csv` y `dir3probe/`) | 6 MB | Reproducibles: salidas de ENT-01/02 y la página de descargas de DIR3 | — |
| B4 | Base de datos PostgreSQL `lopublico` (primera carga, locale C) | 16 GB | Sustituida por `lopublico_v3` (locale builtin C.UTF-8). Con locale C, `upper()/lower()` no convierten letras acentuadas y DUP-01 daba resultados distintos | `lopublico_v3` y el registro de carga |
| B5 | Extensión `lp_ext_ted_hist_ted_bulk_0_1_0` (esquema PostgreSQL) y `data/derived/ext/ted_bulk/ted-bulk-0.1.0/` | 69 MB + 6 MB | Primera versión del parser: **4 identificadores de adjudicatario contienen un DNI/NIE** (campos con varios ID). Corregida en 0.1.1 (con test) | 0.1.1 y RAW TED |

**No se propone borrar:** RAW (incluidos los 16 GB de TED mensual), v3, `audit/out/v3_run20261208a/`, manifiestos ni informes.

## Cómo se ejecutará el borrado tras tu autorización

1. Se vuelve a comprobar el sha256 de cada fichero contra el manifiesto. Si algo cambió, se detiene.
2. Se borra con `rm` en el caso de los ficheros. En PostgreSQL se usa `DROP DATABASE lopublico` y
   `DROP SCHEMA lp_ext_ted_hist_ted_bulk_0_1_0 CASCADE` + `UPDATE lp_meta.extension` (marcada como retirada).
3. Se registra en `data/metadata/manifests/deletions_<fecha>.json` qué se borró, cuándo y con qué autorización.
