# Segunda fase de validación del IRC: cohortes de la CNMC y de los órganos de control

> **Estado:** fase 2 de validación (ampliación documental). Fecha: 2026-12-09.
> Viene de [07-validacion-empirica-retrospectiva.md](07-validacion-empirica-retrospectiva.md). Documento guardado con autorización; contenido del informe entregado en la sesión con una corrección y una nota señaladas entre corchetes.

## Resumen ejecutivo

- **Hemos conseguido 303 procedimientos nuevos documentados por organismos oficiales y localizados en LO PÚBLICO**, repartidos en dos cohortes nuevas:
  - **Cohorte B (prácticas anticompetitivas):** 111 procedimientos de 2 resoluciones de la CNMC.
  - **Cohorte C (irregularidades administrativas):** 192 procedimientos de 5 informes de órganos de control (191 del Tribunal de Cuentas y 1 de la Cámara de Cuentas de Andalucía).
  - Hay 1 procedimiento más localizado solo como contexto (ADIF 2.16/28520.0245), que no se cuenta. *[Corrección: el informe en sesión daba 304, sumando por error este procedimiento de contexto.]*
- **La diversidad es muy baja:**
  - B se concentra en 2 compradores (Dirección General de Carreteras y ADIF) y 2 sectores, entre 2014 y 2018.
  - C es casi íntegramente contratación de emergencia COVID de 2020 en ministerios.
- La Cohorte A (corrupción con condena) no crece en esta fase: sigue con 4 procedimientos.
- **Con este material se puede diseñar una validación por cohortes, pero no una validación independiente y general del IRC.**

**Condiciones del estudio:**
- Todas las consultas forzaron la sesión en solo lectura. No se modificó código, base de datos, política ni documentación, y no se usó Git.
- Los documentos oficiales descargados y las tablas completas de extracción (con textos literales y nombres de empresas) se conservan fuera del proyecto, en un directorio temporal de trabajo. En el proyecto solo se guardan las tablas reducidas de [validacion/](validacion/README.md).
- Todas las puntuaciones salen de la ejecución vigente `20261209T032937Z` (irc-0.3.0). No se recalculó nada.

---

## 1. Resoluciones de la CNMC examinadas (Cohorte B)

| Resolución | Documento | Situación judicial |
|---|---|---|
| **S/0013/19**, conservación de carreteras | Resolución de la Sala de Competencia del 17/08/2021, 363 páginas (cnmc.es/sites/default/files/3660083_0.pdf). Anexo 1 con las 101 licitaciones (págs. 245–248) y Anexos 2–11 con todas las ofertas. **Leída** | Suspensiones cautelares de la Audiencia Nacional en 2022 (solo prensa). **El fondo es desconocido**: el buscador del CGPJ bloqueó las consultas automáticas |
| **S/DC/0598/16**, electrificación ferroviaria | Resolución del 14/03/2019, 375 páginas (cnmc.es/sites/default/files/2380080_1.pdf). Anexos I–III en págs. 327–349, más 29 sentencias de la Audiencia Nacional y 4 resoluciones de ejecución. **Leída** | Firme en general. Ver detalle abajo |

**Detalle judicial de S/DC/0598/16:**
- Sacyr Neopul: multa **anulada** por falta de prueba. Sus licitaciones deben excluirse.
- EYM: anulada su participación en el cártel de líneas convencionales.
- Cobra, Electrén, Inabensa, Cymi y SEMI: la conducta anterior a octubre de 2013 está prescrita (SEMI, antes de julio de 2012), pero el tribunal mantiene los hechos.
- Cobra, Electrén y SEMI: el Supremo inadmitió sus recursos de casación.

**Extracción:**
- **S/0013/19:** 130 filas, todas con clave de expediente (formato 51-XX-NNNN). De ellas:
  - **101 son el núcleo de licitaciones afectadas** (Anexo 1, 2014–2018). Conducta: reparto con ofertas de acompañamiento y una "bolsa" de puntos por grupo.
  - 13 son del grupo 2018.2, donde la CNMC dice que el patrón ya no se observa.
  - 16 son menciones en la narrativa: primer semestre de 2014 y licitaciones anuladas. El listado completo de ese semestre está en una imagen sin texto.
