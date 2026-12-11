# Fase 6 — Entrega 1: IRC por expediente con desglose, explicación y trazabilidad

Fecha: 2026-12-10. Material interno.

## Qué hace

En la ficha de un expediente (`/contratos/<id>`):
- Una línea de resumen en la cabecera con el IRC, el número de señales y de indicadores no evaluables, y un enlace al desglose.
- Una tabla con la composición de la puntuación: cada familia, sus indicadores y su resultado, qué indicador determina la familia,
  los puntos que aporta y la fórmula con los números del expediente.
- Para cada indicador: el resultado y una explicación (qué mide, cuándo se activa, con qué se compara, limitaciones, estado de
  validación y qué no significa), con la evidencia del expediente y su nivel de madurez.
- Los no evaluables agrupados por motivo: no aplica, faltan datos o no son comparables, o no implementado.
- La trazabilidad: la ejecución, la versión de las reglas, los datos de entrada, las huellas de la metodología y del código, y
  comprobaciones de integridad frente a la ejecución.

## Decisiones técnicas (reversibles)

| Decisión | Motivo |
|---|---|
| El desglose se reconstruye a partir de las señales almacenadas y se compara con la puntuación guardada; si no coinciden, se avisa | Explicar la puntuación sin recalcularla. No escribe nada |
| `config/risk-rule-maturity.yaml` guarda la madurez de cada regla y el registro de ejecuciones | Separa las reglas experimentales de las estables sin tocar la metodología. Hoy ninguna regla es estable; promover una exige autorización expresa |
| El registro de ejecuciones copia los metadatos de `lp_risk.run`, sin datos de procesos | El rol de la aplicación no puede leer `lp_risk.run`. Una prueba comprueba que la copia coincide con la base |
| La categoría de "no evaluable" se deduce del prefijo del motivo que genera cada regla SQL | Evita cambiar el SQL o los resultados |
| Los campos derivados se añaden después de la proyección de la política de publicación | No modifica `config/publication-policy.yaml` |
| El nombre del esquema de la ejecución solo se muestra en la vista previa interna | Es información interna |

## Qué no cambia

Sin cambios en la base, en las reglas, en los umbrales, en la metodología, en la política de publicación ni en la ejecución
`lp_risk_run_20261209t032937z`. Las pruebas de regresión comprueban los recuentos de esa ejecución (9.479.853 puntuaciones y
94.798.530 señales) y que la metodología y el código actuales tienen las huellas registradas en ella.

## Pruebas

`app/backend/tests/test_risk_explain.py`, con 23 pruebas:
- **Unitarias:** clasificación de los no evaluables, reglas de agregación, redondeo y madurez.
- **Regresión:** la puntuación reconstruida coincide con la almacenada en 100 expedientes reales de cuatro estratos (IRC alto, intermedio, cero y no calculable). También se comprueban la integridad y la explicación de las señales.

Suite completa del backend: 99 pruebas superadas y 1 omitida (la del estado PENDIENTE, que no aplica).

## Incidencias pendientes

- En los originales de la fase 4 (`operacionalizacion_f4.md` y `select.py`) y en documentos anteriores (07, 08 y
  `validacion/diseno-controles-prerregistro.md`) aparece el nombre de pila de una persona física, usado como denominación de un
  caso judicial. No se ha modificado ni se han tocado sus huellas. Queda pendiente de decisión.
- `risk/tests` ejecuta `risk/run.py synthetic`, que añade una fila `synthetic` a `lp_risk.run` y reconstruye `lp_risk_synth`. Es el
  diseño existente y no afecta a las ejecuciones reales.
