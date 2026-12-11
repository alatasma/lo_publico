# Fase 4 de validación del IRC: evaluación descriptiva con controles prerregistrados

> Material interno de investigación. No forma parte de la capa pública de datos.
> Ejecución del IRC evaluada: `lp_risk_run_20261209t032937z` (irc-0.3.0-experimental). El IRC no se recalculó ni se modificó.
> Prerregistro: `validacion/diseno-controles-prerregistro.md`, SHA-256 `a8acfd56a4d5377b36a65dd83fbd41a911d31bacf9d1cb9ac183c71b0334b446`.
> Material de reproducción: `validacion/fase4/` (ver su `README.md` y `HUELLAS.sha256`).
> Fecha del análisis: 2026-12-09. Resultados descriptivos y exploratorios; no se calculan AUC, ROC, precisión ni sensibilidad.

**En resumen:** salvo en un caso concreto de fraccionamiento, el IRC no separa los procedimientos documentados de sus controles. Ese caso es una sola entidad (la CNMC en 2017) con una cadena de contratos menores, y la señal sale casi entera de R009. En las fiscalizaciones ordinarias, los positivos puntúan igual o algo menos que sus controles. En la colusión de carreteras, las únicas activaciones vienen de R006, que refleja que el comprador adjudicó por tandas, no la conducta colusoria.

Los controles son procedimientos comparables no señalados por la fuente; no se presumen libres de irregularidades.

## 1. Integridad del prerregistro y orden de los pasos

- **Huella comprobada.** La SHA‑256 del prerregistro es `a8acfd56…b446` y coincide con la registrada (copia original sellada a las 20:31:25 UTC). Las reglas no se han modificado.
- **Orden de los pasos, todo antes de ver ninguna puntuación de control:**

| Hora (UTC) | Paso | Huella |
|---|---|---|
| 21:44 | Concreción de las reglas, v1 | `6879b52b…` |
| 21:47 | Concreción, v2 | `43641750…` |
| 21:49 | Selección de controles congelada (`sel_final.json`) | `99d7e122…` |
| después | Nota O19 (adjudicatarios desconocidos), describe un filtro ya aplicado | `02b1a17d…` |
| a continuación | Consulta de puntuaciones | — |

**Desviaciones y decisiones:**
1. **Procesos marcados como eliminados en PLACSP.** La primera versión del universo los dejaba fuera, pero 152 positivos están así marcados y el IRC los puntúa. Se corrigió antes de ver puntuaciones y se cuenta cuántos hay en cada grupo.
2. **Nivel administrativo.** Si el tipo de órgano no constaba, se tomó del DIR3 o de un órgano con el mismo nombre. Para la CNMC y Fraternidad-Muprespa se usó el nivel que da el propio informe (estatal).
3. **Grupo C1 del informe nº 1.333.** El informe anexa la lista completa de contratos menores de la CNMC, pero no dice haberlos revisado todos. Por la regla, C1 se construye, con la etiqueta "listado en el anexo y no señalado".
4. **Grupo B2.** La lista de empresas excluidas es la de participantes citados en la resolución, más amplia que la de sancionadas, para ir sobre seguro. Se aceptaron controles B2 sin adjudicatario registrado y quedan marcados: 58 plazas, que corresponden a 11 controles únicos. (El informe presentado en conversación decía "54"; la cifra correcta, recalculada al construir la tabla de reproducción, es la indicada aquí.)
5. **Controles compartidos.** Un mismo control puede servir a varios positivos. Se da siempre el número de controles únicos.

Ningún control se cambió ni se eliminó después de ver su puntuación.

## 2. Hipótesis 1: fraccionamiento de contratos menores (TCu nº 1.333)

**Muestra:**
- **16 positivos, todos de 2017 y de un solo órgano, la CNMC.** La base solo tiene contratos menores de la CNMC desde 2017: 135 ese año y ninguno en 2015–2016.
- Los 16 forman **4 grupos documentados**: mantenimiento integral, 9 contratos; servicios auxiliares de la sede, 3; mensajería, 2; sillas, 2.
- Controles: todos con la regla estricta, sin relajar. Hay 14 controles únicos en cada grupo.

