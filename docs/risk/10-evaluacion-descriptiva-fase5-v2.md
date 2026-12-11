# Fase 5 — Réplica municipal independiente de R009 (Castilla y León, contratos menores 2023) — versión 2

> **Versión 2 (2026-12-10).** Sustituye como versión vigente a `10-evaluacion-descriptiva-fase5.md` (versión 1, conservada sin
> cambios, SHA-256 `9d05a04e4051cdbc3ff93152b69be174f160c4a948d91b11eb5308f5829e03ce`). Los resultados, datos y cálculos no cambian.
> Las correcciones están descritas en la sección final "Nota de cambios de la versión 2".

> **Material interno de investigación.** No forma parte de la capa pública ni de la metodología publicada. No contiene nombres de
> empresas ni de personas, NIF ni otros identificadores personales; los contratos se identifican por su id interno de LO PÚBLICO y,
> cuando procede, por el código de expediente publicado en el informe de fiscalización. Un indicio del Consejo de Cuentas no es un
> fraccionamiento acreditado, y ninguna señal del IRC ni de una variante experimental es prueba de fraccionamiento ni de irregularidad.
> Los controles no son contratos "limpios" ni "inocentes": son contratos que el informe no señala.

- Fecha: 2026-12-09/10. Ejecución del IRC evaluada: `lp_risk_run_20261209t032937z` (sin recalcular ni modificar).
- Modo: solo lectura en PostgreSQL. Sin cambios en el IRC, sus fórmulas, pesos o umbrales, RAW, Parquet, releases, políticas,
  aplicación o API. Sin Git ni servicios cloud. Nada publicado.
- Material de reproducción: `docs/risk/validacion/fase5/` (véanse `README.md`, `REPRODUCCION.md` y `HUELLAS_v2.sha256`).
- Síntesis conjunta de las fases 4 y 5: `docs/risk/11-sintesis-validacion-fases4-5.md`.

## Conclusión principal (fijada antes de la sensibilidad)

**R009 no reproduce en el ámbito municipal el comportamiento observado en la muestra de la CNMC. Las dos activaciones encontradas
dependen de una sola cadena de La Bañeza y de un contrato que el Consejo no incluyó en ella.**

El análisis de sensibilidad (sección 6) comprueba cuánto depende esta conclusión de los parámetros concretos de R009. No redefine la
regla: ninguna variante experimental se presenta como si hubiera sido la regla original.

---

## 1. Fuente y clasificación documental

Informe del Consejo de Cuentas de Castilla y León sobre la contratación menor de 14 ayuntamientos de más de 10.000 habitantes,
ejercicio 2023 (Acuerdo 123/2025, de 26/11/2025; remitido también a la Fiscalía del Tribunal de Cuentas).

| Clase | Contenido | Referencia |
|---|---|---|
| **F** — señalados por posibles indicios de fraccionamiento | 73 contratos en 17 cadenas (filas "Total" del cuadro); suma 526.996,14 € (coincide con el informe). El informe dice "al menos 73" y "pudieran incurrir en fraccionamiento indebido" | Cuadro 27, apartado VI.3, págs. 62–67 del PDF; conclusión 16 |
| **M** — revisados uno a uno (muestra de legalidad) | 314 contratos; 16 de ellos también en F | Anexo 1, págs. 84–119 |
| **P** — población analizada sin señalamiento | 7.626 contratos comunicados; el análisis de fraccionamiento se hizo sobre todos | Cuadro 28 |
| **G** — hallazgos generales sin contrato concreto | Comunicación incompleta (Benavente, La Bañeza); falta de publicación de menores en PLACSP en seis ayuntamientos (Cuadro 8); concentración de adjudicatarios (conclusión 17); recomendaciones 9–10 | Cuadro 8; conclusiones 16–17 |

**Anomalías del propio informe** (comprobadas sobre la imagen renderizada del PDF; no son errores de extracción):

1. En las cadenas BEJ-1, BEJ-2 y BEJ-5, el importe rotulado "IVA incluido" coincide con el importe sin IVA de la base.
2. Cinco importes de BEJ-2 son idénticos a cinco de PON-2. La base confirma los de Béjar.
3. El expediente de Miranda 2023/00002593E figura con 17.998,75 € en el Cuadro 27 y con 12.100,00 € en el Anexo 1.
4. BEJ-3 (1060/2022 y 1060/2023) y BEJ-4 (114/2023 y 1142/2023) son pares con mismo objeto, importe, fecha y proveedor: posibles
   registros duplicados del mismo contrato.
