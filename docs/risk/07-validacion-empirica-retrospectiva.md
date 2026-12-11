# Validación empírica retrospectiva del IRC

> **Estado:** estudio exploratorio, fase 1 de validación. Fecha: 2026-12-09.
> Ejecución IRC analizada: `20261209T032937Z` (irc-0.3.0-experimental). Consultas en solo lectura.
> Documento guardado con autorización del responsable del proyecto; contenido idéntico al informe entregado en la sesión, salvo esta cabecera y la nota de almacenamiento.
> Continúa en [08-validacion-cohortes-cnmc-tcu.md](08-validacion-cohortes-cnmc-tcu.md).

## Conclusión

**Hoy no se puede validar empíricamente el IRC.** Solo he podido localizar **4 procedimientos positivos verificables** en los datos, y en los cuatro el IRC es **0**. Los controles comparables puntúan igual o más alto. Con 4 casos no hay muestra estadística: esto es un **estudio exploratorio**. Lo más útil que sale de él no son métricas, sino una lista de fallos de diseño y de cobertura que explican por qué el IRC no ve estos casos.

**Restricciones cumplidas:**
- Todas las consultas a PostgreSQL forzaron la sesión en solo lectura. Un intento accidental de crear una tabla temporal fue rechazado por el propio modo lectura.
- No he cambiado código, datos, política ni documentación, ni he usado Git.
- Las búsquedas web solo contenían términos públicos, sin datos del proyecto.
- Los PDF descargados durante la investigación se conservaron en un directorio temporal fuera del proyecto; no forman parte del repositorio.

---

## A. Estado real del IRC (verificado en código y base de datos)

Fuentes: `config/risk-methodology.yaml` (irc-0.3.0-experimental), `risk/run.py`, `risk/sql/*.sql` y la tabla de ejecuciones `lp_risk.run`.

**Lo que difiere de lo que suponía tu resumen:**
- **Las pruebas sintéticas sí se han ejecutado.** `lp_risk.run` registra 11 ejecuciones sintéticas, la última del 2026-12-09 a las 04:28. Que `pytest` pasara no lo puedo comprobar sin escribir en la base.
- **La ejecución vigente es `20261209T032937Z`.** Cubre 9.479.853 procesos, de los que 5.848.422 (61,7 %) tienen IRC calculable. Incluye PLACSP nacional, pero solo de forma interna.
- La capa pública (`mv_risk_score`) tiene 3.564.858 filas y **no incluye PLACSP**.
- `docs/risk/04-validacion.md` describe la versión 0.2 (solo Andalucía) y está desfasado.

**Cálculo del índice** (de `90_score.sql`):
1. La puntuación de cada familia es la intensidad máxima entre sus indicadores. Un indicador "no activado" cuenta 0.
2. IRC = 100 × suma de las puntuaciones de familia / número de familias evaluables, con pesos iguales.
3. Hacen falta al menos 2 familias evaluables. Hay 6 familias, pero modificaciones (R005) y precio (R007) nunca son evaluables, así que el máximo real es 4.
4. Un dato ausente no cuenta como 0: el indicador queda "no evaluable".

| Ind. | Familia | Fórmula exacta (código) | Comparación | Evaluables / activadas |
|---|---|---|---|---|
| R001 Licitador único | competencia | Se activa si algún resultado adjudicado tiene 1 oferta. Intensidad = (lotes con 1 oferta / lotes) × (1 − tasa de oferta única del grupo). | fuente × tipo × procedimiento × año | 1.128.581 / 419.715 (37 %) |
| R002 Concentración (HHI) | concentración | HHI por número de adjudicaciones ≥ 0,25 y el adjudicatario es el principal del grupo. Intensidad = (HHI − 0,25) / 0,75. | órgano × tipo × año, ≥ 20 adjudicaciones | 4.892.797 / 23.986 (0,5 %) |
| R003 Repetición | concentración | k = adjudicaciones previas en 365 días del mismo órgano al mismo proveedor en el mismo tipo; se activa si k ≥ max(10, p99). | fuente × tipo × año | 5.814.356 / 58.710 (1,0 %) |
| R004 Umbral del menor | importe/umbral | Importe entre 0,95 y 1 vez el umbral legal vigente en la fecha (solo menores). | individual | 4.561.887 / 305.089 (6,7 %) |
| R006 Pico semanal | temporal | Semana con ≥ 10 adjudicaciones del órgano y ≥ 5 veces su media semanal del año (λ). | el propio órgano en el año | 4.700.626 / 181.037 (3,9 %) |
| R008 Negociado sin publicidad | competencia | Proceso negociado sin publicidad en un órgano cuya proporción de ese procedimiento es ≥ max(p90, 0,25). | órganos de la misma fuente y año | 2.021.936 / 99.920 (4,9 %) |
| R009 Fragmentación | importe/umbral | ≥ 3 menores del mismo órgano, proveedor y tipo en ±45 días, con títulos similares (trigramas ≥ 0,4) y suma ≥ umbral. | — | 2.947.088 / 90.379 (3,1 %) |
| R010 Dependencia del proveedor | concentración | d = adjudicaciones de este órgano / adjudicaciones del proveedor en el año (todas las fuentes); se activa si d ≥ max(0,8, p90) y el proveedor tiene ≥ 10 adjudicaciones. | proveedores con ≥ 10 adjudicaciones | 3.817.947 / 219.490 (5,7 %) |
| R005, R007 | — | Sin implementar: siempre "no evaluable". | — | 0 |