| | Positivos (16) | C1 misma entidad (14) | C2 otras entidades estatales (14) |
|---|---|---|---|
| IRC > 0 | 11 (69 %) | 4 (29 %) | 4 (29 %) |
| Mediana del IRC | 33,3 (rango intercuartílico 0–33,3) | 0 | 0 |
| R009 activado | **9** | **0** | **0** |
| R004 activado | 5 | 4 | 3 |
| Indicadores no evaluables (media de 10) | 4,2 | 4,9 | 5,4 |
| Familias evaluables | 3 en todos | 3 (2 en dos casos) | 3 (2 en dos casos) |

**R009 sí sigue el mecanismo, pero en un solo grupo de verdad:**
- 8 de los 9 contratos de mantenimiento lo activan. Los contratos agrupados que cita R009 son los mismos que señala el Tribunal: mismo proveedor, objeto parecido y menos de 45 días entre ellos.
- En servicios auxiliares solo 1 de 3, porque los otros dos solo tienen un contrato relacionado y la regla pide al menos dos.
- Mensajería y sillas: 0 de 4. Para R009, cada uno de esos contratos no tiene ningún otro contrato relacionado (mismo proveedor y objeto parecido en ±45 días), y por eso no se detectan.
- En la práctica son **dos cadenas, no 16 observaciones**.

**R004 no distingue.** Sale casi igual en positivos (5 de 16) que en controles (4 de 14 y 3 de 14). En los controles salta en compras corrientes cerca del umbral de 18.000 € (licencias, material informático, escolta). Indica cercanía al umbral, no fraccionamiento.

**Contraste con los menores del cártel de alimentos (S/0016/21).** Es reparto entre licitadores, no fraccionamiento, y se mantiene aparte.
- Los 4 positivos puntúan 33,3, con R009 en los 4 y R004 en 3.
- **Los controles B1 del mismo comprador puntúan igual:** 8 de 9 por encima de 0, R009 en 7 y R004 en 5. La diferencia pareada es 0 en los 4.
- B2: 2 de 7 por encima de 0.
- Conclusión: ahí R004 y R009 reflejan cómo compra ese comprador (menores recurrentes de alimentos), no el cártel.

## 3. Hipótesis 2: fiscalizaciones ordinarias

**Muestra:** 219 positivos, de los que 217 tienen IRC calculable. Todos son hallazgos que nombran el procedimiento salvo uno general. Este positivo general (Castilla y León, publicidad) tiene IRC 32,0, no tiene controles C1, y sus controles C2 puntúan 33, 33, 33, 0 y 33.

**Positivos sin controles C1 suficientes, declarados y no forzados:** 3 del informe nº 1.331; 15 de la administración autonómica de Castilla y León; 10 de las diputaciones.

**Porcentaje con IRC > 0 y tasas de activación (activadas / evaluables), por caso:**

| Caso | IRC > 0: positivos | C1 | C2 | R001: positivos | C1 | C2 | R008: positivos | C1 | C2 |
|---|---|---|---|---|---|---|---|---|---|
| TCu nº 1.331 (2016) | 25 % (15/61) | 20 % | 22 % | 10/41 | 30/118 | 18/88 | 1/60 | 2/198 | 5/133 |
| TCu nº 1.337 (2017) | 14 % (6/44) | 17 % | 27 % | 6/36 | 8/32 | 13/49 | 0/44 | 0/47 | 4/62 |
| Castilla y León, administración autonómica 2021 | 15 % (9/60) | 17 % | 30 % | 6/55 | 19/135 | 30/116 | 2/60 | 4/172 | 12/154 |
| Castilla y León, diputaciones 2021 | 23 % (12/52) | 35 % | 19 % | 10/48 | 38/91 | 18/91 | 0/52 | 0/120 | 0/124 |

