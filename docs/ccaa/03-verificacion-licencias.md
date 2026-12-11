# Verificación de licencias de reutilización (CCAA) — 2026-12-08

Regla: se publica solo si una licencia abierta explícita (CC BY 4.0/3.0, CC0 o equivalente) o unos términos de reutilización explícitos que permitan republicar con atribución se verifican en una página OFICIAL del publicador (o ficha datos.gob.es del propio publicador). Todas las URL se leyeron el 2026-12-08 (HTTP directo; no se usó Wayback: web.archive.org está bloqueado en esta herramienta y la consulta `archive.org/wayback/available` dio timeout).

## Resumen

| source_id | Veredicto | Licencia verificada | Fuente oficial |
|---|---|---|---|
| `vc_roc_contratos` | PUBLICABLE | CC BY 4.0 (general del portal) + CKAN `cc-by` | portaldadesobertes.gva.es/es/avis-legal |
| `ib_contratos_caib` | PUBLICABLE | CC BY 3.0 España (versión solo en el enlace de la página oficial) | caib.es/sites/opendatacaib/ca/politica_i_termes_dus/ |
| `ri_contratacion_electronica` | PUBLICABLE (solo vía datos.gob.es) | CC BY 4.0 | datos.gob.es/es/catalogo/a17002943-contratacion-publica1 |
| `ri_contratos_menores` | PUBLICABLE_CON_CONDICIONES | CC BY 4.0 (verificado en 2020, 2022, 2025, 2026; 2018 sin campo licencia; 2019/2021/2023/2024 sin comprobar) | fichas datos.gob.es |
| `pv_contratos_api` | NO_VERIFICADO | El OpenAPI no declara licencia; el aviso legal solo da la regla general | euskadi.eus informacion-legal-opendata |
| `ct_pscp_publicacions` | PUBLICABLE_CON_CONDICIONES | Llicència oberta d'ús d'informació – Catalunya | web.gencat.cat/.../llicencies |
| `mc_*` (4) | PUBLICABLE_CON_CONDICIONES | Aviso legal con reutilización comercial/no comercial, Ley 37/2007 | datosabiertos.regiondemurcia.es/avisolegal |

---

## 1. VC — `vc_roc_contratos`

URL leída: https://portaldadesobertes.gva.es/es/avis-legal (la ruta con "es/avis-legal" sí existe; las notas previas daban 404 en otros dominios/rutas). Enlazada desde la ficha del dataset como "condiciones de reutilización" (`#condiciones-reutiliz`).

Citas literales:
- "Con carácter general los conjuntos de datos se publican bajo los términos de la licencia Creative Commons - Attribution (CC-BY 4.0). Esta licencia se aplicará sin perjuicio del resto de condiciones de reutilización."
- "En cada conjunto de datos que se ofrecen en el portal de Dades Obertes se indica la licencia concreta que le aplica."
- "La reutilización no deberá conllevar la alteración del contenido de la información ni su desnaturalización." / "Se deberá citar la fuente…" / "Se deberán conservar sin alteración los metadatos sobre la fecha de actualización y las condiciones de reutilización aplicables."
- "Cuando la información contenga datos de carácter personal, la reutilización deberá efectuarse siempre de forma disociada de manera que no permita la identificación, incluso mediante la adición de nuevos datos."
- "No está permitida la reutilización de ningún conjunto de datos para finalidades ilícitas…"

Los datasets `eco-gvo-contratos-YYYY` declaran `cc-by` en CKAN (sin versión), coherente con la general CC BY 4.0. No se localizó ficha de estos datasets en datos.gob.es (la búsqueda del catálogo no devolvió contenido).

Condiciones: atribución a Generalitat Valenciana (indicar fecha de actualización), no sugerir patrocinio, no desnaturalizar, datos personales solo disociados (revisar nombres de personas físicas), no usos ilícitos.
Veredicto: PUBLICABLE (CC BY 4.0 explícita en página oficial; el dataset indica `cc-by`). Recomendado citar "CC BY 4.0".

