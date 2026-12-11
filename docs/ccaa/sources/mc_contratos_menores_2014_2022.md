# mc_contratos_menores_2014_2022 — Región de Murcia, contratos menores (pagos contabilizados) 2014-2022

- **Fuente**: `https://datosabiertos.carm.es/odata/Hacienda/CONTRA_ContratosMenores_{AAAA}.csv` (CARM, Consejería de Hacienda). CSV UTF-8, 5-7 MB/año.
- **Licencia**: Aviso legal de datosabiertos.regiondemurcia.es (https://datosabiertos.regiondemurcia.es/avisolegal, enlazado como licencia en la ficha de datos.gob.es): "Reutilización: el uso de documentos que obran en poder de organismos y entidades del sector público de la Región de Murcia, por personas físicas o jurídicas, con fines comerciales o no comerciales"; se rige por la Ley 37/2007; condiciones: citar la fuente ("Origen de los datos"), mencionar la fecha de última actualización, no desnaturalizar. Titular del sitio: Fundación Integra. **PENDIENTE (revisión jurídica)**: licencia propia, no CC BY 4.0/CC0.
- **Qué es cada fila**: un pago contabilizado de un contrato menor, no una adjudicación: no hay procedimiento, objeto, nº de expediente ni fecha de adjudicación en 2014-2022. La fecha contable del pago se mapea a `award_date` **solo como aproximación**.
- **Cabeceras** (dos familias): 2014-2019 `CONSEJERIA-OA-DESCRIPCION, TIPO_CONTRATO, CPV_CODIGO, ADJUDICATARIO_CIF, ADJUDICATARIO_DESCRIPCION, FECHA, IMPORTE(IVAINCLUIDO)`;
  2020-2022 `UNIDADDESCRIPCION, TIPOCONTRATO, CPVCODIGO, ADJUDICATARIOCODIGO, ADJUDICATARIODESCRIPCION, FECHACONTABPAGO, VALORCONTABPAGO` (mapeo con listas de alternativas).
  Fechas `dd/mm/aa hh:mm:ss,ffffff`; importes con punto decimal (2014-2018), mezcla coma/punto (2019-2022).
- **Semántica**: 2014-2019 el título de columna dice "IVA incluido"; 2020-2022 no lo indica => `amount_semantics: desconocido` para toda la fuente (el importe se mapea a `award_amount_tax_incl`). Sin presupuesto.
- `is_minor` = const true. `process_key: [body_name, award_date, supplier_name, cpv]` (no hay expediente: cada pago es su propio registro).

## Calidad
- Filas: 2014 13.577 · 2015 22.180 · 2016 22.026 · 2017 21.187 · 2018 20.223 · 2019 24.634 · 2020 17.892 · 2021 18.810 · 2022 19.906 (180.435). award_date 100 % (4 filas sin fecha), importe 100 %, resto de fechas/importes sin_iva 0 %.
- `nif_kinds`: cif_valid 153.825 · masked_by_source 26.401 · foreign_or_other 185 · masked_legal_entity 20. 4 filas sin adjudicatario.
- Unicidad de la clave: 180.435 filas -> 159.049 claves (pagos repetidos al mismo proveedor/día/CPV).
- Fechas dentro del año de cada fichero (min/max comprobados). Primeras filas de 2014 y 2021 revisadas contra el CSV.

## Limitaciones
- 26.401 filas con NIF enmascarado (`***9457**`, personas físicas) con nombre completo en `supplier_names` (la fuente publica el nombre): revisión de privacidad antes de publicar.
- No son adjudicaciones: un contrato con varios pagos aparece varias veces; no se puede deduplicar sin expediente (solo desde 2023).
