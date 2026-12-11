# Comunidad de Madrid (MD) - descubrimiento de fuentes de contratación pública

Fecha de la investigación: 2026-12-08.

## Resumen
No he encontrado datos abiertos a nivel de contrato de la Comunidad de Madrid. El portal de datos abiertos regional (`datos.comunidad.madrid`, CKAN, licencia CC BY por defecto) solo publica estadísticas agregadas de contratación (Instituto de Estadística). El Portal de la Contratación Pública (`contratos-publicos.comunidad.madrid`) es consultable por web pero, en lo visto, sin descarga masiva ni API, y su aviso legal reserva derechos. Los datasets "Actividad contractual" que aparecen en datos.gob.es son del Ayuntamiento de Madrid (no de la Comunidad). Conclusión: Madrid no es ingerible con licencia explícita hoy.

## Fuentes (table)
| Fuente | URL (verificada) | Qué es | Licencia |
|---|---|---|---|
| CKAN `datos.comunidad.madrid` - "Contratos administrativos de la Comunidad Autónoma por tipo de contrato" (id 1914620) | https://datos.comunidad.madrid/api/3/action/package_search?q=contratos | estadística agregada (Instituto de Estadística) | `cc-by` (CKAN) |
| ídem por formas de adjudicación (1914621) y por procedimientos (1933725) | misma API | estadística agregada | `cc-by` |
| Portal de la Contratación Pública | https://contratos-publicos.comunidad.madrid/ | perfiles de contratante, buscador web; estadísticas del Registro de Contratos en /servicios-consultas/estadisticas-registro-contratos | sin licencia de reutilización; aviso legal restrictivo |
| Ayuntamiento de Madrid "Actividad contractual" (l01280796) | https://datos.gob.es/es/catalogo/l01280796-actividad-contractual1 | contratos formalizados, modificaciones, menores del Ayuntamiento (NO regional), mensual | no analizada (fuera de alcance) |

Búsquedas CKAN con "licitaciones", "adjudicaciones", "contratos menores", "Registro de Contratos": sin datasets de procedimientos individuales. API: `https://datos.comunidad.madrid/api/3/action/package_search` (sin autenticación; redirige 307 en la ruta /catalogo/).

## Licencia
- CKAN: `license_id=cc-by` ("Creative Commons Attribution") en los datasets estadísticos. Clasificación para esos: CC BY, pero de datos agregados sin utilidad a nivel de expediente.
- Aviso legal del Portal de la Contratación (https://contratos-publicos.comunidad.madrid/aviso-legal-0): no menciona datos abiertos ni licencia; solo prohíbe "La reproducción, distribución, comercialización o transformación no autorizadas". Clasificación: no reutilizable sin autorización (unclear/restrictiva).

## Campos
Solo agregados (tipo/forma/procedimiento por año). Sin NIF, órgano ni importe por contrato en lo verificado.

## Relación con PLACSP
Plataforma propia: Portal de la Contratación Pública de la Comunidad de Madrid. Interconectada con PLACSP desde el 2 de junio de 2017 mediante ficheros de sindicación XML-ATOM (nota de la Comunidad: https://www.comunidad.madrid/noticias/2017/06/07/contratos-comunidad-publican-plataforma-contratacion-estatal, visto en resultados de búsqueda; no abierta directamente). Es decir, sus licitaciones llegan a PLACSP por agregación (feed `PlataformasAgregadasSinMenores.atom`), pero los contratos menores no.

## Recomendación
No priorizar Madrid. Única vía hoy: PLACSP (licencia a aclarar) o solicitar a la Comunidad una licencia/descarga explícita. Alternativa a evaluar aparte: Ayuntamiento de Madrid (no es CCAA).

## Bloqueos / No verificado
- No hay dataset de contratos individuales con licencia abierta.
- No verificado: existencia de un export (XML/Atom) público del portal de contratación, ni de un dataset en datos.gob.es del publisher Comunidad de Madrid para contratos (la búsqueda solo devolvió el del Ayuntamiento).
- Aviso legal del portal de datos abiertos regional no consultado.
