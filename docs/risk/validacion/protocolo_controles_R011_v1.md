# Protocolo prerregistrado de controles para R011 (v1)

**Versión:** R011 0.4.1; **semilla:** `irc-r011-emergency-control-v1`; **máximo:** 20 controles por positivo.

## Positivos

Solo VA-03 (Puertos del Estado) y VA-04 (ADIF), una vez enlazados a un único `process_id`. VA-01 y VA-02 no son expedientes de emergencia y no pertenecen a la evaluación R011. Los cuatro casos conocidos deben estar mapeados de forma única antes de seleccionar controles, para evitar que un positivo no resuelto entre por error como control.

## Selección de controles

Para cada positivo, los controles deben cumplir todos estos criterios, calculados desde las variables de entrada de la ejecución 0.4.1:

1. `urgency_code = 3` (emergencia).
2. Misma `source_id`, año, `contract_type`, `procedure_code` (igualdad nula-segura) y división CPV (dos primeros dígitos).
3. Fecha de adjudicación/formalización y ventana histórica completa desde 2015.
4. Importe adjudicado comparable: entre un tercio y tres veces el importe del positivo. Solo se aceptan importes con cobertura completa de resultados (`amount_ok`).
5. Órgano distinto (`body_key`) y conjunto de adjudicatarios sin solapamiento con el positivo.
6. No ser ninguno de los cuatro positivos conocidos.

Se ordenan determinísticamente por `md5(process_id || seed || case_id)` y se toman como máximo 20 por positivo. La selección usa solo metadatos de entrada y no consulta ni el IRC ni el resultado de R011.

## Interpretación y límites

- `control_not_reported` significa que el expediente no pertenece a los positivos documentados; **no significa contrato limpio**.
- Un control puede repetirse en la comparación de VA-03 y VA-04. Se informan los solapamientos y no se tratan como observaciones independientes.
- Si no hay 20 controles elegibles, se informa el número disponible; no se relajan criterios después de ver las señales.
- Se comparan estados R011, calculabilidad y score, pero no se calcula precisión/sensibilidad como si los controles fueran negativos verdaderos.
- No se ajusta el umbral ni se incorpora R011 al compuesto con estos cuatro positivos.
- El protocolo es específico para R011 y no reemplaza el diseño de validación general del IRC.