## 2. IB — `ib_contratos_caib`

URL leída: https://www.caib.es/sites/opendatacaib/ca/politica_i_termes_dus/ (Política i termes d'ús, Open Data CAIB). El enlace de la licencia apunta a `https://creativecommons.org/licenses/by/3.0/es/deed.ca` (versión visible solo en el href; el texto dice "CC-BY").
Ficha datos.gob.es (publicador Gobierno de las Illes Balears): https://datos.gob.es/es/catalogo/a04003003-contratos-publicos-gobierno-islas-baleares — licencia `http://www.opendefinition.org/licenses/cc-by`; API CKAN `intranet.caib.es/opendatacataleg/api/3/action/package_show?id=contractes-publics-govern-illes-balears` → `license_id=cc-by`, organización "Govern de les Illes Balears".

Citas literales:
- "Tots els conjunts de dades que ofereix el Govern de les Illes Balears, si no s'indica el contrari, es publiquen sota els termes CC-BY de la llicència Creative Commons, i permet: Que es puguin copiar, distribuir i divulgar públicament; Que puguin servir com a base a obres derivades…; Que puguin utilitzar-se amb finalitats comercials o no comercials; Que es puguin modificar, transformar i adaptar, fent-se públics aquests canvis."
- Condiciones: "Que el contingut de la informació no sigui alterat", "Que no es desnaturalitzi el sentit de la informació", "Que se citi la font", "Que s'esmenti la data de l'última actualització".
- Atribución: "Font de les dades: Govern de les Illes Balears"; toda modificación "haurà d'identificar-se com a tal en el moment de la seva distribució".

Veredicto: PUBLICABLE como CC BY 3.0 ES (explícita, comercial y obras derivadas permitidas). Condiciones: atribución con la fórmula indicada, fecha de actualización, marcar los datos derivados como modificados, no sugerir aval, no revertir anonimización. Nota: la versión 3.0 consta solo en el enlace; el CKAN no declara versión.

## 3. RI — `ri_contratacion_electronica`, `ri_contratos_menores`

Portal propio: `www.larioja.org/*` devuelve 403 (Cloudflare) a clientes automáticos; `ias1.larioja.org/opendata` (200) es una SPA sin texto de licencia legible; Wayback no accesible. No se pudo leer texto de aviso legal propio.

Fichas oficiales en datos.gob.es, publicador "Gobierno de La Rioja" (Organismo A17002943), campo Licencia:
- https://datos.gob.es/es/catalogo/a17002943-contratacion-publica1 → "Licencia https://creativecommons.org/licenses/by/4.0/" (creación 11/01/2017, última actualización 28/02/2018; distribuciones `ias1.larioja.org/opendata/download?r=…` = las mismas URL que usa la fuente).
- https://datos.gob.es/es/catalogo/a17002943-contratos-menores-2026-comunidad-autonoma-de-la-rioja → igual CC BY 4.0 (creación 07/01/2026). Fichas 2020, 2022 y 2025 también con ese enlace; la 2018 no mostró campo licencia; 2019, 2021, 2023 y 2024 no se comprobaron una a una (existen en la API de datos.gob.es).

Veredicto:
- `ri_contratacion_electronica`: PUBLICABLE (CC BY 4.0 explícita en ficha del propio publicador en el catálogo nacional; sin confirmación en larioja.org por el bloqueo). Ficha con última actualización 2018: riesgo bajo de que la licencia haya cambiado.
- `ri_contratos_menores`: PUBLICABLE_CON_CONDICIONES: comprobar la licencia de cada ficha anual antes de publicar el año correspondiente (2018 sin licencia visible; omitirlo o confirmar con el publicador); atribución "Gobierno de La Rioja"; datos personales (nombres de personas físicas) a revisar aparte.

## 4. PV — `pv_contratos_api`

