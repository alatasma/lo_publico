# IRC — definición formal de los indicadores (irc-0.2.0-experimental)

> **Aviso (2026-12-09):** documento generado por `risk/report.py` para la metodología `irc-0.2.0-experimental` (ejecución sobre `lp_r2026_12_v3`, solo Andalucía). La metodología y la ejecución vigentes son `irc-0.3.0-experimental` / `20261209T032937Z` (sobre `lp_rel`, 9,48 M procesos). **No se ha regenerado** en la fase de estabilización porque `report.py` sobrescribe estos documentos; queda pendiente de autorización (`docs/stabilization/07-remaining-issues.md`).

Generado desde `config/risk-methodology.yaml` (fuente única, versionada). **Ningún indicador determina ilegalidad, fraude ni corrupción.**

## R001 — Licitador único  ·  estado: `implementado`  ·  familia: `competencia`

- **Hipótesis:** Una sola oferta en un procedimiento abierto a la competencia puede indicar barreras de entrada, pliegos restrictivos o escasa publicidad efectiva.
- **Definición:** El procedimiento competitivo tiene al menos un resultado adjudicado con exactamente una oferta recibida.
- **Fórmula:** activado si ∃ resultado adjudicado con ofertas_recibidas = 1. Intensidad = (lotes con 1 oferta / lotes adjudicados) × (1 − tasa de oferta única del grupo comparable).
- **Variables:** procedure_code, received_tender_quantity, result_kind
- **Periodo de referencia:** año de referencia del procedimiento
- **Grupo de comparación:** misma fuente × tipo de contrato × procedimiento × año
- **Umbral de activación:** ofertas_recibidas = 1
- **Justificación:** Indicador estándar en la literatura de integridad de la contratación (oferta única en procedimientos competitivos). La intensidad se reduce cuando la oferta única es habitual en el grupo, para no penalizar mercados estrechos.
- **Limitaciones:** No distingue causas legítimas (mercado de proveedor único, especificidad técnica). Requiere el nº de ofertas por resultado.
- **Datos necesarios y calidad:** nº de ofertas en todos los resultados adjudicados; procedimiento competitivo (no aplica a menores, negociado sin publicidad, derivados de acuerdo marco).

## R002 — Concentración de adjudicatarios  ·  estado: `implementado`  ·  familia: `concentracion`

- **Hipótesis:** Una concentración muy alta de adjudicaciones en pocos proveedores dentro de un organismo y categoría puede reflejar una competencia limitada.
- **Definición:** El adjudicatario es el principal proveedor de un grupo organismo × tipo × año cuya concentración (HHI por número de adjudicaciones) es alta.
- **Fórmula:** HHI = Σ s_i², con s_i = adjudicaciones del proveedor i / adjudicaciones del grupo. Activado si HHI ≥ 0,25 y el adjudicatario es el de mayor cuota. Intensidad = (HHI − 0,25) / 0,75.
- **Variables:** body_key, contract_type, year, supplier (NIF válido)
- **Periodo de referencia:** año natural
- **Grupo de comparación:** mismo órgano de contratación × tipo de contrato × año (mínimo 20 adjudicaciones con proveedor identificado)
- **Umbral de activación:** HHI ≥ 0,25 (umbral convencional de mercado 'muy concentrado')
- **Justificación:** El HHI es la medida estándar de concentración. Se calcula sobre NÚMERO de adjudicaciones, no importes, porque los importes agregados no están validados.
- **Limitaciones:** Un mercado local pequeño o un servicio muy especializado pueden concentrarse legítimamente. Proveedores identificados solo por nombre quedan fuera.
- **Datos necesarios y calidad:** proveedor con NIF válido, órgano, tipo, fecha.

## R003 — Repetición de adjudicatarios  ·  estado: `implementado`  ·  familia: `concentracion`

- **Hipótesis:** La adjudicación recurrente al mismo proveedor por el mismo órgano y en el mismo tipo de contrato, con una frecuencia poco habitual, merece revisión.
- **Definición:** Nº de adjudicaciones previas (365 días) del mismo órgano al mismo proveedor en el mismo tipo de contrato.
- **Fórmula:** k = adjudicaciones previas en 365 días. Activado si k ≥ max(10, p99 de k en el grupo comparable). Intensidad = min(1, k / (2 × umbral)).
- **Variables:** body_key, supplier (NIF válido), contract_type, reference_date
- **Periodo de referencia:** 365 días anteriores a la fecha de referencia
- **Grupo de comparación:** misma fuente × tipo de contrato × año
- **Umbral de activación:** k ≥ max(10, percentil 99 del grupo)
- **Justificación:** Umbral relativo (p99) para adaptarse a cada mercado, con un mínimo absoluto para evitar señales con números pequeños.
- **Limitaciones:** Contratos de suministro recurrente (p. ej. reposición) generan repetición legítima. Correlacionado con R002 y R010: en el índice se agrupan en una familia y cuenta solo el máximo.
- **Datos necesarios y calidad:** proveedor con NIF válido, órgano, fecha plausible.

