# Cantabria (CB) - Descubrimiento de fuentes de contratación pública

Fecha de la consulta: 2026-12-08.

## Resumen

Cantabria no publica contratacion como dato abierto oficial. El Portal de Transparencia ofrece paginas HTML (plan de contratacion, menores por seccion) con pie CC BY 3.0 ES, sin descarga masiva. La unica base descargable es un CSV de terceros (contratosdecantabria.es, congelado) y un dataset de la Universidad de Cantabria (otro sujeto, licencia no explicita).

## Fuentes

| Dataset | Publicador | Cubre | Años | Formato | URL de descarga | Frecuencia |
|---|---|---|---|---|---|---|
| [Consulta de contratos del Gobierno de Cantabria / Portal de Transparencia (HTML)](https://transparencia.cantabria.es/contratacion-publica) | Gobierno de Cantabria | contratos menores (listados por seccion), plan de contratacion, registro de contratos (remite al RCSP estatal) | variable (planes 2022-2025; menores listados por ano) | Paginas HTML + algunos XLSX de seguimiento | https://transparencia.cantabria.es/contratacion-publica | continua (HTML) |
| [contratosdecantabria.es - CSV completo (tercero, congelado)](https://contratosdecantabria.es) | Jaime Gomez-Obregon (tercero, NO oficial) | adjudicaciones Gobierno de Cantabria (scraping del portal de transparencia) | hasta ~2020 (el autor dice que ya no se actualiza) | CSV.gz ~4,3 MB | https://contratosdecantabria.es/downloads/contratos.csv.gz | congelado |
| [Contratos administrativos (Universidad de Cantabria)](https://datos.gob.es/es/catalogo/u01600001-contratos-administrativos) | Universidad de Cantabria | contratos de la UC adjudicados y prorrogados | 2022-2023 | PDF, XLSX | https://datos.unican.es/gobierno/38/contratos-administrativos.xlsx | Anual |

## Licencia

Pie de https://transparencia.cantabria.es/contratacion-publica: "Los contenidos de este portal se publican bajo la licencia Creative Commons Atribucion 3.0 Espana." La pagina del Registro Publico de Contratos dice que Cantabria no ha desarrollado registro propio y remite al estatal.

Clasificacion: **CC BY 3.0 ES para contenidos HTML; sin dataset oficial reutilizable. Tercero: CC BY 3.0 ES (derivado). UC: unclear.**

## Campos

Sin esquema oficial descargable. El CSV de terceros: esquema no verificado (no descargado).

## Relación con PLACSP

Cantabria usa PLACSP (la pagina de contratacion explica la Plataforma de Contratacion del Sector Publico). Los datos estructurados deben obtenerse de PLACSP.

## Recomendación

**No recomendada** como fuente regional publicable. Opciones: (a) usar PLACSP filtrando por organos de Cantabria (licencia a aclarar); (b) solicitar al Gobierno de Cantabria una exportacion CC BY 4.0 del portal de transparencia; (c) no usar el CSV del tercero (derivado, congelado, RGPD).

## Bloqueos/No verificado

- Url `transparencia.cantabria.es/web/transparencia/consulta-contratos-gobierno` (fuente del tercero) devuelve 404 hoy.
- Esquema del CSV de terceros no verificado.
- Uso de PLACSP por el Gobierno de Cantabria: verificado solo por el texto de la pagina de transparencia; sin comprobar feed de sindicacion.
