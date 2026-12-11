# País Vasco / Euskadi (PV) - descubrimiento de fuentes de contratación pública

Fecha de la investigación: 2026-12-08.

## Resumen
Open Data Euskadi ofrece una API REST de contrataciones (`https://api.euskadi.eus/procurements/...`), sin autenticación, con cuatro recursos: contracting-notices (740.356 registros), contracts (739.073), contracting-authorities (940) y companies (9.467). Cubre Gobierno Vasco y también entidades locales/forales (el campo `scope` incluye CAPV y provincias). La licencia general del portal es Creative Commons Reconocimiento 4.0 (por conjunto de datos CC BY 4.0 o licencia libre de reutilización de información pública); la distribución "API de contrataciones" aparece en datos.gob.es bajo CC BY 4.0. Riesgo: el recurso `companies` expone NIF/DNI completos de personas físicas.

## Fuentes
| Fuente | URL (verificada) | Cubre | Filas |
|---|---|---|---|
| API Contracting Notices | https://api.euskadi.eus/procurements/contracting-notices | anuncios/expedientes: estado (p. ej. Adjudicación), tipo, procedimiento, presupuesto sin IVA, órgano, entidad, contrato menor, SARA, fondos UE | 740.356 |
| API Contracts | https://api.euskadi.eus/procurements/contracts | contratos adjudicados: CIF y razón social adjudicatario, fecha adjudicación/firma/fin, importe con y sin IVA, duración, CPV | 739.073 |
| API Contracting Authorities | https://api.euskadi.eus/procurements/contracting-authorities | poderes adjudicadores (NIF, ámbito, NUTS, entidades) | 940 |
| API Companies | https://api.euskadi.eus/procurements/companies | registro de licitadores (NIF, municipio, actividades) | 9.467 |
| Doc de la API | https://opendata.euskadi.eus/webopd00-apicontract/es/?api=procurements | | |
| XLSX por poder adjudicador/año (p. ej. EITB 2025) | https://opendata.euskadi.eus/catalogo/-/registro-contratos-grupo-euskal-irrati-telebista-del-2025/ | contratos de un ente, mensual, CC BY 4.0 (vía datos.gob.es) | |

Años: el rango real no se ha verificado (la API contiene registros con fecha de publicación 2025 y expedientes antiguos, p. ej. código SE/08/14); en `contracts` se observó una fecha errónea (2926-09-24) en el primer registro: validar fechas. Paginación: `?_pageSize=N&_page=M` (respuesta con totalItems, totalPages, _links.next). Filtros (ej. `contractProcedureStatus=5`) devuelven 200; no se han explorado todos.

## Licencia
- Información legal Open Data Euskadi (https://www.euskadi.eus/gobierno-vasco/-/informacion-legal-opendata/): el contenido "estará sujeta a la licencia Creative Commons que aparece en su página principal" (Reconocimiento 4.0); cada conjunto sigue "la licencia claramente establecida para cada conjunto de datos", que puede ser "Licencia de reconocimiento de autoría" o "licencia libre y gratuita de reutilización de la información pública". Condiciones: no alterar el contenido, no desnaturalizar, citar la fuente, mencionar la fecha de última actualización.
- datos.gob.es (distribución "API de contrataciones" de datasets de contratos): CC BY 4.0, https://creativecommons.org/licenses/by/4.0/.
- La página de documentación de la API no muestra licencia propia: clasificación CC BY 4.0 por el catálogo (confianza media; verificar por recurso).

## Campos
- notices: id, code (expediente), object, entity/org, contractingAuthority (NIF, nombre, ámbito, NUTS), contractType, contractProcedureStatus, contractProcedureType, budgetWithoutVAT, minorContract, sara, financedEuropeanFunds, recoveryPlan, publicationDate.
- contracts: id, object, contractType, procedureStatus/Type, CIF (enmascarado en el ejemplo: XXXXX112F), socialReason (en el ejemplo, el nombre de una persona física), awardDate, companySignatureDate, contractEndDate, awardAmount, awardAmountWithoutVAT, monthsContractDuration, CPV, minorContract.
- Datos personales: sí. `contracts.socialReason` incluye nombres de autónomos (aunque el CIF viene enmascarado) y `companies.identificationNumber` muestra DNI completo (ej. 8 dígitos + letra). Riesgo alto: excluir/enmascarar `companies` y pseudonimizar personas físicas.

## Relación con PLACSP
Plataforma propia: Kontratazio publikoa en Euskadi (https://www.contratacion.euskadi.eus). La búsqueda sobre OIReScon cita al Gobierno Vasco entre las plataformas que publican por agregación, y un convenio de interconexión con el Ministerio de Hacienda se publicó en el BOPV el 2 de febrero de 2026 (según resultado de búsqueda; no he podido abrir el documento). Solapamiento: parcial/en curso, probablemente creciente desde 2026. Contratos menores propios de la plataforma vasca no pasan al feed agregado.

## Recomendación
Fuente a ingerir primero tras Navarra/Valencia: la API `contracts` + `contracting-notices` (cobertura histórica amplia, mejor modelo de datos). Pre-requisitos: confirmar licencia por escrito en la ficha de la API/dataset, pseudonimizar personas físicas y no ingerir `companies`.

## Bloqueos / No verificado
- Licencia exacta de la API en sí (solo inferida del catálogo).
- Rango de años, límites de rate, y relación 1:1 entre notices y contracts.
- Alcance exacto de la interconexión PLACSP (2026).
- El dataset "Contrataciones en Euskadi durante el 2024" (opendata.euskadi.eus/catalogo/-/estadistica/contrataciones-en-euskadi-durante-el-2024/, CC BY 4.0, XLSX 130 KB) parece estadística de contratación (probablemente laboral), no ingerible.
