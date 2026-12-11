# Fase 5 — material de reproducción (interno), versión 2

Material interno de investigación; no forma parte de la capa pública.

- **Informe vigente:** `../../10-evaluacion-descriptiva-fase5-v2.md`.
- **Versión 1 del informe:** `../../10-evaluacion-descriptiva-fase5.md`, sin cambios; copia idéntica en `informe_fase5.md`.
- **Síntesis de las fases 4 y 5:** `../../11-sintesis-validacion-fases4-5.md`.
- **Instrucciones de reproducción:** `REPRODUCCION.md`.
- **Huellas vigentes:** `HUELLAS_v2.sha256`.
- **Ejecución del IRC evaluada:** `lp_risk_run_20261209t032937z`, no recalculada ni modificada. Todo el trabajo se hizo en solo lectura.

El material no contiene nombres de empresas ni de personas, NIF (completos o enmascarados), claves de proveedor ni otros
identificadores personales. Los contratos se identifican por el id interno de LO PÚBLICO y por el código de expediente publicado en
el informe del Consejo de Cuentas.

## Incidencia de protección de datos (2026-12-10) y corrección

- **Qué ocurrió.** La versión 1 de este directorio incluía `anexo1_sin_nif.tsv`, una tabla derivada del Anexo 1 del informe. Se le
  había quitado la columna de NIF enmascarado, pero conservaba la descripción del objeto de cada contrato. En 7 de sus 314 filas,
  esa descripción nombraba al adjudicatario: 1 persona física y 6 agrupaciones o compañías artísticas.
- **Causa.** Los escaneos anteriores buscaban patrones de NIF y claves de proveedor, no nombres propios en texto libre.
- **Detección.** Revisión material del 2026-12-10, previa a la consolidación documental.
- **Corrección:**
  1. `anexo1_sin_nif.tsv` se retira del material vigente. Su huella (SHA-256
     `f08b35ec55477f70a2701000c847de57e94c0d4a1d0512c3a721b5b17991c45e`) permite identificarlo sin conservarlo. Se eliminaron
     también sus copias temporales derivadas.
  2. Se sustituye por `anexo1_referencias.tsv`: ayuntamiento, número, referencia, tipo, fecha e importe. No lleva objeto ni ningún
     otro texto libre.
  3. `build_table_f5.py` (v1), que generaba el fichero retirado, se conserva sin cambios por trazabilidad. `build_table_f5_v2.py`
     genera la tabla de referencias; las demás salidas son idénticas.
  4. Se hizo un nuevo escaneo de todo el material vigente de las fases 4 y 5, ampliado a nombres propios en texto libre: palabras y
     secuencias con mayúscula, texto entrecomillado e identificadores de los scripts, con revisión manual. No quedan nombres de
     adjudicatarios.
- **Nombres.** No se reproducen aquí ni en ningún otro documento.
- **Alcance.** El informe de la fase 5 (versiones 1 y 2) nunca contuvo esos datos. La incidencia no afecta a ningún resultado.
- **Huellas de la versión 1.** `HUELLAS.sha256` se conserva como registro de la versión 1 del directorio. Al comprobarlo ahora,
  fallarán dos entradas, y es lo esperado:
  - `anexo1_sin_nif.tsv`, porque se ha retirado;
  - `README.md`, porque es esta versión 2. El README original se conserva sin cambios como `README_v1.md` y coincide con la huella
    que figura para `README.md` en `HUELLAS.sha256`.

## Ficheros

