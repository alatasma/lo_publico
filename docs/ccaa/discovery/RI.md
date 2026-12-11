# La Rioja (RI): fuentes oficiales de contratación pública

Fecha de investigación: 2026-12-08. Solo metadatos y muestras de ≤2 filas; no se descargaron ficheros completos.

## Resumen

La Rioja publica en su portal Dato Abierto (ias1.larioja.org/opendata, catálogo harvested en datos.gob.es) el dataset 'Contratación Pública' (licitaciones, adjudicaciones y formalizaciones desde 2014, con CPV, lugar de ejecución, lotes, adjudicatario e importes) y contratos menores por año 2018-2026, todos CC BY 4.0, en CSV/XML/XLS/JSON sin autenticación. Es la segunda mejor fuente tras CyL/Aragón y la única con ciclo completo (licitación a formalización) y datos actuales (2026-10).

## Fuentes

| Dataset | Publicador | Cubre | Años | Formato | Acceso | Licencia | Clase | Actualiz. | Verif. |
|---|---|---|---|---|---|---|---|---|---|
| [Contratación Pública (contratacion_electronica)](https://datos.gob.es/catalogo/a17002943-contratacion-publica1) | Gobierno de La Rioja (Dato Abierto, ias1.larioja.org/opendata) | licitaciones, adjudicaciones, formalizaciones, renuncias/desistimientos, lotes | 2014-presente (datos con fechas hasta 2026-10) | CSV (;), XLS, XML, JSON | `https://ias1.larioja.org/opendata/download?r=Y2Q9MTc5fGNmPTAz (CSV; ...PTA0 JSON, ...PTAx XLS, ...PTAy XML)` | Creative Commons Attribution 4.0 (campo Licencia en datos.gob.es) | CC BY 4.0 | diario (metadato) | sí |
| [Contratos menores {año} Comunidad Autónoma de La Rioja](https://datos.gob.es/catalogo/a17002943-contratos-menores-2026-comunidad-autonoma-de-la-rioja) | Gobierno de La Rioja | contratos menores | 2018-2026 (un dataset por año) | CSV (;), XML, XLS, JSON | `https://ias1.larioja.org/opendata/download?r=Y2Q9MTE3NXxjZj0wMw%3D%3D (2026 CSV; r es base64 de 'cd=1175|cf=03')` | Creative Commons Attribution 4.0 | CC BY 4.0 | diario (metadato) | sí |
| [Coronavirus: contratos de emergencia](https://datos.gob.es/catalogo/a17002943-coronavirus-contratos-de-emergencia1) | Gobierno de La Rioja | emergencia | desde 2020-03-17 | XLS | no verificado | CC BY 4.0 | CC BY 4.0 | semanal (histórico) | no verificado |

## Licencia

Ficha datos.gob.es de los tres datasets: `Licencia https://creativecommons.org/licenses/by/4.0/` (Creative Commons Attribution 4.0). La página de licencia del portal (web.larioja.org/dato-abierto/soporte-ayuda#uso) no pudo leerse (403 Cloudflare).

Clasificación: **CC BY 4.0** (verificada vía metadato DCAT en datos.gob.es).

## Campos

Contratación Pública: `CODIGO_EXPEDIENTE`, `ANO_EXPEDIENTE`, `ORGANO_CONTRATACION`, `UNIDAD_COMPETENTE`, `UNIDAD_PROPONENTE`, `OBJETO_CONTRATO`, `PRESUPUESTO_LICITACION`, `VALOR_ESTIMADO`, `LUGAR_EJECUCION` (NUTS), `TIPO_CONTRATO`, `FORMA_ADJUDICACION`, `CRITERIOS_VALORACION`, fechas de publicación (licitación/adjudicación/formalización/renuncia/desistimiento), `ESTADO_LICITACION`, `ENLACE_LICITACION`, `CPVS`, `ANUNCIOS`, `ADJUDICA_*` (lote, tipo ident., identificador, nombre, importe, nº licitadores, resultado, fechas). Menores: `COD_CONTRATO`, `DEPARTAMENTO`, `TIPO_EXPEDIENTE`, `TERC_CIF`, `TERC_NOMBRE`, `CONCEPTO`, `FECHA`, `IMPORTE_EJERCICIO`. Formato: ';' separador, latin-1, importes con ceros a la izquierda y coma decimal. Riesgo: nombres de personas físicas (NIF enmascarado en menores).

## Relación con PLACSP

Plataforma propia (larioja.org/contratacion-publica; contratación electrónica del Gobierno de La Rioja); los enlaces del dataset apuntan a ese portal, no a PLACSP. Si el perfil también se agrega en PLACSP: no verificado (los anuncios DOUE de grandes licitaciones aparecen en TED). Agregación: desconocido.

Agregado en PLACSP: **desconocido**.

## Recomendación

Ingerir `contratacion_electronica.csv` (resource `https://ias1.larioja.org/opendata/download?r=Y2Q9MTc5fGNmPTAz`) y los `Contratos menores {año}` (descubrir `r=` vía `https://datos.gob.es/apidata/catalog/dataset/a17002943-contratos-menores-{año}-comunidad-autonoma-de-la-rioja.json`). Primera prioridad entre regiones con ciclo completo.

## Bloqueos/No verificado

- Portal larioja.org / web.larioja.org bloqueado (403 Cloudflare); usar ias1.larioja.org y datos.gob.es.
- Licencia verificada solo por metadato datos.gob.es.
- Codificación latin-1, relleno con espacios, importes con ceros.
- Menores contiene nombres de personas físicas.
- Relación con PLACSP desconocida (posible duplicidad).
