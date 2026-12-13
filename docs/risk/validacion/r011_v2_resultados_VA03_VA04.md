# R011 v1 frente a v2 y controles v2: resultados de VA-03 y VA-04

**Ejecución:**
- 2026-12-12, en solo lectura.
- Esquema `lp_risk_run_20261211t165637z` (IRC `irc-0.4.1-experimental`; `code_sha256` y `methodology_sha256` iguales a los registrados).
- Comando: `python -m risk.r011_v2.evaluate --schema lp_risk_run_20261211t165637z --mapping <salida de cohorte_a_lookup.sql>`.

Resultado diagnóstico, **no es una validación**. R011 sigue fuera del IRC compuesto.

## 1. Enlace de los casos conocidos

`cohorte_a_lookup.sql` enlaza cada caso con un único `process_id`.

| Caso | Referencia | process_id | Tramitación | CPV |
|---|---|---|---|---|
| VA-01 | 25CON/2013 | `placsp_licitaciones:a034b36d8026a317` | 1 (ordinaria) | 65300000 |
| VA-02 | S20142 | `placsp_licitaciones:ac3065b9c5a01c3c` | 1 (ordinaria) | 34928530 |
| VA-03 | E/019/20 | `placsp_licitaciones:df002562846d5157` | 3 (emergencia) | 18143000 |
| VA-04 | 2.20/04110.0055 | `placsp_licitaciones:9d23c4563d99b007` | 3 (emergencia) | 35113000 |

En VA-01 y VA-02, v1 da `no_aplica` y v2 también. Los dos siguen excluidos de los controles.

## 2. R011 v1 frente a v2

| | VA-03 | VA-04 |
|---|---|---|
| Estado v1 (tabla `signal`) | `activada` | `activada` |
| **Estado v2** | **`sin_antecedentes_observados`** | **`sin_antecedentes_observados`** |
| Fecha de referencia | 2020-03-21 (adjudicación) | 2020-03-27 (adjudicación) |
| Ventana | 2017-03-21 → 2020-03-20 | 2017-03-27 → 2020-03-26 |
| Proveedores evaluados | 1: `sup:nif:B50760123` | 1: `sup:nif:B50760123` |
| Antecedentes en la ventana (todas las fuentes) | 0 | 1 (VA-03, 2020-03-21) |
| Compradores históricos distintos | 0 | 1 (Puertos del Estado) |
| Mismo `body_key` / mismo comprador normalizado | 0 / 0 | 0 / 0 |
| Misma división CPV | 0 | 0 (antecedente en la 18, caso en la 35) |
| Comprador normalizado | `buyer:nif:Q2867022B`, 3 órganos, DIR3 EA0001278 | `buyer:nif:Q2801660H`, 5 órganos, DIR3 EA0003338 |
| Cobertura del comprador | `parcial`: sin atestación; `placsp_menores` sin ingesta de 2017; `placsp_encargos` sin ingesta 2017–2020 | `parcial`: mismos motivos |
| Cobertura sectorial | `parcial`: sin atestación nacional; 32 huecos fuente-año | `parcial`: mismos huecos |
| Motivo | Sin antecedentes observados, pero la cobertura no permite afirmar ausencia real | Igual |

**Canales del comprador (expedientes con fecha válida por año):**

| Comprador | Canal | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | Primera observación |
|---|---|---|---|---|---|---|---|---|---|
| Puertos del Estado | placsp_licitaciones | 6 | 8 | 9 | 10 | 21 | 26 | 30 | 2012-02-16 |
| Puertos del Estado | placsp_menores | – | – | – | 23 | 4 | 85 | 45 | 2017-02-27 |
| ADIF | placsp_licitaciones | 35 | 115 | 190 | 355 | 329 | 542 | 864 | 2014-07-12 |
| ADIF | placsp_menores | 1 | – | 1 | 73 | 1.465 | 1.217 | 1.112 | 2013-04-14 |

**Huecos sectoriales medidos** (sin historial con fecha de adjudicación, proveedor identificado y CPV):
- Cobertura parcial en la ventana:
  - `placsp_agregacion`: utilizables 54 de 32.284 (2017), 205 de 56.678, 596 de 60.539 y 1.575 de 55.505 (2020).
  - `placsp_menores`: 2.034 de 14.242 (2017) y 73.564 de 303.906 (2020).
- Ninguna adjudicación utilizable en algún año de la ventana:
  - `junta_licitaciones`: 0 en todos los años.
  - Otras 26 fuentes autonómicas o municipales con al menos un año de la ventana sin historial utilizable (prefijos `ar_`, `as_`, `cl_`, `cn_`, `ct_`, `ex_`, `ga_`, `ib_`, `junta_menores`, `mc_`, `md_`, `ml_`, `nc_`, `pv_`, `ri_`). La lista completa está en el JSON de `evaluate.py`.