- **S/DC/0598/16:** 280 filas, 63 con expediente y 48 de 2012 en adelante.
  - Conducta: reparto de licitaciones de ADIF, ofertas de cobertura y UTE pactadas.

## 2. Correspondencias de la Cohorte B

**S/0013/19, núcleo de 101 licitaciones:**

| Clase de correspondencia | Número |
|---|---|
| Exacta: clave + órgano + fecha de ofertas ±20 días + importe al céntimo | **97** |
| Muy probable | 3 |
| Posible (la fecha no cuadra) | 1 |
| No localizada | 0 |

- Las 100 localizadas están en PLACSP licitaciones, con órgano Dirección General de Carreteras.
- **97 tienen IRC calculado** y 3 no son calculables.
- Ejemplos: 51-VA-0104 (Anexo 1 nº 1, ofertas el 15/09/2014, 5.320.763,70 € idéntico, 38 ofertas, IRC 0) y 51-V-0305 (nº 41, 14.922.406,58 € idéntico, 32 ofertas, IRC 13,5 por R006).
- Grupo 2018.2: las 13 claves están en PLACSP, pero la fecha no cuadra. Son contexto, no forman parte de la cohorte.
- Narrativa: 8 muy probables y 1 no localizada.

**S/DC/0598/16:**
- **ADIF no aparece en PLACSP antes de 2014**: 175 procesos en 2014 y ninguno antes. Todo lo de 2012–2013 queda fuera de cobertura.
- Localizadas por expediente exacto + ADIF: **11 licitaciones afectadas**.
  - 10 exactas: 2.15/20506.0029 y .0068 (ambas desistidas), 2.15/28540.0009, .0011, .0012 y .0014, 3.15/20810.0058, 3.15/27507.0161 y .0171, y 4.14/20810.0047.
  - 1 muy probable: 2.14/20506.0032, porque la fecha de licitación es distinta (10/06 frente a 18/12/2014).
- Además, 2.16/28520.0245 se localiza pero es contexto: la propia CNMC dice que "no sigue la dinámica acordada".
- Hay claves con el mismo número y distinto año (p. ej. 3.21/27540.0060 frente a 2.12/27540.0060). Son otro expediente: **no las he contado como correspondencias.**

**IRC en la Cohorte B:**

| | Con IRC | IRC > 0 | Indicadores activados | Notas |
|---|---|---|---|---|
| S/0013/19 (núcleo) | 97 | 18 (9,5–28,0) | **solo R006** | 16 a 51 ofertas por licitación (mediana 32): R001 nunca puede activarse. R002 no evaluable en 45 y R010 en 62 |
| S/DC/0598/16 | 11 | 0 | ninguno | R001 "no activada": hubo varias ofertas, entre ellas las de cobertura |

**Dato descriptivo, no es una validación:** de otras 45 licitaciones de conservación de Carreteras del mismo periodo que no están en la resolución, 18 tienen IRC > 0, también todas por R006. **R006 refleja que Carreteras adjudica por tandas, no el cártel.**

## 3. Tribunal de Cuentas, OCEX y OIReScon examinados (Cohorte C)

| Informe | Procedimientos | Con expediente | Localizados | Con IRC | IRC > 0 |
|---|---|---|---|---|---|
| TCu nº 1.489, sector empresarial estatal (BOE-A-2024-16164) | 119 | 119 (30 de Correos con código compartido) | 18 | 18 | 3 |
| TCu nº 1.542, ministerios del área económica (16165) | 152 | 151 | 89 entradas = 87 procesos | 84 | 43 |
| TCu nº 1.473, INGESA y mutuas (16158) | 89 | 88 | 14 | 14 | 8 |
| TCu nº 1.481, área político-administrativa (16162) | 100 | 100 | 72 | 71 | 21 |
| TCu nº 1.488, comunidades sin OCEX (16163) | 442 | **0** | 0 | — | — |
| Cámara de Cuentas de Andalucía, COVID 2020 (BOJA 171/2024) | 201 | 201 | 1 | 1 | 0 |
| OIReScon, informe especial de emergencias 2021 | 0: solo agregados | — | — | — | — |

