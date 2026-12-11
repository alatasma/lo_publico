# Informe de integridad — derivados v3 (resultados idénticos en v1 salvo lo indicado)

Fuente de todas las cifras: `audit/out/v3/<ID>.csv`. SQL y resultados en `evidencias-v3.md`.
Reproducir: `AUDIT_VERSION=v3 .venv/bin/python -I audit/run_audit.py`. Comparación de versiones: `audit/compare_versions.py v1 v3`
(47/49 comprobaciones idénticas; las 2 diferencias están explicadas en §5).

## 1. Recuentos comunicados en la fase 1

| Cifra comunicada | Medida (CNT-03) | Estado | Matiz semántico |
|---|---|---|---|
| 1,56 M procesos | **1.563.950** | Verificado | Incluye 110.064 procesos `execution_only` (comprador de fuera de Andalucía). En ámbito andaluz: **1.453.886** (CNT-02) |
| 1,74 M adjudicaciones | **1.738.938** | Verificado (recuento) / **corregido (significado)** | Son *resultados de licitación*, no adjudicaciones. **56.967** son desiertos, desistimientos, renuncias o estados sin adjudicación (CNT-05/06). Con adjudicatario efectivo: **1.681.460** |
| 886.000 contratos | **886.011** | Verificado (recuento) / **corregido (significado)** | Un "contrato" en el modelo es un resultado con nº de contrato **o** fecha de formalización (CNT-04). 605.557 son contratos menores de la Junta, que solo tienen fecha de formalización (0 con número). No son registros de contrato independientes |

Recuentos por tabla (CNT-01):

| Tabla | Filas |
|---|---|
| processes | 1.563.950 |
| awards | 1.738.938 |
| contracts | 886.011 |
| award_suppliers | 1.681.561 |
| lots | 158.319 |
| contract_events | 3.785.647 |
| documents | 1.651.009 |
| organizations | 4.048 |
| suppliers | 131.771 |
| entity_identifiers | 99.837 |
| entry_versions | 2.463.776 |
| ted_notices | 71.211 |

## 2. Validación estructural (forma, claves, relaciones)

| ID | Comprobación | Resultado | Estado |
|---|---|---|---|
| INT-01 | Unicidad de 8 claves (process_id, award_id, contract_key, org_key, supplier_key, (award_id, position), (source_id, entry_id), (process_id, lot_id)) | 0 duplicados | Verificado |
| INT-02 | Colisiones del hash de `process_id` | 0 | Verificado |
| INT-03 | Huérfanos en 10 relaciones (awards→processes, award_suppliers→awards, contracts→awards, lots, events, documents, supplier_key, buyer_org_key, identifiers, processes→linaje) | 0 en todas | Verificado |
| INT-05 | Contadores desnormalizados (n_awards, n_lots, n_suppliers) | 0 incoherencias | Verificado |
| INT-06 | Exactamente una versión vigente por entrada CODICE | 0 excepciones | Verificado |
| INT-07 | Procedencia: hash SHA-256 de 64 caracteres en todos los procesos | 0 inválidos | Verificado |
| TMP-04 | `last_updated ≥ first_seen_updated` | 0 incoherencias | Verificado |
| SEM-04 | Filas rechazadas por pydantic | 0 | Verificado |
| JXC-01/02 | Contención Junta XML ⊂ agregación (entradas y versiones) | 100 % / 100 % | Verificado |

**Límite de lo estructural:** las relaciones se comprueban en DuckDB sobre Parquet, que no aplica claves foráneas.
Las FK no existen físicamente hasta la migración a PostgreSQL (plan §2.2.4).

## 3. Validación semántica (significado, plausibilidad)

