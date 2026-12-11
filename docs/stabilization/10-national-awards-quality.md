# 10 — Calidad, cobertura y fiabilidad de las adjudicaciones nacionales

**Fecha:** 2026-12-09 · **Base:** `lp_r2026_12_v4` (release candidata), consultas de solo lectura · **Ningún importe se suma.** Las cifras son **recuentos**.

Definición usada: **adjudicación identificable** = fila de `tender_result` con `result_kind` igual a `adjudicado` o `formalizado` (CODICE `TenderResultCode` 8/9 y equivalentes). Es un resultado **por lote** cuando el expediente tiene lotes. Los resultados desiertos, desistidos o renunciados **no** son adjudicaciones.

## 1. Cifras principales

| Medida | Valor | Nota |
|---|---|---|
| Expedientes | 5.380.614 | |
| Resultados de licitación | 6.009.036 | |
| **Adjudicaciones identificables** | **5.766.817** | 4.643.949 adjudicadas + 1.122.868 formalizadas |
| …de ellas, encargos a medios propios | 15.326 | No son adjudicaciones por licitación: mostrarlos aparte |
| …de ellas, en expedientes retirados del feed | en 181.270 expedientes | `is_deleted = true`: la fuente las retiró |
| …de ellas, duplicadas de forma idéntica en origen | 15.097 | `is_exact_duplicate` (licitaciones 12.416, agregación 2.649, menores 32) |
| **Adjudicaciones netas** (sin encargos ni duplicados exactos) | **5.736.394** | Sin descontar las de expedientes retirados |
| Expedientes con al menos una adjudicación | 5.092.219 (94,6 %) | 4.910.949 sin contar los retirados del feed |
| Expedientes **sin** adjudicación identificable | 288.395 (5,4 %) | Detalle en §3 |
| Expedientes con más de una adjudicación | 181.925 | Lotes o varios resultados (máximo 6.901 en uno) |

### Por conjunto de datos

| Fuente | Expedientes | Con adjudicación | Sin adjudicación | Adjudicaciones | Adjudicado | Formalizado | Desierto | Desist. | Renuncia |
|---|---|---|---|---|---|---|---|---|---|
| `placsp_menores` | 3.639.084 | 3.627.983 | 11.101 | 3.656.251 | 3.611.910 | 44.341 | 9.405 | 2.184 | 479 |
| `placsp_licitaciones` | 1.232.870 | 1.037.073 | 195.797 | 1.449.504 | 882.036 | 567.468 | 140.348 | 23.493 | 3.926 |
| `placsp_agregacion` | 490.985 | 411.837 | 79.148 | 645.736 | 150.003 | 495.733 | 47.777 | 12.682 | 1.910 |
| `placsp_encargos` | 15.326 | 15.326 | 0 | 15.326 | — | 15.326 | — | — | — |
| `placsp_cpm` | 2.349 | 0 | 2.349 | 0 | — | — | — | — | — |

## 2. Cobertura temporal (fecha de adjudicación; si falta, de formalización)

| Fuente | Inicio útil | Volumen anual en régimen | Sin ninguna fecha | Fechas imposibles |
|---|---|---|---|---|
| licitaciones | 2012 (9.190) → 2026 | 119 k (2019) → 194 k (2025) | 7.784 | 1.180 anteriores a 2000 + 1 futura |
| menores | 2018 (235 k; 2017 parcial: 14 k) → 2026 | 306 k (2019) → 533 k (2025) | 4 | 19.054 anteriores a 2000 (la mayoría años de dos o tres cifras: 18–26, 201–226, errores del año en origen) + 3 futuras |
| agregación | **sin fecha de adjudicación en ningún resultado**; con fecha de formalización desde ~2018, masivamente desde 2023 | 21 k (2023) → 68 k (2025), solo con fecha de formalización | **413.721 (64 % de sus adjudicaciones)** | 41 anteriores a 2000 + 7 futuras |
| encargos | 2021 → 2026 | 2,4–3,3 k | 0 | 12 anteriores a 2000 |

Total de adjudicaciones sin ninguna fecha: **421.509**; con fecha anterior al 01/01/2000: **20.287**; posteriores a hoy + 366 días: **11** (regla de `docs/stabilization/04-date-quality.md`).
Diciembre de 2026 está incompleto: datos hasta el día 7.

**Qué representa cada fecha:**
- `award_date` es la fecha de adjudicación del `TenderResult`.
- `contract_issue_date`, la de formalización.
- `process_event` guarda además las fechas de **publicación** de cada anuncio (`notice:*`).
- La fecha de referencia del expediente en la capa pública es «primera adjudicación; si no, formalización; si no, primer anuncio».
- En la agregación hay que **indicar siempre** que la fecha no es de adjudicación.

## 3. Expedientes sin adjudicación identificable (288.395)

