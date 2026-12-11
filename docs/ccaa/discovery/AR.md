# Aragón (AR): fuentes oficiales de contratación pública

Fecha de investigación: 2026-12-08. Solo metadatos y muestras de ≤2 filas; no se descargaron ficheros completos.

## Resumen

Aragón publica en su CKAN (opendata.aragon.es) cuatro datasets de contratación con CC-BY-4.0: el Registro de Contratos de la CA desde 2023 (mayores, menores y encargos, con CPV, NIF del órgano y adjudicatario, lotes e importes con/sin IVA), el histórico Contratos Gobierno de Aragón 2009-2025 (XLS por año), los anuncios del perfil del contratante (hasta feb-2021) y las convocatorias de licitación del BOA (desde 2014). La API CKAN (`/api/3/action/package_search`) funciona sin autenticación.

## Fuentes

| Dataset | Publicador | Cubre | Años | Formato | Acceso | Licencia | Clase | Actualiz. | Verif. |
|---|---|---|---|---|---|---|---|---|---|
| [Registro de Contratos de la Comunidad Autónoma de Aragón - Desde 2023 (mayores, menores, encargos a medios propios)](https://opendata.aragon.es/datos/catalogo/dataset/registro-de-contratos-de-la-comunidad-autonoma-de-aragon-desde-2023) | Dirección General de Contratación, Patrimonio y Organización (Gobierno de Aragón) | contratos mayores, contratos menores, encargos a medios propios, modificaciones/estado del expediente | 2023-presente (trimestres) | CSV, JSON, XML, XLSX | `https://opendata.aragon.es/GA_OD_Core/download?resource_id=3132&formato=csv (3132 mayores, 3133 menores, 3134 encargos)` | CC-BY-4.0 (license_id CKAN) | CC BY 4.0 | tiempo real (metadato); modificado 2026-05-14 | sí |
| [Contratos Gobierno de Aragón (desde 2009)](https://opendata.aragon.es/datos/catalogo/dataset/contratos-gobierno-de-aragon) | Dirección General de Contratación, Patrimonio y Organización | contratos adjudicados, contratos menores | 2009-2025 (un recurso HTML/XLS por año; 83 recursos) | HTML, XLS (por año, con y sin menores) | `http://serviciosciudadano.aragon.es/cgi-bin/AODB/BRSCGI?CMD=VERLST&BASE=CONT&DOCS=1-150000&SEC=OPENDATACONTXLS&SORT=-EJER%2CCMEN&SEPARADOR=&%40EJER-GE=2025&%40EJER-LE=2025&PROC-C=&IDAD-C=&ORGA-C=&TIPC-C=&CMEN-C= (parámetro @EJER = año)` | CC-BY-4.0 | CC BY 4.0 | anual (modificado 2026-02-04) | sí |
| [Anuncios del Perfil del Contratante del Gobierno de Aragón](https://opendata.aragon.es/datos/catalogo/dataset/anuncios-del-perfil-del-contratante-del-gobierno-de-aragon) | Dirección General de Contratación, Patrimonio y Organización | anuncios de licitación y complementarios (histórico) | hasta 2021-02-12 (después todo en PLACSP) | CSV, JSON, XML | `https://opendata.aragon.es/GA_OD_Core/download?resource_id=284&sort=fechapublicacion%20desc&formato=csv` | CC-BY-4.0 | CC BY 4.0 | diario (metadato), pero datos cortados en 2021-02 | sí |
| [Licitaciones públicas (BOA)](https://opendata.aragon.es/datos/catalogo/dataset/convocatorias-adjudicaciones-licitaciones-publicas) | Secretaría General Técnica, Dpto. Presidencia, Justicia y Cultura (BOA) | anuncios de convocatoria de licitación en el BOA | desde 2014-01-01 | XML, JSON | `https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VERLST&OUTPUTMODE=JSON&BASE=BOLE&DOCS=1-10000&SEC=OPENDATABOAJSON&SORT=-PUBL&SEPARADOR=&MATE-C=04LIC` | CC-BY-4.0 | CC BY 4.0 | diario | sí |

## Licencia

Metadato CKAN de los cuatro datasets: `license_id: CC-BY-4.0`, `license_title: "Creative Commons Attribution 4.0"`, `license_url: https://creativecommons.org/licenses/by/4.0/`.

Clasificación: **CC BY 4.0**.

## Campos

Registro 2023+ (schema verificado con 2 filas vía `GA_OD_Core/preview`): `anyo`, `trimestre`, `organo_contratacion`, `nif_organo_contratacion`, `numero_de_expediente`, `modalidad`, `tipo_de_contrato`, `procedim_adjudicacion`, `tramitacion`, `objeto_del_contrato`, `cpv`, `estado_del_expediente`, `es_un_lote`, `numero_de_lote`, `sujeto_regulacion_armonizada`, `VALOR_ESTIMADO_(SIN_IVA)`, `PRESUP_BASE_LICIT_*`, `IMPORTE_ADJUDIC_*`, fechas de licitación/adjudicación/formalización/inicio/fin, `razon_social_adjudicatario`, `nif_adjudicatario`, `nacionalidad`, `tipo_de_entidad` (PYME), `num_ofertas_recibidas`, `subcontrataciones`. NIF de personas físicas enmascarado (`***4119**`). Fechas dd/mm/yyyy.

## Relación con PLACSP

El perfil del contratante del Gobierno de Aragón y entidades locales adheridas pasó a PLACSP el 2021-02-12 (texto del dataset de anuncios: "a partir de esa fecha todos los anuncios y licitaciones se publican en la Plataforma de Contratación del Sector Público"). El Registro de Contratos es un registro propio de la Administración aragonesa. Agregación en PLACSP: sí.

Agregado en PLACSP: **si**.

## Recomendación

Ingerir `registro-de-contratos-de-la-comunidad-autonoma-de-aragon-desde-2023` (resource_id 3132 mayores, 3133 menores, 3134 encargos; `https://opendata.aragon.es/GA_OD_Core/download?resource_id=<id>&formato=csv`) y descubrir recursos con `package_show`. Segunda fase: histórico 2009-2022 del dataset `contratos-gobierno-de-aragon` (XLS por año; schema por verificar).

## Bloqueos/No verificado

- Histórico 2009-2022 solo en XLS por año en servidor http antiguo; schema no verificado.
- Descarga dinámica sin paginación verificada; no se descargaron ficheros completos.
- Cobertura limitada a Administración de la CA y su sector público.
- Duplicidad con PLACSP (misma contratación) a reconciliar por expediente.