**Hallazgos de diseño (verificados en el código):**
1. **Ceros estructurales que diluyen el índice.**
   - R008 marca "no activada" cualquier proceso que no sea negociado sin publicidad. Así la familia competencia pasa a ser *evaluable con 0* aunque R001 no se pueda calcular. Le pasa a Collado Villalba: no consta el número de ofertas y aun así su familia competencia vale 0.
   - R006 no puede activarse nunca en un órgano pequeño, porque exige ≥ 10 adjudicaciones en una semana. Serranillos tiene λ = 0,06 y queda en "no activada = 0".
   - Resultado: **en ayuntamientos pequeños el IRC tiende a 0 por construcción.**
2. **Ceguera municipal.** R002 exige ≥ 20 adjudicaciones por órgano, tipo y año. En PLACSP licitaciones, 325.112 procesos son no evaluables solo por esa regla.
3. **R010 está casi apagado en algunos años.** En 2014 el p90 de dependencia fue 1,000, así que solo se activa con un 100 % de dependencia.
4. **No se usa el código de urgencia.** La contratación de emergencia (urgency_code 3) se trata como negociado sin publicidad sin distinguirla.
5. **El mismo contrato puntúa distinto según la fuente.** El contrato DGRE/COVID/2020/RES.2145-20 del Servicio Canario de la Salud saca **42,2 en PLACSP y 0,0 en la fuente canaria**, porque cada fuente se compara con sus propios pares. Los resultados no son comparables entre fuentes ni territorios, y los solapes entre fuentes duplican procedimientos.
6. **Independencia entre indicadores.** La correlación (phi) más alta entre activaciones es 0,198 (R003–R009). No hay redundancia fuerte medida, pero R002, R003 y R010 miden en parte lo mismo y ya comparten familia.
7. **Uso de información futura** (relevante para la sección E):

| Ind. | ¿Usa datos posteriores a la adjudicación? |
|---|---|
| R001 | El número de ofertas se conoce al adjudicar. La intensidad usa la tasa del grupo de todo el año. |
| R002 | Sí: el HHI se calcula con el año completo, incluidas adjudicaciones posteriores. |
| R003 | No en la cuenta (solo los 365 días previos). El umbral p99 usa el año completo. |
| R004 | No. |
| R006 | Sí: λ es la media semanal del año completo. |
| R008 | Sí: proporción y p90 del año completo. |
| R009 | Sí: incluye los 45 días posteriores. |
| R010 | Sí: totales del proveedor en el año completo, en todas las fuentes. |

   Además, los datos son la última versión publicada. Existen 10.058.938 punteros a versiones de 5.380.614 entradas PLACSP (`lp_mirror_v4.entry_versions`), pero **solo se ha analizado la última versión de cada una**. Las anteriores se podrían reconstruir desde el RAW, pero no se ha hecho.

**Cobertura temporal por fuente:**
- PLACSP licitaciones: desde 2012, con el grueso desde 2016.
- PLACSP menores: desde 2018.
- Andalucía (Junta): desde 2016.
- Fuentes de Cataluña: desde 2019.
- Ayuntamiento de Madrid: desde 2020.

## B. Catálogo de casos

Los casos se localizaron con dos investigaciones documentales en paralelo. Las sentencias se leyeron completas en el buscador del CGPJ, aunque **no las he releído yo; conviene una verificación humana de las referencias.**

