# Auditoría técnica inicial y plan de IRC 0.4.0

> Estado: auditoría estática del código y de la documentación; no se han modificado reglas, pesos, datos ni resultados del IRC.
> Base revisada: rama `main`, commit `aae3487c3879fd4b0714bb68429b5525d829233f`.
> Objetivo: preparar una ampliación metodológica y un backtesting reproducible sin ajustar el sistema para memorizar los casos conocidos.

## 1. Conclusión ejecutiva

El problema principal de IRC 0.3.0 no es simplemente que tenga pocas reglas. Hay cuatro limitaciones distintas:

1. **Cobertura de mecanismos:** el catálogo implementado se concentra en licitador único, concentración/repetición, cercanía a umbrales, picos temporales, negociado sin publicidad, fragmentación por proveedor y dependencia del proveedor. No mide directamente varios mecanismos que aparecen en los casos documentados: diseño de pliegos, coordinación entre licitadores, ofertas de cobertura, adjudicación dirigida, relaciones/ conflictos de interés, sobrecostes y modificaciones.
2. **Datos no observables o no disponibles:** faltan ofertas y sus importes en muchos procedimientos históricos, pliegos estructurados, cantidades/unidades, trazabilidad de modificaciones, subcontratación y relaciones societarias históricas. Una regla no puede detectar evidencia que no está en los datos.
3. **Diseño temporal:** varias reglas usan el año completo o ventanas que incluyen fechas posteriores al procedimiento evaluado. Esto impide interpretar el resultado como una señal disponible en el momento de adjudicar.
4. **Composición del índice:** la familia competencia puede recibir cero por R008 aunque el procedimiento no sea negociado sin publicidad y R001 no sea evaluable. Además, el promedio de familias evaluables hace que un cero estructural o una mezcla de coberturas diferentes altere la comparación entre expedientes.

Por tanto, no se recomienda aumentar pesos ni modificar umbrales para conseguir puntuaciones altas en los casos históricos. Primero hay que corregir la semántica de evaluación, separar el backtesting temporal y añadir reglas donde existan datos suficientes.

## 2. Alcance y fuentes revisadas

Revisión estática de:

- `config/risk-methodology.yaml`
- `config/risk-rule-maturity.yaml`
- `risk/run.py`
- `risk/sql/90_score.sql`
- `risk/sql/R001.sql`, `R002.sql`, `R003.sql`, `R004.sql`, `R006.sql`, `R008.sql`, `R009.sql`, `R010.sql`
- `risk/sql/R_not_implemented.sql`
- `risk/tests/test_indicators.py`
- `docs/risk/07-validacion-empirica-retrospectiva.md`
- `docs/risk/08-validacion-cohortes-cnmc-tcu.md`
- `docs/risk/11-sintesis-validacion-fases4-5.md`
- `docs/risk/validacion/README.md`

No se ha conectado a PostgreSQL, no se han ejecutado tests ni backtests, no se han descargado documentos judiciales nuevos y no se han cambiado archivos de producción. Las conclusiones sobre comportamiento observado proceden de los informes de validación versionados; las conclusiones de implementación proceden de lectura estática del SQL y YAML.

## 3. Auditoría del catálogo actual

