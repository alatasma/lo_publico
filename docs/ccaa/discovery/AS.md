# Principado de Asturias (AS) - Descubrimiento de fuentes de contratación pública

Fecha de la consulta: 2026-12-08.

## Resumen

Asturias publica via datos.gob.es (publicador Principado de Asturias) 28 distribuciones en descargas.asturias.es: contratos 2019-2024 (CSV/XLSX/ODS por ano), menores 2016-2020 y emergencia COVID-19, con ID PLACE, CPV, adjudicatario y modificaciones. Licencia CC BY 4.0 explicita por distribucion. Actualizacion anual (ultima 2025-08-12; falta 2025).

## Fuentes

| Dataset | Publicador | Cubre | Años | Formato | URL de descarga | Frecuencia |
|---|---|---|---|---|---|---|
| [Contratacion publica de la Comunidad Autonoma del Principado de Asturias](https://datos.gob.es/es/catalogo/a03002951-contratacion-publica-asturias) | Principado de Asturias | licitaciones/contratos mayores, menores, adjudicaciones, formalizados, modificaciones, resoluciones, emergencia COVID-19 | 2016-2020 (menores), 2019-2024 (todos), 2020-2021 COVID | CSV (~14-45 MB/ano, separador de control, Latin-1), XLSX, ODS; JSON/XML solo menores y COVID | https://descargas.asturias.es/asturias/opendata/SectorPublico/contratacion/dataset-contratacion-centralizada-{2019..2024}.csv ; https://descargas.asturias.es/asturias/opendata/SectorPublico/contratacion/dataset-contratos-menores2016-2020.csv ; https://descargas.asturias.es/asturias/opendata/SectorPublico/contratacion/contratos-emergencia-covid.csv | Anual (modificado 2025-08-12; no hay fichero 2025 -> 404 el 2026-12-08) |
| [Perfil del contratante (2015-2017, XLS)](https://datos.gob.es/es/catalogo/a03002951-perfil-del-contratante) | Principado de Asturias | licitaciones | 2015-2017 | XLS (ftp.asturias.es) | https://datos.gob.es/es/catalogo/a03002951-perfil-del-contratante | cerrado |

## Licencia

URL de licencia en cada distribucion: https://creativecommons.org/licenses/by/4.0/deed.es_ES (la ficha de datos.gob.es no muestra el nombre). Terminos generales del Principado (https://ideas.asturias.es/licencias-terminos-uso): contenidos y datasets bajo CC BY 4.0 salvo indicacion contraria; reconocimiento a 'Administracion del Principado de Asturias'.

Clasificacion: **CC BY 4.0**.

## Campos

Cabecera real (2024, ~100 columnas): N INSCRIPCION; ANO; CLASIFICACION GENERAL; N EXPEDIENTE ORGANO; F. DE ALTA; OBJETO; PRESUPUESTO; IVA; CARACTERISTICAS CONTRATO; ESTADO CONTRATO; ENTE CONTRATANTE; ORGANO CONTRATANTE; ID. PLACE; TIPO SOLICITUD; MODALIDAD; CODIGO CPV; T. TRAMITACION; PLAZO EJECUCION; PROC. ADJUDICACION; FORMA ADJUDICACION; IMP. ADJ. (con IVA / impuesto); F. ADJ.; F. FORMALIZACION; T./N./IMPORTE MODIFICACION; resolucion (causa, fecha); NIF/CIF CONTRATISTA; RAZON SOCIAL CONTRATISTA; ADJUDICADOS A PYMES; recursos; OFERTAS INCURSAS EN PRESUNCION DE ANORMALIDAD; PORCENTAJE DE BAJA. Separador no estandar (caracter de control), importes con coma, fechas dd/mm/aaaa. Incluye menores. Riesgo datos personales: NIF + razon social de personas fisicas.

## Relación con PLACSP

El dataset procede del Registro de Contratos del Principado; contiene `ID. PLACE` (identificador PLACSP), por lo que se puede cruzar con PLACSP. Asturias publica en PLACSP directamente (no plataforma propia).

## Recomendación

**Recomendado** como fuente publicable para 2019-2024 (cuando se incorporen 2025+, repetir). Es la unica fuente autonomica con CPV, bajas, modificaciones y resolucion. Descarga reproducible: URLs fijas por ano en descargas.asturias.es (HEAD para `Last-Modified`/`Content-Length`). Atribuir 'Principado de Asturias, CC BY 4.0'. Complementar 2025+ con PLACSP (si se aclara la licencia) o esperar la siguiente carga anual.

## Bloqueos/No verificado

- No existe fichero 2025 (HEAD 404 el 2026-12-08).
- Encoding exacto (Latin-1 vs cp1252) no verificado: la cabecera se vio con caracteres corruptos.
- Distribucion 'Perfil del contratante' 2015-2017 (XLS): no inspeccionada; licencia CC BY 4.0 segun resultados de busqueda.
- Para el perfil se hizo solo una lectura por rango (2,5 KB) y HEAD.
