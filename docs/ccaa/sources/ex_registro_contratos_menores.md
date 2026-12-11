# ex_registro_contratos_menores

Junta de Extremadura, Registro de Contratos, listado trimestral de contratos menores. `publication_candidate: PENDIENTE`.

- Fuente: https://www.juntaex.es/w/registro-contratos-1t-2026 (y homólogas `registro-contratos-NT-AAAA`); XLSX en `https://www.juntaex.es/documents/77055/621084/<nombre>.xlsx` (nombre distinto cada trimestre; URL explícita sin parámetro `?t=`; 1T 2024 requiere el UUID en la ruta).
- Licencia: **sin licencia abierta -> PENDIENTE.** Aviso legal https://www.juntaex.es/aviso-legal (leído 2026-12-08): "Su uso, reproducción, distribución, comunicación pública, transformación o cualquier otra actividad similar o análoga, queda totalmente prohibida salvo que medie autorización expresa de la JUNTA DE EXTREMADURA. La licencia de uso de cualquier contenido de este sitio Web, otorgada al Usuario, se limita a la descarga de dicho contenido y el uso privado del mismo. De conformidad con el artículo 8 de la Ley 37/2007 ... la reutilización de la información ... estará sometida, entre otras, a las siguientes condiciones generales: (a) Que el contenido de la información no sea alterado. (b) Que no se desnaturalice el sentido de la información (c) Que se cite la fuente y (d) Que se mencione la fecha de la última actualización." No autoriza expresamente la redistribución y "no alterado" choca con normalizar al esquema común. Habría que pedir autorización expresa.
- Cobertura cargada (trimestres con XLSX alcanzable): 2023 2T+3T (conjunto), 2023 4T, 2024 1T-4T, 2025 1T-4T, 2026 1T. 2T 2026 aún no publicado; 1T/3T 2023 sin página; 2022 y anteriores en .xls (no cargados). Filas: 14.908; 12.006; 36.556 (2024-1T); 9.638; 14.161; 7.149; 14.580; 4.590; 4.531; 6.674; 10.105 = 134.898.
- Mapeo con nombres alternativos por esquema (17 a 47 columnas según trimestre): record_id=Número de registro; file_number=Código del expediente; title=Objeto; body_name=Consejería/Organismo/Entidad (alternativa: Denominación órgano de contratación, porque en 2023-2T3T la primera es una fórmula VLOOKUP sin valor); contract_type; province; cpv; NIF y Denominación del adjudicatario; award_amount_tax_excl / award_amount_tax_incl (`amount_semantics: ambos`; hasta 2024 solo con impuestos); fechas de adjudicación y formalización. is_minor=true.
- process_key `[record_id]`.

## Calidad
- award_date 100 %; formalization_date 99,7-100 %; importe con IVA 100 %; importe sin IVA solo desde 2025 (y 2023); en 2024 no existe.
- nif_kinds: cif_valid 128.666, dni_valid 5.621, foreign_or_other 457, nie_valid 86, cif_bad_check 57, dni_bad_check 5; 6 filas sin NIF. Personas físicas seudonimizadas en 5.712 filas.
- Unicidad de record_id dentro de cada trimestre; globalmente 129.988 record_id distintos sobre 134.898 filas: 4.910 repetidos entre trimestres (el XLSX de 2024-1T tiene 36.556 filas y solapa con otros trimestres; también 2023-2T3T/2023-4T). Hay que deduplicar por record_id antes de agregar.
- Fechas de adjudicación anómalas: mínimas 2001 (2023-2T3T) y 2012 (2024-1T); 3 filas anteriores a 2015.
- Anomalía: en 2023-2T3T "Imp. Adjudicación sin Impuesto" vale 0 con importe con impuestos > 0 en algunos registros (p. ej. CM0000010148/2023: 0 / 14.496,96); no se corrige.
- 5 filas contrastadas con el XLSX (CM010217/23, CM0000006642/2023, CM0000010148/2023, CM007157/23, CM010067/23): tipo, expediente, NIF, adjudicatario, fecha e importes coinciden.
