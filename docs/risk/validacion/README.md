# Tablas de correspondencias de la validación del IRC

Documentación auxiliar de [07-validacion-empirica-retrospectiva.md](../07-validacion-empirica-retrospectiva.md) y [08-validacion-cohortes-cnmc-tcu.md](../08-validacion-cohortes-cnmc-tcu.md). Fecha: 2026-12-09. Ejecución IRC: `20261209T032937Z` (irc-0.3.0-experimental).

## Contenido

| Fichero | Cohorte | Fuente oficial | Filas |
|---|---|---|---|
| `cohorte_b_cnmc_s0013_19.tsv` | B (prácticas anticompetitivas) | CNMC S/0013/19, resolución 17/08/2021, Anexos 1 y 11 y narrativa | 130 (101 del núcleo del Anexo 1) |
| `cohorte_b_cnmc_s_dc_0598_16.tsv` | B (prácticas anticompetitivas) | CNMC S/DC/0598/16, resolución 14/03/2019, Anexos I–III | 12 localizadas (11 afectadas + 1 de contexto) |
| `revision_manual_muestra.tsv` | B y C | Revisión manual de 50 correspondencias (muestra con semilla fija) | 50 |
| `diseno-controles-prerregistro.md` | A, B y C | Reglas de controles fijadas antes de ver puntuaciones nuevas (SHA-256 a8acfd56…b446, 2026-12-09T20:31Z) | — |
| `cohorte_b_cnmc_fase3.tsv` | B (fase 3) | CNMC S/DC/0627/18 (consultoras), S/0016/21 (suministro de alimentos), S/0001/23 (agencias de viajes) | 196 |
| `cohorte_c_ordinarias_fase3.tsv` | C (fase 3, fiscalizaciones ordinarias) | TCu nº 1.331, 1.333 y 1.337 (BOE 26/01/2022); Cámara de Cuentas de Andalucía (BOJA 235/2020); Consejo de Cuentas de Castilla y León (Diputaciones 2021; Administración General e Institucional 2021) | 1.755 |
| `revision_manual_muestra_fase3.tsv` | B y C (fase 3) | Revisión manual de 54 correspondencias nuevas | 54 |
| `cohorte_c_control_covid2020.tsv` | C (irregularidades administrativas) | Tribunal de Cuentas, informes nº 1.473, 1.481, 1.488, 1.489 y 1.542 (BOE 05/08/2024) y Cámara de Cuentas de Andalucía (BOJA 171/2024) | 1.103 claves de procedimiento, todas las clases |

Las cohortes **no se mezclan**: una infracción de competencia no es corrupción penal, y una irregularidad administrativa no es ni lo uno ni lo otro.

## Qué se ha omitido y por qué

Para conservar en la documentación ordinaria solo lo necesario:
- **Sin nombres de empresas** (participantes y adjudicatarias). Algunas sanciones de la CNMC fueron anuladas judicialmente (p. ej. Sacyr Neopul en S/DC/0598/16), y el fondo de S/0013/19 está pendiente o es desconocido. Se conserva solo si el adjudicatario coincide (`adjudicatario_coincide`).
- **Sin textos literales** de las resoluciones e informes (conductas, irregularidades).
- **Sin datos de personas físicas.** No se encontraron NIF, NIE, correos ni tratamientos personales en las extracciones. Los informes del Tribunal de Cuentas ya seudonimizan a los adjudicatarios.

Las tablas completas (con textos literales y empresas) y los PDF oficiales se quedan fuera del proyecto, en el directorio temporal de trabajo de la sesión de análisis. Para reconstruirlas basta con la referencia documental (resolución o informe, anexo y página) de cada fila.

## Columnas principales

- `process_id`: identificador interno del procedimiento en `lp_rel` (fuente:hash). Vacío si no se localizó.
- `clase`: clase de correspondencia. En fase 3 se añaden `muy_probable_sin_expediente` (órgano, importe, fecha y objeto coinciden pero el expediente se numera distinto en la fuente), `posible_pass2`, `ambigua_pass2` y `fuera_de_cobertura`. Valores de fase 2: exacta_expediente_organo, muy_probable, muy_probable_variante, posible, ambigua, ambigua_o_colision, no_localizada, sin_expediente, expediente_no_unico, contexto.
- `irc`, `calculable`, `familias_evaluables`, `indicadores_activados`, `indicadores_no_evaluables`: tomados de `lp_risk_run_20261209t032937z.score` y `.signal`, sin recalcular.
- `hallazgo_especifico` (cohorte C): `True` si el informe nombra el contrato en el hallazgo, y `False` si es un hallazgo general de la entidad.