- La mediana del IRC es **0 en todos los grupos**.
- Diferencia pareada (positivo frente a la mediana de sus controles): frente a C1, 32 positivos puntúan más, 136 igual y 23 menos; frente a C2, 40 más, 152 igual y 25 menos.

**Por tipo de irregularidad** (positivos frente a C1 y C2; categorías asignadas por palabras clave):

| Tipo | Positivos | IRC > 0: positivos / C1 / C2 | R001 (activadas / evaluables) |
|---|---|---|---|
| Concurrencia | 56 | **7 %** / 20 % / 27 % | **2/39** / 24/85 / 23/83 |
| Publicidad | 54 | 22 % / 31 % / 21 % | 9/47 / 42/109 / 24/123 |
| Criterios de adjudicación | 101 | 16 % / 23 % / 25 % | 12/95 / 57/209 / 50/207 |
| Ejecución | 68 | 21 % / 24 % / 25 % | 10/63 / 35/153 / 36/155 |
| Justificación del procedimiento | 114 | 16 % / 24 % / 24 % | 15/88 / 58/175 / 48/206 |
| Modificaciones | 10 | 2/10 | R005 no evaluable en los 10 |

- **El hallazgo de concurrencia va al revés de lo esperado.**
  - 9 de sus 10 casos con una sola oferta son negociados sin publicidad o contratos derivados de un acuerdo marco. R001 no salta porque esos procedimientos no son competitivos, y la fórmula no evalúa R001 en ellos.
  - En procedimientos abiertos, los hallazgos de concurrencia del Tribunal de Cuentas y de Castilla y León casi nunca son de oferta única: 37 de 39 recibieron dos o más ofertas. Se refieren a solvencia restrictiva, invitaciones insuficientes y cosas parecidas.
- **R008** se activó en 3 positivos, 6 controles C1 y 21 controles C2. Todas las activaciones son negociados sin publicidad, y 10 de las 21 de C2 son emergencias.
- **R006** se activó en 8 positivos. Aparece por semanas del mismo órgano, compartidas por positivos y controles. Por ejemplo, en una semana de 2016 hubo 32 adjudicaciones, y le salta a 3 positivos y a 4 controles C1. Es una propiedad del órgano en esa semana, no del procedimiento.

## 4. Hipótesis 3: colusión con muchas ofertas (S/0013/19)

Es un solo caso y un solo comprador (la Dirección General de Carreteras).
- **Muestra:** 97 correspondencias exactas, 3 muy probables y 1 posible. La posible no tiene procedimiento localizado y queda fuera.
- **Controles:** B1, 39 únicos, todos de ese mismo comprador; para 55 positivos hubo que ampliar a año ±1. B2, 60 únicos.

| | Exactas (97; 94 calculables) | B1 mismo comprador (39) | B2 otros compradores (60) |
|---|---|---|---|
| IRC > 0 | 17/94 (18 %) | 4/29 calculables (14 %; 10 de los 39 no son calculables) | 19/59 (32 %) |
| Mediana y media del IRC | 0 / 3,3 (máximo 28) | 0 / 4,6 | 0 / 9,5 |
| Mediana de ofertas | **32** (rango intercuartílico 29–37) | 25,5 | 4 |
| R001 | 0/97 | 2/39 (17 no evaluables) | 17/60 |
| R006 | **17/97** | 3/39 | 1/60 |
| R002 / R010 no evaluables | 43 / 60 | 25 / 31 | 29 / 38 |

- Diferencia pareada frente a B1: 15 positivos puntúan más, 50 igual y ninguno menos. Frente a B2: 16 más, 62 igual y 16 menos.
- Las 3 muy probables puntúan 0, 0 y 14,2, sin diferencia con sus controles.
- **Todo lo que puntúa por encima de 0 viene de R006**, y solo en los grupos de 2016 a 2018: grupo 2014, 0 de 21; grupo 2015, 0 de 18; grupo 2016, 3 de 23; grupo 2017, 9 de 30; grupo 2018, 6 de 8.
- El comprador adjudicó varias licitaciones del mismo grupo en la misma semana: de 12 a 21 adjudicaciones frente a una media de unas 2,2 a la semana. Que R006 "distinga" se debe a esa forma de adjudicar en tandas, no al acuerdo colusorio.
- **Se confirma H‑B:** con unas 32 ofertas por licitación, R001 no puede activarse.