- Fuente troncal `placsp_licitaciones`: utilizables 34.889 de 38.102 (2017) y 106.931 de 117.167 (2020).

## 3. Controles

### 3.1 Recuentos por nivel (protocolo v2, prerregistrado en el commit 582bbac)

| Nivel | Condición relajada | VA-03 | VA-04 |
|---|---|---|---|
| v1 (selector de `evaluate_known_cases.py`) | — | 0 | 0 |
| 0 (= v1) | — | 0 | 0 |
| 1 | División CPV → primer dígito | 0 | **47** ← nivel elegido |
| 2 | Sin CPV | **25** ← nivel elegido | 53 |
| 3 | Importe de 1/10 a 10 veces | 142 | 237 |

Embudo v1 (diagnóstico corregido):

| Filtro acumulado | VA-03 | VA-04 |
|---|---|---|
| Emergencia, fecha válida y CPV | 27.245 | 27.245 |
| Misma fuente y año | 13.596 | 13.596 |
| Mismo tipo de contrato | 9.288 | 9.288 |
| Mismo procedimiento | 8.971 | 8.971 |
| Misma división CPV | 684 | 156 |
| Órgano distinto | 683 | 156 |
| Importe entre 1/3 y 3 veces | 0 | 0 |

### 3.2 Positivos frente a controles

| | VA-03 | Controles VA-03 (n=20) | VA-04 | Controles VA-04 (n=20) |
|---|---|---|---|---|
| Fuente / año | placsp_licitaciones / 2020 | Igual (20/20) | placsp_licitaciones / 2020 | Igual (20/20) |
| Tipo / procedimiento | Suministros / 3 | Igual (20/20) | Suministros / 3 | Igual (20/20) |
| CPV | 18 (prendas de protección) | 33 (19), 60 (1) | 35 (equipo de seguridad) | 33 (20) |
| Importe | 20.000.000 € | 8,2–35,2 M€ (mediana 13,8 M€), ratio 0,41–1,76 | 12.500.000 € | 6,6–22,5 M€ (mediana 10,1 M€), ratio 0,53–1,80 |
| Dentro de 1/3–3 veces | — | 20/20 | — | 20/20 |
| Proveedores identificados | 1 | 1 (19), 4 (1) | 1 | 1 (20) |
| Compradores distintos | — | 7 órganos (INGESA 6, C. Valenciana 5, DG Cartera Común 3, Mº Sanidad 3, otros 3) | — | 8 órganos (INGESA 5, C. Valenciana 4, Castilla-La Mancha 4, otros 7) |
| Criterios mínimos incumplidos | — | Ninguno | — | Ninguno |

Advertencias de comparabilidad, que no son incumplimientos de los criterios mínimos:
- Todos los controles salvo uno son compras sanitarias COVID (CPV 33) de autoridades sanitarias. Los positivos son mascarillas compradas por organismos de transporte (CPV 18 y 35).
- Hay pocos compradores y se repiten: los controles no son observaciones independientes.
- 14 controles son comunes a VA-03 y VA-04.
- El control VA-03 n.º 10 (`1ab4772242b914cc`) tiene CPV 60 (transporte) con tipo «Suministros».
- El control VA-03 n.º 11 (`11c062eb45461b0a`) tiene 4 adjudicatarios.

### 3.3 Controles seleccionados

#### VA-03: nivel 2 (se elimina la condición CPV)