| Caso | Situación judicial | Resolución | Contratos 2012+ |
|---|---|---|---|
| Púnica, pieza 6 (Cofely, eficiencia energética municipal) | **Condena no firme** | SAN 34/2025, 19/12/2025, ECLI:ES:AN:2025:5625 | 8 contratos (2012–2014) |
| Koldo / mascarillas MITMA (Puertos del Estado, ADIF) | **Condena firme**, según la investigación: el Supremo en causa especial no admite recurso ordinario; cabe amparo | STS 418/2026, 22/06/2026, ECLI:ES:TS:2026:2553 | 2 contratos (marzo de 2020) |
| Koldo: Interior, Servicio Canario de la Salud, Servicio de Salud de Baleares | **Investigación sin sentencia** (la sentencia del Supremo los menciona fuera de su objeto) | — | 7 registros, nunca positivos |
| Púnica, pieza 7 (Waiter Music, Valdemoro) | Condena no firme | SAN 15/2026, ECLI:ES:AN:2026:2881 | 2012 y 2014 |
| Mascarillas Ayuntamiento de Madrid (Servicios Funerarios) | Hechos establecidos, pero **absolución** de los delitos ligados a los contratos | STSJ M 2/2026 | 2020 |
| Gürtel – Fitur | **Condena firme** | STS 214/2018, ECLI:ES:TS:2018:1551 | Ninguno (2005–2009) |
| Caso 3 %, Lezo, Acuamed, Taula, mascarillas Almería, contratos del SAS | Investigación o juicio sin sentencia | — | Ninguno identificable a nivel de procedimiento |

Los números de expediente vienen anonimizados en las sentencias ("NUM077"…). La única excepción es Torrejón de Velasco (161/2012), que no está en los datos.

## C. Muestra lógica de validación (no se ha creado ninguna tabla)

**Grupo A — positivos:**

| ID | Caso / estado | Procedimiento en los datos | Evidencias de la correspondencia | Confianza | IRC |
|---|---|---|---|---|---|
| VA-01 | Púnica 6, no firme | PLACSP 25CON/2013, Ayuntamiento de Collado Villalba (servicios energéticos) | Adjudicatario Cofely; plazo de ofertas 21/10/2013, anuncio de adjudicación 13/05/2014 y formalización 02/06/2014, todos idénticos a la sentencia | Muy probable, con varias evidencias independientes | **0,0** (R001 no evaluable: falta el número de ofertas, aunque la sentencia dice que hubo un único licitador) |
| VA-02 | Púnica 6, no firme | PLACSP S20142, Ayuntamiento de Serranillos del Valle | Adjudicatario Cofely; anuncio en PLACSP 17/09/2014, que la propia sentencia cita | Muy probable | **0,0** (2 ofertas, así que R001 no se activa) |
| VA-03 | Koldo, firme | PLACSP E/019/20, Puertos del Estado | Adjudicada el 21/03/2020, 20 M€, mascarillas, "Soluciones de Gestión" | Muy probable | **0,0** |
| VA-04 | Koldo, firme | PLACSP 2.20/04110.0055, ADIF | 27/03/2020, 12,5 M€, 5 M de FFP2. El Tribunal de Cuentas (informe nº 1.489, Anexo II) cita **este mismo expediente** | Exacta (expediente vía Tribunal de Cuentas) | **0,0** |

**Positivos no localizados:**
- 6 contratos de Púnica 6 están fuera de cobertura. Torrejón de Velasco, Moraleja, Parla, Valdemoro y Móstoles no tienen procesos en PLACSP antes de 2017–2019, y Alcalá no tiene ninguno en 2012–2014.
- Valdemoro (Púnica 7) también está fuera de cobertura.
- Fitur está fuera de cobertura temporal.
- Los contratos de Servicios Funerarios de Madrid de marzo y abril de 2020 no se localizan. Además no serían positivos, porque hubo absolución.

**Investigación sin sentencia (estrato aparte, nunca positivos):**
- Interior 20V019: 0,0.
- Servicio Canario de la Salud, 4 contratos en PLACSP: 42,2, 32,2, 32,2 y 42,2. Para el mismo contrato, la fuente canaria da 0,0.
- Servicio de Salud de Baleares (PLACSP): 30,1 y 30,1.

**Grupo B — controles.** La regla se fijó antes de ver sus puntuaciones:
- Misma fuente, tipo, procedimiento y año.
- Importe entre 1/3 y 3 veces el del positivo.
- Distinto órgano y distinto adjudicatario.
- Si el positivo es municipal, controles municipales; si es de emergencia, controles con urgency_code 3.
- Orden pseudoaleatorio por md5 del identificador con una semilla fija, y 20 controles por positivo.
- Si no hay suficientes, se relaja por niveles: año ±1 e importe entre ×1/10 y ×10, y después objeto "energ/alumbrado" con cualquier tipo.

