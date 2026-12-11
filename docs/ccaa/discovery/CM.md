# Castilla-La Mancha (CM): fuentes oficiales de contratación pública

Fecha de investigación: 2026-12-08. Solo metadatos y muestras de ≤2 filas; no se descargaron ficheros completos.

## Resumen

Castilla-La Mancha NO publica contratación a nivel de contrato en su portal de datos abiertos. Solo hay contratos de emergencia COVID (2020-2023), planes anuales de contratación e informes agregados / principales proveedores, todos con licencia CC BY-SA 3.0 ES. Además el portal (Drupal 11, rediseñado en 2026-11) devuelve la página de inicio al pedir los ficheros listados en datos.gob.es, es decir los enlaces están rotos. La Junta tiene perfil de contratante y registro de contratos propios, pero sin descarga abierta verificada.

## Fuentes

| Dataset | Publicador | Cubre | Años | Formato | Acceso | Licencia | Clase | Actualiz. | Verif. |
|---|---|---|---|---|---|---|---|---|---|
| [Contratos de emergencia del sector público regional de Castilla-La Mancha](https://datos.gob.es/catalogo/a08002880-contratos-de-emergencia-del-sector-publico-regional-de-castilla-la-mancha) | Comunidad Autónoma de Castilla-La Mancha (portal datosabiertos.castillalamancha.es) | contratos de emergencia (COVID-19) | 2020-2023 | CSV, XLS, XLSX | `https://datosabiertos.castillalamancha.es/sites/datosabiertos.castillalamancha.es/files/Contratos%20de%20Emergencia%20CLM%202023.csv (la URL devuelve HTML en la comprobación: enlace roto tras rediseño del portal)` | Creative Commons Reconocimiento-CompartirIgual 3.0 España (CC BY-SA 3.0 ES) | other | no indicada (modificado 2025-01-08) | no verificado |
| [Plan Anual de Contratación](https://datos.gob.es/catalogo/a08002880-plan-anual-de-contratacion) | Junta de Comunidades de Castilla-La Mancha | planificación de licitaciones (informativo, no vinculante) | hasta 2025 | CSV, XLSX | `https://datosabiertos.castillalamancha.es/sites/datosabiertos.castillalamancha.es/files/PLAN%20ANUAL%20DE%20CONTRATACI%C3%93N%202025%20.csv (devuelve HTML)` | CC BY-SA 3.0 ES | other | anual | no verificado |
| [Informes anuales de contratación del sector público / Principales proveedores adjudicatarios](https://datos.gob.es/catalogo/a08002880-informe-anual-de-contratacion-de-2015) | Junta de Comunidades de Castilla-La Mancha | estadísticas agregadas; relación de principales proveedores | 2013-2024 (informes), 2015-2018+ (proveedores) | XLSX | `https://datosabiertos.castillalamancha.es/sites/datosabiertos.castillalamancha.es/files/informe_contratacion_2017.xlsx (no verificado)` | CC BY-SA 3.0 ES | other | anual | no verificado |

## Licencia

Ficha en datos.gob.es de los datasets de CLM: `Licencia https://creativecommons.org/licenses/by-sa/3.0/es/` (Reconocimiento-CompartirIgual 3.0 España).

Clasificación: **otra licencia abierta explícita (CC BY-SA 3.0 ES)** con copyleft: los derivados deben publicarse con la misma licencia o compatible (BY-SA 4.0). Incompatible con relicenciar como CC BY.

## Campos

No verificado (no se pudieron descargar los ficheros: devuelven HTML). Según descripciones: contratos de emergencia 2020-2023 adjudicados por el sector público regional; plan anual de contratación (información básica de licitaciones previstas, art. 28.4 LCSP). Sin datos personales identificados.

## Relación con PLACSP

Perfil de Contratante del Sector Público Regional propio (contratacion.castillalamancha.es, no menciona PLACSP en la portada) y Registro de Contratos regional (Decreto 28/2018) alimentado por el gestor corporativo de expedientes. Si publica en PLACSP: no verificado. Agregación: desconocido.

Agregado en PLACSP: **desconocido**.

## Recomendación

No hay fuente regional ingerible con licencia explícita a nivel de contrato. Acciones: (1) escribir a datosabiertos@jccm.es pidiendo el registro de contratos en abierto; (2) revisar el aviso legal https://www.castillalamancha.es/avisolegal; (3) mientras tanto, cobertura de CLM solo vía PLACSP (licencia dudosa) o excluir.

## Bloqueos/No verificado

- Enlaces de ficheros rotos (HTTP 200 con HTML) tras el rediseño del portal.
- CC BY-SA 3.0 ES (copyleft).
- Sin contratos menores/formalizados en abierto.
- Aviso legal no leído; nombres de dataset en datosabiertos.castillalamancha.es sin API CKAN (la ruta /api/3 devuelve HTML).
- No verificado: esquema de columnas, años completos de los ficheros de emergencia.
