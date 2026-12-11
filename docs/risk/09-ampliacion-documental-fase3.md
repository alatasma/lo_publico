# Validación del IRC — fase 3: ampliación documental de las cohortes B y C

- **Estado:** informe de ampliación documental. Sin calibración ni evaluación estadística.
- **Fecha:** 2026-12-09.
- **Ejecución IRC consultada (sin recalcular):** `lp_risk_run_20261209t032937z` (irc-0.3.0-experimental).
- **Documentos relacionados:** [07-validacion-empirica-retrospectiva.md](07-validacion-empirica-retrospectiva.md), [08-validacion-cohortes-cnmc-tcu.md](08-validacion-cohortes-cnmc-tcu.md), [validacion/](validacion/README.md).

## Resumen

Se documentan **306 procedimientos nuevos localizados de forma fiable**: 13 en la cohorte B (CNMC) y 293 en la cohorte C (fiscalizaciones ordinarias, no COVID). La diversidad mejora claramente en C, que ya incluye nivel regional, provincial y estatal, años 2015–2021 y, por primera vez, fraccionamiento de contratos menores con expediente. La cohorte B apenas crece en procedimientos localizados. La cohorte A sigue con 4 casos.

No se hace calibración ni evaluación estadística, y no se aplican todavía los controles.

## Documentación auxiliar

En [validacion/](validacion/README.md):
- tablas de correspondencias de B y C de las fases 2 y 3;
- dos revisiones manuales por muestreo;
- las reglas de controles fijadas de antemano, en `diseno-controles-prerregistro.md`.

Criterios de conservación:
- **sin nombres de empresas**, porque algunas sanciones de la CNMC están anuladas o pendientes en los tribunales;
- **sin textos literales** de resoluciones ni informes;
- **sin datos personales** (búsqueda de patrones de NIF, NIE, correos y tratamientos personales: 0 resultados).

Las tablas completas y los PDF oficiales quedan fuera del proyecto, en el directorio temporal de trabajo.

Todas las consultas se hicieron en modo de solo lectura. Dos consultas superaron el límite de 15 minutos y PostgreSQL las canceló; se rehicieron con agregados y no se usó ningún resultado parcial.

## 1. Reglas de controles

Fijadas y selladas con su huella SHA-256 (`a8acfd56a4d5377b36a65dd83fbd41a911d31bacf9d1cb9ac183c71b0334b446`, 2026-12-09T20:31:25Z) **antes** de consultar ninguna puntuación nueva. Texto completo en `validacion/diseno-controles-prerregistro.md`.

- Cada resolución o informe es **un único caso**. Los resultados se dan por caso y por cohorte, sin mezclarlas.
- **Cohorte B:** dos grupos de control.
  - B1: licitaciones del mismo comprador no listadas en la resolución ("no listado", no "limpio").
  - B2: otros compradores del mismo sector, cuyo adjudicatario no esté sancionado.
  - Las licitaciones cuya sanción fue anulada se apartan.
- **Cohorte C:** emergencias COVID y fiscalizaciones ordinarias son estratos separados.
  - C1: contratos de la misma entidad que el informe no revisó.
  - C2: otras entidades no fiscalizadas del mismo nivel administrativo y tamaño.
  - Los hallazgos generales de una entidad se analizan aparte de los que nombran el contrato.
- **Relajación:** por niveles definidos de antemano (año ±1, importe entre 1/10 y 10 veces, procedimiento), siempre anotada.
- **Métricas:** solo descriptivas. Sin AUC, sin umbrales y sin pesos.

## 2. Ampliación de la cohorte B (CNMC)

Infracciones de competencia, **no corrupción penal**.

| Resolución | Sector, compradores y periodo | Situación judicial | Procedimientos | Localizados de forma fiable | Con IRC | IRC > 0 |
|---|---|---|---|---|---|---|
| S/DC/0627/18 Consultoras (11/05/2021) | Ofertas de cobertura en negociados sin publicidad y contratos menores. Ayuntamientos y forales vascos, Gobierno Vasco, Cantabria, Canarias, INE… 2008–2018 | 27 sentencias de la Audiencia Nacional (2026): 21 desestiman, 3 estiman en parte, 3 estiman; 9 firmes (página de vigilancia de la CNMC) | 173 (97 con expediente; 71 de 2015 en adelante) | 5 | 3 | 1 (R008) |
| S/0016/21 Alimentos (10/07/2024) | Defensa, Trabajo Penitenciario (TPFE), Salud e IASS de Aragón; 2015–2022 | Sin recursos visibles; estado dudoso | 21 | 7 | 7 | 6 |
| S/0001/23 Agencias de viajes (10/12/2025) | Banco de España y Universidad Complutense; 2021–2022 | Sin recursos visibles (muy reciente) | 2 | 1 (desierta) + 1 de contexto | 1 | 0 |

- **Consultoras:** 76 licitaciones no tienen código de expediente en el anexo, que además solo da el año; 82 no se localizan, casi todas anteriores a 2015 o de compradores vascos y cántabros que no publicaban en las plataformas cargadas.
- **Alimentos:** 4 de los 7 localizados son contratos menores de TPFE de 2022 y activan R004 y/o R009. La conducta es reparto entre licitadores, no fraccionamiento del órgano: no confirma el mecanismo.

## 3. Ampliación de la cohorte C (fiscalizaciones ordinarias, sin COVID)