Estado del expediente:
- Resuelta sin resultado adjudicado: 134.545 (licitaciones 93.506, agregación 29.941, menores 11.098). Probablemente desiertos o desistidos sin resultado cargado, o resultados que no se publicaron.
- Pendiente de adjudicación: 70.883.
- En plazo: 63.308.
- Anuncio previo: 8.222.
- Anulada: 8.453.
- Consultas preliminares: 2.349 (por naturaleza).
- Otros (adjudicada sin resultado cargado 596, creada 32, cerrada 6, borrador 1): 635.

*[interpretación]* Son expedientes **vivos o sin desenlace publicado**, no errores. El buscador debe mostrarlos como «sin adjudicación publicada».

## 4. Distribución territorial (comunidad según `lp_mirror_v4.processes.region_code`)

| CA | Exped. con adjudicación | Adjudicaciones | de ellas, menores |
|---|---|---|---|
| Madrid | 792.059 | 951.316 | 399.248 |
| Andalucía | 657.259 | 786.222 | 470.009 |
| C. Valenciana | 686.764 | 727.049 | 582.303 |
| Castilla-La Mancha | 554.502 | 579.466 | 514.649 |
| Castilla y León | 425.642 | 460.412 | 364.815 |
| Murcia | 417.191 | 427.688 | 389.708 |
| Canarias | 373.441 | 400.930 | 304.751 |
| Cataluña | 245.974 | 351.320 | 22.608 |
| Galicia | 164.518 | 181.861 | 98.802 |
| País Vasco | 146.212 | 172.239 | 75.889 |
| Aragón | 132.438 | 151.926 | 93.058 |
| Extremadura | 114.686 | 132.644 | 81.971 |
| Cantabria | 115.161 | 126.097 | 91.616 |
| Illes Balears | 98.320 | 112.335 | 63.536 |
| Asturias | 60.166 | 74.716 | 32.313 |
| La Rioja | 28.874 | 36.321 | 18.085 |
| Ceuta | 32.404 | 34.714 | 27.290 |
| Navarra | 16.153 | 26.004 | 2.339 |
| Melilla | 7.486 | 8.076 | 3.601 |
| Sin región | 22.969 | 25.481 | 19.660 |

**Advertencia:** la región se asigna por la provincia del comprador o, si falta, por el lugar de ejecución. «Madrid» incluye a la **Administración General del Estado** con sede en Madrid. Y las cifras de una comunidad **no** son su contratación total: Cataluña, País Vasco, Galicia, Navarra y otras publican sobre todo en sus plataformas propias, que llegan a PLACSP vía agregación (sin menores) o no llegan.

**Municipio:** no hay un campo de municipio fiable. Están `execution_nuts` (hasta NUTS3 = provincia) y `contracting_body.postal_zone` (código postal del órgano, no del contrato). Un filtro por municipio exigiría un cruce por código postal o DIR3 → INE que no está construido.

## 5. Órganos de contratación

37.106 órganos con alguna adjudicación. Los 10 primeros acumulan 454.778 adjudicaciones (7,9 %) y los 100 primeros 1.400.374 (24,3 %). Hay órganos agregados que publican muchísimos menores (p. ej. grandes ayuntamientos y servicios de salud); los volúmenes por órgano **no** son comparables con las fuentes autonómicas.

## 6. Importes

| Medida (sobre adjudicaciones) | menores | licitaciones | agregación | encargos |
|---|---|---|---|---|
| Sin importe sin IVA (nulo o 0) | 16.571 | 61.701 | 47.792 | **15.326 (todos)** |
| Importe < 1 € (acuerdos marco o simbólicos) | 731 | 16.458 | 919 | — |
| ≥ 100 M€ / ≥ 1.000 M€ | 0 / 0 | 6.553 / 27 | 280 / 92 | — |
| Importe repetido entre resultados (`total_repetido`) | 3.154 | 33.066 | 11.628 | — |
| Con importe con IVA (`awarded_payable` > 0) | 3.639.712 (99,5 %) | 1.387.854 (95,7 %) | **0** | 0 |
| Relación con IVA / sin IVA = 1,21, 1,10 o 1,04 | 2.924.167 | 1.076.766 | n/a | — |
| Con IVA = sin IVA (exento o mal informado) | 405.821 | 199.056 | n/a | — |
| Adjudicación > 150 % del presupuesto (sin lotes) | 1.570 | 5.371 | 2.185 | — |
| Moneda distinta de EUR | 0 | 0 | 0 | — |

Contratos **menores** por encima de los umbrales legales (sin IVA): > 15.000 €: 135.625 (pueden ser obras, cuyo límite es 40.000 €); **> 40.000 €: 7.478; > 1 M€: 84**. Son errores de origen o contratos mal clasificados: hay que marcarlos.

**Qué se puede distinguir:**

