# Cataluña (CT) - descubrimiento de fuentes de contratación pública

Fecha de la investigación: 2026-12-08.

## Resumen
Cataluña publica en su portal Socrata (`analisi.transparenciacatalunya.cat`) el volcado completo de la Plataforma de Serveis de Contractació Pública (PSCP, `contractaciopublica.cat`) para todos los órganos de contratación de Cataluña (Generalitat y entes locales), con API SODA sin autenticación. Es la fuente con más cobertura (2,09 M de filas, desde 2011-02 hasta hoy, actualización diaria) pero la licencia es la "Llicència oberta d'ús d'informació - Catalunya" (el campo Socrata dice "See Terms of Use"), no un CC BY estándar: exige cita de fuente y fecha de actualización, prohíbe sublicenciar y exige indicar la finalidad si hay datos personales. Clasificación: otra licencia abierta explícita (tipo atribución), no CC BY 4.0.

## Fuentes (todas verificadas por llamada a la API Socrata; recuentos a 2026-12-08)
| Dataset | id Socrata | Cubre | Filas | Landing |
|---|---|---|---|---|
| Contractació pública a Catalunya: publicacions a la PSCP | `ybgg-dgi6` | todas las publicaciones (anuncio previo, licitación, evaluación, adjudicación, formalización, anulación, contratos menores agregados, encargos) por expediente/lote, de todos los órganos de Cataluña | 2.088.418 | https://analisi.transparenciacatalunya.cat/d/ybgg-dgi6 |
| ...: publicaciones de la fase de ejecución | `8idu-wkjv` | modificaciones, cesiones, prórrogas, suspensiones, penalidades, extinciones | 75.462 | https://analisi.transparenciacatalunya.cat/d/8idu-wkjv |
| Contractació de la Generalitat: adjudicacions darrers 5 anys | `nn7v-4yxe` | solo Generalitat y su sector público; cláusulas sociales/ambientales | 76.664 | https://analisi.transparenciacatalunya.cat/d/nn7v-4yxe |
| Contractació de la Generalitat: menors | `qjue-2pk9` | contratos menores Generalitat, últimos 5 años (cierre 1 abril) | 891.621 | https://analisi.transparenciacatalunya.cat/d/qjue-2pk9 |
| Contractació de la Generalitat: anualitats, modificacions i pròrrogues | `sj2n-8mnr` | solo Generalitat | 94.480 | https://analisi.transparenciacatalunya.cat/d/sj2n-8mnr |
| Registre públic de contractes (`hb6v-jcbf`), contractació programada (`u9d7-egbx`), CPV (`wxdw-5eyv`) | | no analizados en detalle | | |

Publisher de `ybgg-dgi6`: Departament d'Economia i Finances. Años: `data_publicacio_anunci` mín 2011-02-03, máx 2026-12-07.
Hay datasets de ayuntamientos concretos (p. ej. L'Hospitalet `i6ez-mmiq`, `ejzi-y3cr`) con CC BY 4.0 explícita, pero son parciales.

## Acceso
- Formatos: CSV, JSON, XML, RDF vía Socrata. Sin autenticación (app token opcional, solo mejora límites).
- API: `https://analisi.transparenciacatalunya.cat/resource/ybgg-dgi6.json?$limit=N&$offset=M&$order=:id` (SODA 2.x); CSV: `/resource/ybgg-dgi6.csv`; metadatos: `/api/views/ybgg-dgi6.json`; catálogo: `/api/catalog/v1?q=...`.
- Reproducible: paginar con `$order=:id` + `$offset`, o filtrar incremental con `$where=data_publicacio_anunci > '...'`.
- Cada fila incluye `enllac_publicacio` (URL pública en contractaciopublica.cat) y `url_json_*` (JSON por fase de la PSCP).

## Licencia
- Campo Socrata: `licenseId=SEE_TERMS_OF_USE`, "See Terms of Use", con `attributionLink` a https://administraciodigital.gencat.cat/ca/dades/dades-obertes/informacio-practica/llicencies/ (redirige 301 a https://web.gencat.cat/ca/generalitat/dades-indicadors/dades-obertes/llicencies).
- Texto verificado en esa página: "La Llicència oberta d'ús d'informació - Catalunya és un acord de llicència"; condiciones: "Cal citar la font de la informació"; "S'ha d'informar de la darrera data d'actualització de la informació."; "Quan la informació contingui dades de caràcter personal, cal especificar la finalitat"; "No s'autoritza el subllicenciament de les dades."; "No es permet imposar cap altra restricció o condició d'ús"; no se permite alterar el contenido ni distorsionar su sentido; y "La Generalitat es reserva el dret de publicar els conjunts de dades en termes diferents".
- Clasificación: otra licencia abierta explícita (atribución, sin sublicencia). Compatibilidad con publicar bajo CC BY 4.0: no verificada; la cláusula de no sublicenciar es el punto a revisar jurídicamente.

## Campos (`ybgg-dgi6`)
codi_expedient, denominacio, objecte_contracte, nom_organ / nom_departament_ens / codi_dir3 / codi_ine10, tipus_contracte, procediment, tipus_tramitacio, fase_publicacio, valor_estimat_contracte, pressupost_licitacio (sin/con IVA), import_adjudicacio_sense / _amb_iva, identificacio_adjudicatari + denominacio_adjudicatari + tipus_identificacio (valores concatenados con `||` para multilote), ofertes_rebudes, codi_cpv, codi_nuts, lloc_execucio, durada_contracte, fechas por fase (data_publicacio_anunci/adjudicacio/formalitzacio/anul), numero_lot, es_agregada, tipus_empresa, enllac_publicacio, url_json_*.
Datos personales: identificacio_adjudicatari puede ser NIF de persona física (sobre todo en contratos menores); no verificado el enmascaramiento. Riesgo medio.

## Relación con PLACSP
Plataforma propia (PSCP, contractaciopublica.cat). Según la búsqueda sobre los informes OIReScon (IAS 2024/2025) Cataluña figura entre las plataformas autonómicas que publican en PLACSP por agregación; no he podido leer el PDF (binario) para citarlo literalmente: marcar como "si", pero no verificado a nivel de documento. Solapamiento esperable alto con PLACSP agregado (feed `PlataformasAgregadasSinMenores.atom`, ver https://www.hacienda.gob.es/ca-ES/GobiernoAbierto/Datos%20Abiertos/Paginas/LicitacionesAgregacion.aspx). Los contratos menores no entran en ese feed.

## Recomendación
Ingerir primero `ybgg-dgi6` (+ `8idu-wkjv` para modificaciones): cobertura total de Cataluña, incluye entes locales, API estable. Antes de publicar, resolver con revisión jurídica el encaje de la licencia catalana (atribución + no sublicenciar) y mostrar siempre cita de fuente y fecha de actualización. Contratos menores de la Generalitat: `qjue-2pk9`.

## Bloqueos / No verificado
- Licencia no es CC BY: requiere decisión.
- No verificado: enmascaramiento de NIF de personas físicas; frecuencia exacta de refresco (se observa actualización el mismo día 2026-12-08); lista exacta de PLACSP-agregación para Cataluña a nivel de documento OIReScon.
- No se descargaron ficheros masivos.
