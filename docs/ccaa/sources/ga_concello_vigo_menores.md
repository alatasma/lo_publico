# ga_concello_vigo_menores

**MUNICIPAL: Concello de Vigo, no la Xunta de Galicia.** `publication_candidate: PENDIENTE`.

- Fuente: https://datos.vigo.org/data/sector-publico/contratos-menores-AA.json (AA = 19..26), un JSON por año (también .xls/.csv). Alta en datos.gob.es: `l01360577-contratos-menores-del-AAAA-del-ayuntamiento-de-vigo`.
- Licencia: **NO verificable como CC BY 4.0 para este dataset -> PENDIENTE.**
  - Portal https://datos.vigo.org/condiciones-de-uso-de-los-datos/: "A maioría de conxuntos de datos publícanse baixo os termos da licenza Creative Commons – Attribution (CC-BY 4.0)" y "no caso de tipo de datos nos que hai participación de terceiros, a reutilización se ofrece a través da licenza ... Atribución-NoComercial-SinDerivadas 4.0 Internacional (CC BY-NC-ND 4.0)".
  - Ficha datos.gob.es del dataset: "Condiciones de uso: http://publications.europa.eu/resource/authority/licence/ODC_BY" (otra licencia distinta, no CC BY 4.0).
  - La página del dataset en datos.vigo.org no muestra licencia. Los contratos menores implican terceros (adjudicatarios) -> riesgo de CC BY-NC-ND. Pedir confirmación al Concello.
- Cobertura: 2019-2026 (hasta 3-dic-2026). Filas JSON: 2.067; 1.831; 1.805; 1.516; 1.362; 1.403; 1.436; 1.174 = 12.594. Se usa JSON (no .xls).
- Mapeo: file_number=expediente (2019 no lo trae), title=asunto, body_name=unidade, contract_type=tipo, n_tenders=num_licitadores, award_date=data, award_amount_tax_incl=importe (**IVA no indicado -> amount_semantics desconocido**), supplier_name=adxudicatario (sin NIF). is_minor=true. `fin_contrato` no mapeado. process_key `[file_number, title, award_date, body_name]`.
- Calidad: award_date 100 %; importe 100 %; sin NIF (nif_kinds vacío en las 12.594 filas); nombres 100 %, algunos de personas físicas (sin NIF: nada que seudonimizar, el nombre sigue en supplier_names). Unicidad de la clave: 12.382 distintos / 12.594; 227 grupos duplicados (584 filas), 145 de ellos en dos ficheros anuales (el fichero de un año contiene fechas de años contiguos: p. ej. el "2019" abarca 2018-01 a 2021-07), 15 grupos idénticos también en importe y adjudicatario (solape entre ficheros) y el resto con importe/adjudicatario distinto (varios resultados).
- 5 filas contrastadas con el JSON original (posiciones 1215/2020, 1141/2022, 31/2023, 149/2024, 80/2025): tipo, fecha, expediente, asunto, unidad, importe y adjudicatario coinciden.
- Limitaciones: licencia; sin NIF; period no coincide con el año de la fecha; 2019 sin expediente (clave menos fiable).