## R004 — Proximidad a umbrales  ·  estado: `implementado`  ·  familia: `importe_umbral`

- **Hipótesis:** Importes justo por debajo del umbral del contrato menor pueden indicar ajuste del importe para evitar un procedimiento con más publicidad.
- **Definición:** Contrato menor cuyo importe adjudicado sin IVA está en el 5 % inmediatamente inferior al umbral vigente en su fecha.
- **Fórmula:** activado si 0,95·U ≤ importe < U, con U el umbral del contrato menor vigente en la fecha de referencia. Intensidad = (importe − 0,95·U) / (0,05·U).
- **Variables:** importe adjudicado sin IVA, contract_type, reference_date, amount_scope
- **Periodo de referencia:** fecha de referencia del contrato
- **Grupo de comparación:** misma fuente × tipo × año: se informa la proporción en la banda [0,95U, U) frente a [0,85U, 0,90U) (ratio de acumulación)
- **Umbral de activación:** banda del 5 % bajo el umbral
- **Justificación:** Umbrales legales por fecha (LCSP desde 09/03/2018; TRLCSP antes). La comparación con una banda inferior de igual anchura muestra si hay acumulación anómala en el grupo.
- **Limitaciones:** Solo contratos menores de obras, servicios y suministros con importe individual fiable. No se evalúan los umbrales de procedimiento simplificado ni de regulación armonizada (tabla por fechas pendiente de verificar en el BOE).
- **Datos necesarios y calidad:** importe individual con semántica 'resultado', tipo de contrato y fecha.

## R005 — Modificaciones contractuales  ·  estado: `no_implementado`  ·  familia: `modificaciones`

- **Hipótesis:** Modificaciones frecuentes o de gran magnitud respecto al precio original pueden indicar una licitación infravalorada.
- **Definición:** Frecuencia e importe relativo de las modificaciones respecto al importe de adjudicación.
- **Fórmula:** pendiente: (Σ importe modificaciones) / importe adjudicado; nº de modificaciones.
- **Variables:** modificaciones (importe, fecha), importe adjudicado
- **Periodo de referencia:** vida del contrato
- **Grupo de comparación:** tipo de contrato × tramo de importe × año
- **Umbral de activación:** pendiente de definir con datos
- **Justificación:** —
- **Limitaciones:** Las fuentes publicadas (Junta) no informan de modificaciones. PLACSP solo publica anuncios de modificación (23.141) sin importes. La ausencia de anuncio no prueba la ausencia de modificación.
- **Datos necesarios y calidad:** importes de modificaciones: no disponibles. El Registro de Contratos y SiREC podrían aportarlos (autorización pendiente).

## R006 — Concentración temporal  ·  estado: `implementado`  ·  familia: `temporal`

- **Hipótesis:** Muchas adjudicaciones de un órgano concentradas en una misma semana, muy por encima de su ritmo habitual, pueden reflejar urgencias o agotamiento de crédito que merecen revisión.
- **Definición:** Semana con un nº de adjudicaciones del órgano muy superior a su media semanal del año.
- **Fórmula:** Solo procesos cuya fecha de referencia es de adjudicación o formalización. n_sem = adjudicaciones del órgano en la semana ISO. λ = adjudicaciones del año / 52. Activado si n_sem ≥ 10 y n_sem ≥ 5·λ. Intensidad = min(1, (n_sem/λ − 5) / 15 + 0,25).
- **Variables:** body_key, reference_date
- **Periodo de referencia:** semana ISO dentro del año
- **Grupo de comparación:** el propio órgano en el mismo año (estacionalidad propia)
- **Umbral de activación:** n_sem ≥ 10 y ≥ 5 veces la media semanal
- **Justificación:** Compara al órgano consigo mismo, no con otros. El mínimo absoluto evita señales en órganos pequeños.
- **Limitaciones:** Los cierres de ejercicio y la publicación por lotes de la fuente producen picos legítimos. Si la fecha de referencia es la de anuncio y no la de adjudicación, se indica.
- **Datos necesarios y calidad:** fecha de referencia plausible y órgano.

## R007 — Variaciones de precios  ·  estado: `no_implementado`  ·  familia: `precio`

- **Hipótesis:** Precios muy superiores a los de objetos comparables pueden indicar sobreprecio.
- **Definición:** Comparación del importe con objetos suficientemente similares (características, unidades, periodo, contexto).
- **Fórmula:** pendiente
- **Variables:** objeto normalizado, unidades, cantidades, importe
- **Periodo de referencia:** —
- **Grupo de comparación:** objetos equivalentes
- **Umbral de activación:** pendiente
- **Justificación:** —
- **Limitaciones:** Las fuentes no informan de cantidades ni unidades. El título no basta para garantizar la comparabilidad, y los importes agregados no están validados. Implementarlo ahora produciría comparaciones injustas.
- **Datos necesarios y calidad:** cantidades, unidades, CPV a 8 dígitos y pliegos: no disponibles de forma estructurada.

