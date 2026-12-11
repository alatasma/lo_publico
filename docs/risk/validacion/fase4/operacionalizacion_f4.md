# Fase 4 — Operacionalización de las reglas prerregistradas (fijada antes de consultar puntuaciones de controles)

Prerregistro: validacion/diseno-controles-prerregistro.md, SHA-256 a8acfd56a4d5377b36a65dd83fbd41a911d31bacf9d1cb9ac183c71b0334b446 (verificado 2026-12-09 22:4x).
Ejecución IRC: lp_risk_run_20261209t032937z (no se recalcula).

Estas decisiones concretan campos que el prerregistro no fija. No cambian ninguna regla.

O1. Año del procedimiento: año de min(award_date) de tender_result; si falta, min(contract_issue_date); si falta, first_publication_date_latest_version; si falta, first_notice_any_date.
O2. Importe: suma de awarded_tax_exclusive de los resultados no duplicados (is_exact_duplicate no verdadero). Si la suma es nula o <= 1 €, se usa budget_tax_exclusive (decisión por los importes adjudicados de 0,00/0,42 € detectados en Fraternidad). Si ambos faltan, importe desconocido: un control sin importe no es elegible; un positivo sin importe conserva el resto de criterios y la banda de importe se marca "no aplicable".
O3. Nivel administrativo: body_type_code 1,6,9 = estatal; 2,7,10 = autonómico; 3,8,11 = local. Para 4, 5, 12 o nulo: prefijo DIR3 declarado (E = estatal; A = autonómico; L = local); si no, desconocido. Nivel desconocido: no elegible para B2/C2.
O4. Mismo órgano / misma entidad = mismo body_key. Tipo de contrato = contract_type_code dentro de la misma fuente.
O5. Exclusiones del universo de controles: todo process_id presente en cualquier tabla de validación (fases 1–3, cualquier clase, incluidos candidatos alternativos registrados), más folder_id E/019/20, 2.20/04110.0055, 20V019 y los del estrato Koldo sin sentencia (emergencias 2020, fuera de los años usados aquí).
O6. C1 "periodo fiscalizado": TCu 1.331 = 2016; TCu 1.333 = 2015–2017; TCu 1.337 = 2017; CCyL AGI y Diputaciones = 2021. L1 amplía el periodo ±1 año.
O7. C2 "no fiscalizada": body_key distinto de cualquier body_key con algún procedimiento localizado en cualquier informe de la cohorte C (COVID y ordinaria).
O8. C2 tamaño (solo entidades locales): quintil del número de procesos con año O1 = año del positivo, del órgano en la misma fuente, calculado entre órganos de nivel local de esa fuente.
O9. B2 sector: dos primeras cifras de cpv_main. Sin CPV: mismo tipo y palabra clave del objeto predefinida: S/0013/19 = "conserv"; S/0016/21 = "aliment"; S/DC/0627/18 = "consult|asistencia t|estudio".
O10. B2 empresas sancionadas: se excluye el control si algún adjudicatario (supplier.names) contiene, normalizado, alguno de los nombres o abreviaturas de participantes listados en la resolución (lista amplia de participantes como aproximación conservadora a la lista de sancionadas).
O11. Selección: md5(process_id || 'lp-irc-val-2026-12-09') ascendente, primeros k = 5 que cumplan; relajación L1→L3 solo si < 3 controles; registrar nivel.
O12. Positivos de H1: TCu 1.333, hallazgo específico con categoría "fraccionamiento" y clase fiable. Contraste: menores de TPFE de S/0016/21 (cohorte B, con B1/B2).
O13. Positivos de H2: TCu 1.331, 1.337, CCyL AGI y DIP; clases fiables (exacta, muy_probable, muy_probable_sin_expediente). Hallazgos generales (hallazgo_especifico = False) aparte. Subanálisis por categoría (concurrencia, publicidad, criterios_adjudicacion, ejecucion, justificacion_procedimiento, modificaciones); un procedimiento puede estar en varias.
O14. Positivos de H3: S/0013/19 Anexo 1: 97 exactas y 3 muy probables, separadas; la posible (51-BA-0405) no tiene process_id y no entra como positivo.
O15. Interpretación C1 en TCu 1.333 (menores): el informe anexa la relación completa de contratos menores (Anexos IV–VI) pero no declara haberlos revisado todos; por la regla, C1 se construye, etiquetado "listado en anexo, no señalado".
O16. Clases fiables: exacta_expediente_organo, muy_probable, muy_probable_variante, muy_probable_sin_expediente, después de la revisión manual (rechazadas y rebajadas a posible quedan fuera).

## Versión 2 (añadida antes de consultar puntuaciones de controles; 2026-12-09)
O17. `is_deleted` no se usa como filtro. La v1 excluía los procesos marcados como eliminados en PLACSP, pero 152 positivos lo están (archivados en el feed) y el IRC los puntúa. Excluirlos solo de los controles crearía una diferencia sistemática. Se registra la proporción de eliminados en positivos y controles.
O18. Nivel administrativo, respaldo adicional: si body_type_code y DIR3 no lo determinan, se toma el body_type_code más frecuente de los órganos con el mismo nombre normalizado. Para los positivos cuyo nivel sigue desconocido, se usa el nivel que fija el informe (CNMC y Fraternidad-Muprespa: sector público estatal). Un control de nivel desconocido sigue sin ser elegible para B2/C2.
O19. B2 adjudicatario desconocido (sin registros de adjudicatario en result_supplier): el control es elegible y se marca. Lista de sancionadas: participantes y adjudicatarias citados en la resolución (S/0013/19: tenders.csv; S/0016/21: tabla de licitaciones), normalizados sin forma jurídica, coincidencia por palabra completa.
