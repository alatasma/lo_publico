# pv_contratos_menores_api — País Vasco, API de Contrataciones (recurso `contracts`), contratos MENORES adjudicados en 2025

- **Fuente**: `https://api.euskadi.eus/procurements/contracts?minor-contract=true&award-date.gt=2025-01-01&award-date.lt=2026-01-01&orderBy=awardDate&orderType=ASC&itemsOfPage=50&currentPage=N`. Solo `contracts`; **nunca `companies`** (expone DNI). Detalle de parámetros y semántica en `pv_contratos_api.md`.
- **Alcance**: 84.661 filas = 1.694 páginas de 50, pausa 1 s (~48 min, sin errores; 173 MB). 2024 queda fuera: 2024+2025 serían ~3.400 peticiones (> tope de 2.500). Descarga 2026-12-08.
- **Licencia**: igual que pv_contratos_api -> **PENDIENTE** (CC BY 4.0 "o" licencia libre según conjunto; la API no declara cuál). `amount_semantics: ambos`, `budget_semantics: desconocido`. Mapeo idéntico a pv_contratos_api (`process_key: [file_number]`, file_number = id con sufijo `_0000N`).
- **Calidad**: award_date 100 % (2025-01-02..2025-12-31 + 367 filas del 2026-01-01 por el `lt` inclusivo); filas/mes 2.824 (ago) a 9.379 (feb). formalization_date 100 %; importe sin IVA 75,7 %, con IVA 100 %; cpv 31,1 %; is_minor 100 %; sin 0 €; máx. 3.462.640 €; 162 con IVA < sin IVA.
  record_id: 84.660 distintos de 84.661 (1 id repetido entre páginas, desplazamiento de la paginación); 84.640 expedientes distintos sin sufijo. Todas las filas tienen adjudicatario.
  nif_kinds: cif_valid 70.592 · masked_by_source 11.947 · foreign_or_other 1.738 (extranjeros: IVA UE etc.) · nie_valid 286 · dni_valid 67 · cif_bad_check 13 · masked_legal_entity 12 · otros 5.
  Revisión manual: página 100 registro 3 (`2025-5473_00001`, 2025-01-23, 468,6 sin IVA / 567 con IVA, sin CPV) coincide con el JSON RAW.
- **Limitaciones**: (a) **privacidad**: 11.947 filas con NIF enmascarado por la fuente (autónomos, `XXXXX112F`) conservan el nombre completo en `supplier_names` — no publicar hasta resolver (ver pv_contratos_api.md); (b) sin órgano ni nº de expediente limpio; sin presupuesto;
  (c) solo 2025; 2024 pendiente (~1.700 peticiones más); (d) importe sin IVA ausente en 24 %.
