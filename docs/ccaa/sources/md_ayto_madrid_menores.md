# md_ayto_madrid_menores (+ md_ayto_madrid_menores_2023)

**MUNICIPAL: Ayuntamiento de Madrid (y organismos/empresas municipales), NO el Gobierno de la Comunidad de Madrid.**

- Fuente: datos.madrid.es, "Contratos menores" https://datos.madrid.es/dataset/300253-0-contratos-actividad-menores (CSV `;`).
- Licencia: **CC BY 4.0, verificada.** Ficha oficial: "Licencia: Creative Commons Attribution 4.0 International (CC BY 4.0)"; API CKAN `package_show?id=300253-0-contratos-actividad-menores` -> `license_id: cc-by`. `AUTORIZADO`.
- Cobertura cargada: 2021 (desde marzo), 2022, 2023, 2024, 2025, 2026 (hasta oct). Filas: 6.247; 6.695; 5.755; 5.575; 4.830; 3.776 = 32.878. 2023 en `md_ayto_madrid_menores_2023` (3 filas de título previas a la cabecera).
- No incorporados: 2021 "hasta febrero" (567 filas) y 2015-2020 (esquema antiguo con columnas distintas).
- Mapeo: record_id=N. DE REGISTRO; file_number=N. DE EXPEDIENTE; title=Objeto; body_name=CENTRO - SECCION (ORGANO DE CONTRATACION es un cargo, no se usa); contract_type; n_tenders=N. LICITADORES PARTICIPANTES; NIF y RAZON SOCIAL ADJUDICATARIO; award_amount_tax_incl=IMPORTE ADJUDICACION IVA INC.; award_date; publication_date=FECHA DE INSCRIPCION; is_minor=true. Sin fecha de formalización. `con_iva`. No se mapean INVITADOS A PRESENTAR OFERTA (nombres de empresas/personas invitadas) ni PYME. process_key `[record_id]`.
- Calidad: fecha de adjudicación 100 %, inscripción 100 %, importe 100 %. nif_kinds: cif_valid 22.295, dni_valid 4.200, nie_valid 257, foreign_or_other 372, cif_bad_check 16, dni_bad_check 7, nie_bad_check 1 (2023: 4.609/979/66/92/3/5/2). record_id único (27.123/27.123 y 5.755/5.755; sin solape entre los dos YAML). 4.465+1.052 filas con persona física seudonimizada (empresarios individuales con DNI/NIE).
- 5 filas contrastadas con el CSV (registros 2021009715, 2022004411, 2022009257, 2024003134, 2024010386): importe, fecha, tipo, centro, NIF y razón social coinciden; el NIF persona física no aparece en claro (seudónimo).
- Limitaciones: algunos `file_number` están corrompidos por Excel en origen (p. ej. `5,11202E+11`, `1,91E+11` en 2023); no se corrigen. period = año de inscripción (fechas de adjudicación retroceden hasta 2020-21).
