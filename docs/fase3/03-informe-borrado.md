# Informe de borrado autorizado B1–B5 (2026-12-08)

Autorización: expresa del usuario, 2026-12-08, para los bloques B1–B5 de `00-solicitud-de-borrado.md`, con condiciones.
- Procedimiento: `audit/housekeeping/delete_blocks.py pre|delete|post <bloque>`, un bloque cada vez.
- No se ha borrado nada fuera de estos bloques, no se ha usado ni vaciado la papelera (`rm` / `DROP` directos) y no se han hecho
  otras limpiezas.

## Por bloque

| Bloque | Objetivo | Ficheros / objetos eliminados | Tamaño | Liberado medido (df) |
|---|---|---|---|---|
| B1 | v1: `data/staging/` y `data/processed/` | 461 ficheros, cada uno con el sha256 del manifiesto comprobado antes de borrar | 1.892,6 MB | 1,90 GB |
| B2 | v2: `data/derived/v2/` | 461 ficheros (sha256 comprobados) | 1.875,2 MB | 1,88 GB |
| B3 | Temporales del scratchpad | 16.355 ficheros: 16.249 idénticos a un miembro de ZIP RAW (nombre + tamaño + CRC32), 13 idénticos a un fichero RAW (sha256), 89 con copia verificada en RAW, 4 salidas ENT idénticas a `audit/out/v3`. Ningún fichero rechazado | 222,3 MB | 0,29 GB* |
| B4 | Base PostgreSQL `lopublico` | `DROP DATABASE lopublico` (oid 16384, locale libc C, 0 conexiones, 19 tablas). Antes se verificó que la conservada `lopublico_v3` (oid 1265769, builtin C.UTF-8) está en el mismo clúster `data/pg/cluster17` | 17.646,2 MB | 17,84 GB |
| B5 | TED 0.1.0 | Esquema `lp_ext_ted_hist_ted_bulk_0_1_0` (dependencias externas: 0 claves foráneas y 0 vistas; solo su TOAST interno) + `data/derived/ext/ted_bulk/ted-bulk-0.1.0/` (192 ficheros). En `lp_meta.extension` la 0.1.0 queda como `retirada`, con su motivo | 6,1 MB + 69 MB de esquema | 0,08 GB* |
| **Total** | | **17.469 ficheros + 1 base + 1 esquema** | **≈ 21,7 GB** | **21,98 GB** |

\* La medida `df` del volumen APFS incluye otra actividad del sistema y redondeos de bloque. La columna de tamaño es la exacta.

B5 se detuvo una vez antes de borrar nada. La comprobación de dependencias encontró dos objetos fuera del esquema: eran las
tablas TOAST internas de las propias tablas 0.1.0. Se comprobó que no había claves foráneas ni vistas externas, se ajustó la
comprobación para excluir solo ese caso y se ejecutó.

## Comprobaciones después de cada bloque (las 5 OK)

- El objetivo ya no existe (ficheros, directorios, base o esquema).
- v3: los 461 ficheros mantienen su sha256 (`derived_v3_20261208.json`).
- PostgreSQL vigente: recuentos intactos (espejo 1.563.950 procesos y 10.688.802 filas de índice; release 1.563.950 / 1.738.938;
  enlaces TED 0.1.1 16.037; DIR3 74.048).
- Archivo de descubrimiento en RAW presente.
- Auditoría v3 repetida (`scripts/run_audit.sh v3`): 49/49 estados iguales y los 53 CSV iguales a la línea base previa
  (`audit/out/v3_baseline_predelete_20261208/`). Logs: `audit/out/run_audit_v3_postB{1..5}.log`.

## Comprobaciones finales

- RAW: los 543 ficheros registrados en `downloads.jsonl` existen y su sha256 coincide (0 ausentes, 0 distintos).
- Los originales archivados en RAW (`data/raw/otros/descubrimiento-fase1/`, 88 + 1 ficheros) están intactos según sus manifiestos.
- Auditoría sobre PostgreSQL repetida: 49/49 con valores idénticos a DuckDB.
- PRV-03: ya no queda ninguna coincidencia en el esquema 0.1.0. En la 0.1.1 quedan solo campos de código (política de v3).
- Tests: 30/30.

## Manifiestos y hashes conservados

| Fichero | sha256 |
|---|---|
| `data/metadata/manifests/derived_v1_20261208.json` | `29a76eb60e5aabbf2a9caef0063919476575266245bb9423b6e5270d323f023c` |
| `data/metadata/manifests/derived_v2_20261208.json` | `e3b14947b0fb6708080960826cc03f68839c90f5e2a1f2aab539542aa6e28e37` |
| `data/metadata/manifests/derived_v3_20261208.json` | `3147f24bf144a2f153a2ffc50752b8808d6838a770697a2818e65f9a864e5bb9` |
| `deletion_plan_B1_20261208.json` … `B5` (cada fichero borrado: ruta, bytes, sha256, motivo) | B1 `f373675b…dce8a`, B2 `611018cd…62f15`, B3 `812ee33d…6cc03`, B4 `24fa783e…ab0`, B5 `400a603d…91d89` |
| `data/metadata/manifests/deletions_20261208.json` (registro de borrado + comprobaciones posteriores) | — |
| `audit/out/HK-03_scratch_inventory_v2.csv` | `5050e5716ff86d5014b4b26e58fd470f0747a5f6fc8f3284165f12f8d5b16985` |
| `data/raw/otros/descubrimiento-fase1/20261207/_MANIFEST.json` | `78b4f890b69ee72c0d660e708d029537b34195051040988293e5b08e6f425f68` |
| `data/raw/otros/descubrimiento-fase1/20261208/_MANIFEST.json` | `c60cd74b7a42e3f6d08824bf370899576dd0954ef527329c2dfbf8b8b8de6a9a` |

Se conservan también los informes de v1 y v2: `audit/out/v1/`, `audit/out/v2/`, `docs/generated/v1/`, `docs/generated/v2/` y
`data/metadata/profile/v1/`. Para la versión vigente 0.1.1 se conservan el código (`ted_bulk_stage.py`), los tests (`test_ted_bulk.py`),
los datos y el esquema `lp_ext_ted_hist_ted_bulk_0_1_1`, además de esta documentación.
