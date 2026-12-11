# Diseño previo de controles por cohorte (prerregistro)

Fijado el 2026-12-09, ANTES de consultar las puntuaciones IRC de los procedimientos nuevos de la fase 3.
No se ha calculado ninguna métrica con estos controles. Las reglas no se modifican después de ver resultados; cualquier cambio se registra como desviación, con su motivo.

## 1. Principios comunes
1. **Unidad de análisis:** el procedimiento, anidado en su *caso*. Caso = una resolución de la CNMC, un informe de fiscalización o una sentencia. Los procedimientos de un mismo caso no son observaciones independientes. Todo resultado se presenta por caso y por cohorte, nunca agregado entre cohortes.
2. **Cohortes separadas:** A (corrupción con sentencia), B (infracción de competencia), C (irregularidad administrativa). Un procedimiento presente en dos cohortes figura en ambas, marcado, y se analiza dentro de cada una por separado.
3. **Exclusiones del universo de controles:**
   - todo procedimiento de cualquier cohorte (A, B, C), de cualquier clase de correspondencia, incluidas las posibles y ambiguas;
   - el estrato de investigación sin sentencia (Koldo: Interior, Servicio Canario de la Salud, Servicio de Salud de Baleares);
   - los procedimientos de contexto (S/0013/19 grupo 2018.2; ADIF 2.16/28520.0245).
   Un control no es un caso "limpio": solo no está documentado.
4. **Duplicados entre fuentes:** el control se toma de la misma fuente que el positivo. Si el mismo procedimiento aparece en varias fuentes, cuenta una sola vez, en la fuente del positivo.
5. **Selección:** orden por `md5(process_id || 'lp-irc-val-2026-12-09')` ascendente, con los primeros k candidatos que cumplan la regla. k = 5 en las cohortes B y C. La cohorte A mantiene su regla de la fase 1 (k = 20).
6. **Relajación por niveles predeterminados:** se aplica solo si hay menos de 3 controles, y siempre se registra el nivel usado.
   - L0: regla estricta.
   - L1: año ±1.
   - L2: L1 + importe entre ×1/10 y ×10.
   - L3: L2 sin exigir el mismo `procedure_code` (se mantiene el tipo de contrato).
   Si con L3 sigue habiendo menos de 3 controles, el positivo queda como "sin controles". No se inventa otra regla.
7. **Importe:** el de adjudicación sin IVA cuando exista; si no, el de licitación. Banda estricta: entre ×1/3 y ×3 del positivo.
8. **Métricas descriptivas fijadas de antemano**, por caso y por cohorte:
   - proporción de procedimientos con IRC > 0 en positivos frente a controles;
   - mediana del IRC de los positivos frente a la mediana de sus controles;
   - por indicador: tasas de activación y de "no evaluable";
   - número de familias evaluables.
   No se calcularán AUC, umbrales óptimos ni pesos. No hay calibración.

## 2. Cohorte B — prácticas anticompetitivas (CNMC)
**Hipótesis previa (H-B):** los indicadores de competencia del IRC (R001 y R008) no captan la colusión con ofertas de acompañamiento, porque en estos casos hay muchas ofertas. Se contrasta, no se ajusta.

- **B1, controles dentro del mismo comprador:**
  - mismo órgano de contratación, tipo de contrato, `procedure_code` y año;
  - importe en banda estricta;
  - no listado en la resolución.
  
  Sirven para aislar el efecto del comprador (p. ej. R006 por adjudicación en tandas). Se etiquetan "no listado", no "limpio", porque el cártel pudo afectar a otras licitaciones.
- **B2, controles de otros compradores:**
  - otro órgano, del mismo nivel administrativo (estatal, autonómico o local);
  - mismas dos primeras cifras del CPV principal (si falta el CPV: mismo tipo de contrato y palabra clave del objeto predefinida por resolución);
  - mismos tipo, `procedure_code` y año, e importe en banda estricta;
  - adjudicatario distinto de cualquier empresa sancionada en la resolución (por NIF cuando exista; si no, por nombre normalizado).
- **Sanciones anuladas:** las licitaciones cuya única participación acreditada es de una empresa con la sanción anulada (p. ej. Sacyr Neopul en S/DC/0598/16) se excluyen de los positivos y se registran aparte.
- **Licitaciones desistidas o anuladas:** se mantienen como positivos de la conducta (la colusión existió), pero se marcan.
- **Agrupación:** cada resolución es un caso. Dentro de S/0013/19, el grupo de licitación (2014.1, 2015.1…) es el subgrupo.

## 3. Cohorte C — irregularidades administrativas (TCu, OCEX)
**Hipótesis previas, una por mecanismo:**

| Hipótesis | Mecanismo | Indicadores que deberían reflejarlo |
|---|---|---|
| H-C1 | Contratos menores y fraccionamiento | R004, R009 |
| H-C2 | Falta de concurrencia | R001, R008 |
| H-C3 | Emergencias de 2020 | Ninguno específico: se espera el artefacto de R008 |
| H-C4 | Modificaciones | R005, que no está implementado: se espera "no evaluable" |

- **Estratos que nunca se mezclan:** C-COVID (emergencia de 2020) y C-ordinaria (fiscalizaciones 2016–2022 sin emergencia).
- **C1, controles dentro de la entidad fiscalizada:**
  - misma entidad, tipo y `procedure_code`, y año dentro del periodo fiscalizado;
  - importe en banda estricta;
  - no incluido en la muestra del informe.
  
  Se etiquetan "no muestreado". Si el informe declara haber revisado el universo completo, C1 no se construye.
- **C2, controles de otras entidades:**
  - otra entidad, del mismo nivel administrativo;
  - entidades locales: mismo tramo de tamaño, medido como quintil del número de adjudicaciones anuales del órgano en esa fuente;
  - misma fuente, tipo, `procedure_code` y año, e importe en banda estricta;
  - C-COVID: además, el mismo `urgency_code`;
  - no fiscalizada en ninguno de los informes de la cohorte.
- **Hallazgos:** los generales de la entidad (`hallazgo_especifico = False`) se analizan aparte de los que nombran el contrato. Los positivos principales son solo los específicos.
- **Agrupación:** cada informe es un caso. La entidad fiscalizada es el subgrupo.

## 4. Correspondencia y verificación de los procedimientos nuevos
- Clases y criterios: los mismos de la fase 2.
  - Exacta: expediente y órgano, más fecha o importe.
  - Muy probable: expediente y órgano, con discrepancia explicada en fecha o importe; o variante de expediente con órgano, más importe o fecha.
  - Posible: expediente con una sola evidencia más.
  - Ambigua: varios candidatos.
  - No localizada.
  - Fuera de cobertura: el comprador o el periodo no están en las fuentes cargadas.
- Coincidir en dos campos no basta para "exacta" si los demás discrepan.
- La revisión manual por muestreo se hace con muestra aleatoria fija: md5 con la misma semilla.