| # | process_id | CPV | Importe (€) | Ratio | \|ln r\| | Prov. | Comprador | R011 v1 | R011 v2 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `3890c65a9d031936` | 33100000 | 22,500,000 | 1.125 | 0.1178 | 1 | INGESA | no_activada | con_antecedentes |
| 2 | `16023e9a30d84cdc` | 33000000 | 16,319,374 | 0.816 | 0.2034 | 1 | Servicio de Salud Illes Balears | no_activada | con_antecedentes |
| 3 | `f09d3731fb82f223` | 33199000 | 24,650,000 | 1.2325 | 0.209 | 1 | DG Cartera Común SNS (Mº Sanidad) | activada | no_evaluable_cobertura |
| 4 | `60f74a0c07d26921` | 33600000 | 25,875,000 | 1.2937 | 0.2575 | 1 | INGESA | no_activada | con_antecedentes |
| 5 | `2921cedfb343fd90` | 33100000 | 15,029,700 | 0.7515 | 0.2857 | 1 | INGESA | no_activada | con_antecedentes |
| 6 | `b5c1a0fd822c51cf` | 33127000 | 14,168,500 | 0.7084 | 0.3447 | 1 | Ministerio de Sanidad | activada | no_evaluable_cobertura |
| 7 | `c7b25d63d1a8b469` | 33000000 | 13,500,000 | 0.675 | 0.393 | 1 | Gerencia Regional de Salud CyL | no_activada | con_antecedentes |
| 8 | `1ddbc44030001e97` | 33100000 | 29,796,700 | 1.4898 | 0.3987 | 1 | INGESA | no_evaluable | no_evaluable_cobertura |
| 9 | `cbce4fd189d6ca82` | 33100000 | 12,750,000 | 0.6375 | 0.4502 | 1 | Ministerio de Sanidad | activada | no_evaluable_cobertura |
| 10 | `1ab4772242b914cc` | 60000000 | 31,539,646 | 1.577 | 0.4555 | 1 | Subsecretaría Consellería Sanidad (C. Valenciana) | activada | no_evaluable_cobertura |
| 11 | `11c062eb45461b0a` | 33651600 | 32,210,000 | 1.6105 | 0.4765 | 4 | Ministerio de Sanidad | no_activada | con_antecedentes |
| 12 | `1086719594e8abec` | 33000000 | 12,090,184 | 0.6045 | 0.5033 | 1 | Subsecretaría Consellería Sanidad (C. Valenciana) | no_activada | con_antecedentes |
| 13 | `132eea2a5a9b0396` | 33127000 | 35,210,000 | 1.7605 | 0.5656 | 1 | DG Cartera Común SNS (Mº Sanidad) | activada | no_evaluable_cobertura |
| 14 | `94f32f8491bb5404` | 33000000 | 11,019,536 | 0.551 | 0.5961 | 1 | Subsecretaría Consellería Sanidad (C. Valenciana) | activada | no_evaluable_cobertura |
| 15 | `faf25d014042b813` | 33696200 | 10,800,000 | 0.54 | 0.6162 | 1 | SG Servicio de Salud Castilla-La Mancha | no_activada | con_antecedentes |
| 16 | `cfdaf2b8d8abb489` | 33140000 | 10,060,806 | 0.503 | 0.6871 | 1 | Subsecretaría Consellería Sanidad (C. Valenciana) | no_activada | con_antecedentes |
| 17 | `b40af622cbb5932f` | 33199000 | 10,060,000 | 0.503 | 0.6872 | 1 | DG Cartera Común SNS (Mº Sanidad) | activada | no_evaluable_cobertura |
| 18 | `97258990f220d8b1` | 33100000 | 9,000,000 | 0.45 | 0.7985 | 1 | INGESA | no_activada | con_antecedentes |
| 19 | `73c52d73fe5f5ecd` | 33140000 | 8,250,000 | 0.4125 | 0.8855 | 1 | Subsecretaría Consellería Sanidad (C. Valenciana) | no_activada | con_antecedentes |
| 20 | `7891942b4964a700` | 33100000 | 8,200,000 | 0.41 | 0.8916 | 1 | INGESA | no_activada | con_antecedentes |

#### VA-04: nivel 1 (división CPV -> primer dígito CPV)

