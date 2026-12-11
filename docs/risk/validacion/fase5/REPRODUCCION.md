# Fase 5 — instrucciones de reproducción

Material interno. Informe vigente: `../../10-evaluacion-descriptiva-fase5-v2.md`. La versión 1 se conserva en
`../../10-evaluacion-descriptiva-fase5.md`, con copia en `informe_fase5.md`. Huellas vigentes: `HUELLAS_v2.sha256`.

## 1. Condiciones técnicas

| Elemento | Valor |
|---|---|
| Ejecución del IRC | `lp_risk_run_20261209t032937z` |
| Versión de la metodología | `irc-0.3.0-experimental` |
| Base | PostgreSQL 17.12, base `lopublico_v3`, colación y ctype `C`, `pg_trgm` 1.6 |
| Acceso | Solo lectura: `PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=900000"` y `scripts/pg.sh psql -X -f <consulta>.sql` |
| Python | 3.x, biblioteca estándar. Comprobado con 3.15.2. `pypdf` 7.3.1 solo para extraer el texto del PDF |
| Fuente documental | Informe del Consejo de Cuentas de Castilla y León, Acuerdo 123/2025 (PDF público, SHA-256 `d95f1df3f0bce828b298b22396b70566551c9041f0382fb77e5e55a2167aeaf6`) |

**Tablas necesarias:**
- **Vistas relacionales:** `lp_rel.procurement_process`, `lp_rel.tender_result`, `lp_rel.result_supplier`, `lp_rel.supplier`, `lp_rel.contracting_body`.
- **Esquema de la ejecución:** `score`, `signal`, `aw` y `proc`.

Los resultados de R009 dependen de la colación `C`: con ella, `lp_public.similarity` trata las letras acentuadas y la ñ como
separadores (informe, sección 6.1). Una base con otra colación no reproduciría exactamente R009.

**Rutas:** los scripts y las consultas conservan las rutas absolutas del directorio de trabajo original, para no alterar sus huellas.
Para reproducir:
- trabaja en un directorio vacío fuera del proyecto, con un subdirectorio hermano `../f4/` que contenga `univ.pkl` y `pos.json` de la fase 4;
- copia allí los scripts;
- sustituye en los `.sql` la ruta de destino de `\copy`.

Los scripts que reciben `<dir>` leen y escriben en ese directorio.

## 2. Pasos

| Paso | Comando | Salida | Comprobación (2026-12-10) |
|---|---|---|---|
| 1 | `python3 extrae_texto_pdf.py <informe.pdf> cyl.txt` | Texto del informe (no incluido) | Byte a byte: SHA-256 `52e3c66e8db5ae0bd91528f33d701daeb77542aa5d23cecea06c8027af41492a` |
| 2 | `python3 parse_anexo1.py cyl.txt <dir>/anexo1.tsv` | 314 contratos del Anexo 1 (no incluido: lleva NIF enmascarados) | Byte a byte con la huella de `README.md` |
| 3 | `cuadro27.tsv` (incluido) | Transcripción manual del Cuadro 27 (págs. 62–67), contrastada con la imagen renderizada de cada página | Huella en `prereg_f5.sha256` |
| 4 | Ejecutar `q_muni.sql` | `muni.tsv` (no incluido: NIF) | Huella en `prereg_f5.sha256` |
| 5 | `python3 run_match.py <dir>` y `python3 run_match_anexo.py <dir>` | `match_c27.tsv` (no incluido: NIF y títulos) y `match_anexo1.tsv` (incluido) | Byte a byte |
| 6 | Ejecutar `q_prov.sql`; después `python3 select_f5.py <dir>` | `body_prov.tsv`, `sel_f5.json` | **Por contenido** (§3) |
| 7 | Ejecutar `q_scores_f5.sql` | `scores_f5.tsv`, `signals_f5.tsv` (no incluidos) | Huellas en `README.md` |
| 8 | `python3 analyze_f5.py <dir> > resultados_analyze_f5.txt` | Análisis descriptivo | Byte a byte |
| 9 | `python3 build_table_f5_v2.py <dir> <salida>` | `fase5_positivos_controles.tsv`, `fase5_correspondencia_cuadro27.tsv`, `anexo1_referencias.tsv` | Byte a byte |
| 10 | Ejecutar `q_sens.sql`; después `python3 sens_r009.py <dir> > resultados_sens_paso0.txt` | `sens_aw.tsv` y `sens_proc.tsv` (no incluidos); `sens_variantes.tsv`, `sens_cadenas.tsv`, `sens_organos.tsv`, `sens_F_detalle.tsv` | Byte a byte; el paso 0 debe dar 73.707/73.707 |