5. El contrato 1023/2023 de La Bañeza (mismo proveedor y fecha que 1025/2023 y 1026/2023) aparece en el Anexo 1 pero no en el Cuadro 27.

## 2. Correspondencia con LO PÚBLICO

| Clase | Contratos | Cadenas |
|---|---|---|
| Exacta (código de expediente + objeto; 25 también con importe) | **39** | 12 |
| Muy probable / posible aceptada | 0 | — |
| No localizada | 34 | 5 |

- Arroyo (6) y Ponferrada (16): sin contratos menores de 2023 en el feed de PLACSP. El propio informe indica que se publicaron como
  documentos del perfil, no como datos abiertos.
- Santa Marta, SMT-3 (12, mantenimiento informático mensual): no aparece en la base.
- Los candidatos automáticos "posible/ambigua" de estas cadenas se revisaron manualmente y se rechazaron (objeto distinto). No se
  forzó ninguna correspondencia. La tabla anonimizada está en `validacion/fase5/fase5_correspondencia_cuadro27.tsv`.

## 3. Prerregistro y selección (antes de ver puntuaciones)

| Hora (UTC) | Paso | SHA-256 |
|---|---|---|
| 2026-12-09 22:54:54 | Prerregistro congelado (`prereg_f5.md`) | `bd1d0d28ee2257b5d92a84de79dff7d6fee9972302f0737fe555f17ee741b4de` |
| 2026-12-09 22:55:33 | Selección de controles congelada (`sel_f5.json`) | `ec8e03f2fbb673bcfecd227a54f227bc6f448ab4da2c2b2e50dd2fe4efbd1b2a` |
| 2026-12-09 22:55:41 | Primera consulta de puntuaciones | — |

- **Positivos:** los 39 exactos. La unidad principal es la cadena, no el contrato; las 39 observaciones no son independientes.
- **M1 (mismo órgano):** menor de PLACSP, mismo tipo, 2023, importe ×1/3–×3, no señalado, k = 5 por orden de hash con semilla
  fija. 74 únicos; 38 positivos con nivel L0, 1 con L1.
  - **M1-muestra:** los 10 controles M1 que están en el Anexo 1 (el Consejo los revisó uno a uno y no los señaló).
- **M2 (otros ayuntamientos):** entidad local no auditada de Castilla y León, mismo tipo, 2023, banda de importe y quintil de tamaño.
  39 únicos, todos L0.
- **Base:** los 1.610 menores de 2023 de los 7 órganos con positivos localizados, sin F.
- No se usaron puntuaciones para elegir positivos ni controles.

## 4. Resultados del IRC sin modificar

### 4.1 Observado

| Grupo | n | IRC calculable | IRC > 0 | R009 act./evaluables (no evaluables) | R004 act./evaluables | No evaluables (media) |
|---|---|---|---|---|---|---|
| F | 39 | 30 | 10/30 (33 %) | 2/19 (20) | 10/39 | 6,7 |
| M1 | 74 | 69 | 5/69 (7 %) | 1/60 (14) | 4/73 | 5,6 |
| M1-muestra | 10 | 10 | 2/10 | 1/10 (0) | 1/10 | 5,3 |
| M2 | 39 | 34 | 4/34 (12 %) | 0/30 (9) | 1/38 | 5,9 |
| Base | 1.610 | 1.321 | 102/1.321 (8 %) | 2/1.134 (476) | 41/1.598 | 6,1 |
| Anexo 1 exactos no F | 175 | 172 | 35/172 (20 %) | 2/140 (35) | 33/168 | 5,6 |

- Mediana del IRC = 0 en todos los grupos.
- Comparación pareada (positivo frente a la mediana de sus controles): mayor 10, igual 20, menor 0, tanto frente a M1 como frente a M2.
- Los 10 positivos con IRC > 0 son exactamente los 10 con R004 activado (BEJ-1 ×2, BEJ-5 ×2, BAN-1 ×3, LAG-1 ×2, MIR-1 ×1).
- **R009 por cadena:** evaluable en 8 cadenas (ARA-1, BAN-1, BEJ-3, BEJ-4, BEJ-5, LAG-1, MIR-1, SMT-2) y activado en 1 (BAN-1).
  No evaluable por falta de adjudicatario en 4 (BEJ-1, BEJ-2, MIR-2, SMT-1; 20 contratos).
