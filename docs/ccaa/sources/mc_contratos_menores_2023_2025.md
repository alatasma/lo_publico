# mc_contratos_menores_2023_2025 — Región de Murcia, contratos menores (pagos contabilizados) 2023-2025

- **Fuente / licencia**: igual que `mc_contratos_menores_2014_2022`. **Licencia**: Aviso legal de datosabiertos.regiondemurcia.es (https://datosabiertos.regiondemurcia.es/avisolegal, enlazado como licencia en la ficha de datos.gob.es): "Reutilización: el uso de documentos que obran en poder de organismos y entidades del sector público de la Región de Murcia, por personas físicas o jurídicas, con fines comerciales o no comerciales"; se rige por la Ley 37/2007; condiciones: citar la fuente ("Origen de los datos"), mencionar la fecha de última actualización, no desnaturalizar. Titular del sitio: Fundación Integra. **PENDIENTE (revisión jurídica)**: licencia propia, no CC BY 4.0/CC0.
- **Cabecera**: `CODEXPEDIENTE, OBJETO_CONTRATO_MENOR, UNIDADCODIGO, UNIDADDESCRIPCION, CENTROCODIGO, CENTRODESCRIPCION, TIPOCONTRATO, CPVCODIGO, CPVDESCRIPCION, ADJUDICATARIOCODIGO, ADJUDICATARIODESCRIPCION, FECHACONTABPAGO, IMPORTECONTABPAGO|VALORCONTABPAGO, EJERCICIONUM, TRIMESTRE[NUM]`.
  Cada fila es un pago asociado a un expediente (varias filas por expediente). Formatos de fecha: **2023 `mm-dd-aa`** (`02-28-23` = 28/02/2023, verificado con días > 12), 2024-2025 `dd/mm/aaaa`. Importes con punto decimal.
- **Semántica**: sin indicación de IVA => `desconocido`. La fecha de pago se mapea a `award_date` solo como aproximación.
- Mapeo: file_number CODEXPEDIENTE · title OBJETO_CONTRATO_MENOR · body_name UNIDADDESCRIPCION · contract_type TIPOCONTRATO · cpv CPVCODIGO · supplier_* ADJUDICATARIO* · award_amount_tax_incl IMPORTECONTABPAGO|VALORCONTABPAGO · is_minor const true.
  `process_key: [file_number, body_name]`.
## Calidad
- Filas: 2023 21.313 · 2024 21.452 · 2025 20.987 (63.752). award_date 100 % (rangos 2023-01-20..2023-12-31, 2024-01-19..2024-12-31, 2025-01-16..2025-12-30); importe 100 %; 0 anomalías.
- `nif_kinds`: cif_valid 54.065 · masked_by_source 9.532 · foreign_or_other 143 · masked_legal_entity 12. Unicidad: 63.752 filas -> 38.977 expedientes (file_number, body_name) por periodo (varios pagos por expediente; es esperado).
- 3 filas de 2023, 2024 y 2025 revisadas contra el CSV (p. ej. 2023/007031: 302 €, 28-02-2023).
## Limitaciones
- Un expediente de 2023 puede aparecer en el fichero 2024/2025 (pagos posteriores; p. ej. `2023/034602` en 2024). 9.532 filas con NIF enmascarado y nombre de persona en `supplier_names`.
