# Fase 4 — instrucciones de reproducción

Material interno. Complementa `README.md`, que no se modifica. Informe: `../../10-evaluacion-descriptiva-fase4.md`.
Huellas vigentes: `HUELLAS_v2.sha256`, que incluye todo lo listado en `HUELLAS.sha256` (versión 1, conservada y válida) más los
ficheros añadidos el 2026-12-10.

## 1. Condiciones técnicas

| Elemento | Valor |
|---|---|
| Ejecución del IRC | `lp_risk_run_20261209t032937z` |
| Versión de la metodología | `irc-0.3.0-experimental` (`config/risk-methodology.yaml`) |
| Base | PostgreSQL 17.12, base `lopublico_v3`, colación y ctype `C`, `pg_trgm` 1.6 |
| Acceso | Solo lectura: `PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=900000"` y `scripts/pg.sh psql -X -f <consulta>.sql` |
| Python | 3.x, solo biblioteca estándar. Comprobado con 3.15.2 |

**Tablas necesarias:**
- **Vistas relacionales:** `lp_rel.procurement_process`, `lp_rel.tender_result`, `lp_rel.result_supplier`, `lp_rel.supplier`, `lp_rel.contracting_body`.
- **Esquema de la ejecución:** `score` y `signal`.

Las consultas solo leen. No hace falta copiar la base ni el esquema; basta con que la ejecución indicada siga disponible. Si se
eliminara, solo se podrían reproducir los pasos que no consultan puntuaciones (positivos y selección).

**Rutas:** los scripts y las consultas conservan las rutas absolutas del directorio de trabajo original, para no alterar sus huellas.
Para reproducir:
- trabaja en un directorio vacío fuera del proyecto;
- copia allí los scripts;
- sustituye en los `.sql` la ruta de destino de `\copy` por la de ese directorio.

## 2. Pasos

| Paso | Comando | Entradas | Salida | Comprobación |
|---|---|---|---|---|
| 1 | `python3 positives.py pos.json` | Tablas de cohortes de `docs/risk/validacion/` | `pos.json` | Byte a byte con `pos.json` (comprobado el 2026-12-10) |
| 2 | Ejecutar `q_univ.sql` y `q_lev.sql`; después `python3 load_univ.py` | Base | `univ.tsv`, `lev_by_name.tsv` → `univ.pkl` | Huellas de `README.md` |
| 3 | `python3 select.py` | `univ.pkl`, `pos.json` | `sel_stage1.json` | — |
| 4 | Ejecutar `q_sup.sql`; después `python3 etapa2_filtro_resolucion.py` | `sel_stage1.json`, `b2_sup.tsv`, `sanction.py` y las listas de participantes de las resoluciones (§3) | `sel_stage2.json` | — |
| 5 | `python3 etapa3_congelar_seleccion.py` | `sel_stage2.json` | `sel_final.json`, `score_ids.txt` | Byte a byte con `sel_final.json` (comprobado el 2026-12-10) |
| 6 | Ejecutar `q_scores.sql` | Base; la consulta ya incluye los ids de `score_ids.txt` | `scores.tsv`, `signals.tsv` | Huellas de `README.md` |
| 7 | `python3 analyze.py "<lista>"` y `python3 cat.py` (§4) | `pos.json`, `sel_final.json`, `scores.tsv`, `signals.tsv`, `univ.pkl` | Texto | Igual a `resultados_analyze_f4.txt` |
| 8 | `python3 build_table.py fase4_positivos_controles.tsv` | Las de 7 más `b2_sup.tsv` | Tabla | Byte a byte (comprobado el 2026-12-10) |

`etapa2_filtro_resolucion.py` y `etapa3_congelar_seleccion.py` contienen el código literal que se ejecutó en línea durante la fase 4
(21:49:27 y 21:49:36 UTC del 2026-12-09). Se recuperó del registro de la sesión porque no se había guardado como script. Al
ejecutarlo de nuevo con las mismas entradas genera `sel_stage1.json`, `sel_stage2.json`, `sel_final.json` y `score_ids.txt`
idénticos byte a byte a los de la fase 4.

`cat.py` importa `analyze.py`. Hay que ejecutarlo desde el directorio que contiene ambos y sin la opción `-I` de Python.

## 3. Dependencias externas que no se incluyen

| Entrada | Motivo de exclusión | Cómo se obtiene |
|---|---|---|
| `univ.tsv`, `univ.pkl`, `lev_by_name.tsv` | Derivados masivos de la base | Paso 2 |
| `scores.tsv`, `signals.tsv` | Derivados de la base; las evidencias de `signal` contienen claves de proveedor | Paso 6 |
| `b2_sup.tsv` | Contiene nombres de adjudicatarios | `q_sup.sql` |
| Listas de participantes y adjudicatarias de las resoluciones de la CNMC S/0013/19 y S/0016/21 (leídas por `sanction.py`) | Contienen nombres de empresas | Transcripción de las resoluciones públicas: columnas `participantes` y `adjudicataria`, una fila por licitación |

Estas entradas no deben copiarse al proyecto. Sus huellas, cuando se registraron, están en `README.md`.

## 4. Argumentos exactos del análisis

```
python3 analyze.py "[('H1','TCu1333'),('H1b','S0016_21')]"
python3 analyze.py "[('H2','TCu1331'),('H2','TCu1337'),('H2','CCYL_AGI'),('H2','CCYL_DIP'),('H2',None)]"
python3 analyze.py "[('H3','S0013_19',lambda r: P[r['pid']]['cls'].startswith('exacta'),'exactas'),('H3','S0013_19',lambda r: P[r['pid']]['cls']=='muy_probable','muy_probables')]"
python3 cat.py
```

`analyze.py` evalúa su argumento como una lista de llamadas a `block(h, case, filt, label)`. Los dos primeros comandos son los
originales de la fase 4. El de H3 reproduce las cifras del informe:
- exactas: 17 de 94 con IRC > 0;
- controles B1: 4 de 29 calculables;
- controles B2: 19 de 59;
- comparación pareada: 15 / 50 / 0 frente a B1 y 16 / 62 / 16 frente a B2.

## 5. Comprobación por contenido

Las comparaciones byte a byte anteriores son exactas. Para comparar ficheros que podrían diferir solo en el orden de las claves de un
objeto o en el orden de las filas de una tabla, usa:

```
python3 verifica_contenido.py <regenerado> <original>
```

Calcula una SHA-256 canónica:
- JSON con las claves ordenadas;
- tablas con la cabecera más las filas ordenadas.

Imprime "EQUIVALENTES por contenido" si coinciden. Huella canónica de `sel_final.json`:
`be8d77b8c4f28eeee96371201fc2de6649b8b6554ae0c58bb8a315798de6ffcc`.

## 6. Limitaciones de reproducción

- La reproducción completa exige el esquema de la ejecución y las listas de participantes de las resoluciones, que están fuera del
  proyecto por contener datos sensibles.
- Si la base cambia (otra ejecución o vistas actualizadas), los pasos 2 y 6 pueden producir entradas distintas. Las huellas de
  `README.md` permiten detectarlo.
- La salida del paso 7 se guardó por primera vez al regenerarla el 2026-12-10. La fase 4 original solo registró sus cifras en el informe.
