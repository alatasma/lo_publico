# IRC — implementación (fase 3)

**Módulo independiente:** `risk/`. Solo lee la entrada (al principio `lp_r2026_12_v3`; desde la ejecución `20261208T231958Z`, las vistas vigentes `lp_rel`, que incluyen Andalucía, las fuentes autonómicas y PLACSP nacional) y escribe en esquemas propios. No toca RAW ni las releases.

| Pieza | Función |
|---|---|
| `config/risk-methodology.yaml` | Metodología versionada (hoy `irc-0.3.0-experimental`; la fase 3 empezó con la 0.1.0): definiciones, umbrales legales por fecha, familias, pesos y reglas. El código lee de aquí los parámetros |
| `risk/sql/10_inputs_from_release.sql` | Instantánea de las **entradas** de la ejecución: `in_proc`, `in_award` |
| `risk/sql/20_prepare.sql` | Derivados comunes: fecha plausible, procedimiento competitivo y negociado sin publicidad |
| `risk/sql/R0xx.sql` | Un fichero por indicador. Cada uno escribe para **todos** los procesos un estado (`activada`, `no_activada`, `no_evaluable`) con motivo, intensidad (0–1), evidencia y grupo de comparación |
| `risk/sql/R_not_implemented.sql` | R005 y R007: `no_evaluable` con motivo explícito |
| `risk/sql/90_score.sql` | Índice compuesto y dimensiones separadas |
| `risk/run.py` | Orquestación. `real`: esquema nuevo `lp_risk_run_<id>`, nunca sobrescribe. `synthetic`: esquema `lp_risk_synth` |
| `lp_risk.run` | Registro de cada ejecución: versión y sha256 de la metodología, sha256 del código SQL, release de entrada, fechas y validación (recuentos, correlaciones, distribución) |
| `risk/publish.py` | Apunta `lp_risk.current_*` a una ejecución y refresca la capa pública. **No cambia el estado de publicación** |
| `app/db/migrations/0004_risk_public_layer.sql` | Vistas públicas `mv_risk_*`. Vacías salvo que `features.irc` esté AUTORIZADO o en VISTA_PREVIA_INTERNA, y solo para procesos de fuentes publicables |
| `risk/tests/` | Conjunto sintético y 48 pruebas: estados esperados por indicador, umbral por fecha, ausencias ≠ 0, descomposición, agregación por máximo, lenguaje neutral, ningún sintético en ejecuciones reales |
| `risk/report.py` | Genera los documentos 01, 02 y 04 |

**Reproducibilidad:** misma release + misma metodología (sha256) + mismo código (sha256) dan los mismos resultados. Cada ejecución
conserva sus entradas, sus resultados por indicador con evidencia y explicación, y su puntuación.

**Unidad de análisis:** el procedimiento. Las estadísticas de grupo (órgano, proveedor) se usan solo como contexto de comparación dentro
de la explicación. No hay puntuaciones, listas ni rankings de empresas, organismos ni personas.
