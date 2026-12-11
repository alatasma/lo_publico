# Inventario de limitaciones (2026-12-08)

Severidad: **A** = impide un uso previsto o afecta a la seguridad · **M** = obliga a tratar los datos con cuidado · **B** = menor.
Tipo: D = datos de origen · M = modelo/código · C = cobertura · L = legal/acceso · S = seguridad.

| ID | Sev. | Tipo | Limitación | Evidencia | Mitigación / siguiente paso |
|---|---|---|---|---|---|
| L-01 | A | M | **Importes agregados no sumables**: el importe se repite en todos los resultados de un proceso (acuerdos marco); los totales de la fase 1 están inflados (agregación 212.573 → 93.556 M€) | SEM-06/07 | `amounts_additive` y `amount_scope` en el esquema. No publicar sumas hasta tratarlo |
| L-02 | A | S | **FileVault desactivado**: datos personales y clave sin cifrar en disco | `fdesetup status` | Activar FileVault (usuario) |
| L-03 | A | S | **La clave de seudonimización no tiene copia de seguridad** | `tmutil` | `scripts/pseudonym_key_backup.sh export` a un soporte offline (usuario) |
| L-04 | A | S | v1 (y v2) siguen en disco y **v1 contiene DNI/NIE fuera de RAW** | PRV-01 v1 | Borrar tras aprobación. Mientras tanto, 700/600 y fuera de Git |
| L-05 | A | L | Registro de Contratos y SiREC **sin autorización**: no hay modificaciones, prórrogas, fechas de adjudicación de la plataforma Junta ni el histórico anterior a 2018 | `06-licencias` | Carta 1 |
| L-06 | M | L | PLACSP: `robots.txt` `Disallow: /` frente a su publicación como datos abiertos. No hay licencia explícita | LIC-01 | Carta 2. Descarga mínima y secuencial |
| L-07 | M | M | `first_publication_date` mal derivada (solo usa la versión vigente) | TMP-05 | `first_notice_date` sobre todas las versiones (esquema) |
| L-08 | M | M | "Adjudicación" incluye desiertos y desistimientos (56.967). "Contrato" = resultado con fecha o número de formalización | CNT-04/05/06 | `result_kind` y vista `contract` |
| L-09 | M | M | Un solo nivel de organismo: DIR3 (entidad) y órgano de contratación mezclados en `org_key` | ENT-02 | `public_entity` + `contracting_body` |
| L-10 | M | D | Agregación y XML de la Junta: sin fecha de adjudicación, sin identificador del órgano hasta 2024 y sin documentos | COV-08/09/10 | Solo con datos de la Junta (L-05) |
| L-11 | M | D | Junta menores: sin CPV, presupuesto ni identificador del órgano; fechas de adjudicación nulas en el 48–73 % (2018–2021); `ID_EXPEDIENTE` reutilizado | COV-08/09, fase 1 | Clave compuesta (aplicada). Resto irrecuperable en abierto |
| L-12 | M | D | 6.535 `TenderResult` duplicados en origen | DUP-04 | `is_exact_duplicate` |
| L-13 | M | D | Fechas implausibles (1.430 menores antes de 2000; formalización antes de adjudicación en 2.075 casos) | TMP-01/02 | Marcar y no corregir en silencio |
| L-14 | M | M | Clasificación de proveedores: el 23 % son candidatos con precisión baja (acrónimos) | ENT-01 + revisión manual | Detector de acrónimos, BORME y revisión humana |
| L-15 | M | C | TED 2016–2022: 0 % enlazable (sin UUID ni identificadores en la API) | TED-06 | XML masivo (16 GB, viable) |
| L-16 | M | C | Descarga TED filtrada por ES61: pierde anuncios con lugar de ejecución fuera o vacío (≥ 14 casos detectados) | TED-08 | Ampliar el filtro con el NIF/ID de los compradores andaluces |
| L-17 | M | M | El UUID de agregación apunta a veces al anuncio y no al procedimiento | TED-01 | `ted_link.method` |
| L-18 | M | C | Sin directorio oficial de órganos de la Junta: no se puede medir su cobertura | `02-cobertura` §2 | Descargar DIR3 oficial (fase siguiente) |
| L-19 | M | C | 11 municipios sin órgano en PLACSP (≥1 por fallo de cruce) y 17 con órgano pero sin procesos | COV-11 | Comprobación manual y plataformas municipales/provinciales |
| L-20 | B | D | 95 filas malformadas en Junta CSV (`\|` sin escapar) | fase 1 | Conservadas como `malformed` |
| L-21 | B | M | Las FK no existen físicamente (Parquet) | `01-integridad` | PostgreSQL local |
| L-22 | B | S | Residuos de patrón DNI dentro de códigos estructurados (20.570), coherentes con el azar | PRV-02/03 | Revisión ocasional. No es posible excluirlo al 100 % |
| L-23 | B | M | Los documentos (pliegos) no se descargan: 1,44 M referencias | COV-10 | Descarga selectiva futura con minimización |
| L-24 | B | M | El esquema propuesto solo está validado sintácticamente (`pglast`), no ejecutado | `07-esquema` | Ejecutar en PostgreSQL local |
| L-25 | B | L | Avisos legales propios de PLACSP no legibles (WAF/JavaScript) | `06-licencias` | Consulta a la DGPE |
| L-26 | B | C | Nº de expediente sin órgano no sirve para cruzar (miles de falsos positivos) | fase 1, TED | Usar siempre el par órgano + expediente |
| L-27 | B | M | Clasificación y revisión de muestras hechas por el auditor (un sistema de IA) | ENT, TED-07 | Confirmación humana |