| Regla | Qué calcula el código | Limitación principal observada | Acción propuesta |
|---|---|---|---|
| R001 Licitador único | Algún lote adjudicado tiene exactamente una oferta; intensidad relativa al grupo fuente × tipo × procedimiento × año | No detecta ofertas de cobertura ni coordinación cuando hay varias ofertas. Depende de que el número de ofertas esté completo. | Mantener; añadir control de completitud y futura regla de patrones entre ofertas. |
| R002 Concentración | HHI por número de adjudicaciones, órgano × tipo × año; mínimo 20 | La concentración legítima de mercados pequeños/especializados puede activar; mínimo 20 deja fuera órganos pequeños. | Mantener como contexto; explorar comparación jerárquica y umbrales robustos, sin bajar el mínimo sin controles. |
| R003 Repetición | Adjudicaciones previas del mismo órgano/proveedor/tipo en 365 días | El conteo es retrospectivo, pero el p99 usa el año completo. Compra recurrente legítima. | Convertir umbral de referencia a ventana estrictamente histórica. |
| R004 Proximidad al umbral | Contrato menor en banda 95–100 % del umbral legal | Es proximidad, no prueba de fraccionamiento. El estudio fase 5 muestra selección mecánica en positivos del informe. | Mantener como señal descriptiva de importe; no tratarla como evidencia autónoma de corrupción. |
| R005 Modificaciones | No implementada | No hay importes fiables de modificaciones en las fuentes actuales. | Implementar solo cuando haya historial de importe inicial, modificaciones y ejecución. |
| R006 Concentración temporal | Pico semanal respecto a la media anual del órgano | La media usa el año completo; cierres presupuestarios y publicación por lotes producen picos. | Sustituir por baseline móvil calculado solo con pasado; excluir/estratificar fechas de publicación por lotes. |
| R008 Negociado sin publicidad | Proporción anual del órgano frente a p90 de órganos comparables | Confunde emergencia legítima con riesgo; el procedimiento no negociado queda como no activado aunque no mida el mecanismo. | Separar emergencia/urgencia y revisar cuándo una regla es realmente aplicable. |
| R009 Fragmentación | ≥3 contratos menores del mismo órgano, proveedor y tipo en ±45 días, títulos similares, suma ≥ umbral | Mira hacia delante; exige proveedor identificado y similitud textual; no captura unidad funcional con varios proveedores u objetos distintos. Sensibilidad fase 5 advierte que relajar requisitos dispara activaciones en controles. | No cambiar parámetros sin nueva validación prerregistrada. Crear reglas distintas para patrones distintos, no ampliar R009 a ciegas. |
| R010 Dependencia | Cuota del órgano en adjudicaciones del proveedor durante el año, todas las fuentes | Usa datos posteriores; depende de identificación NIF y cobertura de fuentes; p90 puede llegar a 1. | Baseline temporal y métricas de cobertura; interpretar como contexto, no señal de conducta por sí sola. |

### 3.1 Huecos de cobertura prioritarios

Los informes de casos describen mecanismos que no están representados directamente por las reglas actuales:

- **Diseño de pliegos y barreras de entrada:** requisitos técnicos, solvencia, criterios de valoración o especificaciones adaptadas a un operador.
- **Colusión y ofertas de cobertura:** patrones de precios/ofertas, rotación, retirada, UTE, subcontratación cruzada y redes de licitadores.
- **Adjudicación dirigida / proveedor sin trayectoria:** adjudicatario recién creado o sin experiencia comparable, especialmente en contexto de emergencia.
- **Conflicto de interés y relaciones:** vínculos societarios o personales relevantes, cambios de administradores y relaciones con actores del procedimiento. Requiere fuentes legales, históricas y revisión de falsos emparejamientos.
- **Precio y ejecución:** precios unitarios comparables, cantidades, modificaciones, prórrogas, sobrecostes, pagos y subcontratación.
- **Publicidad y trazabilidad:** procedimientos o contratos no publicados, publicación tardía/incompleta y ausencia de documentación. La ausencia en una fuente no prueba ausencia de contratación; necesita medir cobertura de fuente.

No se deben implementar como reglas automáticas hasta tener variables y fuentes suficientes. En particular, el texto del objeto o el nombre del proveedor no bastan para afirmar pliegos a medida, sobreprecio o conflicto de interés.

## 4. Diagnóstico de los casos históricos ya documentados

### Cohorte A: cuatro procedimientos positivos verificables en la fase 1

