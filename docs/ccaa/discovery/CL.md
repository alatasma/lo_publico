# Castilla y León (CL): fuentes oficiales de contratación pública

Fecha de investigación: 2026-12-08. Solo metadatos y muestras de ≤2 filas; no se descargaron ficheros completos.

## Resumen

Castilla y León publica en su portal Opendatasoft (analisis.datosabiertos.jcyl.es) 15 datasets de contratación bajo CC BY 4.0 ES, con API v2.1 y exportación completa CSV/JSON sin autenticación. Cubren contratos ordinarios (formalizados, 9.972 filas), menores (131.256), basados en acuerdo marco, modificados, desistimientos/desiertos y emergencia, desde 2019. Es la mejor fuente de las seis regiones en cuanto a licencia + formato + API para adjudicaciones, aunque sin CPV ni lugar.

## Fuentes

| Dataset | Publicador | Cubre | Años | Formato | Acceso | Licencia | Clase | Actualiz. | Verif. |
|---|---|---|---|---|---|---|---|---|---|
| [Contratos ordinarios (formalizados)](https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-ordinarios/) | Junta de Castilla y León | contratos formalizados | 2019-presente | CSV, JSON, JSONL, XLSX, GeoJSON (Opendatasoft exports) | `https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-ordinarios/exports/csv` | CC BY 4.0 ES (campo license del metadato) | CC BY 4.0 | No indicada (modificado 2026-11-03) | sí |
| [Contratos menores](https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-menores/) | Junta de Castilla y León | contratos menores | 2019-presente | CSV, JSON, JSONL, XLSX, GeoJSON (Opendatasoft exports) | `https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-menores/exports/csv` | CC BY 4.0 ES (campo license del metadato) | CC BY 4.0 | No indicada (modificado 2026-11-03) | sí |
| [Contratos basados en acuerdo marco](https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-basados-en-acuerdo-marco/) | Junta de Castilla y León | adjudicaciones derivadas de acuerdo marco | 2019-presente | CSV, JSON, JSONL, XLSX, GeoJSON (Opendatasoft exports) | `https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-basados-en-acuerdo-marco/exports/csv` | CC BY 4.0 ES (campo license del metadato) | CC BY 4.0 | No indicada (modificado 2026-11-03) | sí |
| [Contratos modificados](https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-modificados/) | Junta de Castilla y León | modificaciones | 2019-presente | CSV, JSON, JSONL, XLSX, GeoJSON (Opendatasoft exports) | `https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-modificados/exports/csv` | CC BY 4.0 ES (campo license del metadato) | CC BY 4.0 | No indicada (modificado 2026-11-03) | sí |
| [Contratos: desistimiento, renuncia, desierto](https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-desistimiento-renuncia-desierto/) | Junta de Castilla y León | licitaciones sin adjudicación | 2019-presente | CSV, JSON, JSONL, XLSX, GeoJSON (Opendatasoft exports) | `https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-desistimiento-renuncia-desierto/exports/csv` | CC BY 4.0 ES (campo license del metadato) | CC BY 4.0 | No indicada (modificado 2026-11-03) | sí |
| [Contratos de emergencia](https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-de-emergencia/) | Junta de Castilla y León | emergencia | 2020-2022 (congelado, modificado 2022-10-28) | CSV, JSON, JSONL, XLSX, GeoJSON (Opendatasoft exports) | `https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-de-emergencia/exports/csv` | CC BY 4.0 ES (campo license del metadato) | CC BY 4.0 | No indicada (modificado 2026-11-03) | sí |
| [Datasets SACYL (ordinarios, menores, modificados, acuerdo marco)](https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-basados-en-acuerdo-marco-de-sacyl/) | Junta de Castilla y León (SACYL) | contratos formalizados, menores, modificaciones, acuerdo marco | hasta 2021 en menores/ordinarios/modificados SACYL (modificado 2021-06-21); acuerdo marco SACYL actualizado 2026-12-04 | CSV/JSON/XLSX | `https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-menores-sacyl/exports/csv` | CC BY 4.0 ES | CC BY 4.0 | mixta; la mayoría congelada desde 2021 | sí |
| [Contratos Hacienda Agregado](https://analisis.datosabiertos.jcyl.es/explore/dataset/contratos-agregado/) | Junta de Castilla y León | agregados estadísticos | hasta 2023-09 | CSV/JSON | `https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/contratos-agregado/exports/csv` | sin licencia en el metadato (license=null) | unclear | congelado | sí |

## Licencia

Campo `license` de los metadatos de cada dataset (API `catalog/datasets/<id>`): **"CC BY 4.0 ES"** (contratos-ordinarios, -menores, -basados-en-acuerdo-marco, -modificados, -desistimiento..., -de-emergencia, y los SACYL). Excepción: `contratos-agregado` tiene `license: null`. URL de licencia asumida https://creativecommons.org/licenses/by/4.0/deed.es (no verificada en el portal; confirmar el aviso legal del portal).

Clasificación: **CC BY 4.0**.

## Campos

Ordinarios: `codigo_contrato`, `fecha_formalizacion`, `titulo`, `organo`, `procedimiento_de_adjudicacion`, `tipo_de_contrato`, `presupuesto_de_licitacion_iva_incluido`, `no_ofertas_presentadas`, `presupuesto_de_adjudicacion_iva_incluido`, `identidad_del_adjudicatario`, `nif_adjudicatario`, `plazo_de_ejecucion_meses/dias`, `enlace_de_publicacion` (deep link a PLACSP). No hay CPV, lugar ni NIF del órgano. Riesgo de datos personales: el NIF de autónomos/personas físicas no está enmascarado (muestra verificada solo con empresas); aplicar filtro.

## Relación con PLACSP

Los `enlace_de_publicacion` apuntan a contrataciondelestado.es (PLACSP, p. ej. `.../wps/poc?uri=deeplink:detalle_licitacion&idEvl=...` y PDFs de formalización), por lo que la Junta publica en PLACSP. Estos datasets son un registro propio (Hacienda) que se superpone a PLACSP: permite enlazar con registros PLACSP por `enlace_de_publicacion`/código de expediente.

Agregado en PLACSP: **si**.

## Recomendación

Ingerir primero `contratos-ordinarios`, `contratos-menores`, `contratos-basados-en-acuerdo-marco` y `contratos-modificados` vía `https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/<id>/exports/csv` (o `/records?limit=100&offset=` para paginar; el export no requiere auth). Reproducible: usar `modified` en `/catalog/datasets/<id>` como versión. Publicar con atribución 'Junta de Castilla y León, CC BY 4.0'.

## Bloqueos/No verificado

- URL de licencia no verificada (solo texto en metadato).
- Sin CPV/lugar/fecha de licitación; solo fase de formalización/adjudicación.
- NIF de personas físicas: pseudonimizar o excluir antes de publicar.
- `contratos-agregado` sin licencia; excluir.
- Datasets SACYL congelados desde 2021-06-21 salvo acuerdo marco.
- No verificado: tamaño exacto de exportaciones; frecuencia declarada (el portal no la indica).
