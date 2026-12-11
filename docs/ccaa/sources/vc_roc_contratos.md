# vc_roc_contratos — Comunitat Valenciana, Registro Oficial de Contratos (REGCON/ROC)

- **Fuente**: dadesobertes.gva.es, datasets CKAN `eco-gvo-contratos-YYYY` (2013-2026), un CSV por año (UUID propio por año -> lista explícita en `urls`).
  Publicador: Conselleria de Hacienda y Modelo Económico. Frecuencia declarada: diaria (el dataset anual se reescribe; recargar 2025-2026 en cada ciclo).
- **Descarga**: 14 ficheros, ~295 MB (2013: 2,5 MB … 2025: 56,8 MB; 2026: 40 MB a 2026-12-08). CSV `;`, UTF-8 (BOM), misma cabecera de 72 columnas todos los años.
- **Licencia**: CKAN `license_id=cc-by`, "Creative Commons Attribution", `license_url=http://www.opendefinition.org/licenses/cc-by` (ficha `package_show`). Sin versión.
  Las páginas de aviso legal del portal (`/es/avis-legal`, `/es/pagina/avis-legal` en dadesobertes.gva.es y portaldadesobertes.gva.es) devuelven 404 y la página
  "Información para reutilizadores" no menciona CC. => **publication_candidate: PENDIENTE** (CC BY sin versión; no verificable CC BY 4.0).
  Atribución: "Generalitat Valenciana — Portal de Datos Abiertos. Registro Oficial de Contratos de la Generalitat. Creative Commons Attribution."
- **Cobertura**: contratos adjudicados e inscritos por la Generalitat y su sector público (no entidades locales), incl. menores ("Menor", "Menor 5000"), lotes e incidencias.
  Filas: 2013 2.833 · 2014 7.299 · 2015 8.799 · 2016 8.838 · 2017 10.918 · 2018 24.716 · 2019 29.457 · 2020 28.863 · 2021 31.065 · 2022 34.272 · 2023 23.854 · 2024 37.432 · 2025 67.714 · 2026 47.610 (total 363.670).
  El año del fichero es el `EJERCICIO` de inscripción, no el de adjudicación (hay adjudicaciones del año anterior).

## Semántica de importes (diccionario de datos del propio dataset CKAN, `extras_json`)
`IMP_ADJUD_SIN_IVA` = "importe adjudicado del contrato sin el IVA"; `IMP_TOTAL_ADJUD` = "importe total adjudicado" (con IVA); `IMPORTE_LICIT_SIN_IVA`, `VALOR_ESTIMADO_SIN_IVA` = "sin el IVA".
=> `amount_semantics: ambos`, `budget_semantics: sin_iva`.
**Aviso**: los importes de adjudicación son del *contrato* y se repiten en cada fila de lote/adjudicatario (p. ej. `705/2022.Bis`: 20 filas con el mismo 28.198.291,4). Los `IMPORTE_LOTE_*` NO suman el importe adjudicado
(en 307 de 410 contratos multifila de 2025 la suma de lotes difiere), por lo que no se usan. Sumar `award_amount_*` por fila sobrecontaría los contratos multilote (~15 % de filas comparte clave); agrupar por `process_key`.

## Mapeo
record_id NUMERO_DE_REGISTRO · file_number EXPEDIENTE · title OBJETO · body_name CONSELLERIA_ENT_ADJUD · contract_type TIPO · procedure PROCEDIMIENTO · cpv CODIGO_CPV · execution_place LUGAR_EJECUCION ·
is_minor CLASE_DE_CONTRATO ∈ {Menor, Menor 5000} (valor exacto: "No menor" contiene "menor") · budget_tax_exclusive IMPORTE_LICIT_SIN_IVA · estimated_value VALOR_ESTIMADO_SIN_IVA ·
award_amount_tax_excl IMP_ADJUD_SIN_IVA · award_amount_tax_incl IMP_TOTAL_ADJUD · award_date FECHA_ADJUDICACION · formalization_date FECHA_FORMALIZACION · publication_date FECHA_PUBL_ADJ_FORM_PERFIL ·
n_tenders NUM_LICITADORES · supplier_tax_id CIF_NIF_ENMASCARADO · supplier_name NOMBRE_O_RAZON_SOCIAL. Fechas `2025/01/23 00:00:00.000000000` (formato `%Y/%m/%d`).
No mapeado: `URL_LICITACION` (en 82 % de filas vale "No encontrada"), CONCEPTO (nombre del lote), incidencias, etc. No hay campos de contacto.
`process_key: [file_number, body_name]`.

## Calidad (DuckDB sobre staging)
- Fechas: award_date 100 % en todos los años; formalization_date 62-91 % (los menores no la informan); publication_date 9-19 %.
- Importes: award_amount_tax_excl/incl 100 %; budget_tax_exclusive 100 % (2013-17), 30-39 % (2018-23), 79-87 % (2024-26) (los menores no tienen licitación); is_minor 74-89 % en 2013-2023 y 19-31 % desde 2024.
- Fechas anómalas (errores de la fuente): 3 filas (`2001-06-26` en 2016, `0202-09-18` en 2023, `0206-02-10` en 2026). Mayor adjudicación 369,97 M€; 0 negativos.
- `nif_kinds`: cif_valid 328.962 · foreign_or_other 485 · cif_bad_check 28 · klm_valid 1. 34.194 filas sin NIF: la fuente anonimiza personas físicas
  ("PERSONA FÍSICA QUE DESARROLLA ACTIVIDAD ECONÓMICA" con CIF vacío), por lo que no hay nombres de personas.
- Unicidad: 363.670 filas -> 307.586 claves (periodo, file_number, body_name) distintas: ~15 % son filas adicionales de lotes/adjudicatarios del mismo expediente. 3 filas sin expediente o sin órgano.
- Revisión manual de 5 filas (registro 1, 5001, 40001, 60001, 67000 de 2025) contra el CSV: coinciden importes (coma decimal), fechas y adjudicatarios.

## Limitaciones
- Nombre de órgano con variantes de mayúsculas/espacios entre años ("CONSELLERIA DE SANIDAD" vs "Conselleria de Sanidad"); normalizar al comparar.
- Licitaciones en curso no incluidas (solo adjudicados); solapa con PLACSP para el ámbito Generalitat.
- Versión de CC BY y aviso legal no verificados (ver licencia).