| # | process_id | CPV | Importe (€) | Ratio | \|ln r\| | Prov. | Comprador | R011 v1 | R011 v2 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `cbce4fd189d6ca82` | 33100000 | 12,750,000 | 1.02 | 0.0198 | 1 | Ministerio de Sanidad | activada | no_evaluable_cobertura |
| 2 | `1086719594e8abec` | 33000000 | 12,090,184 | 0.9672 | 0.0333 | 1 | Subsecretaría Consellería Sanidad (C. Valenciana) | no_activada | con_antecedentes |
| 3 | `c7b25d63d1a8b469` | 33000000 | 13,500,000 | 1.08 | 0.077 | 1 | Gerencia Regional de Salud CyL | no_activada | con_antecedentes |
| 4 | `b5c1a0fd822c51cf` | 33127000 | 14,168,500 | 1.1335 | 0.1253 | 1 | Ministerio de Sanidad | activada | no_evaluable_cobertura |
| 5 | `94f32f8491bb5404` | 33000000 | 11,019,536 | 0.8816 | 0.1261 | 1 | Subsecretaría Consellería Sanidad (C. Valenciana) | activada | no_evaluable_cobertura |
| 6 | `faf25d014042b813` | 33696200 | 10,800,000 | 0.864 | 0.1462 | 1 | SG Servicio de Salud Castilla-La Mancha | no_activada | con_antecedentes |
| 7 | `2921cedfb343fd90` | 33100000 | 15,029,700 | 1.2024 | 0.1843 | 1 | INGESA | no_activada | con_antecedentes |
| 8 | `cfdaf2b8d8abb489` | 33140000 | 10,060,806 | 0.8049 | 0.2171 | 1 | Subsecretaría Consellería Sanidad (C. Valenciana) | no_activada | con_antecedentes |
| 9 | `b40af622cbb5932f` | 33199000 | 10,060,000 | 0.8048 | 0.2172 | 1 | DG Cartera Común SNS (Mº Sanidad) | activada | no_evaluable_cobertura |
| 10 | `16023e9a30d84cdc` | 33000000 | 16,319,374 | 1.3055 | 0.2666 | 1 | Servicio de Salud Illes Balears | no_activada | con_antecedentes |
| 11 | `97258990f220d8b1` | 33100000 | 9,000,000 | 0.72 | 0.3285 | 1 | INGESA | no_activada | con_antecedentes |
| 12 | `73c52d73fe5f5ecd` | 33140000 | 8,250,000 | 0.66 | 0.4155 | 1 | Subsecretaría Consellería Sanidad (C. Valenciana) | no_activada | con_antecedentes |
| 13 | `7891942b4964a700` | 33100000 | 8,200,000 | 0.656 | 0.4216 | 1 | INGESA | no_activada | con_antecedentes |
| 14 | `84f4642754ada2c3` | 33100000 | 7,383,750 | 0.5907 | 0.5264 | 1 | INGESA | no_activada | con_antecedentes |
| 15 | `dd4358a90f204bfd` | 33771000 | 7,290,000 | 0.5832 | 0.5392 | 1 | SG Servicio de Salud Castilla-La Mancha | no_activada | con_antecedentes |
| 16 | `40373c4bda3d1d09` | 33770000 | 7,200,000 | 0.576 | 0.5516 | 1 | SG Servicio de Salud Castilla-La Mancha | no_activada | con_antecedentes |
| 17 | `0146d4b58ba7d0ed` | 33140000 | 6,990,000 | 0.5592 | 0.5812 | 1 | DG Recursos Económicos SCS (Canarias) | no_activada | con_antecedentes |
| 18 | `3890c65a9d031936` | 33100000 | 22,500,000 | 1.8 | 0.5878 | 1 | INGESA | no_activada | con_antecedentes |
| 19 | `e859b144d94b9eab` | 33000000 | 6,750,000 | 0.54 | 0.6162 | 1 | Gerencia Regional de Salud CyL | no_activada | con_antecedentes |
| 20 | `5da341dae92c3a1b` | 33771000 | 6,600,000 | 0.528 | 0.6387 | 1 | SG Servicio de Salud Castilla-La Mancha | no_activada | con_antecedentes |

### 3.4 Estados R011 de los controles

Calculados después de cerrar la selección.

| | v1 activada | v1 no_activada | v1 no_evaluable | v2 con_antecedentes | v2 no_evaluable_cobertura | v2 sin_antecedentes_observados |
|---|---|---|---|---|---|---|
| Controles VA-03 (nivel 2) | 7 | 12 | 1 | 12 | 8 | 0 |
| Controles VA-04 (nivel 1) | 4 | 16 | 0 | 16 | 4 | 0 |

Los 11 controles (7 + 4) con v1 `activada` pasan a `no_evaluable_cobertura` en v2. Su comprador se observa por primera vez dentro de la ventana:
- Ministerio de Sanidad y DG Cartera Común: 2020-03-17/18.
- Consellería de Sanidad valenciana: 2018-06-06.

En los tres casos la clave del órgano es su nombre y no tiene NIF declarado.

## 4. Lectura

- v2 no convierte a VA-03 ni a VA-04 en detecciones validadas. Ambos quedan en «sin antecedentes observados».
- Los controles de los niveles 1–2 **no equivalen** a los del protocolo v1. El nivel 0 no tiene controles para ninguno de los dos casos.
- Con controles del nivel 1–2, ninguno queda en `sin_antecedentes_observados`. Los dos positivos sí, pero con 2 positivos y unos 30 controles únicos, dependientes y de otro sector, esto no permite estimar sensibilidad ni especificidad.
- No se ha ejecutado v2 sobre toda la ejecución. La proporción de activaciones de v1 que pasarían a cada estado de v2 está sin medir.

## Nota (2026-12-12): regla de comprador oficial

Resultados reproducidos con la regla oficial DIR3 estricto (`evaluate.py` actual). VA-03 y VA-04 siguen en `sin_antecedentes_observados`, con la misma cobertura, los mismos motivos y los mismos órganos agrupados (sus órganos comparten NIF y entidad DIR3 de la fuente: EA0001278 y EA0003338). La selección de controles y sus estados v2 no cambian (VA-03: nivel 2, 12 `con_antecedentes` y 8 `no_evaluable_cobertura`; VA-04: nivel 1, 16 y 4).
