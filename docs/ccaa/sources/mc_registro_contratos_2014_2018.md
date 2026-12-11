# mc_registro_contratos_2014_2018 — Región de Murcia, Registro Público de Contratos (mayores) 2014-2018

Misma fuente y mapeo que `mc_registro_contratos` (ver ese documento); se separa porque **2014-2018 está en codificación CP850** (MS-DOS: en el CSV "NEGOCIACIàN" = NEGOCIACIÓN, "ANµLISIS" = ANÁLISIS),
delimitador `;` sin comillas y `fechaformalizacion` como **número de serie Excel** (`42004` = 31/12/2014, convertido por `stage`). El framework solo admite una codificación por fuente
(y el orden de prueba utf-8 -> cp1252 -> latin-1 no la detecta), por lo que se fija `encoding: cp850`; no hay columna `fechaInicio` en estos años.
- **Licencia**: Aviso legal de datosabiertos.regiondemurcia.es (https://datosabiertos.regiondemurcia.es/avisolegal, enlazado como licencia en la ficha de datos.gob.es): "Reutilización: el uso de documentos que obran en poder de organismos y entidades del sector público de la Región de Murcia, por personas físicas o jurídicas, con fines comerciales o no comerciales"; se rige por la Ley 37/2007; condiciones: citar la fuente ("Origen de los datos"), mencionar la fecha de última actualización, no desnaturalizar. Titular del sitio: Fundación Integra. **PENDIENTE (revisión jurídica)**: licencia propia, no CC BY 4.0/CC0.
- Semántica de importes: desconocido (igual que arriba).
## Calidad
- Filas: 2014 1.180 · 2015 1.268 · 2016 1.354 · 2017 1.408 · 2018 1.064 (6.274). formalization_date 100 %; importes 100 %; award_date no existe. 0 fechas anómalas; máx. adjudicación 35,9 M€.
- `nif_kinds`: cif_valid 5.912 · masked_by_source 323 · foreign_or_other 33 · cif_bad_check 5 · dni_valid 1. Unicidad: 6.274 filas -> 6.018 claves (file_number, body_name).
- Acentos verificados en staging tras decodificar (p. ej. "NEGOCIACIÓN SIN PUBLICIDAD", "APLICACIÓN INFORMÁTICA"). Fecha de la 1ª fila: 42004 -> 2014-12-31.
## Nota de procedencia
Los ficheros RAW están en `data/raw/ccaa/mc_contratos_mayores/` (descargados con un id de prueba anterior, ya sin YAML); `acquire` con este source_id los reutiliza (`skipped_unchanged`) y `stage` los lee desde esa ruta.
