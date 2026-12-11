# Galicia (GA) - descubrimiento de fuentes de contratación pública

Fecha de la investigación: 2026-12-08.

## Resumen
El portal `abertos.xunta.gal` solo publica, sobre contratación pública, feeds RSS de actualidad de la Plataforma de Contratos Públicos de Galicia (PCP): últimos días de presentación de ofertas, próximas mesas de contratación, actualidad de la plataforma (últimos 15 días). Licencia explícita CC BY-SA 4.0 (el dataset de mesas figura con CC BY-SA 4.0; un resumen de búsqueda mencionó CC BY 3.0 para él, contradictorio: verificado CC BY-SA 4.0 en la página). No hay datasets de adjudicaciones, contratos formalizados ni menores. El Registro de Contratos del Sector Público Autonómico (Decreto 103/2016) no tiene volcado abierto verificado. Galicia no es ingerible a nivel histórico con licencia explícita; y CC BY-SA obliga a compartir igual.

## Fuentes
| Dataset | Landing | Formato | Licencia | Frecuencia |
|---|---|---|---|---|
| Últimos días de presentación de ofertas (0288) | https://abertos.xunta.gal/catalogo/administracion-publica/-/dataset/0288/ultimos-dias-presentacion-ofertas-plataforma (ficha: https://datos.gob.es/es/catalogo/a12002994-ultimos-dias-de-presentacion-de-ofertas-de-a-plataforma-de-contratos-publicos-de-galicia1) | RSS | CC BY-SA 4.0 | diaria |
| Próximas mesas de contratación (0287) | https://abertos.xunta.gal/catalogo/administracion-publica/-/dataset/0287/proximas-mesas-contratacion-plataforma-contratos | RSS, RDF (metadatos) | CC BY-SA 4.0 | diaria (actualizado 2026-12-08) |
| Actualidade da Plataforma de Contratos Públicos (0252) | https://abertos.xunta.gal/catalogo/administracion-publica/-/dataset/0252/actualidade-plataforma-contratos-publicos | RSS (últimos 15 días, según datos.gob.es) | CC BY-SA 4.0 (según datos.gob.es) | diaria |
| Actualidade da Xunta Consultiva de Contratación (0129) | https://abertos.xunta.gal/catalogo/administracion-publica/-/dataset/0129/actualidade-xunta-consultiva-contratacion | no analizado | no analizada | |

Publisher: Xunta de Galicia (Consellería de Facenda e Administración Pública). Acceso RSS: patrón `.../dataset/<id>/<slug>/101/acceso-aos-datos.rss`. Una petición directa con curl a la URL RSS de 0252 devolvió 403 (posible bloqueo por User-Agent): no verificado el acceso programático. No hay API CKAN (el portal es Liferay; `/api/3/action` no responde).

## Licencia
- Quote (ficha del dataset 0287): "Creative Commons BY-SA 4.0", https://creativecommons.org/licenses/by-sa/4.0/deed.gl. Clasificación: otra licencia abierta explícita (CC BY-SA 4.0, copyleft: obliga a publicar derivados bajo la misma licencia).

## Campos
RSS: estado del procedimiento, tipo de contrato, órgano de contratación, lugar y hora de apertura de mesas, plazo de presentación. Sin NIF, importes ni adjudicatarios. Sin datos personales.

## Relación con PLACSP
Plataforma propia: Plataforma de Contratos Públicos de Galicia (contratosdegalicia.gal). Aparece como plataforma autonómica conectada a PLACSP (resumen de búsqueda sobre portal estatal y OIReScon; mecanismo técnico no verificado). Aggregated: si (no verificado en documento).

## Recomendación
No ingerir Galicia como fuente regional abierta ahora: los feeds son solo de licitaciones en vigor, sin histórico. Para datos de Galicia usar PLACSP agregado (licencia por aclarar) y, aparte, solicitar a la Xunta el volcado del Registro de Contratos con licencia.

## Bloqueos / No verificado
- No hay adjudicaciones/contratos abiertos.
- CC BY-SA 4.0 (copyleft) condiciona cómo republicar.
- No verificado: contenido real de los RSS (403 al acceder por curl), datasets 0252 y 0129 por ficha propia, existencia de otras descargas en contratosdegalicia.gal.
