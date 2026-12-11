# Fase 5 — material de reproducción (interno)

Material interno de investigación; no forma parte de la capa pública. Informe: `../../10-evaluacion-descriptiva-fase5.md`
(copia idéntica en `informe_fase5.md`). Ejecución IRC evaluada: `lp_risk_run_20261209t032937z` (no recalculada ni modificada).
Todo el trabajo se hizo en solo lectura (`PGOPTIONS="-c default_transaction_read_only=on"`).

Sin nombres de empresas ni de personas, sin NIF (ni fragmentos enmascarados) y sin identificadores personales. Los contratos se
identifican por el id interno de LO PÚBLICO y por el código de expediente publicado en el informe del Consejo de Cuentas.

Los scripts, el prerregistro, el plan y las selecciones son copias byte a byte de los originales usados (huellas en
`HUELLAS.sha256`, comprobadas tras la copia). Las rutas absolutas del directorio temporal original se conservan sin editar para no
alterar las huellas; para reproducir, ajústalas.

## Cronología (UTC)

| Hora | Paso | Fichero / SHA-256 |
|---|---|---|
| 2026-12-09 22:54:54 | Prerregistro congelado | `prereg_f5.md` bd1d0d28…41b4de (`prereg_f5.sha256`) |
| 2026-12-09 22:55:33 | Selección de controles congelada | `sel_f5.json` ec8e03f2…fd1b2a (`sel_f5.sha256`) |
| 2026-12-09 22:55:41 | Primera consulta de puntuaciones | `q_scores_f5.sql` |
| (resultados presentados y autorización de la sensibilidad) | | |
| 2026-12-09 23:55:42 | Extracción de entradas de R009 | `q_sens.sql` |
| 2026-12-09 23:56:20 | Plan de sensibilidad congelado | `plan_sens_f5.md` 0d1983d9…d5ef6 (`plan_sens_f5.sha256`) |
| 2026-12-09 23:57:50 | Sensibilidad ejecutada (tras reproducción exacta de R009) | `sens_r009.py` |

`timeline.txt` es el registro original. `sens_r009.py` se corrigió una vez después de congelar el plan, solo para igualar la
tokenización de `lp_public.similarity` (paso 0 del plan); la versión incluida es la definitiva y reproduce R009 en 73.707/73.707 procesos.

## Ficheros

| Fichero | Papel |
|---|---|
| `informe_fase5.md` | Informe y metodología (copia del documento del proyecto). |
| `prereg_f5.md`, `prereg_f5.sha256`, `anexoA.md` | Prerregistro original (clases, reglas de correspondencia, positivos, controles, exclusiones, predicciones) y sus huellas. |
| `cuadro27.tsv` | Transcripción del Cuadro 27 (73 contratos, 17 cadenas); el proveedor figura solo como etiqueta A/B/C/D dentro de cada cadena. |
| `parse_anexo1.py` → `anexo1_sin_nif.tsv` | Extracción del Anexo 1 (314 contratos). La salida original incluía fragmentos enmascarados de NIF; se copia sin esa columna (fichero derivado, no original). |
| `q_muni.sql` | Extracción de solo lectura de los procesos 2022–2024 de los 14 ayuntamientos (la salida `muni.tsv` no se incluye). |
| `match.py`, `run_match.py`, `run_match_anexo.py` | Reglas de correspondencia. |
| `fase5_correspondencia_cuadro27.tsv` | Correspondencia anonimizada del Cuadro 27 (derivada de `match_c27.tsv`, sin títulos ni claves de proveedor). |
| `match_anexo1.tsv` | Correspondencia del Anexo 1 (sin identificadores personales). |
| `q_prov.sql`, `select_f5.py` → `sel_f5.json`, `sel_f5.sha256` | Selección determinista de controles (semilla `lp-irc-val-f5-2026-12-09`, k = 5). |
| `q_scores_f5.sql`, `analyze_f5.py` → `resultados_analyze_f5.txt` | Consulta de `score`/`signal` y análisis descriptivo exacto. |
| `build_table_f5.py` → `fase5_positivos_controles.tsv` | Tabla de positivos y controles: id interno, papel (F, M1/M2 con cadena y nivel, base, anexo1), IRC y estado de R001–R010. |
| `plan_sens_f5.md`, `plan_sens_f5.sha256` | Plan de sensibilidad fijado antes de calcular. |
| `q_sens.sql`, `sens_r009.py` → `resultados_sens_paso0.txt` | Extracción de `aw` y cálculo de las 96 variantes fuera del IRC, con el paso 0 de reproducción. |
| `sens_variantes.tsv` | Las 96 variantes: activados/evaluables/descontados por grupo (F, M1, M1m, M2, base, anx), cadenas, ayuntamientos, órganos. |
| `sens_cadenas.tsv`, `sens_organos.tsv`, `sens_F_detalle.tsv` | Detalle por cadena, por órgano (body_key) y por positivo (ids del grupo que activa). |
| `timeline.txt` | Registro de horas. |