URLs leídas:
- https://www.euskadi.eus/gobierno-vasco/-/informacion-legal-opendata/ (Aviso legal Open Data Euskadi): "…estará sujeta a la licencia Creative Commons que aparece en su página principal. Según el tipo de datos facilitados para su descarga, la persona usuaria se acogerá en cada caso a la licencia claramente establecida para cada conjunto de datos. Esta licencia podrá ser de dos tipos: Licencia de reconocimiento de autoría (establecida en una licencia Creative Commons Reconocimiento 4.0) o licencia libre y gratuita de reutilización de la información pública." Obligaciones: no alterar el contenido, no desnaturalizar el sentido, citar la fuente, mencionar la fecha de última actualización.
- https://opendata.euskadi.eus/api-procurements/ (Swagger "API Rest de Contrataciones Públicas") y descriptor `…/data_apirest/es_def/adjuntos/procurements.json`: `info` solo contiene título, descripción (datos de KontratazioA, actualización diaria, desde 2015) y versión 0.0.1; no hay `license`, `termsOfService` ni mención a Creative Commons. La portada de opendata.euskadi.eus tampoco muestra licencia legible.
- Las rutas de catálogo candidatas (`/catalogo/-/…contrataciones…`) devuelven 404; la búsqueda web no halló ficha de catálogo para esta API. Sí existe el conjunto "Poderes adjudicadores de Euskadi" enlazado desde la descripción, pero es otro dataset.

Veredicto: NO_VERIFICADO. Falta: una ficha/página oficial que asigne CC BY 4.0 (o la licencia libre de reutilización) a la API `contracts` de contrataciones. El aviso legal es solo la regla general, con dos posibles licencias y condición "no alterar el contenido". Acción: preguntar a Open Data Euskadi o localizar la ficha del dataset KontratazioA Open Data (contratacion.euskadi.eus/.../busquedaInformesOpenData, que no muestra licencia).

## 5. CT — `ct_pscp_publicacions`

URL leída: https://web.gencat.cat/ca/generalitat/dades-indicadors/dades-obertes/llicencies (Llicència oberta d'ús d'informació – Catalunya; texto leído íntegro por HTTP). Dataset: https://analisi.transparenciacatalunya.cat/d/ybgg-dgi6 con `attributionLink` a esa página.

Qué permite ("Què permet aquesta llicència?"): "La reutilització de la informació. La distribució i la comunicació pública de la informació. La transformació de la informació per fer-ne obres derivades, per a tot el món i sense cap limitació temporal, sempre que no es contradigui amb la llicència o avís que pugui tenir un conjunt de dades específicament, que és la que preval." La presentación añade: "permet els usuaris compartir, modificar i utilitzar lliurement aquesta informació". No limita usos comerciales (las licencias específicas pueden "establir usos concrets autoritzats, comercials o no", pero este dataset no declara otra).

Condiciones de uso:
- "No es pot alterar el contingut de la informació." / "No es pot desnaturalitzar el sentit de la informació."
- "Cal citar la font de la informació de la manera següent: Generalitat de Catalunya. Departament de [nom departament]. [organisme autònom, empresa pública]".
- "S'ha d'informar de la darrera data d'actualització de la informació."
- Datos personales: "cal especificar la finalitat o les finalitats concretes per a les quals és possible la reutilització futura"; anonimizados: prohibido revertir la disociación con datos de otras fuentes.
- "No s'autoritza el subllicenciament de les dades."
- "No es permet imposar cap altra restricció o condició d'ús a l'exercici dels drets concedits…"
- "No s'autoritza en cap cas l'ús de logotips, marques, escuts i símbols distintius de la Generalitat…" en webs no patrocinadas por ella.
- Recomendaciones: citar la licencia o enlazar, mantener los avisos de derechos, la Generalitat puede cambiar los términos para versiones futuras.

