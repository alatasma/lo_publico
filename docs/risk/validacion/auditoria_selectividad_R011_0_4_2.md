# Auditoría de selectividad de R011 — IRC 0.4.2

## Motivo

El replay real 0.4.1 activó R011 en VA-03 y VA-04, pero el selector de controles devolvió cero controles para ambos positivos. El objetivo de esta fase es explicar esa ausencia sin cambiar a posteriori los criterios prerregistrados.

## Hallazgo de implementación

El protocolo `protocolo_controles_R011_v1.md` exige una ventana histórica completa de tres años. Sin embargo:

- El selector de controles de `evaluate_known_cases.py` filtra fechas válidas desde 2015, fecha de adjudicación/formalización y CPV, pero no verifica un campo de cobertura histórica de la fuente.
- La regla `R011.sql` consulta adjudicaciones observadas dentro de los tres años anteriores y trata la ausencia de registros observados como trayectoria nueva. El esquema de ejecución no contiene un indicador explícito que certifique que el histórico de PLACSP está completo para todo ese intervalo.
- Por tanto, la condición de «ventana completa» no está demostrada por el esquema actual. No debe afirmarse que el historial observado equivale necesariamente al historial real completo.

Esto no demuestra que los dos positivos o los posibles controles estén mal evaluados; identifica una limitación de observabilidad que impide certificar esa premisa.

## Diagnóstico de selectividad

Ejecutar `diagnostico_selectividad_R011.sql` contra el esquema real 0.4.1. La consulta es de solo lectura y devuelve, para VA-03 y VA-04, recuentos acumulativos:

1. Emergencias con fecha válida y CPV.
2. Misma fuente y año.
3. Mismo tipo de contrato.
4. Mismo procedimiento (igualdad NULL-safe).
5. Misma división CPV.
6. Órgano diferente.
7. Importe completo y dentro de 1/3–3 veces el positivo.
8. Proveedor identificado.
9. Conjunto de proveedores sin solapamiento.

La consulta no lee IRC, intensidad ni estado R011 al construir el universo de candidatos. Excluye los cuatro positivos conocidos. No relaja ningún filtro ni selecciona una muestra alternativa.

## Preparación de identificadores verificados

Primero ejecuta el localizador de solo lectura documentado en `cohorte_a_lookup.sql`:

```bash
psql -X -q -A -F $'\\t' -v ON_ERROR_STOP=1 -d lopublico_v3 \
  -f docs/risk/validacion/cohorte_a_lookup.sql > /tmp/cohorte_a_mapping.tsv
```

Comprueba que VA-01, VA-02, VA-03 y VA-04 tienen exactamente un `process_id` cada uno. Si alguno tiene cero o más de uno, no ejecutes el diagnóstico hasta resolver la correspondencia documentalmente. No se deben adivinar IDs.

## Ejecución

Con los cuatro IDs únicos verificados y el esquema de la ejecución real 0.4.1:

```bash
psql -X -v ON_ERROR_STOP=1 -v schema_name=ESQUEMA_041 \
  -v va01_process_id=ID_VA01 -v va02_process_id=ID_VA02 \
  -v va03_process_id=ID_VA03 -v va04_process_id=ID_VA04 \
  -d lopublico_v3 \
  -f docs/risk/validacion/diagnostico_selectividad_R011.sql
```

Sustituye los marcadores por los valores reales. La consulta no crea tablas ni modifica datos.

## Límites y decisiones

- La consulta diagnostica en qué filtro se reduce el universo; no demuestra que los controles sean negativos limpios.
- La completitud del histórico de tres años no puede certificarse con las columnas actuales. No se debe marcar un control como elegible bajo ese requisito hasta incorporar una medida verificable de cobertura de fuente o una fuente histórica independiente.
- No se cambia la regla R011, su ventana, sus umbrales, el selector prerregistrado ni el IRC compuesto.
- No se calculan precisión, sensibilidad, AUC ni tasas de falsos positivos con los controles no etiquetados.
- La siguiente decisión técnica depende de los recuentos reales y de una auditoría de cobertura temporal de la fuente.

## Estado

Diagnóstico preparado; pendiente de ejecutar en una copia local/de desarrollo con la base PLACSP real. No se ha ejecutado contra producción ni se ha modificado la base de datos.
