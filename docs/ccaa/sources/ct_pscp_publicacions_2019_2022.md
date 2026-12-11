# ct_pscp_publicacions_2019_2022 — Cataluña, publicaciones de la PSCP (Socrata ybgg-dgi6), adjudicaciones 2019-2022

- **Fuente / licencia / semántica / mapeo**: idénticos a `ct_pscp_publicacions.md` (mismo dataset https://analisi.transparenciacatalunya.cat/d/ybgg-dgi6, mismo `$select` SoQL, mismo YAML de mapeo). Licencia "Llicència oberta d'ús d'informació - Catalunya": **PENDIENTE** (no CC BY 4.0, prohíbe sublicenciar).
  `amount_semantics: ambos`, `budget_semantics: sin_iva`.
- **Alcance**: 16 consultas `/resource/ybgg-dgi6.csv` por trimestre de `data_adjudicacio_contracte`, 2019Q1-2022Q4 (descarga 2026-12-08). Sin solape con ct_pscp_publicacions (2023-2025). Total 130.944 filas (~92 MB). Antes de 2019 no se pide.
- **Calidad**: filas 2019 Q1-Q4 454/645/569/788 · 2020 1.307/2.531/1.227/1.689 · 2021 2.031/2.614/2.719/7.742 · 2022 20.519/20.650/22.829/42.630. award_date 100 % y dentro de cada trimestre; publication_date 100 %; formalization_date 25 % (no menores);
  importes sin IVA 96,7-99,8 %, con IVA 96,3-99,7 %; presupuesto 31-91 %. is_minor 61,6 % (los menores agregados crecen en 2022). record_id único (130.944). Claves (periodo, expediente, órgano) distintas: 115.840; 5 filas sin expediente.
  Importe máx. 228.000.000 €; 5 importes negativos; 571 con IVA < sin IVA; 0 € en ~1.400 filas (datos de origen).
  nif_kinds: cif_valid 107.876 · masked_by_source 17.715 · masked_legal_entity 2.640 · foreign_or_other 127 · empty 31 · cif_bad_check 3 · sin adjudicatario 2.552.
  Revisión manual de 3 filas (2019Q1 nº 3, 2021Q4 nº 7, 2022Q2 nº 5000) contra el CSV: id_intern, expediente, fecha, importes y NIF coinciden.
- **Limitaciones**: las de ct_pscp_publicacions (multiadjudicatario: solo el primer importe; NIF enmascarado de personas físicas con nombre conservado). Datos 2019-2021 escasos (la PSCP catalana empieza a publicar de forma completa en 2022).