- **R009 por ayuntamiento (F):** Aranda 0/2, Béjar 0/6 evaluables, La Bañeza 2/3, Laguna 0/2, Miranda 0/2, Santa Marta 0/4.
- **La Bañeza:** 1025/2023 y 1026/2023 se activan porque R009 los agrupa con 1023/2023 (mismo proveedor y día). Este contrato está en
  el Anexo 1 con otro objeto, no forma parte de la cadena del Consejo, es el único control M1 con R009 activado y es control M1 de
  los tres positivos de BAN-1. El primer contrato de la cadena (212/2023) queda a 85 días, fuera de ±45. La otra activación de la
  base es una obra de La Bañeza no señalada.
- **Datos ausentes:** R001, R005, R007 y R008 no evaluables en el 100 % de todos los grupos. R009 no evaluable en 20/39 de F y
  476/1.610 de la base; R010 en 28/39 y 922/1.610. Santa Marta: 285 de sus 955 menores de la base sin IRC calculable.
- Las tres predicciones estructurales del prerregistro se cumplieron: ninguna cadena puede activar R009 solo con sus miembros; las
  cuatro cadenas sin adjudicatario son no evaluables; exactamente 10 contratos caen en la franja de R004.

### 4.2 Interpretación

- R009 se activa en F algo más que en los controles, pero con una sola cadena, un solo ayuntamiento y una activación que se apoya en
  un contrato que el Consejo no incluyó en la cadena. No hay base para afirmar que R009 detecte las cadenas del Consejo.
- La diferencia de IRC entre F y los controles procede íntegramente de R004. Es en parte mecánica: el Consejo señala pares cuya suma
  supera el umbral, lo que selecciona contratos próximos al umbral. En la muestra del Anexo 1, elegida por importe alto, R004 llega al 20 %.

## 5. Respuestas a las preguntas de la fase 5

1. **Localizados de forma fiable:** 39 de 73 (todos exactos), en 12 de 17 cadenas.
2. **Con IRC calculado:** 30 de 39. R009 es evaluable en 19.
3. **¿R009 se activa más que en controles?** 2/19 frente a 1/60 (M1), 0/30 (M2) y 2/1.134 (base); diferencia apoyada en una sola
   cadena y en un contrato no señalado.
4. **¿Varios ayuntamientos o uno?** Uno (La Bañeza).
5. **¿R004 aporta información adicional?** Descriptivamente sí (10/39 frente a 4/73, 1/38 y 41/1.598), pero con el sesgo de selección
   descrito en 4.2.
6. **Cadenas independientes:** 17 en el informe, 12 localizadas, 10 si BEJ-3 y BEJ-4 son registros duplicados; R009 evaluable en 8.
7. **Limitaciones:** véase la sección 7.
8. **¿Se reproduce el resultado de la CNMC?** No. En la CNMC, R009 se activó en 9/16 positivos y 0/14 controles, siempre en cadenas
   de 3 o más contratos del mismo proveedor. Aquí el Consejo documenta sobre todo pares, cadenas con varios proveedores o sin
   proveedor identificado, y objetos poco parecidos entre sí.

## 6. Análisis de sensibilidad de R009 (exploratorio, autorizado tras presentar la sección 4)

### 6.1 Método

- **Plan fijado antes de calcular:** `plan_sens_f5.md`, SHA-256 `0d1983d928082465e747903fdbc18634cb28cbd4e6ff9eacf38b72e6240d5ef6`
  (2026-12-09 23:56:20 UTC). No modifica el prerregistro ni la selección.
- **Datos:** extracción de solo lectura de la tabla `aw` de la ejecución evaluada (`q_sens.sql`, 23:55:42 UTC): los 7 órganos con
  positivos y los 22 órganos de procedencia de M2 (73.959 filas de adjudicación; 73.707 procesos).