| Informe | Ámbito | Procedimientos | Localizados de forma fiable | Con IRC | IRC > 0 |
|---|---|---|---|---|---|
| TCu nº 1.331 (BOE-A-2022-1247) | Ministerios del área político-administrativa, 2016 | 107 | 63 | 61 | 15 |
| TCu nº 1.333 (BOE-A-2022-1248) | CNMC como entidad fiscalizada, 2015–2017, con contratos menores | 91 | 74 | 74 | 24 |
| TCu nº 1.337 (BOE-A-2022-1249) | Fraternidad-Muprespa, 2017 | 52 | 44 | 44 | 6 |
| Consejo de Cuentas de Castilla y León, Administración autonómica 2021 | Regional, con modificaciones y prórrogas | 66 | 60 | 60 | 9 |
| Consejo de Cuentas de Castilla y León, Diputaciones 2021 | Local (9 diputaciones) | 58 | 52 | 52 | 12 |
| Cámara de Cuentas de Andalucía, Junta 2016–2017 | Regional, más 1.242 contratos menores | 1.381 | **0: fuera de cobertura** | — | — |

**Corrección de cobertura:** las fuentes de la Junta de Andalucía **solo tienen volumen desde 2018** (277 procesos en 2017 frente a 4.101 en 2018). El informe andaluz queda fuera de cobertura, aunque su lista de contratos menores es la mejor fuente de fraccionamiento encontrada.

**Mecanismos de los procedimientos localizados** (hallazgos que nombran el contrato):
- fraccionamiento y cadenas de contratos menores: 16 casos, todos de la CNMC como entidad fiscalizada; 11 activan R004 y/o R009;
- modificaciones: 11;
- falta de concurrencia, criterios de adjudicación, ejecución y justificación del procedimiento, ya fuera del contexto COVID.

**Activaciones en los 291 con IRC:** R001 34, R008 14, R009 9, R006 8, R004 5, R003 1.
- R004 y R009 no son evaluables en 274 de 291 (la mayoría no son contratos menores).
- R005 (modificaciones) es siempre no evaluable: las modificaciones documentadas son invisibles para el IRC.

Descriptivo: sin controles, no permite afirmar que ningún indicador detecte nada.

## 4. Revisión manual de correspondencias

Muestra aleatoria con semilla fija; se comparan expediente, órgano, fecha, importe, objeto y evidencia. Ficheros `revision_manual_muestra.tsv` y `revision_manual_muestra_fase3.tsv`.

| Muestra | Confirmadas | Se mantienen en muy probable | Rebajadas | Rechazadas | Contexto |
|---|---|---|---|---|---|
| Fase 2 (50) | 37 | 6 | 4 a muy probable + 1 a posible | 0 | 1 |
| Fase 3 (54) | 38 | 12 | 1 a muy probable | 2 | 1 |

Errores encontrados:
- **2 falsos positivos rechazados:** coincidían en importe y órgano (o solo en importe) con objeto distinto. No se cuenta como fiable nada sin coincidencia de objeto o fecha.
- **El importe del informe suele ser el presupuesto con IVA** (21 % o 10 %), no la adjudicación.
- **Datos defectuosos en la base:** importes adjudicados de 0,00 o 0,42 € en Fraternidad; emergencias registradas como procedimiento abierto o sin código de urgencia; ADIF 2.15/20506.0068 figura como adjudicado aunque la CNMC lo da por desistido.
- **Numeraciones distintas para el mismo contrato** (Defensa, Palencia, Gerencia Regional de Salud): clase `muy_probable_sin_expediente`, confirmada cuando el título contenía el número interno citado.
- **Posibles errores de extracción:** columnas desplazadas en el Anexo III de S/DC/0598/16 y en algunos importes de S/0013/19; las categorías de los informes autonómicos se asignaron por palabras clave.

## 5. Estado de la evidencia

| | A (corrupción con sentencia) | B (competencia) | C (irregularidad administrativa) |
|---|---|---|---|
| Casos con algún procedimiento localizado | 2 | 5 resoluciones | 5 informes COVID + 5 ordinarios |
| Procedimientos fiables | 4 | 111 + 13 = 124 (101 de un único caso) | 191 COVID + 293 ordinarios = 484 |
| Niveles administrativos | Municipal y estatal | Estatal y, testimonialmente, autonómico | Estatal, regional (Castilla y León) y provincial |
| Años | 2013–14 y 2020 | 2014–2018 y 2021–2022 | 2015–2021 |

No hay solapamientos entre cohortes en los procedimientos nuevos. Siguen los tres conocidos: ADIF y Puertos del Estado (A y C) y Ministerio del Interior 20V019 (investigación judicial y C).

## 6. Limitaciones

- **Concentración:** B dominada por S/0013/19; en C, el fraccionamiento sale de una sola entidad y la mitad del informe nº 1.331 es Defensa.
- **Huecos:** nivel municipal; autonómico fuera de Castilla y León; Cataluña y Madrid sin informes con expediente; conflictos de interés y pliegos a medida sin casos.
- **Fuentes:** extracciones de PDF delegadas y verificadas por muestreo.
- **Situación judicial:** S/0013/19 sin estado de fondo conocido; S/0016/21 y S/0001/23 sin recursos visibles, lo que no garantiza firmeza.

## 7. Siguiente paso propuesto

1. Aplicar las reglas de controles prerregistradas, de forma descriptiva y por caso, a: fraccionamiento (TCu nº 1.333; menores de Alimentos como contraste), concurrencia en fiscalizaciones ordinarias (nº 1.331, nº 1.337 y Castilla y León) y colusión con muchas ofertas (S/0013/19).
2. Buscar una fiscalización municipal de 2018 en adelante con expedientes.