## 5. Resultados inesperados

**Positivos con IRC 0:** 5 de 16 en H1, 175 de 217 en H2 y 77 de 94 en H3. Las causas son:
- **la fórmula:** R009 exige al menos 3 contratos del mismo proveedor en 45 días; R001 solo mira la oferta única y no se evalúa en procedimientos no competitivos;
- **falta de datos:** R005 y R007 no están implementados; R010 no es evaluable en entre el 44 % y el 62 % de los casos, porque el proveedor tiene menos de 10 adjudicaciones o no tiene NIF válido;
- **el tipo de irregularidad:** criterios de adjudicación, ejecución y justificación del procedimiento no tienen ningún indicador que los mida.

**Controles con IRC alto:**
- H2: dos controles de 58,4 (R006 y R008 en negociados sin publicidad) y uno de 58,2 (R001 y R003).
- H3: un control B2 de 83,5 (R001, R003 y R010).
- H1: controles de hasta 33, siempre por R004 en importes cercanos al umbral.

Ninguno se ha retirado.

**Explicaciones de las demás anomalías:**
- **R006:** se explica por adjudicaciones agrupadas en H2 y en H3 (diferencias de grupo / momento).
- **R008:** la mitad de sus activaciones en C2 son emergencias (fórmula).
- **Modificaciones:** los 10 positivos tienen R005 no evaluable. Son invisibles para el IRC (cobertura).
- **Fraccionamiento sin R004 ni R009:** mensajería y sillas, porque R009 no encontró otros contratos relacionados (fórmula).

## 6. Limitaciones

- **Por fuente:** H1 depende de una sola entidad y un solo año; los menores de 2015–2016 no están en la base. H3 es un solo caso y un solo comprador. Las categorías de H2 se asignaron por palabras clave.
- **Datos en los controles:** muchos controles B1 de H3 tienen datos incompletos (10 de 39 no son calculables y 17 no tienen R001 evaluable). La proporción de procesos marcados como eliminados en PLACSP varía entre grupos; por ejemplo, en H1 son 9 de 14 en C2 frente a 0 de 16 en los positivos.
- **Independencia:** los controles se comparten entre positivos y los procedimientos están agrupados por caso. No hay ninguna inferencia estadística.
- **Cobertura:** hay datos municipales desde 2018, pero no hay ningún positivo municipal en esta fase.

## 7. Búsqueda de una fiscalización municipal (cohorte futura, no incorporada)

Se localizaron 4 informes con contratos identificados uno a uno. La cobertura en la base se comprobó solo con conteos, sin mirar puntuaciones.

| Informe | Contratos | Cobertura en la base |
|---|---|---|
| **Consejo de Cuentas de Castilla y León, contratos menores de 14 ayuntamientos de más de 10.000 habitantes, ejercicio 2023 (Acuerdo 123/2025, remitido a la Fiscalía del Tribunal de Cuentas)** | 314 con referencia de expediente; 73 con indicios de fraccionamiento | Buena en 2023 para Santa Marta (961 menores), Béjar (382), Ciudad Rodrigo (202), Miranda (137) y Aranda (113). Nula o casi nula en Astorga, Arroyo y Benavente, como dice el propio informe |
| Audiencia de Cuentas de Canarias IAC‑013‑2020, ayuntamientos de más de 100.000 habitantes, 2018 | 150 menores, sin número de expediente municipal | Telde 121 y Las Palmas 35 menores en 2018; Santa Cruz repartida por concejalías |
| Cámara de Cuentas de Andalucía, Granada 2020–2021 | 57 (menores y emergencias) | No se localizó el órgano con el nombre esperado. **Dudoso** |
| Cámara de Cuentas de Andalucía, Las Gabias 2022 | ~33 | Tiene menores en PLACSP entre 2020 y 2021; 2022 sin comprobar |