- **Cálculo fuera del IRC:** `sens_r009.py`. No escribe en la base ni altera ninguna señal.
- **Paso 0, reproducción de la regla original:** coincide en **73.707 de 73.707** procesos con el estado R009 almacenado.
  - **Hallazgo técnico:** la primera reproducción dio 5 discrepancias. La causa es que `lp_public.similarity` en esta base trata las
    letras acentuadas y la ñ como separadores de palabra (comportamiento de locale C): por ejemplo, "jardín" se trata como las palabras "jard" y "n". Se comprobó en 111 pares contra PostgreSQL (diferencia 0 tras ajustar la
    réplica). Es una propiedad de la regla original, no de esta fase; afecta a cualquier título con tildes.
  - La primera ejecución con las 5 discrepancias no se interpretó; las variantes solo se leyeron tras la reproducción exacta.
- **Rejilla factorial completa, 96 variantes:**
  - n mínimo del grupo: 3 (original) | 2;
  - ventana: ±45 días (original) | ±90 | ±365 | mismo año natural;
  - proveedor: el mismo (original) | sin exigirlo;
  - similitud de objeto: 0,3 | 0,4 (original) | 0,5;
  - descuento de compras recurrentes: no (original) | sí (contrato con candidatos similares en ≥ 6 meses naturales distintos en ±365 días).
- Todas las variantes, incluidas las que no producen activaciones, están en `sens_variantes.tsv`, con el detalle por cadena
  (`sens_cadenas.tsv`), por órgano (`sens_organos.tsv`) y por positivo (`sens_F_detalle.tsv`).

> **Advertencia de procedencia.** Las variantes se fijaron antes de calcularlas, pero no son ajenas a los datos: la variante "pares"
> (n ≥ 2) y la retirada del requisito de proveedor se propusieron después de ver, en la sección 4, que el Consejo documenta sobre todo
> pares y cadenas sin proveedor. Sus resultados son exploratorios y no pueden tratarse como una validación.

### 6.2 Observado — un factor cada vez respecto de la regla original

"F" y M1/M2/base son contratos activados/evaluables. "Cadenas" son cadenas F con al menos un activado / cadenas con al menos un
evaluable; entre paréntesis, cuántas se activan apoyándose en otro miembro de la misma cadena del Consejo. "Órganos base" son los
órganos (de 7) con alguna activación en contratos no señalados.

| Variante | F | M1 | M1-muestra | M2 | Base | Cadenas | Ayuntamientos F | Órganos base |
|---|---|---|---|---|---|---|---|---|
| **Original** (n≥3, ±45 d, mismo proveedor, 0,4, sin descuento) | 2/19 | 1/60 | 1/10 | 0/30 | 2/1.134 | 1/8 (1) | 1 | 1 |
| n ≥ 2 | **10/19** | 2/60 | 1/10 | 0/30 | 8/1.134 | 5/8 (5) | 3 | 2 |
| ±90 días | 3/19 | 1/60 | 1/10 | 0/30 | 2/1.134 | 1/8 (1) | 1 | 1 |
| ±365 días | 5/19 | 2/60 | 1/10 | 2/30 | 10/1.134 | 2/8 (2) | 2 | 5 |
| Año natural | 3/19 | 1/60 | 1/10 | 1/30 | 2/1.134 | 1/8 (1) | 1 | 1 |
| Sin exigir proveedor | 6/39 | 7/73 | 5/10 | 7/39 | **77/1.599** | 3/12 (3) | 3 | 6 |
| Similitud ≥ 0,3 | 2/19 | 1/60 | 1/10 | 0/30 | 4/1.134 | 1/8 (1) | 1 | 1 |
| Similitud ≥ 0,5 | 2/19 | 1/60 | 1/10 | 0/30 | 1/1.134 | 1/8 (1) | 1 | 1 |
| Descuento de recurrentes | 2/19 | 1/60 | 1/10 | 0/30 | 2/1.134 | 1/8 (1) | 1 | 1 |

Combinaciones relevantes (todas las demás en `sens_variantes.tsv`):

