# Comunidad Foral de Navarra (NC) - descubrimiento de fuentes de contratación pública

Fecha de la investigación: 2026-12-08.

## Resumen
El portal CKAN `datosabiertos.navarra.es` publica, bajo CC BY 4.0 explícita (URI europea `CC_BY_4_0` en el campo licencia), tres familias de datos de contratación del Portal de Contratación de Navarra: anuncios de licitación, adjudicaciones y Registro de Contratos (2007-2024 por año + año vigente). Formato CSV (XLS en 2007-2017) con datastore API, sin autenticación, actualización diaria. Es la mejor fuente por claridad de licencia. Limitación: los dumps vivos parecen cubrir solo el periodo reciente (1.817 anuncios, 2.376 adjudicaciones, 6.526 contratos en año vigente) y los NIF vienen enmascarados.

## Fuentes (verificadas vía `https://datosabiertos.navarra.es/api/3/action/...`)
| Dataset (id CKAN) | Landing | Cubre | Filas | Formato |
|---|---|---|---|---|
| `anuncios-licitaciones` | https://datosabiertos.navarra.es/dataset/anuncios-licitaciones | licitaciones publicadas (estado, cancelaciones) | 1.817 | CSV |
| `adjudicaciones-licitaciones` | https://datosabiertos.navarra.es/dataset/adjudicaciones-licitaciones | adjudicaciones publicadas | 2.376 | CSV |
| `registro-de-contratos-ano-vigente` | https://datosabiertos.navarra.es/dataset/registro-de-contratos-ano-vigente | Registro de contratos, año en curso | 6.526 | CSV |
| `registro-de-contratos` (2007-2024) | https://datosabiertos.navarra.es/dataset/registro-de-contratos | Registro de contratos anual (CSV 2018-2024, XLS 2007-2017) | ~0,4-1,4 MB por año | CSV/XLS |
| `*-2025` (anuncios, adjudicaciones, registro) | p. ej. https://datosabiertos.navarra.es/dataset/registro-de-contratos-2025 | cortes del año 2025 | | CSV |

Publisher: Gobierno de Navarra. Frecuencia: DAILY (año vigente y feeds), ANNUAL (histórico). Cubre administración foral y entidades contratantes del Portal (incluye entes como ANAIN; entidades locales no verificado).

## Acceso
- API CKAN: `https://datosabiertos.navarra.es/api/3/action/package_show?id=<id>`; `datastore_search?resource_id=<rid>&limit=N`.
- Resource ids: anuncios `dda1af7c-0dcd-4992-9852-ded6b1e7625d`; adjudicaciones `177017bf-e28e-4e37-9ff8-b53eda79251f`; registro vigente `f32c7662-3500-44c5-b699-7cab103dd5ab`; registro 2024 `3d449f28-2502-4c83-aa49-ea9ad9e09292`.
- CSV directo, p. ej. `https://datosabiertos.navarra.es/dataset/9299f0a6-755b-480c-b97a-78a51582db77/resource/dda1af7c-0dcd-4992-9852-ded6b1e7625d/download/contrataciones_anuncios.csv`.
- Importes con coma decimal y fechas dd/mm/aaaa: normalizar. Los dumps de feed se reescriben: no son históricos acumulativos; guardar snapshots propios.

## Licencia
CKAN: `license_id=CC-BY-4.0`, "Creative Commons Attribution 4.0", `license_url=http://publications.europa.eu/resource/authority/licence/CC_BY_4_0` en todos los datasets de contratación. Aviso legal del portal no localizado (URL probada 404). Clasificación: CC BY 4.0.

## Campos
- anuncios: Entidad, Organo, Modalidad, TipoContrato, Procedimiento, CriterioAdjudicacion, BreveDescripcion, PrecioLicitacion, ValorEstimado, FechaPublicacion, codigoNUTS, LugarEjecucion, Estado, Motivo, PlazoEjecucion, CPV. (Sin id de expediente.)
- adjudicaciones: Entidad, Organo, Denominacion, Modalidad, TipoContrato, Procedimiento, TipoExpediente, ValorEstimado, PrecioLicitacion, ImporteAdjudicacion, Num_Participantes, Plazo_Ejecucion, CPV, Adjudicatarios, Estado.
- registro: organismo, Titulo, tipo, procedimiento, importes, Adjudicatario, NIF, fechas de adjudicación/publicación/formalización, CPV, lotes, cláusulas sociales/ecológicas, nº participantes.
- Datos personales: NIF enmascarado (`****5239*`, `****4298*`): bajo riesgo, pero NIF parciales impiden cruzar por CIF; nombre de persona física posible en Adjudicatario(s).

## Relación con PLACSP
Plataforma propia: Portal de Contratación de Navarra (Ley Foral 2/2018; medio oficial de publicidad). Un blog sectorial la lista entre las 7 plataformas autonómicas que llegan a PLACSP por agregación (resultado de búsqueda, no verificado en fuente oficial). Solapamiento previsible con el feed agregado, excluidos menores.

## Recomendación
Ingerir primero Navarra (mejor claridad de licencia y API reproducible): `adjudicaciones-licitaciones` + `anuncios-licitaciones` + `registro-de-contratos` (histórico 2007-2024 + año vigente). Dado el enmascarado de NIF, la clave de unión con PLACSP será título/organismo/importe/fecha, no CIF.

## Bloqueos / No verificado
- NIF enmascarados; anuncios sin id de expediente.
- Rango temporal real de los datasets "vigente" no comprobado; sin histórico de anuncios/adjudicaciones previo a 2025 salvo el registro 2007-2024.
- Aviso legal del portal (404); agregación PLACSP de Navarra no verificada oficialmente.
- No verificado si incluye entidades locales.
