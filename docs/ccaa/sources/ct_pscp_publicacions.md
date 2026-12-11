# ct_pscp_publicacions — Cataluña, publicaciones de la PSCP (Socrata ybgg-dgi6), adjudicaciones 2023-2025

- **Fuente**: https://analisi.transparenciacatalunya.cat/d/ybgg-dgi6 — "Contractació pública a Catalunya: publicacions a la Plataforma de serveis de contractació pública".
  Publicador: Departament d'Economia i Finances (Generalitat de Catalunya). 2.088.418 filas (2011-2026), una por expediente/lote o por publicación agregada de contratos menores.
- **Descarga y alcance**: el CSV completo `.../api/views/ybgg-dgi6/rows.csv?accessType=DOWNLOAD` no anuncia tamaño (Content-Length 0, streaming) y la API de vistas lleva cabeceras
  `Deprecation`/`Sunset: 2026-12-22`; con ~1 KB/fila completa serían ~2-3 GB (> 1,5 GB). Se usan consultas SoQL `/resource/ybgg-dgi6.csv` por **trimestre de `data_adjudicacio_contracte`**
  (12 periodos 2023Q1-2025Q4, 3 años completos), `$order=:id`, `$limit=400000` y `$select` con solo las columnas útiles (sin `url_json_*` ni datos de contacto). Total 1.538.593 filas, 777 MB.
  Excluidas: filas sin `data_adjudicacio_contracte` (licitaciones sin adjudicar, ~47.000 en el dataset) y años anteriores a 2023 (hasta 2022 hay pocas filas: 2022 ya tiene ~107.000).
  1,85 M filas del dataset son publicaciones agregadas de contratos menores desde 2023 (94 % de las filas de este staging son `is_minor`).
- **Licencia**: "Llicència oberta d'ús d'informació - Catalunya" (Socrata `licenseId=SEE_TERMS_OF_USE`, `attributionLink` -> https://web.gencat.cat/ca/generalitat/dades-indicadors/dades-obertes/llicencies).
  Citas de esa página: "Cal citar la font de la informació"; "S'ha d'informar de la darrera data d'actualització de la informació"; "No s'autoritza el subllicenciament de les dades";
  "Quan la informació contingui dades de caràcter personal, cal especificar la finalitat". **PENDIENTE (revisión jurídica)**: no es CC BY 4.0 y la cláusula de no sublicenciar choca con republicar bajo CC BY.
- **Semántica**: diccionario Socrata (`/api/views/ybgg-dgi6.json`): `import_adjudicacio_sense` = sin IVA, `import_adjudicacio_amb_iva` = con IVA, `pressupost_licitacio_sense` = presupuesto del lote sin IVA,
  `valor_estimat_contracte` = valor estimado del lote sin IVA. => `amount_semantics: ambos`, `budget_semantics: sin_iva`.

## Decisiones de mapeo
- **Multiadjudicatario**: `identificacio_adjudicatari`, `denominacio_adjudicatari` e importes llegan concatenados con `||` (6,6 % de filas en una muestra; hasta 40 adjudicatarios, importe del lote repetido por adjudicatario).
  El parser pasaría `"60000.00||60000.00"` por `parse_amount` y produciría un número gigante (puntos tratados como miles). Se evita con SoQL: `split_part(import_adjudicacio_sense,'|',1) as import_sense` (y `import_amb_iva`),
  es decir **se toma el primer valor** (que, al estar repetido, es el importe del lote). NIF y nombres se dejan completos: `stage` los separa por `|`.
- award_date `data_adjudicacio_contracte` · formalization_date `data_formalitzacio_contracte` · publication_date = `coalesce(data_publicacio_adjudicacio, data_publicacio_contracte)` (alias `data_publicacio`, hecho en SoQL).
- file_number `codi_expedient` · body_name `nom_organ` · lot_id `numero_lot` · record_id `id_intern` · status `fase_publicacio` · url `enllac_publicacio` · n_tenders `ofertes_rebudes` · is_minor: `procediment` contiene "menor".
  `process_key: [file_number, body_name]` (las filas de lotes comparten clave).

## Calidad
- Filas por periodo: 2023Q1 131.688 · Q2 125.658 · Q3 94.582 · Q4 131.383 · 2024Q1 136.220 · Q2 132.376 · Q3 101.014 · Q4 136.843 · 2025Q1 143.569 · Q2 139.484 · Q3 116.095 · Q4 149.681.
- Fechas parseadas: award_date 100 %; publication_date 99-100 %; formalization_date 4-6 % (solo contratos no menores). award_date dentro de cada trimestre (comprobado min/max). 0 fechas anómalas.
- Importes: award_amount_tax_excl 100 %, tax_incl 99-100 %, budget_tax_exclusive 26-91 % (crece con los años), n_tenders 96 % en no menores y 1 % en menores. Máx. 670.041.367 €; 7.564 filas con 0 €; 39 con importe negativo (mín. −9.250) y 735 con IVA < sin IVA (datos de origen).
- `nif_kinds`: cif_valid 1.300.468 · masked_by_source 226.314 · masked_legal_entity 22.106 · foreign_or_other 834 · cif_bad_check 35 · empty 6. 819 filas sin adjudicatario.
- Unicidad: record_id único (1.538.593). `(file_number, body_name)` por periodo: 1.406.512 claves distintas (~9 % filas adicionales de lote); 2 filas sin clave. Duplicados por (expediente, órgano, lote): 36.192 grupos.
- Revisión de 3 filas (2024Q4 registros 7, 70000, 120000) contra el CSV: correctas.

## Limitaciones
- 226.314 filas con NIF enmascarado por la fuente (`***1234**`, personas físicas): `supplier_names` conserva el nombre indicado por la fuente (ver informe: posible revisión de privacidad en el framework).
- Se pierden multiadjudicatarios en importes (solo el primero). Años 2011-2022 y 2026 no ingeridos.
- El export masivo `rows.csv` queda deprecado el 2026-12-22; las consultas `/resource/*.csv` no lo están.