Significado de "no subllicenciament" (interpretación): quien republica no puede conceder a terceros una licencia propia sobre los datos de la Generalitat (p. ej. etiquetarlos como CC BY 4.0 de LO PÚBLICO) ni imponerles restricciones adicionales; los terceros quedan vinculados directamente por la licencia catalana ("vinculen les persones reutilitzadores pel sol fet d'obtenir la informació"). Se puede publicar, pero indicando "Dades: Generalitat de Catalunya… sota Llicència oberta d'ús d'informació – Catalunya" con enlace, sin relicenciar esos datos.

Veredicto: PUBLICABLE_CON_CONDICIONES. Republicar los datos y datos derivados con atribución en web pública está permitido (reutilización, distribución, comunicación pública, obras derivadas, sin límite temporal ni geográfico). Condiciones: cita de fuente con la fórmula, fecha de actualización, no alterar ni desnaturalizar el contenido (los agregados/derivados deben marcarse como obra derivada y no falsear el sentido), no relicenciar ni añadir restricciones propias a esos datos, sin logos de la Generalitat, nombres de personas físicas: respetar finalidad/no reidentificar. Corrige la nota previa: la cláusula de no sublicenciar no impide publicar, solo impide relicenciar. No es licencia CC; es una licencia abierta propia de la Generalitat con reutilización comercial no excluida, apta según la regla "explícita equivalente". Recomendación jurídica menor: confirmar con un abogado el alcance de "no alterar" para derivados.

## 6. MC — `mc_registro_contratos`, `mc_registro_contratos_2014_2018`, `mc_contratos_menores_2014_2022`, `mc_contratos_menores_2023_2025`

URL leída: https://datosabiertos.regiondemurcia.es/avisolegal (`datosabiertos.carm.es` redirige 302 a `datosabiertos.regiondemurcia.es`). Titular del sitio: Fundación Integra; "propietario de los datos" = entidad publicadora (CARM). Citas literales:
- "Con carácter general se regirá por la Ley estatal 37/2007…"
- "Reutilización: el uso de documentos que obran en poder de organismos y entidades del sector público de la Región de Murcia, por personas físicas o jurídicas, con fines comerciales o no comerciales…"
- "Las presentes condiciones generales permiten la reutilización de los documentos sometidos a ellas para fines comerciales y no comerciales. La reutilización autorizada incluye, a modo ilustrativo, actividades de copia, difusión, modificación, adaptación, extracción, reordenación y combinación de la información."
- "Esta autorización conlleva, asimismo, la cesión gratuita y no exclusiva de los derechos de propiedad intelectual… reproducción, distribución, comunicación pública o transformación… en cualquier modalidad y bajo cualquier formato, para todo el mundo y por el plazo máximo permitido por la Ley."
- Condiciones: "Está prohibido desnaturalizar el sentido de la información"; "Debe citarse la fuente… «Origen de los datos: Propietario de los datos»"; "Debe mencionarse la fecha de la última actualización… siempre cuando estuviera incluida en el documento original"; no sugerir patrocinio; "Deben conservarse… los metadatos sobre la fecha de actualización y las condiciones de reutilización". No hay cláusula de no sublicenciar ni de "no alterar el contenido".
- Responsabilidad "por cuenta y riesgo" del reutilizador; sujeto al régimen sancionador de la Ley 37/2007 art. 11.

Veredicto: PUBLICABLE_CON_CONDICIONES para las 4 fuentes (términos explícitos de reutilización comercial incluyendo modificación y redistribución; no es CC pero es licencia abierta equivalente, con cesión no exclusiva de derechos). Condiciones: citar "Origen de los datos: Comunidad Autónoma de la Región de Murcia (<consejería/publicador>)", fecha de actualización, no desnaturalizar, no sugerir aval, conservar metadatos de condiciones. Pendiente revisar privacidad (26.401 filas con nombres de personas físicas en menores). No se comprobó la ficha de datos.gob.es de cada dataset por separado (las notas previas indican que enlazan este aviso legal como licencia); si alguna ficha declarase otra licencia, esta prevalece sobre el aviso general.
