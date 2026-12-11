# Inventario de fuentes — contratación pública de Andalucía

Fecha de verificación: 2026-12-08. Estados de validación (de menor a mayor):
`documentada` → `endpoint identificado` → `endpoint probado` → `muestra descargada` → `histórico descargado` →
`datos inspeccionados` → `licencia confirmada`.
Los volúmenes son **medidos** sobre los ficheros descargados (ver `acquisition-report.md`), salvo que se indique otra cosa.

## Resumen

| # | Fuente (source_id) | URL | Cobertura temporal real | Formato | Volumen RAW / registros | Frecuencia | Licencia | Acceso | Estado |
|---|---|---|---|---|---|---|---|---|---|
| A1 | PLACSP · Licitaciones perfiles alojados en PLACSP, sin menores (`placsp_licitaciones`, sindicación 643) | [página](https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/licitacionescontratante.aspx) | 2012 → hoy | ZIP de Atom/CODICE (anual + mensual) | 10,79 GB · 26 ficheros · 4.287.362 versiones / 1.232.870 entradas únicas (España) · **193.930 en ámbito Andalucía** | ZIP del mes en curso actualizado (Last-Modified diario); feed Atom continuo | Reutilización Ley 37/2007 – aviso legal Hacienda | Descarga directa anónima | histórico descargado · datos inspeccionados |
| A2 | PLACSP · Agregación (plataformas autonómicas), sin menores (`placsp_agregacion`, 1044) | [página](https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/licitacionesagregacion.aspx) | 2016 → hoy; **Junta de Andalucía solo desde 2018** | idem | 865 MB · 22 ficheros · 1.983.679 / 490.985 · **61.816 Andalucía** | idem | idem | idem | histórico descargado · datos inspeccionados |
| A3 | PLACSP · Contratos menores (`placsp_menores`, 1143) | [página](https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/contratosmenores.aspx) | 2018 → hoy | idem | 1,70 GB · 20 ficheros · 3.765.376 / 3.639.084 · **481.340 Andalucía** | idem | idem | idem | histórico descargado · datos inspeccionados |
| A4 | PLACSP · Encargos a medios propios (`placsp_encargos`, 1383) | [página](https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/encargosmediospropios.aspx) | jul. 2021 → hoy (1.er ZIP: 2022) | idem (solo anual) | 9,3 MB · 5 ficheros · 18.361 / 15.326 · **1.158 Andalucía** | idem | idem | idem | histórico descargado · datos inspeccionados |
| A5 | PLACSP · Consultas preliminares de mercado (`placsp_cpm`, 1403) | [página](https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/consultaspreliminaresmercado.aspx) | abr. 2022 → hoy | idem (solo anual) | 3,0 MB · 5 ficheros · 4.160 / 2.349 · **463 Andalucía** | idem | idem | idem | histórico descargado · datos inspeccionados |
| A6 | PLACSP · Órganos de contratación (`placsp_organos`) | [XLSX](https://contrataciondelsectorpublico.gob.es/datosabiertos/OrganosContratacion.xlsx) | foto actual | XLSX | 1,5 MB · 23.559 órganos (ID plataforma, NIF, DIR3 78 %, CP); 3.131 con CP andaluz, de ellos **solo 1** autonómico | "periódica" | idem | directa | descargado |
| A7 | CODICE · listas de códigos (`placsp_codelists`) | `https://contrataciondelestado.es/codice/cl/<v>/<Lista>-<v>.gc` | — | Genericode XML | 16 listas, 203 códigos | — | documentación técnica pública | directa | descargado · inspeccionado |
| B1 | Junta · "Contratación menor publicada en la Plataforma de Contratación de la Junta de Andalucía" (`junta_menores`) | [CKAN](https://www.juntadeandalucia.es/datosabiertos/portal/dataset/contratacion-menor-plataforma-de-contratacion-andalucia-2025) (un conjunto por año) | 2018 → sept. 2026 | CSV `\|` latin-1 (+JSON) | 578 MB · 9 ficheros · 797.701 filas (95 malformadas) | "Trimestral" (metadato); 2026 a 2026-10-15 | **CC BY 4.0** | Directa (reescribir host interno) | histórico descargado · inspeccionado · licencia confirmada (metadatos) |
| B2 | Junta · "Licitaciones publicadas en el año N" (`junta_licitaciones`) | [CKAN](https://www.juntadeandalucia.es/datosabiertos/portal/dataset/licitaciones-publicadas-2022) | 2018 → abr. 2023 (**discontinuado**) | ZIP de XML CODICE (1 entrada por fichero) | 241 MB · 6 ZIP · 144.595 entradas (27.639 únicas) | "Anual"; sin publicaciones desde 2023 | **CC BY 4.0** | idem | histórico descargado · inspeccionado · licencia confirmada |
| B3 | Junta · CTPDA contratos menores / encargos (órgano concreto) | [CKAN](https://www.juntadeandalucia.es/datosabiertos/portal/dataset/contratos-menores-adjudicados) | trimestral (último 3T 2026) | CSV/ODS/XLS/XML | KB | trimestral | CC BY 4.0 | directa | endpoint probado (agente) · no incorporado (marginal) |
| B4 | Junta · Encomiendas de gestión (API `datos.juntadeandalucia.es/api/v0/concessions-own-entities`) | [CKAN](https://www.juntadeandalucia.es/datosabiertos/portal/dataset/encomiendas-de-gestion-de-la-junta-de-andalucia) | ? | JSON/CSV vía API | ? | ? | CC BY 4.0 | API | endpoint identificado (metadatos) · **no probado** |
| C1 | Registro de Contratos de la Junta (`rc-front-publico`) | [doc](https://www.juntadeandalucia.es/temas/contratacion-publica/cifras/registro-contratos.html) · [buscador](https://www.juntadeandalucia.es/haciendayadministracionpublica/apl/rc-front-publico/buscador-contratos) | inscritos desde 2023 (según la página) | JSON (API interna de la app) | consulta "limpieza" = 5.350 contratos; total no medido | continuo | **no publicada** | Backend no documentado | endpoint probado · muestra mínima (3 registros) · **sin descarga masiva (ADR-009)** |
| D1 | Perfil de contratante / SiREC (`pdc-front-publico`) | [perfiles](https://www.juntadeandalucia.es/temas/contratacion-publica/perfiles-licitaciones.html) | `idExpediente` 15.273 → 1.041.116 (fecha mínima no obtenida) | JSON (proxy Elasticsearch interno), Atom (24 últimos) | 957.093 expedientes (`track_total_hits`) | continuo | **no publicada** | Backend no documentado; paginación profunda limitada (HTTP 500 en `from=20000`) | endpoint probado · muestra 50 · **sin descarga masiva** |
| E1 | TED API v3 (`ted_es61`) | [docs](https://docs.ted.europa.eu/api/latest/index.html) | nov. 2016 → hoy (API) | JSON | 633 MB · 301 páginas · 71.211 anuncios (2016: 152 … 2026: 12.694) | diaria | Decisión 2011/833/UE (reutilización con cita) | POST anónimo, 250/página | histórico descargado (API) · inspeccionado |
| E2 | TED paquetes XML mensuales/diarios | `https://ted.europa.eu/packages/monthly/YYYY-MM` | 2006 → 2026-11 | tar.gz XML (todo el UE) | 139 MB (2016-12) – 380 MB (2024-10) por mes | mensual/diaria | idem | directa (Range 206) | endpoint probado (agente) · **no descargado** |
| F1 | Ayuntamiento de Málaga (CKAN) | [portal](https://datosabiertos.malaga.eu/) | 2016 → 3T 2026 (menores, formalizados, emergencia, modificaciones) | XLSX/ODS/PDF trimestrales | 1.383 datasets en el portal | trimestral | CC BY 4.0 | CKAN | endpoint probado · muestra 1 XLSX (no inspeccionada) |
| F2 | Ayuntamiento de Sevilla | `sevilla.org/servicios/contratacion/contratos/<año>/menores-<mes>-<año>.pdf` | — | **PDF** | — | mensual | ? | — | endpoint probado · no reutilizable sin extracción de PDF |
| F3 | datos.gob.es | [catálogo](https://datos.gob.es/apidata/catalog/dataset/title/contratos) | — | federador | — | — | — | API | endpoint probado · solo replica B2 (no aporta datos nuevos) |
| F4 | Cámara de Cuentas de Andalucía | [transparencia](https://www.ccuentas.es/transparencia_aa35.html) | — | — | — | — | — | — | documentada · sin conjunto abierto de contratos localizado |

## Notas por fuente

### A. PLACSP (Plataforma de Contratación del Sector Público)
- **Mecanismo.** Sindicación Atom/CODICE ("Completo3"). Para cada conjunto hay un feed vivo (`…​.atom` con enlaces
  `rel="next"` hacia atrás) y ZIP históricos: uno anual para los años cerrados y uno mensual para el año en curso y el anterior.
  Cada ZIP contiene una cadena de ficheros `.atom` de 500 entradas. **Un expediente aparece una vez por cada cambio**
  (publicación, adjudicación, formalización, modificación…) y la versión más reciente es la que manda. También hay
  lápidas `at:deleted-entry`.
- **Descubrimiento.** La lista de ficheros se obtiene de las páginas de Hacienda (los ZIP se sirven desde
  `contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_<n>/`). Atención: en `contrataciondelestado.es` la ruta
  equivocada **devuelve HTTP 200 con una página HTML de error** ("Su certificado no está autorizado"). El conector
  lo trata como fallo.
- **TLS.** La cadena usa la raíz FNMT "AC RAIZ FNMT-RCM SERVIDORES SEGUROS", que no está en el bundle de macOS (ADR-008).
- **HEAD.** Las peticiones HEAD se cortan con *connection reset*. El ETag (formato Apache `"<tamaño hex>-<mtime hex>"`)
  permite saber el tamaño sin descargar. No se admite `Range`.
- **Andalucía en 643.** Entidades locales andaluzas, universidades, sociedades y órganos estatales con sede en
  Andalucía que alojan su perfil en PLACSP. Tienen identificadores completos (DIR3, NIF, ID_PLATAFORMA), dirección y jerarquía.
- **Andalucía en 1044.** Plataforma de Contratación de la Junta agregada. **El órgano viene sin identificador ni dirección**:
  solo el nombre y el padre "Junta de Andalucía". El enlace apunta a `juntadeandalucia.es`. No incluye fecha de
  adjudicación ni de formalización. **En 2016–2017 no hay ninguna entrada de la Junta** (las regiones agregadas eran otras).
- **Documentación de referencia descargada:** `DGPE_PLACSP_ResumenDatosAbiertos.pdf` y `especificacion-sindicacion.pdf`
  (en `data/raw/placsp/placsp_doc_*`).

### B. Portal de Datos Abiertos de la Junta (CKAN)
- API `…/datosabiertos/portal/api/3/action/package_search` (CKAN). Los recursos apuntan a un host interno
  (`gdc-pdpopendata-ckan.paas.junta-andalucia.es`) que **no resuelve**. La misma ruta bajo `www.juntadeandalucia.es/datosabiertos/portal/`
  funciona y el conector reescribe el host (guarda las dos URL).
- **B1 es la única fuente abierta de contratos menores de la plataforma de la Junta.** La agregación en PLACSP es
  "sin menores" y A3 solo cubre los perfiles alojados en PLACSP.
- **B2 tiene el mismo contenido y formato que A2** (las entradas usan los mismos `entry/id`), publicado como un XML por entrada.
  Se interrumpió en abril de 2023.

### C/D. Registro de Contratos y SiREC
- Las APIs que usan los buscadores públicos son internas: no están documentadas, no tienen licencia ni términos y no
  ofrecen exportación. Probadas a pequeña escala. **SiREC (957.093 expedientes) es probablemente la fuente más completa de la
  plataforma autonómica**: tiene adjudicaciones con NIF, lotes y anuncios. **El Registro de Contratos es la única fuente
  con modificaciones y prórrogas** (campos `modificaciones` y `prorrogas`). Para incorporarlas hace falta autorización
  de la Junta (Dirección General de Patrimonio / Servicio de Coordinación y Contratación Electrónica) o una exportación
  oficial. Ver la petición propuesta en `acquisition-report.md`.

### E. TED
- Consulta: `(place-of-performance=ES61* OR buyer-country-sub=ES61*) AND publication-date in año`, en modo `ITERATION`.
- **Limitación importante:** en los anuncios anteriores a eForms (antes de nov. 2023) la API **no devuelve**
  `winner-identifier`, `winner-name`, `organisation-identifier-buyer` ni `internal-identifier-proc`. Para ese histórico
  habría que procesar los paquetes XML (E2).
- Solo cubre los contratos que superan los umbrales armonizados (SARA) y los que se publican voluntariamente.

## Licencias, reutilización y datos personales

| Fuente | Licencia / condiciones | Atribución | Redistribución | Datos personales | Medidas |
|---|---|---|---|---|---|
| PLACSP (A1–A7) | Reutilización de información del sector público (Ley 37/2007, RD 1495/2011). Aviso legal del Ministerio de Hacienda: citar la fuente, no desnaturalizar, indicar fecha de actualización. | Sí: "Fuente: Plataforma de Contratación del Sector Público – Ministerio de Hacienda" + fecha | Permitida con las condiciones generales. **No hay una licencia tipo CC explícita en la página del conjunto.** Conviene confirmarlo por escrito con la DGPE antes de redistribuir conjuntos derivados masivos. | Sí: nombres, emails y teléfonos de contacto de los órganos; NIF y nombre de **adjudicatarios persona física** (autónomos); documentos (pliegos, actas) que pueden contener firmas. | Contactos no extraídos fuera de RAW. DNI/NIE seudonimizados. Documentos no descargados. RAW no se redistribuye. |
| Junta CKAN (B1, B2) | **CC BY 4.0** (campo `license_id` de cada conjunto) | Sí: "Junta de Andalucía – Portal de Datos Abiertos" | Permitida con atribución | NIF/nombre de adjudicatarios persona física en menores | Ídem |
| Registro de Contratos, SiREC (C1, D1) | **Ninguna publicada** para los backends | — | **No** hasta tener autorización | NIF de contratistas, posibles personas físicas | No se descarga masivamente |
| TED (E1, E2) | Decisión 2011/833/UE sobre reutilización de documentos de la Comisión (reutilización autorizada con cita); consultar el aviso legal de TED | Sí: "© Unión Europea, TED" | Permitida | Nombres e identificadores de adjudicatarios | No se piden los campos `winner-email`/`winner-person` |
| Málaga (F1) | CC BY 4.0 (CKAN Málaga) | Sí | Permitida | Posibles personas físicas | — |

> La licencia Apache 2.0 del código de LO PÚBLICO **no concede derechos sobre estos datos**. Que un dato sea público no
> lo hace reutilizable sin condiciones. Antes de publicar un conjunto derivado hay que: (1) quitar o seudonimizar las
> personas físicas, (2) incluir la atribución de cada fuente y la fecha de extracción, (3) no reproducir documentos adjuntos.