## R008 — Distribución por procedimiento  ·  estado: `implementado`  ·  familia: `competencia`

- **Hipótesis:** Un uso del procedimiento negociado sin publicidad muy superior al de órganos comparables merece revisión.
- **Definición:** Procedimiento negociado sin publicidad de un órgano cuya proporción anual de este procedimiento está en el 10 % superior de los órganos comparables.
- **Fórmula:** s = procesos NSP / procesos no menores del órgano en el año. Activado si el proceso es NSP, el órgano tiene ≥ 10 procesos no menores y s ≥ max(p90 del grupo; 0,25). Intensidad = rango percentil de s.
- **Variables:** procedure_code, body_key, year
- **Periodo de referencia:** año
- **Grupo de comparación:** órganos de la misma fuente y año con ≥ 10 procesos no menores
- **Umbral de activación:** s ≥ max(percentil 90; 0,25)
- **Justificación:** Comparación con pares para no confundir el uso legítimo (urgencias, exclusividad) con patrones atípicos. Mínimo absoluto de 0,25: cuando casi ningún par usa el procedimiento, el percentil 90 cae a valores mínimos y un uso aislado activaría la señal (detectado en las pruebas sintéticas).
- **Limitaciones:** Los pares pueden no ser homogéneos (mezcla de entidades de distinta naturaleza). No evalúa contratos menores.
- **Datos necesarios y calidad:** procedimiento y órgano.

## R009 — Fragmentación potencial  ·  estado: `implementado`  ·  familia: `importe_umbral`

- **Hipótesis:** Varios contratos menores del mismo órgano al mismo proveedor, de objeto parecido y cercanos en el tiempo, cuya suma supera el umbral, pueden estar relacionados.
- **Definición:** Contrato menor con al menos otros 2 contratos menores del mismo órgano, proveedor y tipo en ±45 días, con objeto similar, y cuya suma supera el umbral vigente.
- **Fórmula:** Activado si |grupo| ≥ 3 y Σ importes del grupo ≥ U, con cada importe < U. Similitud de objeto: trigramas ≥ 0,4. Intensidad = min(1, Σ importes / (2·U)).
- **Variables:** body_key, supplier (NIF válido), contract_type, reference_date, título, importe
- **Periodo de referencia:** ±45 días
- **Grupo de comparación:** contratos menores del mismo órgano y proveedor
- **Umbral de activación:** ≥ 3 contratos relacionados y suma ≥ umbral
- **Justificación:** Operativiza el patrón descrito por los órganos de control (contratos menores sucesivos con el mismo objeto). Es una señal de relación potencial, NO una afirmación de fraccionamiento ilegal, que requiere analizar la unidad funcional del objeto.
- **Limitaciones:** La similitud de títulos no prueba la unidad del objeto. Las compras recurrentes legítimas (consumibles) se activarán.
- **Datos necesarios y calidad:** importe individual fiable, proveedor con NIF válido, título, fecha.

## R010 — Dependencia del proveedor  ·  estado: `implementado`  ·  familia: `concentracion`

- **Hipótesis:** Un proveedor que obtiene casi todos sus contratos de un único órgano presenta una relación de dependencia que puede merecer revisión.
- **Definición:** Proporción de las adjudicaciones del proveedor en el año que proceden de este órgano.
- **Fórmula:** d = adjudicaciones del proveedor por este órgano / adjudicaciones del proveedor en el año (todas las fuentes, por NIF). Activado si el proveedor tiene ≥ 10 adjudicaciones en el año y d ≥ max(0,8; p90 del grupo). Intensidad = d.
- **Variables:** supplier (NIF válido), body_key, year
- **Periodo de referencia:** año
- **Grupo de comparación:** proveedores con ≥ 10 adjudicaciones en el año (todas las fuentes)
- **Umbral de activación:** d ≥ max(0,8; percentil 90)
- **Justificación:** Mide la dependencia desde el lado del proveedor (complementa R002, que la mide desde el órgano). Solo con proveedores identificados por NIF válido.
- **Limitaciones:** Las empresas locales o especializadas dependen legítimamente de un comprador. La cobertura parcial de fuentes (solo una fuente) sobrestima la dependencia.
- **Datos necesarios y calidad:** proveedor con NIF válido y órgano.

## Umbrales legales por fecha (R004, R009)

| Desde | Hasta | Base legal | Obras | Servicios | Suministros |
|---|---|---|---|---|---|
| 2018-03-09 | — | Ley 9/2017 (LCSP). art. 118.1 | 40.000 € | 15.000 € | 15.000 € |
| 2011-12-16 | 2018-03-08 | RDLeg 3/2011 (TRLCSP). art. 138.3 | 50.000 € | 18.000 € | 18.000 € |
