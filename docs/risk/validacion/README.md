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

### Enlace de la cohorte A a los identificadores internos

El registro manual usa referencias externas de expediente y no inventa `process_id`. Para resolverlos en una copia local de la base, ejecutar la consulta estrictamente de solo lectura:

```bash
# Solo en una copia local/de desarrollo, si aún no hay una ejecución real 0.4.1:
.venv/bin/python -I risk/run.py real

psql -X -q -A -F $'\t' -v ON_ERROR_STOP=1 -d lopublico_v3 -f docs/risk/validacion/cohorte_a_lookup.sql > /tmp/cohorte_a_mapping.tsv
.venv/bin/python -I risk/backtest/evaluate_known_cases.py --mapping /tmp/cohorte_a_mapping.tsv --output /tmp/cohorte_a_irc_04_1.json
```

`risk/run.py real` crea una nueva ejecución/esquema de cálculo y registra sus metadatos en esa base; no publica vistas. Aun así, es una operación de escritura: ejecutarla solo en una copia local/de desarrollo con respaldo, nunca directamente en producción. La consulta de mapeo posterior sí es de solo lectura.

La consulta devuelve todos los candidatos por `folder_id` o número de contrato. Si un expediente devuelve más de un proceso, hay que resolver la correspondencia documentalmente; no seleccionar el primero. El resultado debe conservar `case_id`, `process_id`, `source_id`, fechas, CPV y `urgency_code`. El evaluador solo acepta una correspondencia única de los cuatro casos y una ejecución real `irc-0.4.1-experimental`; rechaza expresamente resultados antiguos. Devuelve score, desglose de reglas y estado R011. Para VA-03/VA-04 selecciona además hasta 20 controles por positivo según el protocolo prerregistrado `protocolo_controles_R011_v1.md`, sin consultar scores ni señales para seleccionarlos. Informa estados y solapamientos, pero no calcula precisión/sensibilidad como si los controles fueran negativos verdaderos.

## Registro manual de cohorte A (casos conocidos)

`cohorte_a_registro_manual.tsv` conserva los cuatro positivos verificables de la fase 1, con su estado judicial, referencia externa, confianza de correspondencia y puntuación histórica 0.3.0:

- VA-01 y VA-02: Púnica, pieza 6; condena no firme.
- VA-03 y VA-04: Koldo, Puertos del Estado y ADIF; condena firme según la investigación documentada.
- Los cuatro tienen IRC 0,0 en `irc-0.3.0-experimental`.
- VA-03 y VA-04 son los objetivos principales de R011 por la dimensión de emergencia y proveedor sin trayectoria.

Este registro **no se mezcla todavía con el manifiesto automático**: contiene referencias externas de expediente, no los identificadores internos `process_id` de la release. No se inventan esos identificadores ni se convierte el estado judicial en una etiqueta de corrupción genérica. `r011_status=no_evaluado` significa que R011 aún no se ha ejecutado sobre los historiales reales de esos proveedores.

## Manifiesto candidato reproducible (2026-12)

Se ha generado `manifesto_candidatos_irc_2026-12.tsv` mediante `risk/backtest/build_candidates.py`. Integra cinco tablas de extracción B/C, dos muestras de revisión manual y las tablas de positivos/controles prerregistrados de las fases 4 y 5. El informe de procedencia y exclusiones es `informe_build_candidatos_irc_2026-12.json`.

- **2.740 filas de comparación** en 41 estratos (no son 2.740 procedimientos únicos: positivos y controles pueden repetirse entre estratos): B = 138; C ordinaria = 299; C COVID 2020 = 190; fase 4 = 1.852; fase 5 = 261.
- Etiquetas: 344 `competition_decision`, 941 `administrative_finding`, 78 `oversight_indication`, 1.357 `control_not_reported` y 20 `unknown`. Las etiquetas describen la fuente y el rol en la comparación; no equivalen a corrupción penal ni a irregularidad acreditada.
- 2.618 filas tienen IRC calculable; las restantes conservan IRC vacío y `calculable=false`.
- En fase 4, los controles repetidos dentro del mismo estrato se consolidan en una fila con todas sus referencias (456 grupos de repetición). Se excluyen 6 grupos de proceso duplicados no resueltos en las tablas B/C (13 filas).
- En fase 5, los positivos se replican en estratos M1 y M2 para comparar cada grupo por separado. Los controles pueden compartirse entre cadenas; el agrupamiento de folds conecta los casos que comparten `process_id` para evitar fugas.
- Las clases `no_localizada` y `fuera_de_cobertura` se excluyen incluso si la extracción conservaba un ID provisional. Se incorporan las revisiones manuales como referencias y rebajas de confianza.
- Los controles de fases 4 y 5 son procedimientos que la fuente no señala; **no son contratos limpios ni negativos conocidos**. Las tablas de extracción B/C no tienen controles emparejados.
- No hay tabla canónica de cohorte A entre estas fuentes.