| Caso | Mecanismo descrito en la documentación | Por qué el IRC 0.3 no lo detectó | Requisito para una futura regla |
|---|---|---|---|
| Púnica 6, Collado Villalba (25CON/2013) | Pliegos redactados por el adjudicatario, criterios de juicio de valor y un único licitador según la sentencia | R001 no evaluable por falta del número de ofertas en PLACSP; no hay regla de pliegos | Acceso al expediente/pliegos y acta de ofertas; regla de concurrencia solo si el dato está completo. |
| Púnica 6, Serranillos del Valle (S20142) | Pliegos a medida y sobrecoste por cláusula del 2–3 %, según la sentencia | Dos ofertas: R001 no activa. No hay regla de pliegos ni de precio/ejecución | Pliegos, oferta económica, mediciones, cláusula y liquidación/ejecución. |
| Koldo, Puertos del Estado (E/019/20) | Adjudicación directa de emergencia dirigida por influencia, según la documentación judicial citada | R008 mide proporción del órgano, no dirección del contrato; no hay regla de emergencia ni de proveedor nuevo/relación | Cronología de decisión, expediente de emergencia, proveedor, ofertas, justificación y evidencia documental. |
| Koldo, ADIF (2.20/04110.0055) | Adjudicación directa de emergencia dirigida por influencia, según la documentación judicial citada | Mismo hueco: R008 es contextual y no representa la conducta atribuida | Igual que Puertos; reconstrucción de datos disponibles en la fecha de adjudicación. |

Advertencia: dos positivos de Púnica están documentados como condenas no firmes en el informe de validación; los dos de Koldo se clasifican allí como firmes. Las etiquetas procesales deben mantenerse separadas y citarse por su fuente. No mezclar investigaciones abiertas ni absoluciones con positivos.

### Cohortes B y C

- Cohorte B incluye resoluciones de competencia y no equivale automáticamente a corrupción penal. La fase 2 documenta 97 licitaciones localizadas de S/0013/19, con IRC >0 en 18, todas por R006; la propia validación concluye que R006 refleja adjudicaciones por tandas y no el cártel. En S/DC/0598/16, 0 de 11 licitaciones tuvieron IRC positivo.
- Cohorte C contiene irregularidades administrativas y procedimientos de emergencia, no una etiqueta homogénea de corrupción. El sesgo de R008 por contexto COVID ya está documentado.
- Fase 5 de contratación menor municipal no valida R009: las dos activaciones se concentran en una cadena de La Bañeza y dependen de otro contrato que el Consejo no incluyó en esa cadena. Relajar R009 a pares eleva positivos, pero también activa controles y presenta circularidad con el criterio de selección del informe.

## 5. Cambios de arquitectura necesarios antes de añadir reglas

### 5.1 Separar estado de aplicabilidad

El motor debe distinguir al menos:

- `activada`: regla aplicable y condición observada.
- `no_activada`: regla aplicable, datos suficientes y condición no observada.
- `no_aplica`: el mecanismo no corresponde al procedimiento (por ejemplo, regla de negociado en un procedimiento abierto).
- `no_aplica`: el mecanismo no corresponde al procedimiento; no entra en el denominador de familias ni cuenta como cero.
- `no_evaluable`: el mecanismo podría aplicar, pero faltan datos o cobertura.

No convertir `no_aplica` en cero ni permitir que una regla no pertinente haga evaluable una familia. La puntuación debe mostrar también cobertura por regla y familia, y la aplicabilidad por separado.

### 5.2 Eliminar fuga temporal

Crear dos modos explícitos:

1. **As-of / prospectivo simulado:** solo datos disponibles hasta la fecha de adjudicación (o fecha de decisión definida).
2. **Retrospectivo de auditoría:** puede usar información posterior, pero nunca presentarse como capacidad de detección ex ante.

Para el modo as-of:
- R002 debe usar solo adjudicaciones anteriores al procedimiento y una ventana histórica definida.
- R003 debe estimar percentiles con cohortes anteriores, no con el año completo.
- R006 debe comparar contra semanas previas o una estacionalidad estimada con años anteriores.
- R008 debe usar distribución de procedimientos de periodos previos.
- R009 debe contar solo contratos anteriores al contrato evaluado; no usar ±45 días simétricos.
- R010 debe calcular dependencia con adjudicaciones conocidas hasta esa fecha.
- Guardar fecha de corte, versión de datos y huella de cada dataset.

