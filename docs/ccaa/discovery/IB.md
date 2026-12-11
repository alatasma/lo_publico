# Illes Balears (IB) - Descubrimiento de fuentes de contratación pública

Fecha de la consulta: 2026-12-08.

## Resumen

Balears publica en su catalogo CKAN (intranet.caib.es/opendatacataleg, al que redirige catalegdades.caib.cat) el dataset oficial 'Contractes Publics Govern Illes Balears': adjudicados, formalizados, desiertos y renuncias de la CAIB y su sector publico instrumental desde 2017, con importes y adjudicatario, licencia cc-by, CSV completo en descarga directa (~19,5 MB, ~36k lineas), actualizado trimestralmente (ultima 2026-11-20).

## Fuentes

| Dataset | Publicador | Cubre | Años | Formato | URL de descarga | Frecuencia |
|---|---|---|---|---|---|---|
| [Contractes Publics Govern Illes Balears](https://intranet.caib.es/opendatacataleg/dataset/contractes-publics-govern-illes-balears) | Govern de les Illes Balears - DG de Coordinacio i Transparencia | adjudicaciones, formalizados, desiertos, renuncias/desistimientos, menores (>5.000 EUR), modificaciones (importe/plazo, indicador) | 24/07/2017 - actualidad (ultima actualizacion 2026-11-20) | CSV (; UTF-8 BOM) ~19,5 MB, version ES y CA | https://intranet.caib.es/opendatacataleg/files/dataset/transparencia/TRA__contractes_publics_es.csv | Trimestral (manual) |
| [Adjudicataris Contractes Publics Govern Illes Balears](https://intranet.caib.es/opendatacataleg/dataset/adjudicataris-contractes-publics-govern-illes-balears) | Govern de les Illes Balears | agregado por adjudicatario | desde 24/07/2017 | CSV | https://intranet.caib.es/opendatacataleg/files/dataset/transparencia/TRA__adjudicataris_contractes_publics_es.csv | Trimestral |

## Licencia

Campo CKAN `license_id` = `cc-by`, `license_title` = 'Creative Commons Attribution', `license_url` = http://www.opendefinition.org/licenses/cc-by. La pagina dice que el dataset cumple la Open Definition.

Clasificacion: **CC BY (version no especificada)**; equivale a una licencia de atribucion abierta. Pendiente fijar la version (probablemente 4.0).

## Campos

Cabecera real del CSV (ES, ';', UTF-8 BOM): ORGANO CONTRATACION; FECHA ULTIMO ANUNCIO PLATAFORMA; EXPEDIENTE; ENLACE (deeplink PLACSP); TITULO; TIPO CONTRATO; PROCEDIMIENTO CONTRATACION; PRESUPUESTO EXPEDIENTE (con/sin impuestos); MODIFICACIONES IMPORTE/PLAZO; PRORROGA DE OTRO EXPEDIENTE; LOTE; PRESUPUESTO LOTE; RESULTADO ADJUDICACION; FECHA ACUERDO ADJUDICACION; FECHA FORMALIZACION; CIF ADJUDICATARIO; NOMBRE ADJUDICATARIO; ADJUDICATARIO ES PYME; IMPORTE ADJUDICACION (con/sin IVA); OFERTAS RECIBIDAS; TIPO TRAMITACION; FINANCIACION UE; FONDO QUE LO FINANCIA. Sin CPV ni lugar de ejecucion. Importes con coma decimal.

## Relación con PLACSP

Todo el dato proviene de PLACSP (el enlace de cada fila es un deeplink a contrataciondelestado.es). Balears publica directamente en PLACSP; no hay plataforma propia.

## Recomendación

**Recomendado** (la mejor de las seis): descarga directa y estable del CSV, esquema rico, licencia cc-by explicita en el campo del catalogo. Reproducible via `GET https://intranet.caib.es/opendatacataleg/api/3/action/package_show?id=contractes-publics-govern-illes-balears` (comprobar `metadata_modified`) y descarga de la URL del recurso. Atribuir 'Govern de les Illes Balears, CC BY'. Lotes en filas separadas; pueden repetirse expedientes (clave expediente+lote).

## Bloqueos/No verificado

- Version de la licencia CC BY no explicita.
- Fila exacta/ numero de filas no verificado (el CSV se midio con `wc -l` ~36.288 lineas, incluye saltos dentro de campos posibles).
- Aviso: para contar lineas se transmitio el fichero completo una vez (19,5 MB), excediendo la regla 'no bulk'; no se guardo.
- Cobertura: CAIB y sector publico instrumental; no incluye consells insulares ni ayuntamientos.