| Variante | F | M1 | M1-muestra | M2 | Base | Cadenas | F activados sin proveedor |
|---|---|---|---|---|---|---|---|
| n≥2, ±365 d, mismo proveedor, 0,4 | 11/19 | 4/60 | 2/10 | 2/30 | 26/1.134 | 5/8 (5) | 0 |
| n≥2, año natural, sin proveedor, 0,3 | 22/39 | 22/73 | 8/10 | 19/39 | 483/1.599 | 8/12 (7) | 11 |
| la misma con descuento de recurrentes | 8/39 | 12/73 | 3/10 | 4/39 | 118/1.599 | 4/12 (3) | 4 |
| n≥3, ±365 d, sin proveedor, 0,3 | 25/39 | 26/73 | 8/10 | 21/39 | 592/1.599 | 9/12 (8) | 14 |

**Detalle por cadena (variante n ≥ 2, resto original):** se activan ARA-1 (2/2), BAN-1 (2/3), BEJ-3 (2/2), BEJ-4 (2/2) y BEJ-5
(2/2), siempre apoyándose en el otro miembro de la cadena. No se activan:

| Cadena | Motivo observado |
|---|---|
| LAG-1 | Objetos con similitud 0,11 |
| MIR-1 | Objetos con similitud 0,18 y 55 días de separación |
| SMT-2 | Similitud ≤ 0,21; mezcla de servicios y suministros |
| BEJ-1, BEJ-2, MIR-2, SMT-1 | Sin adjudicatario, no evaluables |

Por órganos, en la base solo aparecen activaciones en La Bañeza (4/20) y Aranda (4/50).

**Similitud de objeto dentro de las cadenas del Consejo (pares con datos):** ARA-1 0,44; BAN-1 0,60–0,69; BEJ-1 0,29; BEJ-3 0,87;
BEJ-4 0,65; BEJ-5 0,81; LAG-1 0,11; MIR-1 0,18; MIR-2 0,51; SMT-2 0,13–0,21.

### 6.3 Variantes con falsos positivos potenciales

Se llama así a las activaciones en contratos que el Consejo no señaló (base, M1, M2), sabiendo que el informe dice "al menos 73" y
que, por tanto, parte de ellas podrían ser omisiones del informe y no errores de la regla.

- **Sin exigir proveedor:** es la que más carga genera. La base pasa de 2/1.134 a 77/1.599 con la regla original, y llega a 616/1.599
  con n≥2, ±365 días, sin proveedor y similitud 0,3. M2 se activa tanto como F o más con la regla original sin proveedor
  (7/39 frente a 6/39) y queda cerca de F con n≥2, año natural, sin proveedor y similitud 0,3 (19/39 frente a 22/39). Hay activaciones en 6 de
  los 7 órganos de la base. **Potencial de falsos positivos alto; no separa F de los controles.**
- **±365 días y año natural sin proveedor:** carga de base del 10–39 % sin descuento de recurrentes. **Alto.**
- **±365 días con mismo proveedor:** base 10/1.134 (5 órganos) y M2 2/30. **Moderado.**
- **n ≥ 2 con mismo proveedor y ±45 días:** base 8/1.134 (0,7 %, en 2 órganos), M1 2/60, M2 0/30. **Bajo en carga absoluta**, pero
  véanse las cautelas de 6.4.
- **Similitud 0,3:** duplica la base (2 → 4) sin ganar ningún positivo. **Bajo, sin beneficio.**
- **Descuento de recurrentes:** no cambia la regla original. En las variantes sin proveedor reduce mucho la base, pero también
  elimina positivos (de 11 a 2 en n≥3, ±45 d, 0,3). Descuenta precisamente el tipo de compra periódica que el Consejo considera
  fraccionamiento (por ejemplo, SMT-3, mantenimiento mensual), así que entra en conflicto con su criterio.

### 6.4 Dependencia del adjudicatario

- 20 de los 39 positivos (4 cadenas) no tienen adjudicatario en la base. **Ninguna variante con mismo proveedor puede evaluarlos.**
- Solo las variantes sin proveedor activan alguno de ellos (hasta 16, con n≥2, ±365 días y similitud 0,3), y lo hacen con una
  carga de base de entre el 2 % y el 39 %. Cualquier mejora en esas cadenas depende de relajar un requisito que dispara las activaciones en contratos no señalados.
- En la base, 476 de 1.610 menores no son evaluables por R009 por falta de adjudicatario (285 de ellos en Santa Marta).

### 6.5 Interpretación

