# R011 v1 frente a v2: evaluación poblacional y conciliación (IRC 0.4.2)

**Ejecución:**
- 2026-12-12, en solo lectura, sobre `lp_risk_run_20261211t165637z` (`irc-0.4.1-experimental`).
- **Población completa, sin muestreo:** los 9.479.853 expedientes de la ejecución, todos con señal R011 v1.

**Comandos:**
- Regla oficial de R011 v2 (DIR3 estricto): `python -m risk.r011_v2.population --schema lp_risk_run_20261211t165637z`.
- Regla anterior por NIF, solo como referencia histórica y sensibilidad: `… --buyer-rule nif_entidad_unica`.

**Huellas** (reproducidas en ejecuciones independientes):

| Regla | Estado | Huella |
|---|---|---|
| `dir3_estricto` | **Oficial** | `e64ec22b8a75dce039e466bbcf72c642fd464251d2b074b90fab8a538ac40d72` |
| `nif_entidad_unica` | Histórica (PR #10) | `a36d8e511932b0afa7ce39418f4d04e2ca4f395cd351aac0226168bbf78b6535` |

Resultado diagnóstico, **no una validación**. Una reducción de activaciones no es una mejora predictiva. R011 sigue fuera del IRC compuesto: ninguno de los 9.479.853 scores la incluye. R011 v1 se conserva como referencia histórica, y no cambian ni la metodología del IRC ni los scores.

## 0. Decisión sobre la identidad del comprador (2026-12-12)

Se adopta la regla **DIR3 estricto** como regla oficial de R011 v2 (`classify.buyer_key`):

- Dos órganos de contratación son el mismo comprador solo si declaran el mismo NIF único **y** la misma entidad DIR3 enlazada desde la fuente (`lp_rel.contracting_body.entity_link_basis = 'fuente_dir3_unico'`).
- No se unen órganos solo por NIF, por nombre ni por una entidad derivada del propio NIF (`ent:nif:…`).
- Sin esa acreditación, cada órgano conserva su `body_key` e historial propios, y se aplican los estados de cobertura que correspondan.

**Motivo:** la regla anterior (`nif_entidad_unica`, PR #10) también aceptaba entidades derivadas del NIF y no tenía en cuenta los órganos sin entidad. De las 42 activaciones de v1 que pasaban a `con_antecedentes` por unión de NIF, DIR3 solo confirma 30 (apartado 4). La regla anterior se conserva como `classify.buyer_key_nif_entidad_unica` y en la opción `--buyer-rule nif_entidad_unica`, solo como referencia histórica y análisis de sensibilidad.

**Efecto en los casos conocidos:** VA-03 y VA-04 siguen en `sin_antecedentes_observados`, con la misma cobertura y los mismos controles seleccionados (`evaluate.py`; ver `r011_v2_resultados_VA03_VA04.md`).

## 1. Método

| Universo | Expedientes | Cómo se decide v2 |
|---|---|---|
| No urgentes (tramitación ≠ 3 o ausente) | 9.449.163 | Solo por la tramitación (`process_precheck`): 1 o 2 da `no_aplica`; ausente da `datos_insuficientes` |
| Emergencias (tramitación 3) | 30.690 | Características por lotes (`sql/pop_*.sql`) y `classify.py` |

**Coherencia:**
- El v1 recalculado coincide con `signal` en 30.690 de 30.690 expedientes de emergencia.
- La agregación de v1 por proveedor reproduce el estado de cada expediente sin ninguna discrepancia.

## 2. Matriz de transición oficial (expedientes; % sobre el total de cada fila de v1)

| v1 \ v2 | no_aplica | datos_insuficientes | con_antecedentes | no_evaluable_cobertura | sin_antecedentes_observados | sin_antecedentes_cobertura_verificada | Total (% de 9.479.853) |
|---|---|---|---|---|---|---|---|
| activada | 0 | 0 | 38 (1,87 %) | 808 (39,78 %) | 1.185 (58,35 %) | 0 | 2.031 (0,021 %) |
| no_activada | 0 | 0 | 21.750 (100 %) | 0 | 0 | 0 | 21.750 (0,229 %) |
| no_evaluable | 0 | 4.995.581 (99,964 %) | 295 (0,006 %) | 1.491 (0,030 %) | 0 | 0 | 4.997.367 (52,716 %) |
| no_aplica | 4.458.705 (100 %) | 0 | 0 | 0 | 0 | 0 | 4.458.705 (47,033 %) |
| **Total (% de 9.479.853)** | 4.458.705 (47,033 %) | 4.995.581 (52,697 %) | 22.083 (0,233 %) | 2.299 (0,024 %) | 1.185 (0,013 %) | 0 | **9.479.853** |

Cada expediente aparece una sola vez: `proc` y `signal` tienen el `process_id` como clave primaria, y 9.449.163 + 30.690 = 9.479.853.

## 3. Granularidad y conciliación (regla oficial)

### 3.1 Expedientes de emergencia (30.690)

| Grupo | Expedientes | Estado v2 |
|---|---|---|
| No pasan la comprobación previa (sin CPV 2.149; sin fecha de adjudicación 1.286; anteriores a 2015: 8) | 3.443 | `datos_insuficientes` (los 3.443 eran `no_evaluable` en v1) |
| Pasan la comprobación previa y no tienen adjudicatario | 31 | `datos_insuficientes` |
| Pasan la comprobación previa y solo tienen proveedores sin CIF válido | 1.649 | `datos_insuficientes` |
| Pasan la comprobación previa y tienen al menos un proveedor con CIF | 25.567 | con_antecedentes 22.083 · no_evaluable_cobertura 2.299 · sin_antecedentes_observados 1.185 |
| **Total** | **30.690** | |

`datos_insuficientes` suma 5.123 = 3.443 + 31 + 1.649. No depende de la regla de comprador.

### 3.2 Pares expediente-proveedor (31.679)

Solo se forman pares en los 27.247 expedientes que pasan la comprobación previa (27.247 = 30.690 − 3.443). No depende de la regla de comprador.

| Pares por expediente | Expedientes | Pares |
|---|---|---|
| 0 | 31 | 0 |
| 1 | 25.993 | 25.993 |
| 2 o más | 1.223 | 5.686 |
| **Total** | **27.247** | **31.679** |

- **Identificados:** 29.768 pares. Corresponden al primer CIF de cada resultado, el mismo criterio que la ejecución y que v1.
- **No identificados:** 1.911 grupos (procedente de `lp_rel`).
  - Los proveedores sin clave de un mismo expediente se agrupan en un solo par: 1.590 de los 1.911 tienen clave nula.
  - En todas las emergencias, la release tiene 2.538 filas de proveedor sin CIF válido (2.128 sin clave) en 2.338 expedientes, que se agrupan en 2.364 pares.
  - Los 1.911 son los de los expedientes que pasan la comprobación previa. Por eso «proveedores no identificados» cuenta grupos por expediente, no personas.
- **Duplicados:** no hay ningún par expediente-proveedor repetido.

### 3.3 Agregación de proveedores al expediente

- **Regla:** el expediente toma el estado más relevante de entre sus proveedores evaluables. El orden es: verificada > observados > no evaluable por cobertura > datos insuficientes > con antecedentes. Si todos sus proveedores tienen datos insuficientes, el expediente también.
- **Comprobación:** recalculada sobre los 27.247 expedientes, 0 discrepancias.
- **Expedientes con estados distintos entre proveedores:** 569 de los 1.223 con varios proveedores (566 con la regla anterior). Por ejemplo, en 187 el expediente es `no_evaluable_cobertura` y sus proveedores solo están en `con_antecedentes` o `no_evaluable_cobertura` (191 con la regla anterior). El detalle por proveedor se conserva en el JSON de `population.py`.

### 3.4 Activaciones de v1 (2.031)

| Estado v2 | Expedientes | Proveedores «nuevos» en v1 |
|---|---|---|
| sin_antecedentes_observados | 1.185 | 1.337 |
| no_evaluable_cobertura | 808 | 980: 975 no evaluables y 5 con antecedentes |
| con_antecedentes | 38 | 40 |
| **Total** | **2.031** | **2.357** |

- Hay 123 expedientes con más de un proveedor «nuevo» en v1.
- **Proveedores nuevos que pasan a `con_antecedentes`:** son 45 = 40 + 5. Los 5 están en expedientes que siguen no evaluables, porque otro de sus proveedores lo es.
- **Motivos de los 808:**
  - 730: el comprador se observa por primera vez dentro de la ventana.
  - 77: falta ingesta del canal del expediente.
  - 1: solo historial previo sin CPV.

## 4. Verificación de los 42 recuperados por NIF (regla anterior)

Esta verificación motivó la decisión del apartado 0. Con la regla anterior, en 42 activaciones de v1 el antecedente era del mismo comprador por NIF normalizado y tenía otro `body_key`.

| Tipo de coincidencia | Casos |
|---|---|
| Identificador de plataforma ↔ clave por nombre | 17 |
| Mismo nombre en licitaciones y en menores | 14 |
| Dos claves por nombre distintas | 7 |
| Dos identificadores de plataforma | 4 |

| Evidencia de que es el mismo organismo | Expedientes | Estado con la regla oficial |
|---|---|---|
| DIR3 enlazado desde la fuente (`entity_link_basis = fuente_dir3_unico`), igual en ambos órganos | **30** | `con_antecedentes` (30) |
| Entidad derivada del propio NIF (`ent:nif:…`): no es una confirmación independiente | 7 | 4 `no_evaluable_cobertura`, 3 `sin_antecedentes_observados` |
| El órgano del antecedente no tiene entidad | 5 | 2 `no_evaluable_cobertura`, 3 `sin_antecedentes_observados` |

- **Otras comprobaciones:** ningún órgano de antecedente declara más de un NIF, y ningún antecedente es de la misma división CPV que el caso.
- **Expediente compartido:** 3 filas de antecedente comparten número de expediente con el caso (`ac05260e1cebc938`, `T-OB 60.01/052021`). Son el mismo antecedente, un acuerdo marco de 2021-10-20 contado 3 veces. El contrato de emergencia de 2022 es otro expediente distinto bajo ese acuerdo marco.

## 5. Sensibilidad: regla oficial frente a la regla anterior

| Activaciones de v1 que pasan a… | Regla anterior (`nif_entidad_unica`) | **Regla oficial (`dir3_estricto`)** |
|---|---|---|
| con_antecedentes | 42 | **38** (30 de los 42 + 8 nuevos) |
| no_evaluable_cobertura | 851 | **808** |
| sin_antecedentes_observados | 1.138 | **1.185** |
| sin_antecedentes_cobertura_verificada | 0 | 0 |

Los 8 nuevos con antecedentes proceden de órganos dentro de NIF compartidos por varias entidades DIR3, que la regla anterior no unía y la oficial une por entidad. En total cambian 274 emergencias:

| Regla anterior → regla oficial | Expedientes |
|---|---|
| no_evaluable_cobertura → con_antecedentes | 85 |
| no_evaluable_cobertura → sin_antecedentes_observados | 81 |
| con_antecedentes → no_evaluable_cobertura | 62 |
| sin_antecedentes_observados → no_evaluable_cobertura | 38 |
| con_antecedentes → sin_antecedentes_observados | 6 |
| sin_antecedentes_observados → con_antecedentes | 2 |

Matriz con la regla anterior, para referencia: fila `activada` 42 / 851 / 1.138; fila `no_evaluable` 272 `con_antecedentes` y 1.514 `no_evaluable_cobertura`; totales de emergencia 22.064 / 2.365 / 1.138.

## 6. Duplicidades entre fuentes

- **Grupos duplicados:** hay 543 grupos de emergencias con el mismo número de expediente y el mismo NIF de comprador en `placsp_licitaciones` y `placsp_menores`. Suman 1.089 expedientes:
  - v1: 1.049 `no_activada`, 36 `no_evaluable` y 4 `activada`.
  - v2 (igual con ambas reglas): 1.049 `con_antecedentes`, 34 `datos_insuficientes`, 4 `sin_antecedentes_observados` y 2 `no_evaluable_cobertura`.
- **Efecto en las cifras:** el recuento por `process_id` es exacto, pero en esos grupos un contrato real puede contarse dos veces.
- **Efecto en los antecedentes:** solo en un caso el gemelo de la otra fuente actúa como antecedente (`placsp_licitaciones:b3793fc558796492`, `no_activada` en ambas versiones). No afecta a ninguna activación.

## 7. Porcentajes y denominadores (regla oficial)

| Afirmación | Numerador / denominador | Valor |
|---|---|---|
| Activaciones v1 sobre el universo | 2.031 / 9.479.853 | 0,021 % |
| Activaciones v1 sobre las emergencias | 2.031 / 30.690 | 6,618 % |
| Emergencias evaluables (`con_antecedentes` + `sin_antecedentes_observados`) | 23.268 / 30.690 | 75,816 % |
| Lo mismo sobre el universo | 23.268 / 9.479.853 | 0,245 % |
| Cobertura verificada | 0 / 30.690 | 0 % |
| No evaluables en v2 (`datos_insuficientes` + `no_evaluable_cobertura`) | 4.997.880 / 9.479.853 | 52,721 % |
| No evaluables en v2, emergencias | 7.422 / 30.690 | 24,184 % |
| No evaluables en v1, emergencias | 6.909 / 30.690 | 22,512 % |
| `no_aplica` + `datos_insuficientes` sobre el universo | 9.454.286 / 9.479.853 | 99,730 % |
| `no_evaluable_cobertura` en `placsp_licitaciones` 2020 | 1.439 / 2.299 | 62,59 % |
| Comprador con cobertura desconocida en 2020 | 9.303 / 15.655 | 59,4 % |
| Comprador con cobertura desconocida en 2022–2026 | 132/1.404, 152/1.250, 425/2.483, 200/1.735, 40/1.397 | 9,4 %, 12,2 %, 17,1 %, 11,5 %, 2,9 % |

Con la regla anterior los valores eran 75,601 %, 52,722 %, 24,399 %, 63,13 % (1.493 / 2.365), 58,3 % y 21,4 / 13,3 / 19,5 / 12,1 / 4,9 %. El 99,730 % sustituye al 99,68 % dado en un informe anterior, que era la proporción de expedientes no urgentes (9.449.163 / 9.479.853).

Los porcentajes por fuente, año, procedimiento, tipo y comunidad usan como denominador las emergencias de cada segmento.

## 8. Limitaciones de cobertura

- **Sin atestaciones:** no hay ninguna atestación documental, así que ninguna fuente, comprador ni periodo está verificado.
- **Ingesta no es publicación:** `lp_meta.raw_file` acredita la ingesta, no la publicación completa.
- **Fuentes con cobertura sin acreditar:**
  - `mc_*` no tiene registro RAW con su identificador.
  - `ga_concello_vigo_menores` solo tiene ficheros sin validar.
  - Los ficheros únicos y las páginas de API no acreditan periodos.
- **Feed de menores:** empieza en 2018, así que no cubre las ventanas que comienzan antes.
- **Agregación y Junta:** `placsp_agregacion` casi no tiene fecha de adjudicación entre 2017 y 2020, y `junta_licitaciones` no la tiene nunca.
- **Comprador:** solo se unen órganos con NIF único y entidad DIR3 acreditada desde la fuente. Un mismo organismo publicado con órganos sin entidad DIR3 queda fragmentado y puede parecer comprador nuevo; en ese caso cae en `no_evaluable_cobertura` o `sin_antecedentes_observados`, nunca en `sin_antecedentes_cobertura_verificada`.