| ID | Hallazgo | Magnitud | Estado / impacto |
|---|---|---|---|
| SEM-06/07 | **El importe adjudicado se repite en todos los resultados de un proceso** (p. ej. el acuerdo marco Junta 2020/660297 repite 1.196.061.823,65 € en 90 lotes) | 579 procesos (junta_licitaciones), 730 (agregación), 1.353 (placsp_licitaciones), 299 (menores) | **Las sumas de importes de la fase 1 no son válidas.** Total ingenuo → sin repetición: agregación 212.573 M€ → 93.556 M€; junta_licitaciones 150.448 → 33.502; placsp_licitaciones 28.104 → 27.744. Ni siquiera el total "sin repetición" está validado: no trata acuerdos marco con importes distintos ni dobles cómputos entre fuentes |
| CNT-05/06 | Resultados sin adjudicación contados como "adjudicaciones" | 56.967 | Corregido en el esquema propuesto (`result_kind`) |
| DUP-04 | `TenderResult` idénticos repetidos en origen (mismo lote, importe, fecha, nº de contrato y proveedor) | 6.535 filas repetidas en 1.506 grupos (3.615 en placsp_licitaciones, 1.873 en agregación, 1.045 en junta_licitaciones) | Se conservan. En el esquema propuesto se marcan con `is_exact_duplicate` |
| DUP-01 | Mismo órgano + nº expediente + título con distinto `entry_id` dentro de una fuente | junta_menores 5.659 grupos (11.369 procesos), agregación 685, junta_licitaciones 279, menores 160, licitaciones 112 | Republicaciones o lotes publicados aparte. No se fusionan. Revisión pendiente |
| TMP-05 | **`first_publication_date` mal derivada**: se calcula con los anuncios de la versión vigente, no de todas | fin de plazo anterior a la "1.ª publicación" en 11.916 de 29.546 (agregación) y 10.902 de 18.120 (Junta XML; mediana +13 días) | **Defecto del modelo** (L-07). Se corrige en el esquema propuesto (`first_notice_date` = mínimo sobre todas las versiones) |
| TMP-01 | Fechas implausibles | placsp_menores: 1.430 adjudicaciones antes de 2000 (años de 2 dígitos). placsp_licitaciones: 54 adjudicaciones antes de 2000, 213 formalizaciones antes de 2000 y 10 en el futuro. junta_menores: 3 + 1 | Errores de origen. Se conservan y se marcan |
| TMP-02 | Formalización anterior a la adjudicación | 1.692 (licitaciones), 352 (menores), 31 (Junta menores) | Errores de origen o de carga |
| TMP-02 | Adjudicación anterior al fin de plazo de ofertas | 2.729 (licitaciones), 5.164 (menores) | Sin explicar (posibles plazos modificados). No verificado |
| SEM-01 | Importes ≤ 0 con resultado adjudicado | 12.782 (licitaciones), 1.008 (menores), 359 (Junta menores) | Probables acuerdos marco o precios unitarios. No verificado caso a caso |
| SEM-01 | Adjudicado > 3 × presupuesto | 627 / 149 / 67 / 58 | A revisar (posibles importes con IVA o errores de unidad) |
| SEM-01 | Importe nulo | 33.255 (licitaciones), 13.669 (agregación), 8.284 (Junta XML) | Incluye desiertos (sin importe por definición) |
| SEM-02 | Estado RES/ADJ sin resultados | 20 (placsp_licitaciones, RES) | Menor |
| SEM-03 | Contratos menores por encima del umbral legal | ver CSV | Indicador de calidad. No implica irregularidad |
| TMP-03 | Plazo adjudicación → formalización (placsp_licitaciones) | mediana 11 días, p95 50, 341 > 1 año | Plausible |

## 4. Consistencia temporal de versiones y linaje
- Cada entrada CODICE tiene exactamente una versión vigente (INT-06) y 2.463.776 apariciones en el linaje (`entry_versions`).
- La contención Junta XML ⊂ agregación se comprueba también en contenido. Ver `02-cobertura.md` §6.

## 5. Diferencias entre versiones (VER-01)
v1 → v3: **47/49 comprobaciones idénticas.**
- CNT-01: `organizations` 4.047 → 4.048 y `entity_identifiers` 99.839 → 99.837. Dos órganos tenían como clave un NIF de **persona física**
  (`org:nif:<DNI>`). En v3 ese NIF se seudonimiza en staging y el órgano pasa a la siguiente clave disponible.
- COV-04: un órgano con hueco en 2022 menos (41 → 40), por el mismo motivo.
v2 → v3: 49/49 idénticas.

## 6. Conclusión
- **Integridad estructural: verificada.**
- **Integridad semántica: parcial.** Los recuentos son fiables, pero dos campos derivados no se pueden usar tal cual:
  - los **importes agregados** (no son sumables sin tratamiento);
  - **`first_publication_date`** (mal derivada).
- "Adjudicación" y "contrato" deben redefinirse como en el esquema propuesto.
