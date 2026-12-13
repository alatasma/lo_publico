# Protocolo prerregistrado de controles para R011 (v2)

**Estado:** prerregistro. Este documento se confirma en git **antes** de calcular los candidatos de los niveles 1–3 y antes de consultar el estado R011 (v1 o v2), el IRC o cualquier otra señal de los candidatos.

**Semilla:** `irc-r011-emergency-control-v2` · **máximo:** 20 controles por positivo · **mínimo para aceptar un nivel:** 5 controles.

El protocolo v1 (`protocolo_controles_R011_v1.md`) se conserva sin cambios y se ejecuta como nivel 0. Sus resultados no se reinterpretan.

## Positivos y exclusiones

- Positivos evaluados: VA-03 (`E/019/20`, Puertos del Estado) y VA-04 (`2.20/04110.0055`, ADIF), solo si cada uno se enlaza a un único `process_id`.
- VA-01 (`25CON/2013`) y VA-02 (`S20142`) no son expedientes de emergencia ni objetivos de R011, pero siguen excluidos de la cohorte de controles.

## Criterios mínimos de comparabilidad (se exigen en todos los niveles y nunca se relajan)

1. `urgency_code = '3'` (tramitación de emergencia).
2. Misma `source_id`.
3. Mismo año de referencia.
4. Mismo `contract_type`.
5. Mismo `procedure_code` (igualdad nula-segura).
6. Fecha válida (`date_ok`), base de fecha de adjudicación o formalización y fecha ≥ 2015-01-01.
7. `cpv_main` informado.
8. Importe completo (`amount_ok` en todos los resultados) y positivo.
9. Al menos un adjudicatario identificado por CIF válido.
10. Órgano distinto (`body_key`).
11. Ningún adjudicatario en común con el positivo.
12. No ser ninguno de los cuatro positivos conocidos.

A partir del nivel 1 se añade el criterio 10 bis: el comprador normalizado (NIF declarado único por órgano, con una sola entidad DIR3) también debe ser distinto, para que dos órganos de la misma persona jurídica no se emparejen entre sí. En el nivel 0 no se añade, para no alterar v1.

## Niveles jerárquicos

Cada nivel relaja **una sola condición** respecto al anterior.

| Nivel | CPV | Importe | Condición relajada respecto al anterior | Pérdida de comparabilidad |
|---|---|---|---|---|
| 0 (= v1) | Misma división (2 dígitos) | Entre 1/3 y 3 veces | — | — |
| 1 | Mismo primer dígito del CPV | Entre 1/3 y 3 veces | División → primer dígito | El primer dígito no es un nivel oficial del CPV. Agrupa sectores heterogéneos (p. ej. 30–39 incluye informática, material sanitario, transporte, seguridad y mobiliario). La trayectoria sectorial del proveedor de control se mide en otra división. |
| 2 | Sin restricción | Entre 1/3 y 3 veces | Se elimina el CPV | Se compara solo por fuente, año, tipo de contrato, procedimiento e importe. La probabilidad de proveedor «nuevo» depende del sector, así que los controles dejan de ser comparables en esa dimensión. |
| 3 | Sin restricción | \|ln(importe control / importe positivo)\| ≤ ln 10 (entre 1/10 y 10 veces) | Se amplía el intervalo de importe | El tamaño del contrato puede ser hasta un orden de magnitud distinto. Los contratos grandes de emergencia tienden a concentrarse en pocos proveedores grandes; los pequeños, no. |

El intervalo fijo de v1 equivale a \|ln r\| ≤ ln 3. En todos los niveles se informa además la distancia logarítmica \|ln r\| de cada control.

## Regla de parada

1. Se calculan los recuentos de todos los niveles (transparencia).
2. Se seleccionan controles **solo del primer nivel con al menos 5 candidatos elegibles**.
3. Dentro de ese nivel se ordenan por \|ln r\| ascendente y, en caso de empate, por `md5(process_id | semilla | case_id)`. Se toman como máximo 20.
4. Si ningún nivel llega a 5, se declara que **no es posible construir controles razonablemente comparables** para ese positivo. Los candidatos existentes (1–4) se listan como insuficientes y no se usan para comparar.
5. No hay niveles adicionales. No se relajan año, fuente, tipo de contrato, procedimiento ni tramitación de emergencia.

## Independencia de la selección

- La selección usa solo variables de entrada de la ejecución 0.4.1 (`proc`, `aw`) y el NIF declarado del comprador en `lp_rel`.
- No lee `signal`, `score`, el estado R011 v1 o v2, ni ninguna otra señal de riesgo.
- Los estados R011 de los controles se calculan **después** de cerrar la selección, en un paso separado.

## Interpretación

- Los controles de los niveles 1–3 **no equivalen** a los del nivel 0: cada informe indica el nivel y la condición relajada.
- `control_not_reported` significa que el expediente no figura entre los casos documentados; no significa contrato limpio.
- No se calculan precisión, sensibilidad, especificidad ni AUC.
- R011 permanece fuera del IRC compuesto.

## Enmienda (2026-12-12): regla de comprador

El comprador normalizado del criterio 10 bis pasa a ser el de la regla oficial DIR3 estricto (`classify.buyer_key`: mismo NIF único y misma entidad DIR3 enlazada desde la fuente; ver `r011_v2_diseno.md`, apartado 5). El texto anterior («NIF declarado único por órgano, con una sola entidad DIR3») describe la regla histórica. Con la regla oficial, la selección de controles de VA-03 y VA-04 es idéntica: mismos recuentos por nivel, mismo nivel elegido y mismos expedientes de control.