Para regenerar desde la raíz del repositorio:

```bash
python risk/backtest/build_candidates.py
python risk/backtest/cli.py docs/risk/validacion/manifesto_candidatos_irc_2026-12.tsv --output /tmp/irc-benchmark.json
```

El manifiesto es un conjunto de comparaciones trazables y descriptivas, no un gold standard ni una validación general del IRC.

### Lectura descriptiva inicial

El resumen reproducible está en `resumen_descriptivo_candidatos_irc_2026-12.json`. Algunas comparaciones ilustran por qué hay que mantener los estratos separados:

- Fase 4, TCu 1.333 (H1): 11/16 positivos con IRC > 0 frente a 4/14 controles C1 y 4/14 C2; R009 se activa en 9/16 positivos y 0/14 controles de cada grupo. Es una sola entidad y un año, no evidencia general de sensibilidad.
- Fase 4, CNMC S/0016/21 (H1b): 4/4 positivos frente a 8/9 controles B1 del mismo comprador tienen IRC > 0; el índice no separa el reparto investigado de la pauta habitual de compra del órgano.
- Fase 4, CNMC S/0013/19 (H3): se conservan por separado B1/B2 y la confianza exacta/muy probable. La lectura del informe atribuye las activaciones principalmente a R006 y a adjudicaciones por tandas, no a la colusión; no se interpreta el agregado de filas como una medida de detección del cártel.
- Fase 5, cadena BAN-1: 3/3 positivos tienen IRC > 0, frente a 1/4 controles M1 y 1/5 M2; R009 se activa en 2/3 positivos, 1/4 M1 y 0/5 M2. La señal depende de contratos adicionales y la cadena no es independiente del resto de comparaciones; véase el informe de fase 5.
- Fase 5, SMT-1: ninguno de los 9 positivos tiene IRC calculable, por ausencia de adjudicatario en la base. No se convierte esa falta de datos en score cero.

Estas tasas no son sensibilidad, precisión, AUC ni evidencia causal. Los controles pueden contener irregularidades no señaladas; los positivos proceden de informes/resoluciones seleccionados; hay controles compartidos y cobertura desigual. No se optimizan pesos ni umbrales a partir de estos resultados. La prioridad siguiente es revisar duplicados pendientes, auditar las correspondencias por estrato y comprobar la integridad del universo de controles con los datos de ejecución, sin recalcular el IRC.
\\t' -v ON_ERROR_STOP=1 -d lopublico_v3 \\
  -f docs/risk/validacion/cohorte_a_lookup.sql > /tmp/cohorte_a_mapping.tsv

.venv/bin/python -I risk/backtest/evaluate_known_cases.py \\
  --mapping /tmp/cohorte_a_mapping.tsv \\
  --output /tmp/cohorte_a_irc_04_1.json