Notas sobre los recuentos:
- Los cinco informes del Tribunal de Cuentas fueron aprobados por la Comisión Mixta el 30/04/2024. Todos tratan **solo de emergencias de 2020**.
- El recuento de procedimientos del informe 1.488 difiere del de la extracción (442 frente a 422) por variantes en los números de muestra.

**Clases de correspondencia en total:**

| Clase | Número |
|---|---|
| Exacta (expediente + órgano + fecha o importe) | 155 |
| Muy probable | 26 |
| Muy probable por variante de expediente (p. ej. "E/019/20/00" frente a "E/019/20"), exigiendo órgano y además importe o fecha | 13 |
| Posible | 21 |
| Ambigua | 66 (47 de INGESA del tipo "Covid1" frente a "Covid10") |
| No localizada | 348 |
| Sin expediente | 444 |

En total hay **194 entradas localizadas, que son 192 procedimientos distintos.**

**Por qué no se localizan:**
- **TRAGSA** (68 de los 70 no localizados del informe 1.489): el propio Tribunal de Cuentas documenta que **no publicó en PLACSP**.
- **Andalucía**: los contratos de emergencia del Servicio Andaluz de Salud y su agencia sanitaria de 2020 no están en las fuentes cargadas. 179 de los 182 no localizados tienen además una irregularidad de publicidad.
- **La propia irregularidad de "no publicar" hace invisible el procedimiento para el IRC.**

**IRC en la Cohorte C** (188 con puntuación):
- **75 tienen IRC > 0**. La mediana es 0 y la media 14,6.
- Activaciones: R008 sola en 39, R006 + R008 en 16, R001 en 18 y R004 en 1.
- Casi todos son negociados sin publicidad de emergencia: 153 de 194 tienen procedimiento 3 y 170 tienen código de urgencia 3.
- El patrón coincide con el artefacto de la fase anterior: en 2020, R008 se activa por la pandemia, no por el procedimiento concreto.

**Irregularidades documentadas en los localizados** (por categoría):

| Categoría | Procedimientos |
|---|---|
| Control interno | 141 |
| Publicidad | 133 |
| Ejecución | 71 |
| Pagos | 70 |
| Transparencia | 60 |
| Criterios de adjudicación | 59 |
| Concurrencia | 21 |
| Justificación del procedimiento | 13 |
| Modificaciones | 8 |
| **Fraccionamiento** | **0** |

169 de los procedimientos localizados tienen un hallazgo que nombra el contrato; el resto solo tiene hallazgos generales de la entidad.

## 4. Duplicidades y solapamientos (solo identificados, nada alterado)

- **Entre cohortes:**
  - ADIF 2.20/04110.0055 y Puertos del Estado E/019/20 están en la **Cohorte A (Koldo)** y en la **Cohorte C** (informe 1.489).
  - Interior 20V019, que está en investigación en el caso Koldo y nunca ha sido positivo, aparece en C (informe 1.481, muestras nº 1, 2, 25 y 35, todas con hallazgos).
- **Entre fuentes:** el expediente 202000000566 está a la vez en PLACSP licitaciones y en PLACSP menores.
- **Dentro de la CNMC:**
  - Claves reutilizadas en convocatorias anuladas y relanzadas, por ejemplo 51-BA-0105 y 51-CA-0205, que tienen 2 procesos con la misma referencia 30.xx.
  - Errores de la propia resolución: 51-A-0504 aparece también como 51-A-0204, y 51-MA-0205 también como 51-MA-0605.
- **En los informes de control:** la muestra MISAN-20 tiene dos expedientes distintos en dos anexos del informe 1.542.

## 5. Calidad y diversidad de las muestras

| | Cohorte A | Cohorte B | Cohorte C |
|---|---|---|---|
| Documentos oficiales revisados | 2 sentencias | 2 resoluciones + 29 sentencias + 5 documentos auxiliares | 6 informes + 1 de OIReScon |
| Procedimientos extraídos | 13 | 101 + 48 de 2012 en adelante (núcleo) | 1.103 |
| Con expediente | 1 | 101 + 48 | 659 |
| Localizados de forma fiable | 4 | **100 + 11** | **192** |
| Con IRC | 4 | 108 | 188 |
| Casos o resoluciones independientes | 2 | **2** | **5 informes, 1 contexto (COVID 2020)** |
| Compradores | 4 | **2** | unas 25 entidades, sobre todo Sanidad (57), Defensa (34) e Interior (17) |
| Años | 2013–2014 y 2020 | 2014–2018 | **2020** |