### 5.3 Hacer comparables las puntuaciones

- Deduplicar procedimientos entre fuentes antes de agregarlos o, como mínimo, definir una clave canónica y evitar doble conteo en benchmarks.
- Publicar scores por familia junto al score total.
- No comparar directamente puntuaciones construidas con familias evaluables distintas sin normalizar y declarar cobertura.
- Evaluar resultados por estratos: emergencia/no emergencia, menores/no menores, municipal/estatal, tipo de contrato, fuente y periodo.
- Mantener la unidad de análisis en procedimiento; las observaciones de una misma trama/resolución no son independientes.

## 6. Catálogo de reglas candidatas para 0.4.x

No asignar todavía números definitivos, pesos ni umbrales. Primero aprobar definiciones y comprobar disponibilidad de datos.

| Familia | Regla candidata | Variables mínimas | Prioridad |
|---|---|---|---|
| Competencia | Patrones de ofertas de cobertura / precios anómalamente próximos | Ofertas por licitador, importes, lotes, fechas, adjudicatario | Alta para cohortes CNMC |
| Competencia | Rotación de ganadores y reparto de lotes | Licitadores por procedimiento, adjudicatarios, histórico de participaciones | Alta si existe histórico |
| Competencia | UTE y subcontratación recurrente entre competidores | Miembros UTE, adjudicatario, subcontratistas, fechas | Media |
| Diseño | Requisitos/pliegos altamente restrictivos o coincidencias con especificaciones del adjudicatario | Pliegos completos, historial/versiones, criterios y ofertas | Alta para Púnica; necesita documentos |
| Emergencia | Justificación, cronología y duración de emergencia | Fecha de necesidad, declaración, adjudicación, publicación, justificación | Alta para cohorte Koldo/COVID, con controles de contexto |
| Proveedor | Proveedor sin trayectoria previa en sector/objeto o recién creado | Fecha de constitución, adjudicaciones anteriores, CPV/actividad | Media; no inferir por nombre |
| Precio | Precio unitario atípico frente a bienes/servicios comparables | Unidades, cantidades, especificaciones, precios y periodo | Alta si se obtiene granularidad |
| Ejecución | Modificaciones, prórrogas y sobrecostes acumulados | Precio inicial/final, modificaciones, pagos, ejecución | Alta si hay Registro de Contratos/SiREC |
| Relaciones | Vínculos societarios/beneficiario efectivo entre licitadores | Identificadores empresariales históricos y relaciones verificadas | Media; riesgo de falsos emparejamientos |
| Publicidad | Ausencia, retraso o fragmentación de publicación | Inventario de fuentes, fechas de publicación, expediente canónico | Media; requiere medir cobertura |

Una regla solo pasa a implementada si tiene: hipótesis, fórmula predefinida, ventana temporal, universo aplicable, requisitos de datos, motivo de no evaluabilidad, explicación reproducible, test sintético positivo/negativo/límite y prueba de regresión.

## 7. Diseño del motor de backtesting

Crear un módulo separado del motor de producción, sin escribir resultados sobre las tablas publicables:

- `risk/backtest/`: ingesta de etiquetas, normalización, particiones, ejecución y métricas.
- `data/risk/benchmark/`: manifiestos de casos y controles, con identificadores de procedimiento, clase de evidencia, estado procesal, fuente y referencia documental. Evitar datos personales.
- `reports/risk/backtest/`: informes reproducibles por versión.