## Advertencias

- Las clases son el resultado de reglas automáticas de emparejamiento (expediente, órgano, fecha e importe). **No están todas verificadas a mano.** La revisión manual por muestreo se documenta en la fase siguiente.
- Una puntuación elevada no prueba una irregularidad, y una puntuación 0 no prueba la ausencia de riesgo.
- Las licitaciones de una misma resolución o de un mismo informe **no son observaciones independientes.**

## Manifiesto candidato reproducible (2026-12)

Se ha generado `manifesto_candidatos_irc_2026-12.tsv` mediante `risk/backtest/build_candidates.py`, a partir de las cinco tablas de extracción enumeradas arriba. El informe de procedencia y exclusiones es `informe_build_candidatos_irc_2026-12.json`.

- **627 filas candidatas**: B = 138; C ordinaria = 299; C COVID 2020 = 190. Las cohortes permanecen separadas.
- Etiquetas de origen: 136 `competition_decision`, 473 `administrative_finding` y 18 `unknown`. Las dos primeras describen el tipo de fuente/hallazgo; no son etiquetas de corrupción penal.
- 610 filas tienen IRC calculable; las restantes conservan IRC vacío y `calculable=false`.
- Se excluyeron 6 grupos de proceso duplicados (13 filas) para reconciliación manual, además de filas sin `process_id` y correspondencias con clase `no_localizada` o `fuera_de_cobertura`, incluso cuando la extracción conservaba un `process_id` provisional. Las decisiones de la muestra manual se incorporan como referencias y rebajas de confianza; las coincidencias rechazadas no se tratan como positivas.
- La confianza de correspondencia se conserva en cada fila. Las correspondencias no se consideran todas verificadas: las muestras manuales existentes no equivalen a revisión exhaustiva.
- **No se han creado controles**. `unknown` no significa control limpio; una ausencia en la resolución o informe tampoco acredita ausencia de irregularidad.
- No hay tabla canónica de cohorte A entre estas fuentes. No se fabrican positivos penales ni estados procesales.

Para regenerar desde la raíz del repositorio:

```bash
python risk/backtest/build_candidates.py
```

El manifiesto es un conjunto de candidatos trazables para revisión y análisis descriptivo, no un gold standard ni una validación del IRC.

### Lectura descriptiva inicial del manifiesto

El resumen reproducible está en `resumen_descriptivo_candidatos_irc_2026-12.json` y se regenera con el CLI del harness. En las filas calculables:

- B, decisiones de competencia: 27/128 con IRC > 0 (21,1 %), repartidas en 3 de 5 resoluciones con al menos una alerta.
- C COVID 2020, hallazgos administrativos específicos: 63/169 (37,3 %), en 4 de 5 informes.
- C ordinaria, hallazgos administrativos específicos: 67/295 (22,7 %), en los 6 informes.

Estas tasas **no son sensibilidad, precisión ni capacidad de detectar corrupción**: los positivos se seleccionaron precisamente desde resoluciones/informes que describen conductas o irregularidades, no hay controles incorporados y las observaciones están agrupadas por resolución/informe. Las medianas IRC de los tres grupos específicos son 0, lo que también desaconseja resumir el comportamiento con una tasa binaria aislada.

Hay 18 filas `unknown`; 11 tienen IRC > 0. No deben convertirse en controles negativos: incluyen procedimientos contextuales o hallazgos generales no atribuidos específicamente al contrato. En C COVID, por ejemplo, 10/15 filas `unknown` tienen IRC > 0, principalmente por R008. Esto ilustra por qué la etiqueta de fuente y la aplicabilidad del mecanismo deben permanecer separadas.

No se calculan AUC, umbrales óptimos, pesos, precisión ni recall. La siguiente tarea metodológica es completar controles emparejados según el prerregistro, resolver duplicados y ampliar la revisión manual antes de comparar cohortes.