## Reproducción

1. Extraer con `q_muni.sql` y `q_prov.sql` (solo lectura). Reconstruir `univ.pkl` con el material de `../fase4/`
   (`q_univ.sql`, `load_univ.py`).
2. `python3 run_match.py` y `python3 run_match_anexo.py` (requieren `cuadro27.tsv`, `anexo1.tsv` y `muni.tsv`).
3. `python3 select_f5.py <dir>` y comparar `sel_f5.json` con `sel_f5.sha256`.
4. Ejecutar `q_scores_f5.sql` y luego `python3 analyze_f5.py <dir>` y `python3 build_table_f5.py <dir> <salida>`.
5. Ejecutar `q_sens.sql` (lista de 29 órganos incluida en la consulta) y `python3 sens_r009.py <dir>`. El paso 0 debe dar
   73.707/73.707 coincidencias con la ejecución indicada.

Las regeneraciones dependen de la base en el estado de la ejecución indicada. Si las huellas de las entradas no incluidas difieren,
la reproducción no es exacta.

## No incluidos

- `match_c27.tsv` y `muni.tsv` (contienen NIF de adjudicatarios), `anexo1.tsv` original (fragmentos enmascarados de NIF).
- `scores_f5.tsv`, `signals_f5.tsv` (las evidencias contienen claves de proveedor), `sens_aw.tsv`, `sens_proc.tsv`,
  `body_prov.tsv` y `univ.pkl` (derivados de la base).
- El PDF del informe y sus renderizados de páginas.

Huellas de entradas no incluidas (SHA-256):
- match_c27.tsv `1a45f0f947272683a97b3fe5fad9b69b54f9713136650da548ed3ff1861d263d`
- muni.tsv `a2110dd6447dab42271ac1b22363b78db9c01183c7dd7492635a716e230db38d`
- anexo1.tsv `73f63254378b7b4ab295865459524ad9aa45f356868ac902671cb565acdac009`
- scores_f5.tsv `dd589d233be199f3e6ea564a90a0e0302c9a18d6b8a3a990191ee0c8e93f726c`
- signals_f5.tsv `94061a820e1c61dfa35c3ef9797647bcd37cd8ca3e0feef6fa1f3a467bad1d0a`
- sens_aw.tsv `16329407020a11fee0aa9f56ac5256435d15d54c133ab4ce7fc0b8d0d7d0faea`
- sens_proc.tsv `ff3543e3d8271751e5efe0b71e202bbafc6ea61ad9ee031391c837c04fcee878`
- body_prov.tsv `92ac18b44a1413b587abd40b60f91da148fbf5270c847411325a47e266ebfe9d`
- univ.pkl `5cd21f2ce1f78d79a9944c27f13384f9141e48dc7de824477bb6aa5ecf115bf1`