Cada observación debe incluir:
- `case_id` (caso/trama/resolución, unidad de agrupación);
- `process_id` (procedimiento);
- `label_class` (firme, no firme, sanción administrativa, indicio de órgano de control, control no señalado, desconocido);
- `mechanism` (colusión, pliegos, emergencia, fraccionamiento, ejecución, etc.);
- `match_confidence` (exacta, muy probable, posible, no localizada);
- `evidence_reference` (documento, página/apartado y fecha);
- `known_at` (fecha en la que el hecho/etiqueta se hizo público);
- `decision_at` (fecha de adjudicación o corte);
- `data_coverage` y motivo de datos faltantes.

### Particiones y prevención de contaminación

- Agrupar siempre por caso/resolución/trama y, cuando proceda, por comprador y periodo.
- Desarrollo: permite formular hipótesis y depurar reglas.
- Validación: permite seleccionar umbrales y calibración.
- Prueba ciega: se bloquea hasta congelar metodología, código, fuentes y métricas.
- Nunca repartir licitaciones de una misma trama entre entrenamiento y test.
- Los controles se emparejan por periodo, tipo, comprador/mercado y cuantía, con selección prerregistrada y revisión de posibles positivos no detectados.

### Métricas mínimas

- Sensibilidad/recall por caso y por procedimiento.
- Precisión/PPV con cautela por sesgo de selección de positivos.
- Precision@k y recall@top-decile para priorización.
- Tasa de alertas en controles y carga de revisión.
- PR-AUC solo cuando haya tamaño y prevalencia razonables; intervalos agrupados por caso.
- Cobertura/evaluabilidad por regla, familia, cohorte y estrato.
- Resultados con y sin correspondencias posibles/ambiguas.
- Ablación: cuánto aporta cada regla nueva y qué falsos positivos introduce.
- Calibración probabilística solo si se dispone de etiquetas y muestreo que permitan estimar prevalencia; mientras tanto, IRC no es probabilidad.

### Umbral de aceptación propuesto

No fijar como requisito que cada caso histórico dé 90–100. Antes de medir, definir objetivos por mecanismo y por cohorte. Una versión no se considera mejor si solo sube los positivos: debe mejorar la recuperación de casos sin elevar desproporcionadamente alertas en controles, y mantener resultados en prueba ciega. Un score 90–100 significa intensidad/prioridad extrema de señales observables, nunca probabilidad de culpabilidad.

## 8. Plan de ejecución recomendado

1. **0.4-A — saneamiento metodológico:** estados de aplicabilidad, score/cobertura, deduplicación, fechas as-of y estratos de emergencia.
2. **0.4-B — banco de pruebas:** formalizar las cohortes existentes, verificar manualmente correspondencias y documentar referencias; mantener separadas las etiquetas penales, competencia y control administrativo.
3. **0.4-C — nuevas reglas con datos existentes:** empezar por competencia/colusión usando anexos de ofertas CNMC; no empezar por reglas de pliegos o sobrecostes si no tenemos esos documentos/datos.
4. **0.4-D — incorporación de fuentes:** pliegos, modificaciones, ejecución, relaciones empresariales y contratación histórica donde exista base jurídica y calidad suficiente.
5. **0.4-E — calibración y prueba ciega:** congelar un conjunto de casos por trama/periodo, ejecutar informe y comparar con 0.3.0.

## 9. Criterios de salida de la auditoría

Esta auditoría queda como diagnóstico estático inicial. Para cerrar la auditoría ejecutable faltan:
- ejecutar la suite de pruebas en un entorno reproducible;
- inspeccionar los datos de entrada y comprobar las columnas realmente disponibles;
- reproducir el benchmark a partir de los manifiestos y referencias documentales;
- reconstruir los snapshots históricos para el modo as-of;
- verificar que las consultas de backtesting no introducen información posterior ni duplican procedimientos.

Hasta entonces, no se declara que una regla nueva mejore el IRC ni que 0.4.0 esté validado.


## 10. Primer cambio aplicado para IRC 0.4.0 (pendiente de validación real)

En la rama `irc-04-applicability` se implementa una corrección de semántica, no un aumento artificial de puntuaciones:

- Nuevo estado `no_aplica`: una regla fuera de su universo no se interpreta como una evaluación negativa.
- R001, R004 y R009 declaran explícitamente los supuestos fuera de ámbito como `no_aplica`.
- R008 solo evalúa procedimientos negociados sin publicidad no menores; los procedimientos abiertos y otros procedimientos conocidos pasan a `no_aplica`, no a `no_activada`.
- Una familia solo es evaluable si al menos una regla está en `activada` o `no_activada`. Una familia formada solo por reglas `no_aplica`/`no_evaluable` no aporta cero.
- `coverage` mide la proporción de reglas evaluables entre las aplicables; `applicability` informa de qué proporción del catálogo resulta aplicable. Se conserva `data_quality` como dimensión distinta.
- La API separa `not_applicable` de `not_evaluable`; el desglose no suma las reglas no aplicables.

La ejecución congelada `irc-0.3.0` permanece intacta. La versión `irc-0.4.0-experimental` no tiene todavía ejecución real ni se publica. Se añade una suite PostgreSQL sintética a CI para probar el SQL real, además de las pruebas unitarias del benchmark.

**Límite importante:** esta corrección evita ceros estructurales y mejora la interpretación de cobertura; no demuestra que los cuatro positivos históricos pasen a detectarse. Para eso hacen falta las variables del expediente (ofertas, pliegos, urgencia/emergencia, trayectoria del proveedor, modificaciones y ejecución) y una ejecución sobre la release histórica.


## 11. Candidato R011: proveedor nuevo en contratación de emergencia (0.4.1)

La extracción del IRC conserva ahora `urgency_code` y `cpv_main`. La especificación técnica de PLACSP 2.4.1 identifica `UrgencyCode = 3` como tramitación de emergencia (pág. 69): [especificación oficial de PLACSP](https://contrataciondelestado.es/wps/wcm/connect/a7a7426d-dead-48b1-8be5-fb653c0176b6/DGPE_PLACSP_EspecificacionTecnicaMecanismoAgregacion_2.4.1.pdf?CACHEID=a7a7426d-dead-48b1-8be5-fb653c0176b6%5D&CONVERT_TO=url&MOD=AJPERES#page=70). La emergencia no es por sí misma una señal de irregularidad. Los códigos de tramitación no reconocidos se mantienen no evaluables, no se fuerzan a ordinarios.

R011 se ejecuta como diagnóstico separado:
- Solo expedientes con `urgency_code = 3`.
- Solo fechas de adjudicación o formalización y ventana histórica completa de tres años (desde 2015, dado el inicio del universo de datos usado).
- Al menos un proveedor con CIF válido sin adjudicaciones observadas al mismo órgano ni a la misma división CPV en los tres años previos.
- El historial se calcula con registros anteriores a la fecha del contrato; nunca usa adjudicaciones futuras.
- Si existen adjudicaciones previas sin CPV, la trayectoria sectorial queda no evaluable en vez de asumir que no existía.
- Informa la tasa de proveedores nuevos entre expedientes comparables de emergencia (fuente × año × división CPV).

**R011 no forma parte del IRC compuesto de 0.4.1.** Se guarda y muestra como candidato experimental, pero no modifica el score, las ponderaciones, ni el umbral. La razón es evitar que la novedad de proveedor en 2020 se convierta en una señal automática contra proveedores que entraron legítimamente durante la pandemia.

La hipótesis procede de la dimensión descrita en los dos expedientes Koldo de la cohorte A (Puertos del Estado y ADIF): adjudicaciones de emergencia a un proveedor sin trayectoria observada. Todavía no hemos ejecutado R011 contra esos expedientes ni contra los controles de COVID; por tanto, no afirmamos que los detecte. Para promoverlo al compuesto se exigirá: correspondencia exacta del proveedor y del procedimiento, cobertura histórica suficiente, comparación contra controles de emergencia del mismo año/CPV y revisión de falsos positivos.