```

La consulta devuelve todos los candidatos por `folder_id` o número de contrato. Si un expediente devuelve más de un proceso, hay que resolver la correspondencia documentalmente; no seleccionar el primero. El resultado debe conservar `case_id`, `process_id`, `source_id`, fechas, CPV y `urgency_code`. El evaluador solo acepta una correspondencia única y una ejecución real `irc-0.4.1-experimental`; rechaza expresamente resultados antiguos. Devuelve score, desglose de reglas y estado R011. Todavía no calcula métricas de rendimiento frente a controles.

## Registro manual de cohorte A (casos conocidos)

`cohorte_a_registro_manual.tsv` conserva los cuatro positivos verificables de la fase 1, con su estado judicial, referencia externa, confianza de correspondencia y puntuación histórica 0.3.0:

- VA-01 y VA-02: Púnica, pieza 6; condena no firme.
- VA-03 y VA-04: Koldo, Puertos del Estado y ADIF; condena firme según la investigación documentada.
- Los cuatro tienen IRC 0,0 en `irc-0.3.0-experimental`.
- VA-03 y VA-04 son los objetivos principales de R011 por la dimensión de emergencia y proveedor sin trayectoria.

Este registro **no se mezcla todavía con el manifiesto automático**: contiene referencias externas de expediente, no los identificadores internos `process_id` de la release. No se inventan esos identificadores ni se convierte el estado judicial en una etiqueta de corrupción genérica. `r011_status=no_evaluado` significa que R011 aún no se ha ejecutado sobre los historiales reales de esos proveedores.

## Manifiesto candidato reproducible (2026-12)

Se ha generado `manifesto_candidatos_irc_2026-12.tsv` mediante `risk/backtest/build_candidates.py`. Integra cinco tablas de extracción B/C, dos muestras de revisión manual y las tablas de positivos/controles prerregistrados de las fases 4 y 5. El informe de procedencia y exclusiones es `informe_build_candidatos_irc_2026-12.json`.

- **2.740 filas de comparación** en 41 estratos (no son 2.740 procedimientos únicos: positivos y controles pueden repetirse entre estratos): B = 138; C ordinaria = 299; C COVID 2020 = 190; fase 4 = 1.852; fase 5 = 261.
- Etiquetas: 344 `competition_decision`, 941 `administrative_finding`, 78 `oversight_indication`, 1.357 `control_not_reported` y 20 `unknown`. Las etiquetas describen la fuente y el rol en la comparación; no equivalen a corrupción penal ni a irregularidad acreditada.
- 2.618 filas tienen IRC calculable; las restantes conservan IRC vacío y `calculable=false`.
- En fase 4, los controles repetidos dentro del mismo estrato se consolidan en una fila con todas sus referencias (456 grupos de repetición). Se excluyen 6 grupos de proceso duplicados no resueltos en las tablas B/C (13 filas).
- En fase 5, los positivos se replican en estratos M1 y M2 para comparar cada grupo por separado. Los controles pueden compartirse entre cadenas; el agrupamiento de folds conecta los casos que comparten `process_id` para evitar fugas.
- Las clases `no_localizada` y `fuera_de_cobertura` se excluyen incluso si la extracción conservaba un ID provisional. Se incorporan las revisiones manuales como referencias y rebajas de confianza.
- Los controles de fases 4 y 5 son procedimientos que la fuente no señala; **no son contratos limpios ni negativos conocidos**. Las tablas de extracción B/C no tienen controles emparejados.
- No hay tabla canónica de cohorte A entre estas fuentes.

Para regenerar desde la raíz del repositorio:

```bash
python risk/backtest/build_candidates.py
python risk/backtest/cli.py docs/risk/validacion/manifesto_candidatos_irc_2026-12.tsv --output /tmp/irc-benchmark.json
```

El manifiesto es un conjunto de comparaciones trazables y descriptivas, no un gold standard ni una validación general del IRC.

### Lectura descriptiva inicial

El resumen reproducible está en `resumen_descriptivo_candidatos_irc_2026-12.json`. Algunas comparaciones ilustran por qué hay que mantener los estratos separados:

- Fase 4, TCu 1.333 (H1): 11/16 positivos con IRC > 0 frente a 4/14 controles C1 y 4/14 C2; R009 se activa en 9/16 positivos y 0/14 controles de cada grupo. Es una sola entidad y un año, no evidencia general de sensibilidad.
- Fase 4, CNMC S/0016/21 (H1b): 4/4 positivos frente a 8/9 controles B1 del mismo comprador tienen IRC > 0; el índice no separa el reparto investigado de la pauta habitual de compra del órgano.
- Fase 4, CNMC S/0013/19 (H3): se conservan por separado B1/B2 y la confianza exacta/muy probable. La lectura del informe atribuye las activaciones principalmente a R006 y a adjudicaciones por tandas, no a la colusión; no se interpreta el agregado de filas como una medida de detección del cártel.
- Fase 5, cadena BAN-1: 3/3 positivos tienen IRC > 0, frente a 1/4 controles M1 y 1/5 M2; R009 se activa en 2/3 positivos, 1/4 M1 y 0/5 M2. La señal depende de contratos adicionales y la cadena no es independiente del resto de comparaciones; véase el informe de fase 5.
- Fase 5, SMT-1: ninguno de los 9 positivos tiene IRC calculable, por ausencia de adjudicatario en la base. No se convierte esa falta de datos en score cero.

Estas tasas no son sensibilidad, precisión, AUC ni evidencia causal. Los controles pueden contener irregularidades no señaladas; los positivos proceden de informes/resoluciones seleccionados; hay controles compartidos y cobertura desigual. No se optimizan pesos ni umbrales a partir de estos resultados. La prioridad siguiente es revisar duplicados pendientes, auditar las correspondencias por estrato y comprobar la integridad del universo de controles con los datos de ejecución, sin recalcular el IRC.
