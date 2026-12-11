# mc_registro_contratos — Región de Murcia, Registro Público de Contratos (mayores) 2019-2024

- **Fuente**: `https://datosabiertos.carm.es/odata/transparencia/contratosOD{AAAA}.csv` (ficha: datos.gob.es "Contratos CARM {año} (excluidos contratos menores)"). Publicador: CARM. Un CSV por año; 2025+ devuelve 404.
- **Licencia**: Aviso legal de datosabiertos.regiondemurcia.es (https://datosabiertos.regiondemurcia.es/avisolegal, enlazado como licencia en la ficha de datos.gob.es): "Reutilización: el uso de documentos que obran en poder de organismos y entidades del sector público de la Región de Murcia, por personas físicas o jurídicas, con fines comerciales o no comerciales"; se rige por la Ley 37/2007; condiciones: citar la fuente ("Origen de los datos"), mencionar la fecha de última actualización, no desnaturalizar. Titular del sitio: Fundación Integra. **PENDIENTE (revisión jurídica)**: licencia propia, no CC BY 4.0/CC0.
- **Formato**: CSV UTF-8 (BOM), 17 columnas (`ejercicio, codinscripcion, tipocontrato, procedimiento, objeto, importlicitacion, importadjudicacion, adjudicatariodescripcion, adjudicatariocodigo, fechaformalizacion, duracion, organo, cpvcodigo, cpvdescripcion, nummodificaciones, codigoOrgano, fechaInicio`). Delimitador `,` (detectado por Sniffer); 2019-2023 con campos entre comillas, 2024 sin ellas; fechas `dd/mm/aaaa`.
- **Semántica**: no hay diccionario; la ficha no dice si los importes llevan IVA => `amount_semantics: desconocido`, `budget_semantics: desconocido` (los importes no se publicarán). Se mapean a `award_amount_tax_excl`/`budget_tax_exclusive` como en la referencia NC.
- **Mapeo**: file_number codinscripcion (`1311/2024`) · title objeto · body_name organo · contract_type tipocontrato · procedure procedimiento · cpv cpvcodigo · budget importlicitacion · award_amount importadjudicacion ·
  formalization_date fechaformalizacion (`%d/%m/%Y`) · supplier_tax_id adjudicatariocodigo · supplier_name adjudicatariodescripcion. Sin fecha de adjudicación en el fichero (solo formalización y `fechaInicio`, no mapeada).
  `process_key: [file_number, body_name]`.

## Calidad
- Filas: 2019 1.361 · 2020 1.554 · 2021 1.264 · 2022 1.672 · 2023 1.983 · 2024 1.291 (9.125). award_date 0 % (no existe); formalization_date 99-100 %; importes adjudicación y licitación 99-100 %. 0 fechas anómalas, 0 importes negativos (máx. 136 M€).
- `nif_kinds`: cif_valid 8.612 · masked_by_source 396 · foreign_or_other 124 · cif_bad_check 2 · masked_legal_entity 1. 1 fila sin adjudicatario.
- Unicidad: 9.125 filas -> 8.818 claves distintas (file_number, body_name) por periodo (lotes/adjudicatarios múltiples). 0 claves nulas.
- Revisión manual: filas de 2019 y 2024 del CSV original leídas (importes con punto decimal, fechas dd/mm/aaaa) y comprobado que staging produce los mismos valores en la misma estructura que 2014-2018 (fila 1239/2014 verificada celda a celda).

## Limitaciones
- 396 filas con NIF enmascarado (personas físicas); `supplier_names` conserva el nombre dado por la fuente (p. ej. "GARCIA LAZARO, MARIA DOLORES"): revisar privacidad antes de publicar.
- Sin IVA documentado; sin fecha de adjudicación; `nummodificaciones` no mapeado.
