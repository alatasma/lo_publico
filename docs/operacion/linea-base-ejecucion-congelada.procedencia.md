# Línea base de integridad de la ejecución congelada: procedencia

| Campo | Valor |
|---|---|
| Fichero | `docs/operacion/linea-base-ejecucion-congelada.json` |
| SHA-256 del fichero | `d5116c509c423bb6ba50cc486a35837efc79b66601829ee7835030382f5ddd3f` |
| Calculada | 2026-12-10 a las 14:15:45 (+01:00), en unos 55 s |
| Calculada con | `scripts/frozen_run_fingerprint.py --save`; SHA-256 del script: `8da40bf58f0671b4be8f6203659f49bfdb55111f54401b14f5faadbebc0469a4` |
| Entorno | Este equipo; PostgreSQL 17.12 (Homebrew), base `lopublico_v3`, colación `C`, solo socket local. La conexión de administrador local se usó en transacción de solo lectura |
| Quién | La calculó Claudio durante la preparación de la comprobación final, con autorización del responsable para preparar esa comprobación (2026-12-10) |
| Huellas registradas | `docs/operacion/linea-base-ejecucion-congelada.sha256`. `scripts/final_check.py` comprueba que la línea base y el script no han cambiado antes de compararla |

## Qué contiene

Para cada una de las 11 tablas de `lp_risk_run_20261209t032937z`:
- el número exacto de filas;
- la suma, que no depende del orden, de `hashtextextended(fila::text, 0)`. Cualquier fila añadida, borrada o modificada cambia la huella.

Incluye además:
- la fila de la ejecución en `lp_risk.run` (identificador, modo, esquema, versión, huellas de metodología y código, fechas, validación);
- la definición de las vistas `lp_risk.current_*`.

| Tabla | Filas |
|---|---|
| aw | 10.059.084 |
| coarse | 67 |
| in_award | 10.059.084 |
| in_proc | 9.479.853 |
| placeholder_date | 6 |
| proc | 9.479.853 |
| score | 9.479.853 |
| signal | 94.798.530 |
| src_cif | 331.286 |
| src_first_cif | 8.594.071 |
| src_result | 10.393.669 |

## Relación con las verificaciones anteriores

| Verificación | Fecha | Qué comprobaba | Coherencia con esta línea base |
|---|---|---|---|
| Creación de la ejecución (`risk/run.py real`) | 2026-12-09, 04:29:37 | Registró en `lp_risk.run` las huellas de metodología (`858877cd…`) y de código (`340f2de2…`) y los recuentos de validación (9.479.853 procesos) | La fila de `lp_risk.run`, con esa misma fecha de fin y esas huellas, forma parte de esta línea base |
| Fases 4 y 5 de validación | 2026-12-09 y 2026-12-10 | Usaron esta ejecución sin recalcularla (`docs/risk/10-…`, `docs/risk/11-sintesis-validacion-fases4-5.md`). La sensibilidad replicó R009 en 73.707 de 73.707 procesos | Sin contradicción: no hubo escrituras en el esquema; aquellas fases fueron de solo lectura |
| Prueba de regresión `test_frozen_run_unchanged` | Desde el 2026-12-10, en cada ejecución de la batería | Recuentos exactos de `score` (9.479.853) y `signal` (94.798.530) y fecha de fin de la ejecución | Mismos recuentos |
| Registro de ejecuciones (`config/risk-rule-maturity.yaml`) y comprobación de salud | Desde el 2026-12-10 | Metodología y código actuales idénticos a los de la ejecución | Mismas huellas que en la fila de `lp_risk.run` |
| Segunda comparación de prueba | 2026-12-10, después del cálculo | `--compare` contra esta línea base | Idéntica |

## Alcance

- **Desde cuándo protege.** La línea base detecta cualquier cambio posterior a las 14:15:45 del 2026-12-10. No prueba, por sí sola, el estado del contenido antes de esa hora. La continuidad con las verificaciones anteriores se apoya en los recuentos exactos, en la fila de metadatos de la ejecución, cuya fecha de fin no ha cambiado, y en las huellas de metodología y código.
- **Qué no cubre.** No es una huella criptográfica del volcado binario. Sirve para detectar alteraciones del contenido, no como prueba forense ante terceros.
- **Si hubiera que renovarla.** Por ejemplo, tras una recuperación autorizada. Se genera una nueva con otra fecha, se conserva esta y se documenta el motivo. Nunca se sobrescribe.