Se recomienda el primero como **réplica independiente de H1**, con prerregistro propio antes de ver puntuaciones.

## 8. Conclusiones por hipótesis

- **H1 (fraccionamiento):** R009 coincide con el mecanismo documentado en una cadena de una sola entidad, y no salta en sus controles. R004 no distingue. Es evidencia de un solo caso. El contraste con el comprador de alimentos muestra que R009 también salta con compras recurrentes.
- **H2 (fiscalizaciones ordinarias):** no hay diferencia descriptiva en R001, R008 ni en el IRC total en ninguno de los 4 casos. En concurrencia, los positivos puntúan menos que sus controles. Es la conclusión más sólida, porque se repite en 4 casos y en 3 niveles administrativos.
- **H3 (colusión):** el IRC no capta la colusión con muchas ofertas. La única diferencia, R006, sale de las tandas de adjudicación del comprador.

## 9. Respuestas a las preguntas de cierre

1. **¿R004 y R009 difieren de sus controles en fraccionamiento?** R009 sí: 9 de 16 frente a 0 de 14 y 0 de 14, pero se concentra en dos cadenas de una entidad y salta igual en controles del comprador de alimentos. R004 no: 5 de 16 frente a 4 de 14 y 3 de 14.
2. **¿R001 y R008 difieren en las fiscalizaciones ordinarias?** No. R001 sale igual o más bajo en los positivos, sobre todo en concurrencia. R008 es raro en todos los grupos y aparece más en los controles.
3. **¿R006 distingue las licitaciones colusorias de las comparables del mismo comprador?** Solo en apariencia: 17 de 97 frente a 3 de 39. La diferencia la causan las adjudicaciones agrupadas por semanas, y no hay ninguna activación en los grupos de 2014 y 2015.
4. **¿Qué indicadores tienen más datos ausentes?** R005 y R007: 100 %. R004 y R009: 100 % fuera de los contratos menores. R001: 100 % en menores y en procedimientos no competitivos. R010: entre el 44 % y el 62 %. R002: entre el 44 % y el 55 %.
5. **¿Qué es sólido y qué depende de un único caso?** Sólido: la ausencia de diferencias en H2, el problema de R001 cuando hay muchas ofertas y que R006 dependa de cómo adjudica el órgano. De un único caso: todo H1 (la CNMC en 2017), el contraste de alimentos (TPFE) y todo H3 (Dirección General de Carreteras).
6. **¿Qué mecanismos no están representados?** Conflictos de interés, pliegos a medida, colusión con pocos licitadores, modificaciones y sobrecostes (no medibles), fraccionamiento entre distintos proveedores, y nivel municipal posterior a 2018.
7. **¿Qué cambios del IRC merecería la pena investigar (sin implementarlos)?**
   - **R009:** probar en un análisis aparte, sin cambiar el IRC, una ventana temporal más larga y la opción de no exigir el mismo proveedor; agrupar cada cadena como un solo caso; y descontar las compras recurrentes del órgano.
   - **R004:** usarlo solo combinado con otra señal.
   - **R006:** no contar las tandas de adjudicación de un mismo grupo de licitaciones.
   - **R008:** separar las emergencias.
   - **Indicadores de dispersión de ofertas**, si hay datos por oferta.
   - **R005:** implementarlo, si hay datos de modificaciones.
   - **Presentación:** publicar la cobertura de cada puntuación junto al IRC, porque un 0 sin datos no se distingue de un 0 con datos.

## Recomendación sobre la siguiente fase

Antes de cambiar nada del IRC, prerregistrar y documentar la cohorte municipal de Castilla y León 2023 como réplica independiente de H1. Con los datos ya congelados, probar después las variantes de R009 y R006 como análisis de sensibilidad aparte, sin implementarlas en el IRC.