Las 101 licitaciones de S/0013/19 cuentan como **un solo caso**: comparten cártel, comprador, sector y periodo. No son 101 observaciones independientes.

## 6. Limitaciones documentales

- **Fondo judicial de S/0013/19 desconocido.**
- **S/DC/0598/16:**
  - El Anexo I se leyó por posición de columnas, con riesgo de desplazamiento de una columna.
  - Una "x" en el anexo marca la presencia de la empresa, no una oferta confirmada.
- **Tribunal de Cuentas:**
  - Los adjudicatarios están seudonimizados.
  - Los hallazgos generales se han repartido entre los contratos de la entidad y van marcados.
  - El informe 1.488 no da expedientes.
- **Cámara de Cuentas de Andalucía:** texto con fuentes corruptas, reconstruido y con 3 objetos ilegibles.
- **No he verificado yo personalmente** las sentencias ni los PDF. Lo hicieron las extracciones. Antes de guardar nada conviene una revisión humana por muestreo.

## 7. Recomendación sobre la siguiente fase

Es viable una **validación por cohortes con hipótesis específicas**. No lo es un estudio de rendimiento general.

- B sirve para comprobar si el IRC capta la **colusión entre licitadores**, y la respuesta descriptiva ya es que no tiene ningún indicador para ello.
- C sirve para comprobar si capta **deficiencias en emergencias**, con el sesgo conocido de R008.

---

## Respuestas finales

1. **¿Cuántos procedimientos adicionales con evidencia oficial?**
   - B: 101 licitaciones (S/0013/19) y 48 de 2012 en adelante (S/DC/0598/16).
   - C: 659 procedimientos con expediente, más 444 sin expediente.
2. **¿Cuántos localizados de forma fiable?**
   - **111 en B** (97 + 10 exactas y 3 + 1 muy probables).
   - **192 en C** (exactas, muy probables o variantes verificadas).
3. **¿Cuántos tienen IRC?** 108 en B y 188 en C.
4. **¿Qué mecanismos representan?**
   - B: reparto de mercado, ofertas de cobertura y UTE pactadas.
   - C: falta de publicidad o de transparencia, control interno, criterios de adjudicación, ejecución y pagos, y justificación de la emergencia.
5. **¿Qué mecanismos siguen sin representar?**
   - Fraccionamiento de contratos menores (0 localizados).
   - Modificaciones (8).
   - Conflictos de interés, cohecho y pliegos a medida, fuera de A.
   - Ámbito local y autonómico (Andalucía no localizada; el informe 1.488 sin expedientes).
   - Años anteriores a 2014 y posteriores a 2020 en estas cohortes.
6. **¿Hay diversidad suficiente para una validación independiente?** **No.** B son 2 casos, C es 1 contexto excepcional y A son 2 casos.
7. **¿Qué falta antes de modificar el IRC?**
   - Confirmar la situación judicial de S/0013/19.
   - Ampliar C con fiscalizaciones ordinarias (no COVID) de 2016 en adelante y con informes autonómicos que identifiquen expedientes, sobre todo de fraccionamiento de menores.
   - Revisar a mano una muestra de las correspondencias.
   - Fijar de antemano, por cohorte, la hipótesis y el grupo de control antes de calcular nada.

**Propuesta de siguiente fase:**
- **(a)** Ampliar C con 3–5 fiscalizaciones ordinarias del Tribunal de Cuentas y de OCEX de los años 2016–2022 que tabulen expedientes de contratos menores y modificados.
- **(b)** Añadir a B otras resoluciones de la CNMC con licitaciones de 2015 en adelante y compradores autonómicos o locales.
- **(c)** Fijar de antemano los controles: mismas condiciones de comprador, año, tipo y tramo de importe.
- **(d)** Solo después, una evaluación descriptiva por cohorte.

*[Nota]* Los recuentos de "localizados de forma fiable" de este documento son previos a la revisión manual por muestreo de las correspondencias, que se documenta en la fase siguiente.

Tablas reducidas de correspondencias: [validacion/](validacion/README.md).