| Concepto | Campo | Disponible |
|---|---|---|
| Presupuesto base sin IVA | `procurement_process.budget_tax_exclusive` | 99,9 % |
| Presupuesto base con IVA | `budget_total` | 90,8 % |
| Valor estimado | `estimated_value` | 63,8 % (menores casi nunca) |
| Importe adjudicado sin IVA | `tender_result.awarded_tax_exclusive` | 5.625.427 de 5.766.817 adjudicaciones (97,5 %) |
| Importe adjudicado con IVA | `awarded_payable` | licitaciones y menores; **no** agregación |
| Importe formalizado | **No existe como campo aparte**: el CODICE de PLACSP da el importe del resultado. Formalizado = resultado de tipo «formalizado» | — |
| Presupuesto por lote | `lot.budget_tax_exclusive` | 612.163 de 748.763 lotes |

**Doble contabilización:** el riesgo es real. Hay acuerdos marco con el total repetido en cada lote (47.848 resultados `total_repetido`), duplicados exactos (15.097), procesos con varias versiones (resuelto: solo se usa la última), expedientes repetidos (§7) y solape con las fuentes autonómicas (§8). **No se debe sumar** sin resolverlo.

## 7. Adjudicatarios e identificación

| Tipo de adjudicatario (filas de `result_supplier`) | Filas |
|---|---|
| Persona jurídica con CIF válido | 4.774.815 (82,8 %) |
| **Persona física** (seudonimizada, no publicable) | 874.935 (15,2 %) |
| Sin NIF resoluble: extranjero u otro | 110.274 |
| CIF con dígito de control erróneo | 4.706 |
| Vacío | 2.298 |
| Sin clave | 1 |

- Adjudicaciones sin adjudicatario: 7. Con varios adjudicatarios en el mismo resultado: 0. Las UTE aparecen como un adjudicatario.
- Las empresas **no** se fusionan por nombre (ADR-006): 336.491 claves de persona jurídica con 1.052.449 denominaciones.
- Número de ofertas recibidas: disponible en licitaciones (1.423.286) y menores. En agregación, el valor es 1 o mayor en el 100 % de los casos: sospechoso de un valor por defecto (NV).
- PYME adjudicataria: licitaciones 958.287 y menores 2.093.083; agregación 0.

## 8. Duplicidades y relaciones

| Comprobación | Resultado | Estado |
|---|---|---|
| Resultados sin expediente | 0 | V |
| Adjudicatarios sin resultado | 0 | V |
| Resultados que citan un lote ausente en `lot` | **167.384** | V. La relación resultado → lote no es completa |
| `lot` sin clave primaria | Sí | V. No se garantiza la unicidad de (`process_id`, `lot_id`) |
| Mismo expediente (`folder_id` + órgano) en varias entradas de la **misma** fuente | 4.458 claves / 12.347 entradas (sobre todo agregación: 4.027 / 11.314) | V. Posible republicación con otro `entry_id` |
| Mismo expediente en **dos** fuentes PLACSP | 1.221 claves / 2.458 entradas | V |
| Solape con la release andaluza v3 | 738.707 procesos idénticos (20 resultados de diferencia por actualizaciones) | V. `lp_rel` ya lo resuelve |
| Solape con fuentes **autonómicas** (mismo `folder_id`) | Cataluña-agregación: 125.109 de 239.549; Valencia-menores: 143.043 de 578.490; Madrid-menores: 50.013 de 401.276; Aragón-licitaciones: 15.770 de 49.088 | **VP**: el `folder_id` solo no prueba la identidad (los números se repiten entre órganos). Es un indicio fuerte en Cataluña, cuya plataforma se agrega a PLACSP |
| Expedientes retirados del feed con adjudicaciones | 181.270 | V. Hay que decidir si se muestran |
| Varias versiones por expediente | 1.328.420 expedientes con ≥ 2 versiones | V. La release usa solo la última; el historial está en `record_version` |

## 9. Valores anómalos (resumen)

- Fechas de anuncios y eventos con años 1, 2, 18, 2100, 2501 o 2924 (`process_event`).
- Menores por encima del umbral legal (7.478 por encima de 40.000 €).
- Importes de 1.000 M€ o más (119) e inferiores a 1 € (18.108).
- Agregación: sin fecha de adjudicación, sin NIF del órgano y sin importe con IVA.
- Encargos: sin importes.

## 10. Valoración de fiabilidad

| Uso | Fiabilidad | Condición |
|---|---|---|
| Buscar un expediente y ver sus adjudicaciones | **Alta** | Mostrar por resultado y lote, con fuente, fecha de descarga y enlace oficial |
| Saber a quién se adjudicó (persona jurídica) | **Alta** (82,8 % con CIF válido) | Sin fusión por nombre |
| Fechas de adjudicación | **Alta** en licitaciones y menores; **inexistente en agregación** | Etiquetar el tipo de fecha |
| Importes individuales | **Media-alta** | Solo `amount_scope = 'resultado'`, sin duplicados, con la base de IVA indicada |
| Totales o rankings por importe | **No fiable** | Acuerdos marco, duplicados, solapes, IVA |
| Cobertura «toda la contratación de España» | **No** | Faltan las plataformas autonómicas no agregadas y sus menores |