| Fichero | Papel |
|---|---|
| `README.md` | Este documento (versión 2). |
| `README_v1.md` | README original de la versión 1, sin cambios. |
| `REPRODUCCION.md` | Condiciones técnicas, pasos con argumentos exactos, comprobación por contenido, dependencias externas y limitaciones. |
| `informe_fase5.md` | Copia de la versión 1 del informe. |
| `prereg_f5.md`, `prereg_f5.sha256`, `anexoA.md` | Prerregistro original y sus huellas. |
| `cuadro27.tsv` | Transcripción del Cuadro 27 (73 contratos, 17 cadenas). El proveedor figura solo como etiqueta A/B/C/D dentro de cada cadena. |
| `extrae_texto_pdf.py` | Extracción del texto del informe (añadido en la v2; reproduce byte a byte el texto usado). |
| `parse_anexo1.py` | Extracción del Anexo 1. Su salida es una entrada intermedia que no se incluye. |
| `anexo1_referencias.tsv` | Referencias del Anexo 1, sin objeto ni NIF (sustituye a `anexo1_sin_nif.tsv`). |
| `q_muni.sql` | Extracción de solo lectura de los procesos 2022–2024 de los 14 ayuntamientos. |
| `match.py`, `run_match.py`, `run_match_anexo.py` | Reglas de correspondencia. |
| `fase5_correspondencia_cuadro27.tsv` | Correspondencia anonimizada del Cuadro 27, sin títulos ni claves de proveedor. |
| `match_anexo1.tsv` | Correspondencia del Anexo 1, sin identificadores personales. |
| `q_prov.sql`, `select_f5.py` → `sel_f5.json`, `sel_f5.sha256` | Selección determinista de controles (semilla `lp-irc-val-f5-2026-12-09`, k = 5). |
| `q_scores_f5.sql`, `analyze_f5.py` → `resultados_analyze_f5.txt` | Consulta de `score`/`signal` y análisis descriptivo. |
| `build_table_f5.py` | Versión 1. Se conserva; no debe usarse (véase la incidencia). |
| `build_table_f5_v2.py` → `fase5_positivos_controles.tsv`, `fase5_correspondencia_cuadro27.tsv`, `anexo1_referencias.tsv` | Tablas anonimizadas. |
| `plan_sens_f5.md`, `plan_sens_f5.sha256` | Plan de sensibilidad fijado antes de calcular. |
| `q_sens.sql`, `sens_r009.py` → `resultados_sens_paso0.txt`, `sens_*.tsv` | Sensibilidad de R009 fuera del IRC (96 variantes), con el paso 0 de reproducción. |
| `verifica_contenido.py` | Comprobación de equivalencia por contenido, independiente del orden de claves o filas. |
| `timeline.txt` | Registro de horas. |
| `HUELLAS.sha256` | Huellas de la versión 1 (registro). |
| `HUELLAS_v2.sha256` | Huellas vigentes. |

## Fuera del material

- **No incluidos, por contener NIF, claves de proveedor, títulos o texto completo con nombres:** `match_c27.tsv`, `muni.tsv`,
  `anexo1.tsv`, el texto extraído del PDF, `scores_f5.tsv`, `signals_f5.tsv`, `sens_aw.tsv` y `sens_proc.tsv`.
- **No incluidos, por ser derivados masivos de la base:** `body_prov.tsv` y `univ.pkl`.
- **No se ha copiado la base ni el esquema de la ejecución.**

Huellas de las entradas no incluidas (SHA-256):
- match_c27.tsv `1a45f0f947272683a97b3fe5fad9b69b54f9713136650da548ed3ff1861d263d`
- muni.tsv `a2110dd6447dab42271ac1b22363b78db9c01183c7dd7492635a716e230db38d`
- anexo1.tsv `73f63254378b7b4ab295865459524ad9aa45f356868ac902671cb565acdac009`
- scores_f5.tsv `dd589d233be199f3e6ea564a90a0e0302c9a18d6b8a3a990191ee0c8e93f726c`
- signals_f5.tsv `94061a820e1c61dfa35c3ef9797647bcd37cd8ca3e0feef6fa1f3a467bad1d0a`
- sens_aw.tsv `16329407020a11fee0aa9f56ac5256435d15d54c133ab4ce7fc0b8d0d7d0faea`
- sens_proc.tsv `ff3543e3d8271751e5efe0b71e202bbafc6ea61ad9ee031391c837c04fcee878`
- body_prov.tsv `92ac18b44a1413b587abd40b60f91da148fbf5270c847411325a47e266ebfe9d`
- univ.pkl `5cd21f2ce1f78d79a9944c27f13384f9141e48dc7de824477bb6aa5ecf115bf1`
- PDF del informe `d95f1df3f0bce828b298b22396b70566551c9041f0382fb77e5e55a2167aeaf6`
- texto extraído del PDF `52e3c66e8db5ae0bd91528f33d701daeb77542aa5d23cecea06c8027af41492a`