- **La conclusión principal es robusta a la ventana temporal, a la similitud de objeto y al descuento de recurrentes.** Con n ≥ 3 y
  mismo proveedor, F nunca supera 5/19, siempre en 1–2 cadenas (BAN-1 y, con ±365 días o con año natural y similitud 0,3, BEJ-5) y 1–2 ayuntamientos.
- **El parámetro que más cambia el resultado es el tamaño mínimo del grupo.** Con n ≥ 2, F pasa a 10/19 frente a 2/60 (M1), 0/30
  (M2) y 8/1.134 (base), en 5 cadenas y 3 ayuntamientos. Este resultado no debe leerse como una validación:
  - reproduce casi literalmente el criterio con el que el Consejo construyó las cadenas (pares del mismo proveedor cuya suma supera
    el umbral), así que en parte es circular;
  - 2 de esas 5 cadenas (BEJ-3, BEJ-4) son probables registros duplicados del mismo contrato, y su "par" puede ser el propio
    duplicado; sin ellas quedan 3 cadenas (ARA-1, BAN-1, BEJ-5), 6 contratos y 3 ayuntamientos;
  - la variante se propuso tras ver que el Consejo documenta sobre todo pares (advertencia de 6.1);
  - una regla de pares eleva la carga en la base sobre todo en órganos pequeños (La Bañeza 4/20).
- **El límite principal no es paramétrico.** El Consejo agrupa por unidad funcional del gasto, aunque los objetos sean distintos
  (LAG-1, MIR-1, SMT-2, BEJ-1: similitud 0,11–0,29), haya varios proveedores (MIR-2, PON-2) o no conste el adjudicatario. Ninguna
  combinación de ventana, umbral de similitud o tamaño de grupo con mismo proveedor alcanza esas cadenas. Las que sí las alcanzan
  (sin proveedor) dejan de distinguir F de los controles.
- **No se propone modificar R009.** Cualquier cambio exigiría una validación nueva, prerregistrada, en datos que no hayan motivado
  la variante.

## 7. Limitaciones

- Arroyo y Ponferrada (22 señalados) no publican sus menores como datos abiertos; 34 de 73 sin localizar.
- 51 % de los señalados localizados sin adjudicatario en la base.
- Solo una cadena con señal en la regla original; 12 cadenas localizadas (10 si se colapsan duplicados): ningún resultado es
  estadísticamente concluyente.
- Errores de edición en el propio informe (importes duplicados entre ayuntamientos, IVA mal rotulado, importes discrepantes, posibles
  registros duplicados).
- "Al menos 73": los controles pueden contener fraccionamientos no detectados por el Consejo.
- El criterio del Consejo (unidad funcional, sin exigir proveedor ni fechas) es más amplio que el de R009.
- La similitud de objeto de la regla original trata las letras acentuadas como separadores (6.1); afecta por igual a todos los grupos.
- La sensibilidad se calculó en los 29 órganos implicados (7 con positivos y 22 de procedencia de M2), no en todo el universo.
- Ninguna limitación técnica impidió reproducir un resultado: la regla original se reprodujo en el 100 % de los procesos extraídos.

## Nota de cambios de la versión 2

Ninguna corrección altera datos, cálculos, tablas de resultados ni conclusiones. Todas las cifras se han comprobado contra
`validacion/fase5/sens_variantes.tsv`.

1. **Sección 6.2, tabla de combinaciones.** La versión 1 llamaba "la más amplia" a la combinación n≥2, año natural, sin proveedor y
   similitud 0,3. No es la que más activa: la de ±365 días activa más contratos en la base. Se sustituye la etiqueta por la descripción
   literal de la combinación.
2. **Sección 6.3, primer punto.** La versión 1 atribuía 616/1.599 a "la combinación más amplia" (en realidad n≥2, ±365 días, sin
   proveedor, similitud 0,3). Además decía que M2 se activa "tanto como F o más" citando 19/39 frente a 22/39, par en el que M2 queda
   por debajo de F. Se reescribe la frase con cada cifra asociada a su combinación exacta.
3. **Referencias.** Se apuntan `REPRODUCCION.md`, `HUELLAS_v2.sha256` y la síntesis conjunta. El material de la fase 5 registra en su
   `README.md` una incidencia de protección de datos (un fichero derivado del Anexo 1 conservaba descripciones de objeto que
   identificaban adjudicatarios) y su corrección. El fichero se ha retirado. Este informe nunca contuvo esos datos.