- `build_table_f5.py` (versión 1) se conserva por trazabilidad, pero **no debe usarse**: escribía el fichero retirado en la
  incidencia descrita en `README.md`. `build_table_f5_v2.py` solo cambia esa salida; las demás tablas son idénticas.
- `parse_anexo1.py` y `run_match.py` generan ficheros con NIF enmascarados, títulos o descripciones de objeto. Esos ficheros son
  entradas intermedias y nunca deben copiarse al proyecto.

## 3. Comprobación por contenido de `sel_f5.json`

`select_f5.py` es determinista en qué controles elige y en qué orden: la selección depende de un hash md5 con semilla fija.
El orden de las **claves** del bloque `base` sí cambia entre ejecuciones, porque se recorren a partir de un conjunto de Python y
Python cambia ese orden en cada ejecución. Por eso la huella byte a byte del fichero puede variar sin que cambie ningún dato.

Comprobación del 2026-12-10 con `PYTHONHASHSEED` = 0, 1 y 2:
- tres huellas byte a byte distintas;
- las tres, **equivalentes por contenido** al `sel_f5.json` congelado: positivos, niveles, controles M1 y M2, base por órgano y
  muestra coinciden.

```
python3 verifica_contenido.py <dir>/sel_f5.json sel_f5.json   # debe imprimir "EQUIVALENTES por contenido"
```

Huella canónica de `sel_f5.json`: `3e2589a516d0459e4acad564411e6718e6673b5ed0feb0949dbd1b78977b9f4f`. La huella byte a byte del
fichero congelado (`ec8e03f2…`) sigue siendo la referencia del prerregistro. **Esta diferencia de orden no es un fallo de
reproducibilidad.**

## 4. Dependencias externas que no se incluyen

| Entrada | Motivo | Cómo se obtiene |
|---|---|---|
| PDF del informe y su texto (`cyl.txt`) | El texto completo incluye nombres de personas y empresas | PDF público; paso 1 |
| `anexo1.tsv` | NIF enmascarados y descripciones de objeto | Paso 2 |
| `muni.tsv`, `match_c27.tsv` | NIF y claves de proveedor | Pasos 4 y 5 |
| `scores_f5.tsv`, `signals_f5.tsv`, `sens_aw.tsv`, `sens_proc.tsv` | Derivados de la base; contienen claves de proveedor | Pasos 7 y 10 |
| `body_prov.tsv`, `univ.pkl` | Derivados masivos de la base | Paso 6 y fase 4 |

Las huellas de estas entradas están en `README.md` y en `prereg_f5.sha256`.

## 5. Limitaciones de reproducción

- Los pasos 4, 6, 7 y 10 requieren que la ejecución `lp_risk_run_20261209t032937z` y las vistas `lp_rel` sigan en el estado de la
  fase. No se ha copiado la base ni el esquema.
- Conservar el esquema de la ejecución es una decisión aparte. Requiere justificación operativa, autorización de acceso y garantías
  de protección de datos, y no forma parte de este material.
- El paso 1 depende de la versión de `pypdf`; otra versión puede extraer el texto de forma distinta. Las huellas del texto y de
  `anexo1.tsv` permiten detectarlo.
- La transcripción del Cuadro 27 (paso 3) es manual. Las anomalías del propio informe están documentadas en el prerregistro y en el
  informe.
