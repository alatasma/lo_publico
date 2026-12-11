# Canarias (CN) - Descubrimiento de fuentes de contratación pública

Fecha de la consulta: 2026-12-08.

## Resumen

Canarias publica un unico dataset oficial de contratacion (CKAN datos.canarias.es, API CKAN v3 abierta sin autenticacion), actualizado mensualmente, con contratos adjudicados y formalizados (incluidos menores) del Gobierno de Canarias desde 2020 publicados en PLACSP. Licencia: CC BY 4.0 por defecto segun el aviso legal del portal.

## Fuentes

| Dataset | Publicador | Cubre | Años | Formato | URL de descarga | Frecuencia |
|---|---|---|---|---|---|---|
| [Contratos adjudicados y formalizados del Gobierno de Canarias (desde 01/01/2020)](https://datos.canarias.es/catalogos/general/dataset/contratos-adjudicados-y-formalizados-del-gobierno-de-canarias) | Gobierno de Canarias - Consejería de Hacienda y Relaciones con la UE | adjudicaciones, formalizados, menores | 2020 - actualidad (modificado 2026-12-01) | CSV (;) ~58,7 MB + diccionario de datos CSV | https://datos.canarias.es/catalogos/general/dataset/c915a5c5-a0da-4e3d-8a97-039f46add0ac/resource/96154b4a-5212-46c7-8bd9-36599a8165b9/download/contratos_desde_01_01_2020.csv | Mensual |
| [Contratos adjudicados y formalizados del Gobierno de Canarias. 2019](https://datos.canarias.es/catalogos/general/dataset/contratos-adjudicados-y-formalizados-del-gobierno-de-canarias-2019) | Gobierno de Canarias | adjudicaciones, formalizados | 2019 | CSV (no verificado) | https://datos.canarias.es/catalogos/general/dataset/contratos-adjudicados-y-formalizados-del-gobierno-de-canarias-2019 | cerrado (no verificado) |

## Licencia

Campo CKAN `license_id`: `gobcan-aviso-legal` -> https://datos.canarias.es/portal/aviso-legal-y-condiciones-de-uso

Cita (apartado 3, Condiciones de la reutilizacion): "Todos los conjuntos de datos que ofrece el Gobierno de Canarias, si no se indica lo contrario, se publican bajo los terminos de la licencia Creative Commons-Reconocimiento (CC-by 4.0), y que permite: Copiar, distribuir y divulgar publicamente. [...] Utilizar con fines comerciales o no comerciales."

Nota: la ficha de la iniciativa en datos.gob.es (https://datos.gob.es/es/iniciativas/open-data-del-gobierno-de-canarias) indica CC0 1.0. Clasificacion: **CC BY 4.0** (la mas restrictiva, usar atribucion).

## Campos

Diccionario oficial (CSV): objeto_contrato, entidad_adjudicadora, procedimiento_contratacion, tramitacion_tipo, lote, adjudicacion_fecha, adjudicataria_nif, importe_ofertado, expediente_numero, licitacion_enlace (deeplink PLACSP), licitacion_estado, clasificacion_cpv, contrato_tipo, publicacion_fecha, publicacion_medio, licitacion_resultado, pliego_enlace, perfil_contratante_enlace, financiacion_europea, fuente_financiacion(_id), localizador_programa_ue, formula_revision_precios. Valores desconocidos: `_U`; no aplicable: `_Z`. Sin nombre de adjudicatario. Riesgo datos personales: NIF de personas fisicas en menores.

## Relación con PLACSP

Los datos proceden de PLACSP (columna `licitacion_enlace` = deeplink contrataciondelestado.es y `perfil_contratante_enlace` = sindicacion/Canarias). Canarias no tiene plataforma propia; publica directamente en PLACSP.

## Recomendación

**Recomendado** como fuente regional publicable. Descarga reproducible: `GET https://datos.canarias.es/catalogos/general/api/3/action/package_show?id=contratos-adjudicados-y-formalizados-del-gobierno-de-canarias` y bajar la URL del recurso CSV (comprobar `last_modified`). Registrar la atribucion 'Gobierno de Canarias, CC BY 4.0'. Cruzar con PLACSP por `expediente_numero`/`licitacion_enlace` para importes y nombre.

## Bloqueos/No verificado

- Discrepancia CC0 (datos.gob.es) vs CC BY 4.0 (aviso legal).
- Dataset 2019 separado: no inspeccionado en detalle.
- Filas totales no verificadas (CSV de 58,7 MB; no descargado). Solo se leyo cabecera y 2 filas por rango HTTP.
- Cobertura limitada al Gobierno de Canarias y su sector publico.
