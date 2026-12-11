# Comunitat Valenciana (VC) - descubrimiento de fuentes de contratación pública

Fecha de la investigación: 2026-12-08.

## Resumen
El portal CKAN `dadesobertes.gva.es` publica el Registro Oficial de Contratos de la Generalitat (REGCON/ROC) en un dataset anual por año (2013-2026), CSV con API de datastore, licencia `cc-by` (CKAN), actualización diaria. Cubre contratos adjudicados e inscritos por la Generalitat y su sector público (no administración local). Es la mejor combinación de licencia explícita + descarga reproducible para esta región, con la salvedad de que la licencia CKAN apunta a la definición abierta genérica `cc-by` (sin versión) y que solo cubre adjudicaciones, no licitaciones en curso.

## Fuentes (verificadas vía `https://dadesobertes.gva.es/api/3/action/...`)
| Dataset | URL | Cubre | Filas / tamaño |
|---|---|---|---|
| Listado de contratos inscritos en el ROC 2013..2026 (`eco-gvo-contratos-YYYY`) | https://dadesobertes.gva.es/es/dataset/eco-gvo-contratos-2025 | contratos adjudicados (menores incluidos: "Menor 5000", menor, no menor), lotes, modificaciones de plazo/importe (incidencias), conclusión | 2025: 67.714 filas, CSV 56,8 MB; 2013 CSV 2,5 MB |
| Contratos ROC relacionados con la DANA (`eco-contratos-dana`) | https://dadesobertes.gva.es/es/dataset/eco-contratos-dana | desde 29-oct-2024 | CSV/JSON/XML |
| Estadísticas de contratación (`tra-ocu-contratos-YYYY`) | https://dadesobertes.gva.es/es/dataset/tra-ocu-contratos-2024 | estadística agregada (Observatorio de Contratación) | CSV |
| Datos de contratos en la Comunitat Valenciana (`datos-de-contratos-en-la-comunitat-valenciana`) | https://dadesobertes.gva.es/es/dataset/datos-de-contratos-en-la-comunitat-valenciana | no analizado (formatos HTML/WMS/WFS/GPKG/CSV: parece geoespacial) | |

Publisher: Conselleria de Hacienda y Modelo Económico (origen_datos), organización "Generalitat Valenciana". Frecuencia (campo `frequency`): Diaria. Años: 2013 a 2026 (el dataset 2026 se modificó el 2026-12-08).

## Acceso
- CKAN sin autenticación: `https://dadesobertes.gva.es/api/3/action/package_search?q=contratos`, `package_show?id=eco-gvo-contratos-2025`.
- Datastore activo: `https://dadesobertes.gva.es/api/3/action/datastore_search?resource_id=eb94c040-e7c0-4793-b921-144d2342d531&limit=2` (2025). Resource id 2013: `48c361fd-fdfb-48ac-aec0-5d53ac1ee084`.
- CSV: `https://dadesobertes.gva.es/dataset/3e266e68-c4b6-4f0e-bfef-5b12f0d1f121/resource/eb94c040-e7c0-4793-b921-144d2342d531/download/contratos-inscritos-en...` (2025; la URL completa está en `package_show`). Importes con coma decimal ("1144,5") y fechas "2025/01/23 00:00:00.000000000": normalizar.
- Cada dataset anual se reescribe (no incremental): recargar el año en curso (y el anterior) en cada ciclo.

## Licencia
CKAN `license_id=cc-by`, `license_title="Creative Commons Attribution"`, `license_url=http://www.opendefinition.org/licenses/cc-by`. No se especifica versión (4.0). Aviso legal del portal no localizado (la URL probada devolvió 404): pendiente de verificar. Clasificación: CC BY (versión sin especificar) - tratar como CC BY con atribución; confirmar versión y aviso legal.

## Campos
EJERCICIO, NUMERO_DE_REGISTRO, EXPEDIENTE, CLASE_DE_CONTRATO, NUMERO_DE_LOTES, CONSELLERIA_ENT_ADJUD, UNIDAD, OBJETO, LUGAR_EJECUCION, TIPO, TIPO_TRAMITACION, PROCEDIMIENTO, FORMA_DE_ADJUDICACION, VALOR_ESTIMADO_SIN_IVA, IMPORTE_LICIT_*, IMP_ADJUD_SIN_IVA / IMP_ADJUD_IVA / IMP_TOTAL_ADJUD / IMP_DEFINITIVO_CONTRATO, CIF_NIF_ENMASCARADO, NOMBRE_O_RAZON_SOCIAL, UTE, PYME, NUM_LICITADORES, FECHA_ADJUDICACION, FECHA_FORMALIZACION, fechas de publicación (DOCV/BOE/DOUE/PERFIL), CODIGO_CPV, CPV, fondos europeos, incidencias (modificaciones), TIPO_DE_CONCLUSION, URL_LICITACION (enlace a contrataciondelestado.es).
Datos personales: el nombre/razón social puede ser persona física (contratos menores); el NIF se publica "enmascarado" según el diccionario, pero en la muestra de una empresa (A79102331) aparece completo: el enmascarado solo parece aplicar a personas físicas (no verificado). Riesgo medio.

## Relación con PLACSP
La Generalitat Valenciana aloja sus perfiles de contratante directamente en PLACSP (un acuerdo publicado en el BOE en 2025 lo recoge según búsqueda; convenio de 2015 con Hacienda), y `URL_LICITACION` apunta a contrataciondelestado.es. Por tanto sus licitaciones NO llegan por "agregación" sino de forma nativa: solapamiento total entre el ROC y PLACSP para el ámbito Generalitat. El ROC aporta el registro post-adjudicación (incluidos menores) con licencia explícita; para licitaciones hay que ir a PLACSP.
Aggregated: "no" (publicación nativa).

## Recomendación
Ingerir primero `eco-gvo-contratos-YYYY` (2013-2026) vía CKAN datastore o CSV. Es la fuente regional con licencia CC BY explícita y histórico más largo tras Navarra. Para licitaciones y anuncios hace falta PLACSP.

## Bloqueos / No verificado
- Versión de CC BY y aviso legal del portal (404).
- Cobertura de entes locales: no incluidos (solo Generalitat y sector público instrumental, según descripción).
- Enmascarado de NIF no verificado.
- La referencia de BOE 2025 sobre perfiles en PLACSP viene de un resumen de búsqueda, no abierta directamente.
