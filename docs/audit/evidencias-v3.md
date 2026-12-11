# Evidencias de auditoría — derivados v3

Generado: 2026-12-08T12:44:49.715087+00:00 por `AUDIT_VERSION=v3 .venv/bin/python -I audit/run_audit.py`.
Resultados completos por comprobación: `audit/out/v3/<ID>.csv`. Tipo: *estructural* (claves, relaciones, tipos) o *semántica* (significado/plausibilidad).

| ID | Área | Tipo | Estado | Comprobación |
|---|---|---|---|---|
| [CNT-01](#cnt-01) | recuentos | estructural | info | Filas por tabla del modelo procesado |
| [CNT-02](#cnt-02) | recuentos | estructural | info | Procesos, adjudicaciones y contratos por fuente y ámbito |
| [CNT-03](#cnt-03) | recuentos | estructural | pass | Totales comunicados en fase 1 (1,56 M / 1,74 M / 886 k) vs. medidos |
| [CNT-04](#cnt-04) | recuentos | semántica | info | Qué significa 'contrato': contratos con nº o fecha de formalización, por fuente |
| [CNT-05](#cnt-05) | recuentos | semántica | info | Adjudicaciones por código de resultado (¿todas son adjudicaciones efectivas?) |
| [INT-01](#int-01) | integridad | estructural | pass | Unicidad de claves primarias |
| [INT-02](#int-02) | integridad | estructural | pass | Hash de process_id: colisiones (mismo id, distinto entry_id) |
| [INT-03](#int-03) | integridad | estructural | pass | Huérfanos: hijos sin padre (integridad referencial) |
| [INT-04](#int-04) | integridad | estructural | info | Padres sin hijos esperados (procesos sin órgano / adjudicaciones sin proveedor clave) |
| [INT-05](#int-05) | integridad | estructural | pass | Contadores denormalizados coherentes (n_awards, n_lots, n_suppliers) |
| [INT-06](#int-06) | integridad | estructural | pass | Linaje: exactamente una versión 'latest' por entrada CODICE |
| [INT-07](#int-07) | integridad | estructural | pass | Procedencia: toda fila de processes apunta a un RAW existente con el hash declarado |
| [DUP-01](#dup-01) | duplicados | semántica | info | Posibles duplicados dentro de una fuente: mismo órgano + nº expediente + título |
| [DUP-02](#dup-02) | duplicados | semántica | info | Mismo expediente publicado en dos feeds (entre fuentes) |
| [DUP-03](#dup-03) | duplicados | estructural | info | Adjudicaciones idénticas repetidas dentro de un proceso |
| [TMP-01](#tmp-01) | temporal | semántica | info | Fechas fuera de rango plausible (antes de 2000 o en el futuro) |
| [TMP-02](#tmp-02) | temporal | semántica | info | Orden de eventos: formalización < adjudicación; adjudicación < fin de plazo de ofertas |
| [TMP-03](#tmp-03) | temporal | semántica | info | Retraso adjudicación → formalización (días) por fuente |
| [TMP-04](#tmp-04) | temporal | estructural | pass | Versiones: last_updated >= first_seen_updated |
| [SEM-01](#sem-01) | semántica | semántica | info | Importes: nulos, ≤0, con IVA < sin IVA, adjudicado > 3× presupuesto |
| [SEM-02](#sem-02) | semántica | semántica | info | Estado del expediente vs. adjudicaciones (ADJ/RES sin adjudicación; PUB con adjudicación) |
| [SEM-03](#sem-03) | semántica | semántica | info | Contratos menores por encima del umbral legal (sin IVA) |
| [SEM-04](#sem-04) | semántica | estructural | pass | Validación pydantic: filas rechazadas (tabla ausente = 0 rechazos) |
| [SEM-05](#sem-05) | semántica | semántica | info | Ámbito: procesos por clase y combinación de señales |
| [SEM-06](#sem-06) | semántica | semántica | info | Importe repetido en todas las adjudicaciones de un proceso (no sumable) |
| [SEM-07](#sem-07) | semántica | semántica | info | Totales ingenuos de importes comunicados en fase 1 vs. sin repetición de importe por proceso |
| [DUP-04](#dup-04) | duplicados | semántica | info | Adjudicaciones idénticas incluido el proveedor (TenderResult repetido en origen) |
| [CNT-06](#cnt-06) | recuentos | semántica | info | Adjudicaciones efectivas (con adjudicatario) vs. resultados sin adjudicación |
| [TMP-05](#tmp-05) | temporal | semántica | info | first_publication_date: fin de plazo anterior a la 'primera publicación' (defecto de derivación) |
| [COV-01](#cov-01) | cobertura | semántica | info | Cobertura temporal: procesos por fuente y año (año = adjudicación más temprana; si no, 1.ª versión) |
| [COV-02](#cov-02) | cobertura | semántica | info | Cobertura temporal de registros RAW (versiones) por fuente y año de 'updated' |
| [COV-03](#cov-03) | cobertura | semántica | info | Órganos activos por fuente y año |
| [COV-04](#cov-04) | cobertura | semántica | info | Órganos con huecos: activos en año N-1 y N+1 pero sin procesos en N (PLACSP licitaciones+menores) |
| [COV-05](#cov-05) | cobertura | semántica | info | Cobertura por tipo de contrato (etiqueta oficial CODICE cuando existe) |
| [COV-06](#cov-06) | cobertura | semántica | info | Cobertura por procedimiento (etiqueta oficial CODICE cuando existe) |
| [COV-07](#cov-07) | cobertura | semántica | info | Contratos menores: adjudicaciones por año y fuente (año de adjudicación) |
| [COV-08](#cov-08) | cobertura | semántica | info | Cobertura de campos clave (% no nulo) por fuente |
| [COV-09](#cov-09) | cobertura | semántica | info | Cobertura de campos en adjudicaciones (% no nulo) por fuente |
| [COV-10](#cov-10) | cobertura | semántica | info | Cobertura documental: procesos con referencias a documentos (no descargados) |
| [JXC-01](#jxc-01) | cobertura | estructural | pass | Nivel 1 — entrada: entry_id de la XML Junta presentes en agregación |
| [JXC-02](#jxc-02) | cobertura | estructural | info | Nivel 2 — versión: pares (entry_id, updated) de la XML Junta presentes en agregación |
| [JXC-03](#jxc-03) | cobertura | semántica | info | Nivel 3 — contenido: para la misma versión, ¿el registro parseado es idéntico? |
| [JXC-04](#jxc-04) | cobertura | estructural | info | Inverso: entradas Junta de agregación (enlace juntadeandalucia.es) ausentes en la XML Junta, por año de updated |
| [TED-01](#ted-01) | ted | estructural | info | Denominadores: procesos PLACSP, con UUID TED, con coincidencia (procedure-identifier / notice-identifier) |
| [TED-02](#ted-02) | ted | semántica | info | Denominador relevante: procesos SARA (OverThreshold) — solo esos deben ir a TED |
| [TED-03](#ted-03) | ted | semántica | info | Cobertura temporal del UUID y de la coincidencia (año de 1.ª versión del proceso) |
| [TED-04](#ted-04) | ted | semántica | info | Falsos positivos (UUID coincide): coherencia de nº expediente y de identificador del órgano |
| [TED-05](#ted-05) | ted | semántica | info | Falsos negativos del UUID: pares alta confianza (órgano + expediente) sin UUID coincidente |
| [TED-06](#ted-06) | ted | semántica | info | Anuncios TED ES61 enlazados a algún proceso, por año (cobertura inversa) |

## CNT-01
**Filas por tabla del modelo procesado** — recuentos · estructural · estado: `info`

```sql
SELECT 'processes' AS tabla, count(*) AS filas FROM processes UNION ALL SELECT 'awards' AS tabla, count(*) AS filas FROM awards UNION ALL SELECT 'award_suppliers' AS tabla, count(*) AS filas FROM award_suppliers UNION ALL SELECT 'contracts' AS tabla, count(*) AS filas FROM contracts UNION ALL SELECT 'lots' AS tabla, count(*) AS filas FROM lots UNION ALL SELECT 'contract_events' AS tabla, count(*) AS filas FROM contract_events UNION ALL SELECT 'documents' AS tabla, count(*) AS filas FROM documents UNION ALL SELECT 'organizations' AS tabla, count(*) AS filas FROM organizations UNION ALL SELECT 'suppliers' AS tabla, count(*) AS filas FROM suppliers UNION ALL SELECT 'entity_identifiers' AS tabla, count(*) AS filas FROM entity_identifiers UNION ALL SELECT 'entry_versions' AS tabla, count(*) AS filas FROM entry_versions UNION ALL SELECT 'ted_notices' AS tabla, count(*) AS filas FROM ted_notices
```

| tabla | filas |
|---|---|
| lots | 158319 |
| processes | 1563950 |
| awards | 1738938 |
| award_suppliers | 1681561 |
| contracts | 886011 |
| contract_events | 3785647 |
| documents | 1651009 |
| organizations | 4048 |
| suppliers | 131771 |
| entity_identifiers | 99837 |
| entry_versions | 2463776 |
| ted_notices | 71211 |

## CNT-02
**Procesos, adjudicaciones y contratos por fuente y ámbito** — recuentos · estructural · estado: `info`

```sql
SELECT p.source_id, p.scope_class, count(DISTINCT p.process_id) procesos, count(DISTINCT a.award_id) adjudicaciones, count(DISTINCT c.contract_key) contratos FROM processes p LEFT JOIN awards a USING (process_id) LEFT JOIN contracts c ON c.award_id = a.award_id GROUP BY ALL ORDER BY 1, 2
```

| source_id | scope_class | procesos | adjudicaciones | contratos |
|---|---|---|---|---|
| junta_licitaciones | andalusian_buyer | 27639 | 61619 | 0 |
| junta_menores | junta_platform | 797604 | 797606 | 605557 |
| placsp_agregacion | andalusian_buyer | 61804 | 122244 | 48111 |
| placsp_agregacion | execution_only | 12 | 16 | 4 |
| placsp_cpm | andalusian_buyer | 463 | 0 | 0 |
| placsp_encargos | andalusian_buyer | 873 | 873 | 0 |
| placsp_encargos | execution_only | 285 | 285 | 0 |
| placsp_licitaciones | andalusian_buyer | 171837 | 234421 | 173679 |
| placsp_licitaciones | execution_only | 22093 | 32854 | 24045 |
| placsp_menores | andalusian_buyer | 393666 | 400400 | 29320 |
| placsp_menores | execution_only | 87674 | 88620 | 5295 |

## CNT-03
**Totales comunicados en fase 1 (1,56 M / 1,74 M / 886 k) vs. medidos** — recuentos · estructural · estado: `pass`

```sql
SELECT (SELECT count(*) FROM processes) procesos, (SELECT count(*) FROM awards) adjudicaciones, (SELECT count(*) FROM contracts) contratos, (SELECT count(*) FROM processes WHERE scope_class <> 'execution_only') procesos_ambito_andaluz
```

| procesos | adjudicaciones | contratos | procesos_ambito_andaluz |
|---|---|---|---|
| 1563950 | 1738938 | 886011 | 1453886 |

## CNT-04
**Qué significa 'contrato': contratos con nº o fecha de formalización, por fuente** — recuentos · semántica · estado: `info`

> En el modelo, un 'contrato' es una adjudicación con nº de contrato o fecha de formalización; no es un registro de contrato independiente.

```sql
SELECT p.source_id, count(*) contratos, count(c.contract_id_raw) con_numero, count(c.issue_date) con_fecha_formalizacion FROM contracts c JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 2 DESC
```

| source_id | contratos | con_numero | con_fecha_formalizacion |
|---|---|---|---|
| junta_menores | 605557 | 0 | 605557 |
| placsp_licitaciones | 197724 | 182400 | 194963 |
| placsp_agregacion | 48115 | 48112 | 48115 |
| placsp_menores | 34615 | 31000 | 34160 |

## CNT-05
**Adjudicaciones por código de resultado (¿todas son adjudicaciones efectivas?)** — recuentos · semántica · estado: `info`

> Códigos CODICE 3/4/5/6/7 = desierto/desistimiento/renuncia: son resultados, no adjudicaciones a un proveedor.

```sql
SELECT p.source_id, a.result_code, count(*) n FROM awards a JOIN processes p USING (process_id) GROUP BY ALL ORDER BY 1, 3 DESC
```

| source_id | result_code | n |
|---|---|---|
| junta_licitaciones | 9 | 40329 |
| junta_licitaciones | 8 | 13820 |
| junta_licitaciones | 3 | 4845 |
| junta_licitaciones | 4 | 2520 |
| junta_licitaciones | 5 | 105 |
| junta_menores | Resuelto | 488015 |
| junta_menores | Resuelta | 270890 |
| junta_menores | Adjudicado | 38655 |
| junta_menores | Evaluación | 35 |
| junta_menores | Borrador | 6 |
| junta_menores | Suspendido | 3 |
| junta_menores | Publicada - convocat | 1 |
| junta_menores | Anulado | 1 |
| placsp_agregacion | 9 | 91891 |
| placsp_agregacion | 8 | 17764 |
| placsp_agregacion | 3 | 9263 |
| placsp_agregacion | 4 | 3179 |
| placsp_agregacion | 5 | 163 |
| placsp_encargos | 11 | 1158 |
| placsp_licitaciones | 8 | 131182 |
| placsp_licitaciones | 9 | 102774 |
| placsp_licitaciones | 3 | 28334 |
| placsp_licitaciones | 4 | 4102 |
| placsp_licitaciones | 5 | 840 |
| placsp_licitaciones | 2 | 27 |

… 33 filas en total (ver CSV).

## INT-01
**Unicidad de claves primarias** — integridad · estructural · estado: `pass`

```sql
SELECT 'processes.process_id' k, count(*) - count(DISTINCT process_id) dup FROM processes UNION ALL SELECT 'awards.award_id', count(*) - count(DISTINCT award_id) FROM awards UNION ALL SELECT 'contracts.contract_key', count(*) - count(DISTINCT contract_key) FROM contracts UNION ALL SELECT 'organizations.org_key', count(*) - count(DISTINCT org_key) FROM organizations UNION ALL SELECT 'suppliers.supplier_key', count(*) - count(DISTINCT supplier_key) FROM suppliers UNION ALL SELECT 'award_suppliers(award_id,position)', count(*) - count(DISTINCT (award_id, position)) FROM award_suppliers UNION ALL SELECT 'processes(source_id,entry_id)', count(*) - count(DISTINCT (source_id, entry_id)) FROM processes UNION ALL SELECT 'lots(process_id,lot_id)', count(*) - count(DISTINCT (process_id, lot_id)) FROM lots
```

| k | dup |
|---|---|
| organizations.org_key | 0 |
| contracts.contract_key | 0 |
| lots(process_id,lot_id) | 0 |
| awards.award_id | 0 |
| suppliers.supplier_key | 0 |
| processes.process_id | 0 |
| award_suppliers(award_id,position) | 0 |
| processes(source_id,entry_id) | 0 |

## INT-02
**Hash de process_id: colisiones (mismo id, distinto entry_id)** — integridad · estructural · estado: `pass`

```sql
SELECT count(*) FROM (SELECT process_id FROM processes GROUP BY 1 HAVING count(DISTINCT entry_id) > 1)
```

| count_star() |
|---|
| 0 |

## INT-03
**Huérfanos: hijos sin padre (integridad referencial)** — integridad · estructural · estado: `pass`

```sql
SELECT 'awards→processes' rel, count(*) n FROM awards a ANTI JOIN processes p USING (process_id) UNION ALL SELECT 'award_suppliers→awards', count(*) FROM award_suppliers s ANTI JOIN awards a USING (award_id) UNION ALL SELECT 'contracts→awards', count(*) FROM contracts c ANTI JOIN awards a USING (award_id) UNION ALL SELECT 'lots→processes', count(*) FROM lots l ANTI JOIN processes p USING (process_id) UNION ALL SELECT 'contract_events→processes', count(*) FROM contract_events e ANTI JOIN processes p USING (process_id) UNION ALL SELECT 'documents→processes', count(*) FROM documents d ANTI JOIN processes p USING (process_id) UNION ALL SELECT 'award_suppliers.supplier_key→suppliers', count(*) FROM award_suppliers s WHERE s.supplier_key IS NOT NULL AND s.supplier_key NOT IN (SELECT supplier_key FROM suppliers) UNION ALL SELECT 'processes.buyer_org_key→organizations', count(*) FROM processes p WHERE p.buyer_org_key IS NOT NULL AND p.buyer_org_key NOT IN (SELECT org_key FROM organizations) UNION ALL SELECT 'entity_identifiers→entidades', count(*) FROM entity_identifiers e WHERE e.entity_key NOT IN (SELECT org_key FROM organizations UNION SELECT supplier_key FROM suppliers) UNION ALL SELECT 'processes→entry_versions (latest)', count(*) FROM processes p ANTI JOIN (SELECT source_id, entry_id FROM entry_versions WHERE is_latest) v ON v.source_id=p.source_id AND v.entry_id=p.entry_id
```

| rel | n |
|---|---|
| lots→processes | 0 |
| awards→processes | 0 |
| contract_events→processes | 0 |
| contracts→awards | 0 |
| award_suppliers→awards | 0 |
| documents→processes | 0 |
| award_suppliers.supplier_key→suppliers | 0 |
| processes.buyer_org_key→organizations | 0 |
| entity_identifiers→entidades | 0 |
| processes→entry_versions (latest) | 0 |

## INT-04
**Padres sin hijos esperados (procesos sin órgano / adjudicaciones sin proveedor clave)** — integridad · estructural · estado: `info`

```sql
SELECT source_id, count(*) procesos, count(*) FILTER (buyer_org_key IS NULL) sin_organo, count(*) FILTER (n_awards = 0) sin_adjudicacion FROM processes WHERE scope_class <> 'execution_only' GROUP BY 1 ORDER BY 1
```

| source_id | procesos | sin_organo | sin_adjudicacion |
|---|---|---|---|
| junta_licitaciones | 27639 | 0 | 3210 |
| junta_menores | 797604 | 0 | 0 |
| placsp_agregacion | 61804 | 0 | 4362 |
| placsp_cpm | 463 | 0 | 463 |
| placsp_encargos | 873 | 0 | 0 |
| placsp_licitaciones | 171837 | 0 | 18729 |
| placsp_menores | 393666 | 0 | 0 |

## INT-05
**Contadores denormalizados coherentes (n_awards, n_lots, n_suppliers)** — integridad · estructural · estado: `pass`

```sql
WITH a AS (SELECT process_id, count(*) n FROM awards GROUP BY 1), l AS (SELECT process_id, count(*) n FROM lots GROUP BY 1), s AS (SELECT award_id, count(*) n FROM award_suppliers GROUP BY 1) SELECT (SELECT count(*) FROM processes p LEFT JOIN a USING (process_id) WHERE p.n_awards <> coalesce(a.n,0)) n_awards_mal, (SELECT count(*) FROM processes p LEFT JOIN l USING (process_id) WHERE p.n_lots <> coalesce(l.n,0)) n_lots_mal, (SELECT count(*) FROM awards x LEFT JOIN s USING (award_id) WHERE x.n_suppliers <> coalesce(s.n,0)) n_suppliers_mal
```

| n_awards_mal | n_lots_mal | n_suppliers_mal |
|---|---|---|
| 0 | 0 | 0 |

## INT-06
**Linaje: exactamente una versión 'latest' por entrada CODICE** — integridad · estructural · estado: `pass`

```sql
SELECT source_id, count(*) entradas_con_latest_distinto_de_1 FROM ( SELECT source_id, entry_id, sum(is_latest::int) k FROM entry_versions WHERE source_id <> 'junta_menores' GROUP BY 1, 2 HAVING k <> 1) GROUP BY 1
```

| source_id | entradas_con_latest_distinto_de_1 |
|---|---|

## INT-07
**Procedencia: toda fila de processes apunta a un RAW existente con el hash declarado** — integridad · estructural · estado: `pass`

```sql
SELECT count(*) procesos, count(DISTINCT prov_raw_path) ficheros_raw_referenciados, count(*) FILTER (prov_raw_sha256 IS NULL OR length(prov_raw_sha256) <> 64) hash_invalido FROM processes
```

| procesos | ficheros_raw_referenciados | hash_invalido |
|---|---|---|
| 1563950 | 90 | 0 |

## DUP-01
**Posibles duplicados dentro de una fuente: mismo órgano + nº expediente + título** — duplicados · semántica · estado: `info`

> Distintas entry_id con el mismo expediente: republicaciones, lotes publicados como expedientes o errores. No se fusionan.

```sql
SELECT source_id, count(*) grupos, sum(k) procesos_implicados FROM ( SELECT source_id, buyer_org_key, upper(folder_id) f, lower(title) t, count(*) k FROM processes WHERE scope_class <> 'execution_only' AND folder_id IS NOT NULL GROUP BY ALL HAVING count(*) > 1) GROUP BY 1 ORDER BY 2 DESC
```

| source_id | grupos | procesos_implicados |
|---|---|---|
| junta_menores | 5659 | 11369 |
| placsp_agregacion | 685 | 2133 |
| junta_licitaciones | 279 | 1322 |
| placsp_menores | 160 | 320 |
| placsp_licitaciones | 112 | 224 |

## DUP-02
**Mismo expediente publicado en dos feeds (entre fuentes)** — duplicados · semántica · estado: `info`

```sql
WITH k AS (SELECT DISTINCT source_id, upper(trim(folder_id)) f, lower(trim(buyer_name_raw)) b FROM processes WHERE folder_id IS NOT NULL AND scope_class <> 'execution_only') SELECT a.source_id s1, b.source_id s2, count(*) n FROM k a JOIN k b ON a.f=b.f AND a.b=b.b AND a.source_id<b.source_id GROUP BY ALL ORDER BY 3 DESC
```

| s1 | s2 | n |
|---|---|---|
| junta_licitaciones | placsp_agregacion | 25671 |
| placsp_licitaciones | placsp_menores | 30 |
| placsp_cpm | placsp_licitaciones | 23 |
| junta_licitaciones | junta_menores | 13 |
| junta_menores | placsp_agregacion | 13 |
| placsp_encargos | placsp_licitaciones | 6 |
| placsp_encargos | placsp_menores | 2 |
| junta_menores | placsp_menores | 1 |

## DUP-03
**Adjudicaciones idénticas repetidas dentro de un proceso** — duplicados · estructural · estado: `info`

```sql
SELECT count(*) grupos, sum(k-1) filas_sobrantes FROM ( SELECT process_id, lot_id, result_code, awarded_tax_exclusive, award_date, contract_id_raw, count(*) k FROM awards GROUP BY ALL HAVING count(*) > 1)
```

| grupos | filas_sobrantes |
|---|---|
| 4156 | 17554 |

## TMP-01
**Fechas fuera de rango plausible (antes de 2000 o en el futuro)** — temporal · semántica · estado: `info`

```sql
SELECT p.source_id, count(*) FILTER (a.award_date < DATE '2000-01-01') adj_antes_2000, count(*) FILTER (a.award_date > DATE '2026-12-08') adj_futuro, count(*) FILTER (a.contract_issue_date < DATE '2000-01-01') form_antes_2000, count(*) FILTER (a.contract_issue_date > DATE '2026-12-08') form_futuro FROM awards a JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1
```

| source_id | adj_antes_2000 | adj_futuro | form_antes_2000 | form_futuro |
|---|---|---|---|---|
| junta_licitaciones | 0 | 0 | 0 | 0 |
| junta_menores | 3 | 1 | 0 | 0 |
| placsp_agregacion | 0 | 0 | 8 | 0 |
| placsp_encargos | 2 | 0 | 0 | 0 |
| placsp_licitaciones | 54 | 0 | 213 | 10 |
| placsp_menores | 1430 | 0 | 26 | 0 |

## TMP-02
**Orden de eventos: formalización < adjudicación; adjudicación < fin de plazo de ofertas** — temporal · semántica · estado: `info`

```sql
SELECT p.source_id, count(*) adjudicaciones, count(*) FILTER (a.contract_issue_date < a.award_date) formalizacion_antes_adjudicacion, count(*) FILTER (a.award_date < p.tender_deadline_date) adjudicacion_antes_fin_plazo, count(*) FILTER (p.tender_deadline_date < p.first_publication_date) fin_plazo_antes_publicacion FROM awards a JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1
```

| source_id | adjudicaciones | formalizacion_antes_adjudicacion | adjudicacion_antes_fin_plazo | fin_plazo_antes_publicacion |
|---|---|---|---|---|
| junta_licitaciones | 61619 | 0 | 0 | 39558 |
| junta_menores | 797606 | 31 | 0 | 0 |
| placsp_agregacion | 122260 | 0 | 0 | 44255 |
| placsp_encargos | 1158 | 0 | 0 | 0 |
| placsp_licitaciones | 267275 | 1692 | 2729 | 27564 |
| placsp_menores | 489020 | 352 | 5164 | 55617 |

## TMP-03
**Retraso adjudicación → formalización (días) por fuente** — temporal · semántica · estado: `info`

```sql
SELECT p.source_id, count(*) n, median(datediff('day', a.award_date, a.contract_issue_date)) mediana, quantile_cont(datediff('day', a.award_date, a.contract_issue_date), 0.95) p95, count(*) FILTER (datediff('day', a.award_date, a.contract_issue_date) > 365) mas_de_1_ano FROM awards a JOIN processes p USING (process_id) WHERE a.award_date IS NOT NULL AND a.contract_issue_date IS NOT NULL GROUP BY 1 ORDER BY 1
```

| source_id | n | mediana | p95 | mas_de_1_ano |
|---|---|---|---|---|
| junta_menores | 386561 | 0.0 | 0.0 | 21 |
| placsp_licitaciones | 191477 | 11.0 | 50.0 | 341 |
| placsp_menores | 34160 | 0.0 | 17.0 | 17 |

## TMP-04
**Versiones: last_updated >= first_seen_updated** — temporal · estructural · estado: `pass`

```sql
SELECT count(*) FROM processes WHERE last_updated < first_seen_updated
```

| count_star() |
|---|
| 0 |

## SEM-01
**Importes: nulos, ≤0, con IVA < sin IVA, adjudicado > 3× presupuesto** — semántica · semántica · estado: `info`

```sql
SELECT p.source_id, count(*) n, count(*) FILTER (a.awarded_tax_exclusive IS NULL) nulo, count(*) FILTER (a.awarded_tax_exclusive <= 0) le_cero, count(*) FILTER (a.awarded_payable < a.awarded_tax_exclusive) con_iva_menor, count(*) FILTER (a.awarded_tax_exclusive > 3 * p.budget_tax_exclusive AND p.budget_tax_exclusive > 0) gt_3x_presupuesto, count(*) FILTER (a.awarded_tax_exclusive > 1e9) gt_1000M FROM awards a JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1
```

| source_id | n | nulo | le_cero | con_iva_menor | gt_3x_presupuesto | gt_1000M |
|---|---|---|---|---|---|---|
| junta_licitaciones | 61619 | 8284 | 0 | 0 | 58 | 90 |
| junta_menores | 797606 | 229 | 359 | 791 | 0 | 0 |
| placsp_agregacion | 122260 | 13669 | 0 | 0 | 67 | 90 |
| placsp_encargos | 1158 | 1158 | 0 | 0 | 0 | 0 |
| placsp_licitaciones | 267275 | 33255 | 12782 | 0 | 627 | 0 |
| placsp_menores | 489020 | 3569 | 1008 | 0 | 149 | 0 |

## SEM-02
**Estado del expediente vs. adjudicaciones (ADJ/RES sin adjudicación; PUB con adjudicación)** — semántica · semántica · estado: `info`

```sql
SELECT source_id, status_code, count(*) n, count(*) FILTER (n_awards = 0) sin_adjudicacion FROM processes WHERE source_id LIKE 'placsp%' OR source_id = 'junta_licitaciones' GROUP BY ALL HAVING count(*) > 50 ORDER BY 1, 3 DESC
```

| source_id | status_code | n | sin_adjudicacion |
|---|---|---|---|
| junta_licitaciones | RES | 20572 | 0 |
| junta_licitaciones | ADJ | 3857 | 0 |
| junta_licitaciones | EV | 1938 | 1938 |
| junta_licitaciones | PUB | 1202 | 1202 |
| junta_licitaciones | PRE | 70 | 70 |
| placsp_agregacion | RES | 53105 | 0 |
| placsp_agregacion | ADJ | 4348 | 0 |
| placsp_agregacion | EV | 2617 | 2617 |
| placsp_agregacion | PUB | 1596 | 1596 |
| placsp_agregacion | ANUL | 77 | 77 |
| placsp_agregacion | PRE | 73 | 73 |
| placsp_cpm | PUB | 429 | 429 |
| placsp_encargos | PUB | 1158 | 0 |
| placsp_licitaciones | RES | 145600 | 20 |
| placsp_licitaciones | ADJ | 28976 | 0 |
| placsp_licitaciones | PUB | 9079 | 9079 |
| placsp_licitaciones | EV | 8917 | 8915 |
| placsp_licitaciones | ANUL | 886 | 886 |
| placsp_licitaciones | PRE | 469 | 469 |
| placsp_menores | RES | 481161 | 0 |
| placsp_menores | ADJ | 179 | 0 |

## SEM-03
**Contratos menores por encima del umbral legal (sin IVA)** — semántica · semántica · estado: `info`

```sql
SELECT p.source_id, p.contract_type_code, count(*) n, count(*) FILTER (a.awarded_tax_exclusive > 15000) gt_15k, count(*) FILTER (a.awarded_tax_exclusive > 40000) gt_40k FROM awards a JOIN processes p USING (process_id) WHERE p.source_id IN ('placsp_menores','junta_menores') GROUP BY ALL HAVING count(*) > 1000 ORDER BY 1, 3 DESC
```

| source_id | contract_type_code | n | gt_15k | gt_40k |
|---|---|---|---|---|
| junta_menores | Suministros | 618492 | 477 | 58 |
| junta_menores | Servicios | 154588 | 636 | 90 |
| junta_menores | Obras | 18007 | 7416 | 122 |
| junta_menores | Privado | 6335 | 38 | 8 |
| placsp_menores | 2 | 242587 | 1183 | 96 |
| placsp_menores | 1 | 205526 | 1125 | 132 |
| placsp_menores | 3 | 29347 | 13572 | 157 |
| placsp_menores | 8 | 11214 | 303 | 42 |

## SEM-04
**Validación pydantic: filas rechazadas (tabla ausente = 0 rechazos)** — semántica · estructural · estado: `pass`

> normalize.py no escribe la tabla si no hay rechazos; _SUMMARY.json registra validation_errors.

```sql
SELECT 0 AS rechazos
```

| rechazos |
|---|
| 0 |

## SEM-05
**Ámbito: procesos por clase y combinación de señales** — semántica · semántica · estado: `info`

```sql
SELECT source_id, scope_class, and_hierarchy, and_buyer_postal, and_execution_nuts, and_source_platform, count(*) n FROM processes GROUP BY ALL ORDER BY 1, 7 DESC
```

| source_id | scope_class | and_hierarchy | and_buyer_postal | and_execution_nuts | and_source_platform | n |
|---|---|---|---|---|---|---|
| junta_licitaciones | andalusian_buyer | True | False | True | True | 27247 |
| junta_licitaciones | andalusian_buyer | True | False | False | True | 392 |
| junta_menores | junta_platform | False | False | True | True | 524922 |
| junta_menores | junta_platform | False | False | False | True | 272682 |
| placsp_agregacion | andalusian_buyer | True | False | True | True | 61124 |
| placsp_agregacion | andalusian_buyer | True | False | False | True | 680 |
| placsp_agregacion | execution_only | False | False | True | False | 12 |
| placsp_cpm | andalusian_buyer | True | True | False | False | 446 |
| placsp_cpm | andalusian_buyer | False | True | False | False | 17 |
| placsp_encargos | andalusian_buyer | True | True | True | False | 478 |
| placsp_encargos | execution_only | False | False | True | False | 285 |
| placsp_encargos | andalusian_buyer | True | True | False | False | 232 |
| placsp_encargos | andalusian_buyer | False | True | False | False | 141 |
| placsp_encargos | andalusian_buyer | False | True | True | False | 22 |
| placsp_licitaciones | andalusian_buyer | True | True | True | False | 98514 |
| placsp_licitaciones | andalusian_buyer | False | True | True | False | 66218 |
| placsp_licitaciones | execution_only | False | False | True | False | 22093 |
| placsp_licitaciones | andalusian_buyer | False | True | False | False | 6327 |
| placsp_licitaciones | andalusian_buyer | True | True | False | False | 769 |
| placsp_licitaciones | andalusian_buyer | True | False | False | False | 5 |
| placsp_licitaciones | andalusian_buyer | True | False | True | False | 4 |
| placsp_menores | andalusian_buyer | True | True | True | False | 286503 |
| placsp_menores | andalusian_buyer | False | True | True | False | 97089 |
| placsp_menores | execution_only | False | False | True | False | 87674 |
| placsp_menores | andalusian_buyer | True | False | True | False | 6239 |

## SEM-06
**Importe repetido en todas las adjudicaciones de un proceso (no sumable)** — semántica · semántica · estado: `info`

> Ej.: acuerdo marco 2020/660297 (Junta) repite 1.196.061.823,65 € en 90 lotes. Las sumas de importes de la fase 1 NO son válidas.

```sql
WITH g AS (SELECT process_id, count(*) n, count(DISTINCT awarded_tax_exclusive) d, max(awarded_tax_exclusive) mx, sum(awarded_tax_exclusive) s FROM awards WHERE awarded_tax_exclusive > 0 GROUP BY 1 HAVING count(*) > 1) SELECT p.source_id, count(*) procesos_multiadjudicacion, count(*) FILTER (d = 1) mismo_importe_en_todas, round(sum(s)/1e6) suma_ingenua_meur, round(sum(CASE WHEN d = 1 THEN mx ELSE s END)/1e6) suma_sin_repeticion_meur FROM g JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1
```

| source_id | procesos_multiadjudicacion | mismo_importe_en_todas | suma_ingenua_meur | suma_sin_repeticion_meur |
|---|---|---|---|---|
| junta_licitaciones | 3706 | 579 | 142086.0 | 25139.0 |
| junta_menores | 1 | 0 | 0.0 | 0.0 |
| placsp_agregacion | 6281 | 730 | 192280.0 | 73263.0 |
| placsp_licitaciones | 22161 | 1353 | 12095.0 | 10125.0 |
| placsp_menores | 2690 | 299 | 23.0 | 21.0 |

## SEM-07
**Totales ingenuos de importes comunicados en fase 1 vs. sin repetición de importe por proceso** — semántica · semántica · estado: `info`

```sql
WITH g AS (SELECT a.process_id, count(DISTINCT a.awarded_tax_exclusive) d, count(*) n, max(a.awarded_tax_exclusive) mx, sum(a.awarded_tax_exclusive) s FROM awards a WHERE a.awarded_tax_exclusive > 0 GROUP BY 1) SELECT p.source_id, round(sum(g.s)/1e6,1) ingenuo_meur, round(sum(CASE WHEN g.n > 1 AND g.d = 1 THEN g.mx ELSE g.s END)/1e6,1) corregido_meur FROM g JOIN processes p USING (process_id) WHERE p.scope_class <> 'execution_only' GROUP BY 1 ORDER BY 1
```

| source_id | ingenuo_meur | corregido_meur |
|---|---|---|
| junta_licitaciones | 150448.4 | 33501.7 |
| junta_menores | 6560.8 | 6560.8 |
| placsp_agregacion | 212572.9 | 93555.8 |
| placsp_licitaciones | 28104.0 | 27743.5 |
| placsp_menores | 1704.7 | 1703.5 |

## DUP-04
**Adjudicaciones idénticas incluido el proveedor (TenderResult repetido en origen)** — duplicados · semántica · estado: `info`

```sql
WITH x AS (SELECT a.process_id, a.lot_id, a.result_code, a.awarded_tax_exclusive, a.award_date, a.contract_id_raw, s.supplier_key, count(*) k FROM awards a LEFT JOIN award_suppliers s USING (award_id) GROUP BY ALL HAVING count(*) > 1) SELECT p.source_id, count(*) grupos, sum(k - 1) filas_repetidas FROM x JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 3 DESC
```

| source_id | grupos | filas_repetidas |
|---|---|---|
| placsp_licitaciones | 702 | 3615 |
| placsp_agregacion | 476 | 1873 |
| junta_licitaciones | 326 | 1045 |
| placsp_menores | 1 | 1 |
| junta_menores | 1 | 1 |

## CNT-06
**Adjudicaciones efectivas (con adjudicatario) vs. resultados sin adjudicación** — recuentos · semántica · estado: `info`

```sql
SELECT p.source_id, count(*) resultados, count(*) FILTER (a.result_code IN ('3','4','5','6','7') OR a.result_code IN ('Anulado','Borrador','Evaluación','Suspendido','Publicada - convocat')) sin_adjudicacion, count(*) FILTER (a.n_suppliers > 0 AND NOT (a.result_code IN ('3','4','5','6','7','Anulado','Borrador','Evaluación','Suspendido','Publicada - convocat'))) efectivas_con_proveedor FROM awards a JOIN processes p USING (process_id) GROUP BY 1 ORDER BY 1
```

| source_id | resultados | sin_adjudicacion | efectivas_con_proveedor |
|---|---|---|---|
| junta_licitaciones | 61619 | 7470 | 54149 |
| junta_menores | 797606 | 46 | 797049 |
| placsp_agregacion | 122260 | 12605 | 109655 |
| placsp_encargos | 1158 | 0 | 1158 |
| placsp_licitaciones | 267275 | 33277 | 233998 |
| placsp_menores | 489020 | 3569 | 485451 |

## TMP-05
**first_publication_date: fin de plazo anterior a la 'primera publicación' (defecto de derivación)** — temporal · semántica · estado: `info`

> first_publication_date se toma de los anuncios de la versión vigente; en agregación/Junta la fecha es la de republicación. Defecto del modelo (L-07).

```sql
SELECT source_id, count(*) n, count(*) FILTER (tender_deadline_date < first_publication_date) plazo_antes_publicacion, median(datediff('day', tender_deadline_date, first_publication_date)) mediana_dias FROM processes WHERE tender_deadline_date IS NOT NULL AND first_publication_date IS NOT NULL GROUP BY 1 ORDER BY 1
```

| source_id | n | plazo_antes_publicacion | mediana_dias |
|---|---|---|---|
| junta_licitaciones | 18120 | 10902 | 13.0 |
| placsp_agregacion | 29546 | 11916 | -14.0 |
| placsp_licitaciones | 173873 | 23127 | -15.0 |
| placsp_menores | 75940 | 54889 | 8.0 |

## COV-01
**Cobertura temporal: procesos por fuente y año (año = adjudicación más temprana; si no, 1.ª versión)** — cobertura · semántica · estado: `info`

> Años fuera de 2005–2027 corresponden a fechas erróneas en origen (ver TMP-01).

```sql
WITH aw AS (SELECT process_id, min(award_date) d FROM awards GROUP BY 1) PIVOT (SELECT p.source_id, coalesce(year(aw.d), year(try_cast(left(p.first_seen_updated,10) AS DATE)), try_cast(left(p.last_updated,4) AS INT)) y FROM processes p LEFT JOIN aw USING (process_id) WHERE p.scope_class <> 'execution_only') ON source_id USING count(*) GROUP BY y ORDER BY y
```

| y | junta_licitaciones | junta_menores | placsp_agregacion | placsp_cpm | placsp_encargos | placsp_licitaciones | placsp_menores |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 0 | 0 | 2 | 6 |
| 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| 16 | 0 | 0 | 0 | 0 | 0 | 3 | 0 |
| 17 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| 18 | 0 | 0 | 0 | 0 | 0 | 6 | 0 |
| 19 | 0 | 0 | 0 | 0 | 0 | 4 | 85 |
| 20 | 0 | 0 | 0 | 0 | 0 | 5 | 158 |
| 21 | 0 | 0 | 0 | 0 | 0 | 2 | 281 |
| 22 | 0 | 0 | 0 | 0 | 0 | 5 | 416 |
| 23 | 0 | 0 | 0 | 0 | 0 | 4 | 34 |
| 24 | 0 | 0 | 0 | 0 | 0 | 6 | 36 |
| 25 | 0 | 0 | 0 | 0 | 0 | 1 | 13 |
| 26 | 0 | 0 | 0 | 0 | 0 | 0 | 11 |
| 201 | 0 | 1 | 0 | 0 | 0 | 1 | 3 |
| 202 | 0 | 0 | 0 | 0 | 0 | 1 | 15 |
| 203 | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| 204 | 0 | 0 | 0 | 0 | 0 | 1 | 6 |
| 205 | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| 206 | 0 | 0 | 0 | 0 | 0 | 1 | 4 |
| 209 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| 218 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| 219 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| 222 | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| 223 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| 224 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |

… 59 filas en total (ver CSV).

## COV-02
**Cobertura temporal de registros RAW (versiones) por fuente y año de 'updated'** — cobertura · semántica · estado: `info`

```sql
PIVOT (SELECT source_id, left(updated,4) y FROM idx WHERE kind='entry' AND (and_hierarchy OR and_buyer_postal OR and_execution_nuts OR coalesce(and_source_platform,false))) ON source_id USING count(*) GROUP BY y ORDER BY y
```

| y | junta_licitaciones | placsp_agregacion | placsp_cpm | placsp_encargos | placsp_licitaciones | placsp_menores |
|---|---|---|---|---|---|---|
| 2012 | 0 | 0 | 0 | 0 | 1475 | 0 |
| 2013 | 0 | 0 | 0 | 0 | 2509 | 0 |
| 2014 | 0 | 0 | 0 | 0 | 2624 | 0 |
| 2015 | 0 | 0 | 0 | 0 | 3943 | 0 |
| 2016 | 0 | 0 | 0 | 0 | 7060 | 0 |
| 2017 | 0 | 0 | 0 | 0 | 10791 | 0 |
| 2018 | 16240 | 16590 | 0 | 0 | 22749 | 17691 |
| 2019 | 27103 | 27142 | 0 | 0 | 39185 | 31127 |
| 2020 | 27046 | 27117 | 0 | 0 | 41880 | 32930 |
| 2021 | 32943 | 32968 | 0 | 54 | 54560 | 41987 |
| 2022 | 29251 | 29281 | 168 | 238 | 70883 | 54747 |
| 2023 | 12012 | 41243 | 178 | 323 | 106764 | 62175 |
| 2024 | 0 | 31664 | 193 | 295 | 112384 | 79913 |
| 2025 | 0 | 35667 | 185 | 309 | 127660 | 85277 |
| 2026 | 0 | 44958 | 84 | 285 | 124641 | 97678 |

## COV-03
**Órganos activos por fuente y año** — cobertura · semántica · estado: `info`

```sql
WITH aw AS (SELECT process_id, min(award_date) d FROM awards GROUP BY 1) PIVOT (SELECT p.source_id, p.buyer_org_key, coalesce(year(aw.d), try_cast(left(p.last_updated,4) AS INT)) y FROM processes p LEFT JOIN aw USING (process_id) WHERE p.scope_class <> 'execution_only' AND coalesce(year(aw.d), try_cast(left(p.last_updated,4) AS INT)) BETWEEN 2012 AND 2026) ON source_id USING count(DISTINCT buyer_org_key) GROUP BY y ORDER BY y
```

| y | junta_licitaciones | junta_menores | placsp_agregacion | placsp_cpm | placsp_encargos | placsp_licitaciones | placsp_menores |
|---|---|---|---|---|---|---|---|
| 2012 | 0 | 0 | 0 | 0 | 0 | 73 | 1 |
| 2013 | 0 | 0 | 0 | 0 | 1 | 88 | 0 |
| 2014 | 0 | 0 | 0 | 0 | 0 | 104 | 0 |
| 2015 | 0 | 0 | 0 | 0 | 0 | 133 | 0 |
| 2016 | 0 | 1 | 0 | 0 | 0 | 173 | 5 |
| 2017 | 0 | 19 | 0 | 0 | 0 | 229 | 14 |
| 2018 | 161 | 234 | 161 | 0 | 0 | 713 | 96 |
| 2019 | 207 | 208 | 207 | 0 | 1 | 924 | 145 |
| 2020 | 171 | 228 | 171 | 0 | 0 | 933 | 400 |
| 2021 | 238 | 305 | 237 | 0 | 19 | 978 | 516 |
| 2022 | 303 | 291 | 288 | 27 | 33 | 1038 | 590 |
| 2023 | 200 | 227 | 274 | 21 | 41 | 1032 | 617 |
| 2024 | 0 | 242 | 209 | 28 | 42 | 1052 | 680 |
| 2025 | 0 | 247 | 190 | 33 | 37 | 1105 | 704 |
| 2026 | 0 | 243 | 198 | 25 | 30 | 1129 | 659 |

## COV-04
**Órganos con huecos: activos en año N-1 y N+1 pero sin procesos en N (PLACSP licitaciones+menores)** — cobertura · semántica · estado: `info`

```sql
WITH aw AS (SELECT process_id, min(award_date) d FROM awards GROUP BY 1), y AS (SELECT DISTINCT p.buyer_org_key o, coalesce(year(aw.d), try_cast(left(p.last_updated,4) AS INT)) y FROM processes p LEFT JOIN aw USING (process_id) WHERE p.scope_class <> 'execution_only' AND p.source_id IN ('placsp_licitaciones','placsp_menores')) SELECT a.y + 1 AS anio_sin_datos, count(*) organos_con_hueco FROM y a JOIN y c ON a.o = c.o AND c.y = a.y + 2 WHERE NOT EXISTS (SELECT 1 FROM y b WHERE b.o = a.o AND b.y = a.y + 1) AND a.y BETWEEN 2016 AND 2024 GROUP BY 1 ORDER BY 1
```

| anio_sin_datos | organos_con_hueco |
|---|---|
| 2017 | 12 |
| 2018 | 13 |
| 2019 | 33 |
| 2020 | 48 |
| 2021 | 52 |
| 2022 | 40 |
| 2023 | 32 |
| 2024 | 42 |
| 2025 | 35 |

## COV-05
**Cobertura por tipo de contrato (etiqueta oficial CODICE cuando existe)** — cobertura · semántica · estado: `info`

```sql
WITH cl AS (SELECT code, label FROM read_parquet('/Users/andres/Documents/lo publico/data/derived/v3/processed/codelists.parquet') WHERE list='ContractCode') SELECT p.source_id, coalesce(cl.label, p.contract_type_code, '(nulo)') tipo, count(*) n FROM processes p LEFT JOIN cl ON cl.code = p.contract_type_code WHERE p.scope_class <> 'execution_only' GROUP BY ALL ORDER BY 1, 3 DESC
```

| source_id | tipo | n |
|---|---|---|
| junta_licitaciones | Servicios | 15018 |
| junta_licitaciones | Suministros | 7011 |
| junta_licitaciones | Obras | 3209 |
| junta_licitaciones | Patrimonial | 1398 |
| junta_licitaciones | Privado | 621 |
| junta_licitaciones | Administrativo especial | 377 |
| junta_licitaciones | Gestión de Servicios Públicos | 3 |
| junta_licitaciones | Colaboración entre el sector público y sector privado | 1 |
| junta_licitaciones | (nulo) | 1 |
| junta_menores | Suministros | 618492 |
| junta_menores | Servicios | 154586 |
| junta_menores | Obras | 18007 |
| junta_menores | Privado | 6335 |
| junta_menores | Patrimoniales | 140 |
| junta_menores | Arrendamiento | 29 |
| junta_menores | Administrativo especial | 9 |
| junta_menores | Concesión de Servicios | 5 |
| junta_menores | Concesión de obras | 1 |
| placsp_agregacion | Servicios | 30352 |
| placsp_agregacion | Suministros | 20301 |
| placsp_agregacion | Obras | 7026 |
| placsp_agregacion | Privado | 1792 |
| placsp_agregacion | Patrimonial | 1622 |
| placsp_agregacion | Administrativo especial | 572 |
| placsp_agregacion | Concesión de Servicios | 133 |

… 64 filas en total (ver CSV).

## COV-06
**Cobertura por procedimiento (etiqueta oficial CODICE cuando existe)** — cobertura · semántica · estado: `info`

```sql
WITH cl AS (SELECT code, label FROM read_parquet('/Users/andres/Documents/lo publico/data/derived/v3/processed/codelists.parquet') WHERE list='SyndicationTenderingProcessCode') SELECT p.source_id, coalesce(cl.label, p.procedure_code, '(nulo)') procedimiento, count(*) n FROM processes p LEFT JOIN cl ON cl.code = p.procedure_code WHERE p.scope_class <> 'execution_only' GROUP BY ALL ORDER BY 1, 3 DESC
```

| source_id | procedimiento | n |
|---|---|---|
| junta_licitaciones | Abierto | 9461 |
| junta_licitaciones | Abierto simplificado | 7624 |
| junta_licitaciones | Derivado de acuerdo marco | 6550 |
| junta_licitaciones | Negociado sin publicidad | 2602 |
| junta_licitaciones | Otros | 1097 |
| junta_licitaciones | Basado en un sistema dinámico de adquisición | 122 |
| junta_licitaciones | Licitación con negociación | 67 |
| junta_licitaciones | (nulo) | 66 |
| junta_licitaciones | Negociado con publicidad | 26 |
| junta_licitaciones | Restringido | 22 |
| junta_licitaciones | Concurso de proyectos | 2 |
| junta_menores | MENOR | 797604 |
| placsp_agregacion | Abierto | 23571 |
| placsp_agregacion | Otros | 13713 |
| placsp_agregacion | Abierto simplificado | 10334 |
| placsp_agregacion | Derivado de acuerdo marco | 9065 |
| placsp_agregacion | Negociado sin publicidad | 4755 |
| placsp_agregacion | Basado en un sistema dinámico de adquisición | 122 |
| placsp_agregacion | Restringido | 80 |
| placsp_agregacion | Licitación con negociación | 69 |
| placsp_agregacion | (nulo) | 66 |
| placsp_agregacion | Negociado con publicidad | 26 |
| placsp_agregacion | Concurso de proyectos | 2 |
| placsp_agregacion | Diálogo competitivo | 1 |
| placsp_cpm | Abierto | 234 |

… 46 filas en total (ver CSV).

## COV-07
**Contratos menores: adjudicaciones por año y fuente (año de adjudicación)** — cobertura · semántica · estado: `info`

```sql
PIVOT (SELECT p.source_id, year(a.award_date) y FROM awards a JOIN processes p USING (process_id) WHERE p.source_id IN ('placsp_menores','junta_menores') AND p.scope_class <> 'execution_only' AND year(a.award_date) BETWEEN 2016 AND 2026) ON source_id USING count(*) GROUP BY y ORDER BY y
```

| y | junta_menores | placsp_menores |
|---|---|---|
| 2016 | 1 | 11 |
| 2017 | 42 | 62 |
| 2018 | 26095 | 1743 |
| 2019 | 25474 | 4069 |
| 2020 | 24376 | 9952 |
| 2021 | 26622 | 39339 |
| 2022 | 69815 | 54796 |
| 2023 | 101321 | 61248 |
| 2024 | 116296 | 76367 |
| 2025 | 124805 | 85053 |
| 2026 | 63759 | 66666 |

## COV-08
**Cobertura de campos clave (% no nulo) por fuente** — cobertura · semántica · estado: `info`

```sql
SELECT p.source_id, count(*) procesos, round(100*avg((p.buyer_org_key NOT LIKE 'org:name:%')::int),1) organo_con_id, round(100*avg((p.cpv_main IS NOT NULL)::int),1) cpv, round(100*avg((p.execution_nuts IS NOT NULL)::int),1) nuts, round(100*avg((p.budget_tax_exclusive IS NOT NULL)::int),1) presupuesto, round(100*avg((p.procedure_code IS NOT NULL)::int),1) procedimiento, round(100*avg((p.ted_uuid IS NOT NULL)::int),1) uuid_ted FROM processes p WHERE p.scope_class <> 'execution_only' GROUP BY 1 ORDER BY 1
```

| source_id | procesos | organo_con_id | cpv | nuts | presupuesto | procedimiento | uuid_ted |
|---|---|---|---|---|---|---|---|
| junta_licitaciones | 27639 | 0.0 | 100.0 | 99.8 | 100.0 | 99.8 | 0.0 |
| junta_menores | 797604 | 0.0 | 0.0 | 66.0 | 0.0 | 100.0 | 0.0 |
| placsp_agregacion | 61804 | 51.4 | 100.0 | 99.9 | 100.0 | 99.9 | 6.6 |
| placsp_cpm | 463 | 100.0 | 65.7 | 0.0 | 0.0 | 63.5 | 0.0 |
| placsp_encargos | 873 | 100.0 | 41.0 | 95.4 | 100.0 | 0.0 | 0.0 |
| placsp_licitaciones | 171837 | 99.7 | 98.0 | 99.9 | 100.0 | 100.0 | 4.2 |
| placsp_menores | 393666 | 98.4 | 42.6 | 100.0 | 100.0 | 100.0 | 0.0 |

## COV-09
**Cobertura de campos en adjudicaciones (% no nulo) por fuente** — cobertura · semántica · estado: `info`

```sql
SELECT p.source_id, count(*) adjudicaciones, round(100*avg((a.award_date IS NOT NULL)::int),1) fecha_adj, round(100*avg((a.contract_issue_date IS NOT NULL)::int),1) fecha_form, round(100*avg((a.awarded_tax_exclusive IS NOT NULL)::int),1) importe, round(100*avg((a.n_suppliers > 0)::int),1) con_proveedor, round(100*avg((a.received_tender_quantity IS NOT NULL)::int),1) n_ofertas FROM awards a JOIN processes p USING (process_id) WHERE p.scope_class <> 'execution_only' GROUP BY 1 ORDER BY 1
```

| source_id | adjudicaciones | fecha_adj | fecha_form | importe | con_proveedor | n_ofertas |
|---|---|---|---|---|---|---|
| junta_licitaciones | 61619 | 0.0 | 0.0 | 86.6 | 87.9 | 100.0 |
| junta_menores | 797606 | 72.5 | 75.9 | 100.0 | 99.9 | 43.0 |
| placsp_agregacion | 122244 | 0.0 | 39.4 | 88.8 | 89.7 | 100.0 |
| placsp_encargos | 873 | 100.0 | 0.0 | 0.0 | 100.0 | 0.0 |
| placsp_licitaciones | 234421 | 98.3 | 72.9 | 88.1 | 88.1 | 97.3 |
| placsp_menores | 400400 | 100.0 | 7.2 | 99.2 | 99.2 | 99.9 |

## COV-10
**Cobertura documental: procesos con referencias a documentos (no descargados)** — cobertura · semántica · estado: `info`

```sql
WITH d AS (SELECT process_id, count(*) n, count(*) FILTER (kind='LegalDocumentReference') pca, count(*) FILTER (kind='TechnicalDocumentReference') ppt FROM documents GROUP BY 1) SELECT p.source_id, count(*) procesos, count(d.process_id) con_documentos, count(*) FILTER (d.pca > 0) con_pliego_administrativo, count(*) FILTER (d.ppt > 0) con_pliego_tecnico, coalesce(sum(d.n),0) referencias, 0 AS documentos_descargados FROM processes p LEFT JOIN d USING (process_id) WHERE p.scope_class <> 'execution_only' GROUP BY 1 ORDER BY 1
```

| source_id | procesos | con_documentos | con_pliego_administrativo | con_pliego_tecnico | referencias | documentos_descargados |
|---|---|---|---|---|---|---|
| junta_licitaciones | 27639 | 0 | 0 | 0 | 0 | 0 |
| junta_menores | 797604 | 0 | 0 | 0 | 0 | 0 |
| placsp_agregacion | 61804 | 0 | 0 | 0 | 0 | 0 |
| placsp_cpm | 463 | 463 | 0 | 0 | 720 | 0 |
| placsp_encargos | 873 | 836 | 0 | 0 | 1127 | 0 |
| placsp_licitaciones | 171837 | 152876 | 147289 | 145227 | 1441955 | 0 |
| placsp_menores | 393666 | 24544 | 19148 | 20481 | 58126 | 0 |

## JXC-01
**Nivel 1 — entrada: entry_id de la XML Junta presentes en agregación** — cobertura · estructural · estado: `pass`

```sql
WITH j AS (SELECT DISTINCT entry_id FROM idx WHERE source_id='junta_licitaciones' AND kind='entry'), a AS (SELECT DISTINCT entry_id FROM idx WHERE source_id='placsp_agregacion' AND kind='entry') SELECT (SELECT count(*) FROM j) junta_entries, (SELECT count(*) FROM j SEMI JOIN a USING (entry_id)) en_agregacion
```

| junta_entries | en_agregacion |
|---|---|
| 27639 | 27639 |

## JXC-02
**Nivel 2 — versión: pares (entry_id, updated) de la XML Junta presentes en agregación** — cobertura · estructural · estado: `info`

```sql
WITH j AS (SELECT DISTINCT entry_id, updated FROM idx WHERE source_id='junta_licitaciones' AND kind='entry'), a AS (SELECT DISTINCT entry_id, updated FROM idx WHERE source_id='placsp_agregacion' AND kind='entry') SELECT left(j.updated,4) anio, count(*) versiones_junta, count(a.entry_id) en_agregacion, round(100*count(a.entry_id)/count(*),2) pct FROM j LEFT JOIN a USING (entry_id, updated) GROUP BY 1 ORDER BY 1
```

| anio | versiones_junta | en_agregacion | pct |
|---|---|---|---|
| 2018 | 16240 | 16240 | 100.0 |
| 2019 | 27103 | 27103 | 100.0 |
| 2020 | 27046 | 27046 | 100.0 |
| 2021 | 32943 | 32943 | 100.0 |
| 2022 | 29251 | 29251 | 100.0 |
| 2023 | 12012 | 12012 | 100.0 |

## JXC-03
**Nivel 3 — contenido: para la misma versión, ¿el registro parseado es idéntico?** — cobertura · semántica · estado: `info`

```sql
WITH j AS (SELECT entry_id, updated, any_value(record_json) r FROM stg WHERE source_id='junta_licitaciones' GROUP BY 1,2), a AS (SELECT entry_id, updated, any_value(record_json) r FROM stg WHERE source_id='placsp_agregacion' GROUP BY 1,2) SELECT count(*) versiones_comparadas, count(*) FILTER (j.r = a.r) identicas, count(*) FILTER (j.r <> a.r) distintas, count(*) FILTER (json_extract(j.r,'$.results') <> json_extract(a.r,'$.results')) difieren_en_results, count(*) FILTER (json_extract(j.r,'$.project') <> json_extract(a.r,'$.project')) difieren_en_project, count(*) FILTER (json_extract(j.r,'$.buyer') <> json_extract(a.r,'$.buyer')) difieren_en_buyer, count(*) FILTER (json_extract(j.r,'$.notices') <> json_extract(a.r,'$.notices')) difieren_en_notices FROM j JOIN a USING (entry_id, updated)
```

| versiones_comparadas | identicas | distintas | difieren_en_results | difieren_en_project | difieren_en_buyer | difieren_en_notices |
|---|---|---|---|---|---|---|
| 144595 | 144595 | 0 | 0 | 0 | 0 | 0 |

## JXC-04
**Inverso: entradas Junta de agregación (enlace juntadeandalucia.es) ausentes en la XML Junta, por año de updated** — cobertura · estructural · estado: `info`

```sql
WITH a AS (SELECT entry_id, min(left(updated,4)) y FROM idx WHERE source_id='placsp_agregacion' AND kind='entry' AND coalesce(and_source_platform,false) GROUP BY 1), j AS (SELECT DISTINCT entry_id FROM idx WHERE source_id='junta_licitaciones') SELECT a.y anio_primera_version, count(*) entradas_junta_en_agregacion, count(j.entry_id) tambien_en_xml FROM a LEFT JOIN j USING (entry_id) GROUP BY 1 ORDER BY 1
```

| anio_primera_version | entradas_junta_en_agregacion | tambien_en_xml |
|---|---|---|
| 2018 | 4842 | 4842 |
| 2019 | 4266 | 4266 |
| 2020 | 3846 | 3846 |
| 2021 | 5554 | 5554 |
| 2022 | 6346 | 6346 |
| 2023 | 8171 | 2785 |
| 2024 | 5931 | 0 |
| 2025 | 9489 | 0 |
| 2026 | 13359 | 0 |

## TED-01
**Denominadores: procesos PLACSP, con UUID TED, con coincidencia (procedure-identifier / notice-identifier)** — ted · estructural · estado: `info`

```sql
SELECT p.source_id, p.scope_class, count(*) procesos, count(p.ted_uuid) con_uuid, count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc)) match_procedure_id, count(*) FILTER (p.ted_uuid NOT IN (SELECT pid FROM ted_proc) AND p.ted_uuid IN (SELECT nid FROM ted_notice)) match_solo_notice_id, count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc) OR p.ted_uuid IN (SELECT nid FROM ted_notice)) match_alguno, round(100.0*count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc)) / nullif(count(p.ted_uuid),0), 2) pct_sobre_con_uuid, round(100.0*count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc)) / count(*), 2) pct_sobre_procesos FROM processes p WHERE p.source_id IN ('placsp_licitaciones','placsp_agregacion') GROUP BY ALL ORDER BY 1, 2
```

| source_id | scope_class | procesos | con_uuid | match_procedure_id | match_solo_notice_id | match_alguno | pct_sobre_con_uuid | pct_sobre_procesos |
|---|---|---|---|---|---|---|---|---|
| placsp_agregacion | andalusian_buyer | 61804 | 4073 | 819 | 2762 | 3581 | 20.11 | 1.33 |
| placsp_agregacion | execution_only | 12 | 0 | 0 | 0 | 0 | None | 0.0 |
| placsp_licitaciones | andalusian_buyer | 171837 | 7236 | 7111 | 0 | 7111 | 98.27 | 4.14 |
| placsp_licitaciones | execution_only | 22093 | 890 | 866 | 0 | 866 | 97.3 | 3.92 |

## TED-02
**Denominador relevante: procesos SARA (OverThreshold) — solo esos deben ir a TED** — ted · semántica · estado: `info`

> Cuenta sobre entradas en staging (ámbito Andalucía, cualquier versión).

```sql
SELECT s.source_id, count(DISTINCT s.entry_id) entradas, count(DISTINCT s.entry_id) FILTER (json_extract_string(s.record_json,'$.process.over_threshold') = 'true') sara, count(DISTINCT s.entry_id) FILTER (json_extract_string(s.record_json,'$.process.over_threshold') = 'true' AND json_extract_string(s.record_json,'$.uuid') IS NOT NULL) sara_con_uuid, count(DISTINCT s.entry_id) FILTER (json_extract_string(s.record_json,'$.process.over_threshold') = 'true' AND s.updated >= '2024') sara_version_2024_o_posterior, count(DISTINCT s.entry_id) FILTER (json_extract_string(s.record_json,'$.process.over_threshold') = 'true' AND s.updated >= '2024' AND json_extract_string(s.record_json,'$.uuid') IS NOT NULL) sara_2024_con_uuid FROM stg s WHERE s.source_id IN ('placsp_licitaciones','placsp_agregacion') GROUP BY 1
```

| source_id | entradas | sara | sara_con_uuid | sara_version_2024_o_posterior | sara_2024_con_uuid |
|---|---|---|---|---|---|
| placsp_licitaciones | 193930 | 13851 | 7622 | 10673 | 7622 |
| placsp_agregacion | 61816 | 6493 | 3955 | 6493 | 3955 |

## TED-03
**Cobertura temporal del UUID y de la coincidencia (año de 1.ª versión del proceso)** — ted · semántica · estado: `info`

```sql
SELECT p.source_id, left(p.first_seen_updated, 4) anio, count(*) procesos, count(p.ted_uuid) con_uuid, count(*) FILTER (p.ted_uuid IN (SELECT pid FROM ted_proc)) match_procedure_id FROM processes p WHERE p.source_id IN ('placsp_licitaciones','placsp_agregacion') AND p.scope_class <> 'execution_only' GROUP BY ALL HAVING count(p.ted_uuid) > 0 ORDER BY 1, 2
```

| source_id | anio | procesos | con_uuid | match_procedure_id |
|---|---|---|---|---|
| placsp_agregacion | 2021 | 5554 | 7 | 2 |
| placsp_agregacion | 2022 | 6346 | 61 | 5 |
| placsp_agregacion | 2023 | 8171 | 303 | 85 |
| placsp_agregacion | 2024 | 5931 | 815 | 277 |
| placsp_agregacion | 2025 | 9489 | 1109 | 195 |
| placsp_agregacion | 2026 | 13359 | 1778 | 255 |
| placsp_licitaciones | 2019 | 13102 | 14 | 14 |
| placsp_licitaciones | 2020 | 13732 | 33 | 33 |
| placsp_licitaciones | 2021 | 16439 | 85 | 85 |
| placsp_licitaciones | 2022 | 19182 | 117 | 117 |
| placsp_licitaciones | 2023 | 19052 | 686 | 675 |
| placsp_licitaciones | 2024 | 21569 | 2011 | 1981 |
| placsp_licitaciones | 2025 | 25455 | 2298 | 2247 |
| placsp_licitaciones | 2026 | 24084 | 1992 | 1959 |

## TED-04
**Falsos positivos (UUID coincide): coherencia de nº expediente y de identificador del órgano** — ted · semántica · estado: `info`

> En agregación el órgano no tiene NIF/ID plataforma (solo nombre o DIR3), por lo que 'organo_ok' es estructuralmente imposible: no es evidencia de falso positivo.

```sql
WITH pr AS (SELECT p.process_id, p.source_id, p.ted_uuid, upper(regexp_replace(p.folder_id, '\s', '', 'g')) fid, list(DISTINCT e.value_normalized) oids FROM processes p LEFT JOIN entity_identifiers e ON e.entity_key = p.buyer_org_key WHERE p.ted_uuid IS NOT NULL GROUP BY 1, 2, 3, 4), m AS (SELECT pr.process_id, pr.source_id, bool_or(list_contains(t.int_ids, pr.fid)) folder_ok, bool_or(len(list_intersect(t.b_ids, pr.oids)) > 0) organo_ok, bool_or(len(t.int_ids) > 0) ted_tiene_expediente, bool_or(len(t.b_ids) > 0) ted_tiene_organo FROM pr JOIN ted_ids t ON list_contains(t.proc_ids, pr.ted_uuid) OR t.notice_id = pr.ted_uuid GROUP BY 1, 2) SELECT source_id, count(*) procesos_enlazados, count(*) FILTER (folder_ok AND organo_ok) expediente_y_organo_coinciden, count(*) FILTER (folder_ok AND NOT organo_ok) solo_expediente, count(*) FILTER (organo_ok AND NOT folder_ok) solo_organo, count(*) FILTER (NOT folder_ok AND NOT organo_ok) ninguno_sospechoso, count(*) FILTER (NOT folder_ok AND NOT organo_ok AND ted_tiene_expediente AND ted_tiene_organo) ninguno_con_datos_ted FROM m GROUP BY 1 ORDER BY 1
```

| source_id | procesos_enlazados | expediente_y_organo_coinciden | solo_expediente | solo_organo | ninguno_sospechoso | ninguno_con_datos_ted |
|---|---|---|---|---|---|---|
| placsp_agregacion | 3581 | 0 | 852 | 1 | 2728 | 1980 |
| placsp_licitaciones | 7977 | 7977 | 0 | 0 | 0 | 0 |

## TED-05
**Falsos negativos del UUID: pares alta confianza (órgano + expediente) sin UUID coincidente** — ted · semántica · estado: `info`

> 'falsos_negativos_uuid_sin_uuid' = enlazables por regla alta pero sin UUID. 'conflicto_uuid_distinto' = la regla alta apunta a un anuncio con otro procedure-identifier.

```sql
WITH pr AS (SELECT DISTINCT p.process_id, p.source_id, p.ted_uuid, upper(regexp_replace(p.folder_id, '\s', '', 'g')) fid, e.value_normalized oid FROM processes p JOIN entity_identifiers e ON e.entity_key = p.buyer_org_key WHERE p.folder_id IS NOT NULL AND p.source_id IN ('placsp_licitaciones','placsp_agregacion')), t AS (SELECT publication_number, proc_ids, unnest(int_ids) iid, unnest(b_ids) bid FROM ted_ids WHERE len(int_ids) > 0 AND len(b_ids) > 0), hi AS (SELECT DISTINCT pr.process_id, pr.source_id, pr.ted_uuid, t.publication_number, t.proc_ids FROM pr JOIN t ON t.iid = pr.fid AND t.bid = pr.oid) , per AS (SELECT process_id, source_id, any_value(ted_uuid) ted_uuid, bool_or(list_contains(proc_ids, ted_uuid)) uuid_en_alguno FROM hi GROUP BY 1, 2) SELECT source_id, count(*) procesos_regla_alta, count(*) FILTER (uuid_en_alguno) tambien_por_uuid, count(*) FILTER (ted_uuid IS NULL) falsos_negativos_uuid_sin_uuid, count(*) FILTER (ted_uuid IS NOT NULL AND NOT coalesce(uuid_en_alguno, false)) conflicto_uuid_distinto FROM per GROUP BY 1
```

| source_id | procesos_regla_alta | tambien_por_uuid | falsos_negativos_uuid_sin_uuid | conflicto_uuid_distinto |
|---|---|---|---|---|
| placsp_licitaciones | 8498 | 7977 | 414 | 107 |

## TED-06
**Anuncios TED ES61 enlazados a algún proceso, por año (cobertura inversa)** — ted · semántica · estado: `info`

```sql
WITH lk AS (SELECT DISTINCT t.publication_number FROM ted_ids t, processes p WHERE p.ted_uuid IS NOT NULL AND (list_contains(t.proc_ids, p.ted_uuid) OR t.notice_id = p.ted_uuid)) SELECT year(t.publication_date) anio, count(*) anuncios, count(lk.publication_number) enlazados_por_uuid, round(100.0*count(lk.publication_number)/count(*),1) pct FROM ted_ids t LEFT JOIN lk USING (publication_number) GROUP BY 1 ORDER BY 1
```

| anio | anuncios | enlazados_por_uuid | pct |
|---|---|---|---|
| 2016 | 152 | 0 | 0.0 |
| 2017 | 2809 | 0 | 0.0 |
| 2018 | 3571 | 0 | 0.0 |
| 2019 | 4980 | 0 | 0.0 |
| 2020 | 5718 | 0 | 0.0 |
| 2021 | 6840 | 0 | 0.0 |
| 2022 | 7010 | 0 | 0.0 |
| 2023 | 7442 | 398 | 5.3 |
| 2024 | 8326 | 6023 | 72.3 |
| 2025 | 11669 | 7613 | 65.2 |
| 2026 | 12694 | 8049 | 63.4 |
