# R011 v1 frente a v2: evaluación poblacional (IRC 0.4.2)

**Ejecución:** 2026-12-12, en solo lectura, sobre `lp_risk_run_20261211t165637z` (`irc-0.4.1-experimental`). El universo son los 9.479.853 expedientes de la ejecución.
**Comando:** `python -m risk.r011_v2.population --schema lp_risk_run_20261211t165637z`.
**Huella de resultados:** `a36d8e511932b0afa7ce39418f4d04e2ca4f395cd351aac0226168bbf78b6535`, idéntica en dos ejecuciones.

Resultado diagnóstico, **no una validación**. Una reducción de activaciones no es una mejora predictiva.

## Método

- **Expedientes no urgentes** (tramitación distinta de 3 o ausente: 9.449.163): v2 se decide solo por la tramitación, sin historial. Tramitación 1 o 2 da `no_aplica`; tramitación ausente da `datos_insuficientes`.
- **Expedientes de emergencia** (30.690): se obtienen las características por lotes (`sql/pop_*.sql`) y se clasifican con el mismo código que en el PR #10 (`classify.py`, `evaluate.Context`, `sector_gaps`).
- **Controles de coherencia:**
  - El v1 recalculado con las mismas características coincide con la tabla `signal` en 30.690 de 30.690 expedientes.
  - Los 28 expedientes evaluados uno a uno en el PR #10 coinciden con la versión poblacional en estado y cobertura del comprador.

## Matriz de transición (expedientes)

| v1 \ v2 | no_aplica | datos_insuficientes | con_antecedentes | no_evaluable_cobertura | sin_antecedentes_observados | verificada | total |
|---|---|---|---|---|---|---|---|
| activada | 0 | 0 | 42 | 851 | 1.138 | 0 | 2.031 |
| no_activada | 0 | 0 | 21.750 | 0 | 0 | 0 | 21.750 |
| no_evaluable | 0 | 4.995.581 | 272 | 1.514 | 0 | 0 | 4.997.367 |
| no_aplica | 4.458.705 | 0 | 0 | 0 | 0 | 0 | 4.458.705 |

`sin_antecedentes_cobertura_verificada` no se produce: el registro de atestaciones está vacío.

## Lectura

- **Activaciones v1 (2.031):**
  - 1.138 (56,0 %) pasan a `sin_antecedentes_observados`.
  - 851 (41,9 %) pasan a `no_evaluable_cobertura`: en 772 el comprador se observa por primera vez dentro de la ventana; en 77 falta ingesta del canal del expediente.
  - 42 (2,1 %) pasan a `con_antecedentes`: aparece un antecedente del mismo comprador al unir órganos por NIF.
- **Concentración:** casi todos los `no_evaluable_cobertura` de las emergencias están en `placsp_licitaciones` de 2020 (1.493 de 2.365).
- Solo PLACSP informa la tramitación de emergencia. Las fuentes autonómicas no tienen `urgency_code` y quedan `datos_insuficientes` en ambas versiones.

Los desgloses por fuente, año, procedimiento, tipo, comunidad, comprador e identificación se regeneran desde el JSON de `population.py`.