**Grupo C — contraste:** no se ha podido construir a nivel de procedimiento.
- Los informes COVID del Tribunal de Cuentas seudonimizan a los adjudicatarios.
- La CNMC (expediente S/0013/19, conservación de carreteras: 71 licitaciones de Fomento 2014–2018) tiene la lista en una resolución que no se ha abierto.
- Es la vía más prometedora para la segunda fase.

## D. Evaluación empírica

Las métricas se fijaron antes de mirar resultados: proporción de positivos con IRC > 0, IRC de los positivos frente a la mediana de sus controles, y desglose por indicador.

| Positivo | Controles | IRC de los controles | Positivo |
|---|---|---|---|
| VA-01 Collado | 7 (relajado a año ±1 e importe ×10; ningún control con la regla estricta) | 0; 0; 0; 0; 0; 16,5; 16,5 | 0 |
| VA-02 Serranillos | 3 con la regla estricta, 20 con la relajada | todos 0 | 0 |
| VA-03 Puertos del Estado | 20 de 36 | mediana ≈ 32,3; 18 de 20 > 0 | 0 |
| VA-04 ADIF | 20 de 67 | mediana ≈ 32,3; 18 de 20 > 0 | 0 |

- **Sensibilidad (IRC > 0): 0 de 4.** El intervalo de Wilson al 95 % va de 0 a 0,49.
- No tiene sentido calcular precisión, ROC o curvas precisión-recall con 4 positivos.
- **En emergencias de 2020, los positivos puntúan por debajo de los controles.**
- **En contratos municipales grandes de 2013–2015, todo puntúa 0**: positivos y controles por igual. El IRC no discrimina en ese estrato. En PLACSP municipal, solo el 4–7 % de los procesos calculables tiene IRC > 0, y entre el 34 % y el 47 % no tiene datos para R001.

## E. Evaluación temporal (sin información futura)

- **Evaluación retrospectiva (datos actuales):** ningún positivo tiene señal.
- **Evaluación prospectiva simulada (datos disponibles al adjudicar):**
  - No es necesaria para refutar nada, porque ya con datos posteriores la puntuación es 0. Usar información futura solo podría haber *inflado* las puntuaciones, y aquí no lo ha hecho.
  - **No se puede reconstruir el estado histórico de los datos** sin volver a procesar las versiones RAW.
  - **Ningún resultado de este estudio demuestra capacidad predictiva.**

## F. Falsos negativos y falsos positivos

| Positivo | Mecanismo según la sentencia | ¿Lo representa algún indicador? | Causa de que no se detecte |
|---|---|---|---|
| Collado | Pliegos redactados por el adjudicatario, criterios de juicio de valor, único licitador | R001 (único licitador) | **Falta de datos**: PLACSP no informa el número de ofertas de 2014. Más el cero estructural de R008/R006 |
| Serranillos | Pliegos a medida, sobrecoste por cláusula del 2–3 % | Ninguno | **Fenómeno no observable**: hubo 2 ofertas, y los pliegos y el sobrecoste no están en datos estructurados. Falta R007 (precio) |
| Puertos / ADIF | Adjudicación directa de emergencia dirigida por influencia, proveedor sin trayectoria | R008 mide al órgano, no al procedimiento | **La fórmula no representa el fenómeno**: la emergencia está legitimada por norma, y la proporción de negociados del órgano no destaca |

**Falsos positivos.** Los controles de emergencia de 2020 puntúan alrededor de 32 casi exclusivamente por R008. Los servicios de salud usaron masivamente el procedimiento de emergencia en la pandemia. Es una **característica legítima del periodo**, no un patrón de riesgo; el IRC la confunde porque no distingue la urgencia ni el contexto excepcional.

## G. Validez: qué se puede afirmar y qué no

- **¿Detecta el IRC patrones presentes en casos documentados?** No hay evidencia de que lo haga. En los 4 casos disponibles no los detecta.
- **¿Qué indicadores aportan señal?** Ninguno ha quedado validado. R001 *habría* coincidido con el único licitador de Collado si existiera el dato; es una hipótesis plausible, no una validación.
- **¿Qué indicadores no se han podido validar?** Todos los relacionados con contratos menores (R004, R009), con concentración (R002, R003, R010) y con temporalidad (R006): no hay positivos en esos ámbitos.
- **¿Qué mecanismos quedan fuera?** Pliegos a medida, cohecho, sobrecostes y modificaciones, influencia en la adjudicación de emergencia, proveedores sin trayectoria y licitadores de comparsa.
- **Se puede afirmar:** "en una prueba exploratoria con 4 procedimientos judicializados, el IRC v0.3 no señaló ninguno".
- **No se puede afirmar:** que el IRC funcione, ni que no funcione en general.

## H. Recomendaciones (solo propuestas, nada aplicado)

**Mantener:**
- La unidad de análisis por procedimiento.
- "Dato ausente no es 0".
- Los avisos.
- La no publicación.
- R003, que solo usa datos previos.

**Investigar:**
- Pasar todos los indicadores a ventanas que solo miren hacia atrás, para eliminar la información futura.
- Reprocesar las versiones históricas del RAW.

**Replantear:**
1. Que "no aplica" (R008 en procesos no negociados, R006 en órganos pequeños) cuente como evaluable con 0.
2. El mínimo de 20 adjudicaciones de R002.
3. El umbral de R010 cuando el p90 es 1.
4. Tratar la emergencia como un estrato propio.
5. Deduplicar procedimientos entre fuentes antes de puntuar.

**Retirar:** nada con esta evidencia.

**Añadir, solo si hay datos y validación independiente:**
- Proveedor nuevo o sin trayectoria en el sector.
- Objeto ajeno a la actividad del proveedor.
- Precio unitario (R007).
- Modificaciones con importe (R005).

Nada de esto debe calibrarse con estos 4 casos.

**Plan para la segunda fase:**
1. Construir el Grupo C a partir de las resoluciones completas de la CNMC (S/0013/19 y S/DC/0598/16, que nombran licitaciones de Fomento y ADIF) y de los anexos del Tribunal de Cuentas, emparejando por número de expediente.
2. Usar el Módulo X de OIReScon (irregularidades codificadas) como taxonomía de etiquetas.
3. Pedir acceso a Registro de Contratos y SiREC para disponer de modificaciones.
4. Reservar una muestra de prueba antes de tocar ninguna fórmula.
5. Registrar de antemano las métricas y la regla de controles.
6. Objetivo: ≥ 30 positivos de procedimiento antes de calcular métricas con intervalos.

## Estado de cierre

| Área | Estado | Evidencia | Limitación |
|---|---|---|---|
| Auditoría del IRC | Completa | Código SQL, YAML, `lp_risk.run` | Documentación v0.2 desfasada |
| Casos judiciales identificados | 7 casos clasificados | Sentencias en el buscador del CGPJ | Leídas por la investigación, no por mí; expedientes anonimizados |
| Positivos verificables | **4** | Sentencias, fechas, adjudicatario, informe del Tribunal de Cuentas | 2 no firmes |
| Controles comparables | 3 grupos de controles | Regla fijada de antemano con hash | Collado solo 7 controles, con la regla relajada |
| Correspondencias con LO PÚBLICO | 4 de 13 contratos de los casos | Coincidencias multicriterio | 8 fuera de cobertura; 1 no localizado |
| Evaluación temporal | Parcial | Análisis de qué datos usa cada indicador | Estado histórico no reconstruido |
| Evaluación estadística | No viable | Sensibilidad 0 de 4 (IC 0–0,49) | Muestra mínima |
| Falsos positivos | Explicados | R008 en emergencias de 2020 | Descriptivo |
| Falsos negativos | Explicados (4 de 4) | Comparación del mecanismo con la fórmula | — |
| Viabilidad de la validación | **No viable con los datos actuales** | — | Cobertura municipal anterior a 2017 casi nula |

## Las cinco preguntas

1. **¿Podemos validar empíricamente el IRC con los datos actuales?** No. Solo es posible una prueba exploratoria.
2. **¿Cuántos positivos concretos y verificables tenemos?** Cuatro: dos de Púnica (no firmes) y dos de Koldo (firmes).
3. **¿Qué parte del IRC ha quedado validada?** Ninguna. Ha quedado *cuestionada* la mecánica de agregación, que convierte "no aplica" en 0, y su aplicación a las emergencias y a los municipios pequeños.
4. **¿Qué cambios serían prioritarios?**
   - Que "no aplica" deje de contar como 0.
   - Usar solo ventanas que miren hacia atrás.
   - Deduplicar entre fuentes.
   - Tratar la emergencia como un estrato aparte.

   Son prioritarios porque hoy sesgan sistemáticamente las puntuaciones, con independencia de cualquier validación.
5. **¿Cuál es el siguiente paso más útil y seguro?** Abrir y extraer, sin tocar la base, la lista de licitaciones de las resoluciones de la CNMC y los anexos del Tribunal de Cuentas, para construir un Grupo C de decenas de procedimientos emparejables por expediente. 