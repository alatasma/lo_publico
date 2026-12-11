# Búsqueda ampliada de fuentes abiertas de contratación (MD, GA, CM, EX, CB, CE)

Fecha: 2026-12-08. Segunda pasada sobre las seis comunidades sin fuente publicable en `discovery/`.
Método: API de datos.gob.es (por publicador y por título/keyword), CKAN de portales regionales y municipales, avisos legales, sondeos de ≤5 filas. Solo se listan URLs que respondieron.

Veredictos: USABLE_PUBLICABLE (licencia abierta explícita + formato máquina), USABLE_INTERNAL_ONLY (datos máquina pero sin licencia abierta explícita), NOT_USABLE.

## Resumen

| CCAA | Mejor candidato | Publicador | Cobertura | Licencia | Veredicto |
|---|---|---|---|---|---|
| MD | Actividad contractual + Contratos menores (datos.madrid.es) | **Ayuntamiento de Madrid** (municipal) | contratos registrados y menores, 2015-2026 | CC BY 4.0 | USABLE_PUBLICABLE (solo municipal) |
| MD | Portal Contratación Pública CAM, "Exportar CSV" | Comunidad de Madrid | ~4,9 M filas en listado | Aviso legal reserva derechos | USABLE_INTERNAL_ONLY (no verificado) |
| GA | Concello de Vigo, contratos menores (datos.vigo.org) | **Concello de Vigo** (municipal) | menores 2019-2026 | CC BY 4.0 (mayoría de datasets) | USABLE_PUBLICABLE (solo municipal) |
| GA | Xunta: PCPG vía abertos.xunta.gal | Xunta de Galicia | solo RSS de licitaciones abiertas, 15 días | CC BY-SA 4.0 | NOT_USABLE (sin adjudicaciones) |
| CM | Contratos de emergencia + principales proveedores (datosabiertos.castillalamancha.es) | JCCM | emergencia 2020-2023; proveedores 2015-2018 | CC BY-SA 3.0 ES | USABLE_PUBLICABLE con reservas (ficheros hoy 404) |
| EX | Registro de Contratos trimestral (juntaex.es) | Junta de Extremadura | mayores, menores, incidencias por trimestre (1T 2026 visto) | Aviso legal: condiciones Ley 37/2007 (citar fuente, no alterar), sin CC | USABLE_INTERNAL_ONLY |
| CB | contratosdecantabria.es (tercero) | Jaime Gómez-Obregón (no el Gobierno) | ~20.000 contratos, congelado | "citar la fuente", sobre datos oficiales | NOT_USABLE |
| CE | ceuta.es/economica/contratos | Ciudad Autónoma de Ceuta | CONTRATOS 2020-2023, MENORES 2020-2023 | sin licencia vista; formato no verificado | NOT_USABLE |

## Madrid (MD)

Datos.gob.es, publicador A13002908: 2.672 datasets revisados; los únicos de contratación son estadísticos (por tipo/forma/procedimiento, licitación oficial de obras) y "Compras y gastos del Hospital Central de la Defensa Gómez Ulla" (organismo estatal, no revisado a fondo). CKAN `datos.comunidad.madrid` (67 resultados para "contratos"), todo agregado, `cc-by`.

### 1. Ayuntamiento de Madrid, Actividad contractual y Contratos menores (secundario, municipal)
- Landing: https://datos.madrid.es/dataset/216876-0-contratos-actividad y https://datos.madrid.es/dataset/300253-0-contratos-actividad-menores (respondieron 200).
- API: CKAN `https://datos.madrid.es/api/3/action/package_show?id=216876-0-contratos-actividad` (devuelve `license_id: cc-by`, "Creative Commons Attribution 4.0 International (CC BY 4.0)"; enlace en página: https://creativecommons.org/licenses/by/4.0/legalcode.es). Modificado 2026-11-05.
- Formato: ~30 recursos (CSV, XLSX, XLS) por año/tipo (inscritos, basados en acuerdo marco, modificaciones, prórrogas, etc.); menores en CSV/XLSX por año. Separador `;`, codificación latin-1.
- Campos (inscritos 2026): fecha inscripción, centro-sección, nº registro, nº expediente, objeto, tipo, procedimiento, nº licitadores, presupuesto, valor estimado, importe adjudicación, adjudicatario `(CIF) RAZON SOCIAL PYME: SI`, fecha adjudicación/formalización, % baja, acuerdo marco, organismo contratante. Menores: nº registro, expediente, órgano, objeto, tipo, NIF y razón social adjudicatario, PYME, importes, fechas.
- Filas: no medidas (descarga completa no hecha). Miles por año.
- Riesgo datos personales: en menores el adjudicatario puede ser empresario individual (nombre completo + NIF de persona física, p. ej. fila de 2023). Filtrar/pseudonimizar NIF que no empiecen por letra de persona jurídica.
- Cobertura: Ayuntamiento y organismos municipales (EMVS, distritos), NO la Comunidad de Madrid.
- Verdict: USABLE_PUBLICABLE (municipal).

### 2. Portal de la Contratación Pública de la Comunidad de Madrid
- https://contratos-publicos.comunidad.madrid/contratos muestra "Mostrando 1 - 10 de 4919754" y un enlace "Exportar CSV" (`/buscador-contratos/csv`). La petición directa devolvió HTML (requiere sesión/formulario), no se pudo ver el CSV.
- Aviso legal (https://contratos-publicos.comunidad.madrid/aviso-legal-0): reserva de propiedad intelectual, reproducción no autorizada prohibida salvo uso personal. Sin licencia de reutilización. Nota de prensa regional 2023 confirma exportación CSV de resultados de búsqueda.
- Verdict: USABLE_INTERNAL_ONLY, a validar con el servicio (contratospublicos@madrid.org) para una licencia o autorización escrita.

## Galicia (GA)

Publicador A12002994 (564 datasets): únicos relevantes son 3 feeds RSS de la PCPG ("Actualidad", "Próximas mesas de contratación", "Últimos días de presentación de ofertas"). Ficha: https://abertos.xunta.gal/catalogo/administracion-publica/-/dataset/0288/ultimos-dias-presentacion-ofertas-plataforma (200), licencia mostrada "Creative Commons BY SA 4.0" (https://creativecommons.org/licenses/by-sa/4.0/deed.gl). RSS, solo licitaciones en plazo (15 días), sin adjudicaciones ni histórico: NOT_USABLE para el objetivo.
contratosdegalicia.gal/portada.jsp (200) solo ofrece suscripción RSS; no hay "datos abertos" de adjudicaciones. No se encontró registro de contratos descargable.

### 1. Concello de Vigo, Contratos menores (secundario, municipal)
- Datasets por año 2019-2026 en datos.gob.es (`l01360577-contratos-menores-del-AAAA-del-ayuntamiento-de-vigo`), descarga: https://datos.vigo.org/data/sector-publico/contratos-menores-25.json (200, 486 KB; también .xls y otros formatos). Actualización diaria.
- Licencia: https://datos.vigo.org/condiciones-de-uso-de-los-datos/: "A maioría de conxuntos de datos publícanse baixo ... Creative Commons Attribution (CC-BY 4.0)"; los que implican terceros, CC BY-NC-ND 4.0. Hay que confirmar la licencia por dataset.
- Campos: tipo, data, expediente, asunto, unidade, num_licitadores, adxudicatario (nombre, sin NIF), importe, fin_contrato.
- Riesgo personal: adjudicatario sin NIF, pero puede ser persona física por nombre.
- Verdict: USABLE_PUBLICABLE (municipal), solo menores; cobertura mínima.

(Otros municipios gallegos: A Coruña, Santiago, Lugo, Ourense, Pontevedra no aparecen con datasets de contratación en datos.gob.es con las búsquedas hechas; sin evidencia.)

## Castilla-La Mancha (CM)

Publicador A08002880 en datos.gob.es. Portal nuevo (Drupal 11, noviembre 2026) https://datosabiertos.castillalamancha.es/ (200).

### 1. Contratos de emergencia del sector público regional
- Ficha datos.gob.es: https://datos.gob.es/es/catalogo/a08002880-contratos-de-emergencia-del-sector-publico-regional-de-castilla-la-mancha (modificado 2025-01-08; 9 distribuciones CSV/XLS/XLSX para 2021, 2022, 2023 y 2020-21).
- Licencia: CC BY-SA 3.0 ES (https://creativecommons.org/licenses/by-sa/3.0/es/), mostrada por datos.gob.es y por las fichas del portal CLM.
- Problema: las URLs `.../sites/datosabiertos.castillalamancha.es/files/Contratos%20de%20Emergencia%20CLM%202023.csv` redirigen (301) a `/system/404` tras la migración del portal; las fichas antiguas redirigen a la portada, que avisa de que el portal está en rediseño. Ficheros pequeños (17-485 KB, cientos de filas).
- Cobertura: contratos de emergencia (COVID y posteriores) de todo el sector público regional.
- Verdict: USABLE_PUBLICABLE con reservas: CC BY-SA obliga a compartir igual; ficheros no recuperables hoy; contactar datosabiertos@jccm.es.

### 2. Principales proveedores adjudicatarios
- `a08002880-relacion-de-los-principales-proveedores-adjudicatarios-de-la-comunidad-autonoma-de-castilla_la-mancha` (XLSX 2015-2018, licencia CC BY-SA 3.0 ES en portal). Agregado por proveedor; mismos 404 de descarga. Valor bajo.

### 3. Visor de contratos de Transparencia
- https://transparencia.castillalamancha.es/visor-de-contratos incrusta https://recursostransparencia.castillalamancha.es/gvn/web/section/modules/transparency/egob/procurements/?idP=71753&lang=es (200; tabla DataTables con botones de exportación en JS). Sin licencia propia; aviso legal general https://www.castillalamancha.es/avisolegal. USABLE_INTERNAL_ONLY (no explorado en profundidad).

## Extremadura (EX)

Publicador A11002926 (53 datasets): solo "Registro de Convenios", "Proveedores de asistencia sanitaria", convenios colectivos; ningún dataset de contratos.

### 1. Registro de Contratos trimestral (Junta de Extremadura)
- Landing 1T 2026: https://www.juntaex.es/w/registro-contratos-1t-2026 (200), índice https://www.juntaex.es/transparencia/contratacion-administrativa-y-concesiones. Base legal: art. 8 Ley 4/2013 de Gobierno Abierto y art. 13.2 Decreto 75/2021.
- Ficheros XLSX vistos y descargados (1 prueba): `LISTADO CONTRATOS MAYORES 1º T 2026.xlsx` (183 KB, A1:AC911, ~910 filas) y `LISTADO CONTRATOS MENORES 1º T 2026.xlsx` (1,3 MB, A1:U10106, ~10.100 filas), más listado de incidencias. URL base `https://www.juntaex.es/documents/77055/621084/LISTADO+CONTRATOS+MAYORES+1%C2%BA+T+2026.xlsx`.
- Campos: nº registro, código/nombre del órgano (SES, consejerías), tipo, provincia, expediente, objeto, CPV, procedimiento, criterio, NIF y razón social adjudicatario, importes.
- Licencia: aviso legal https://www.juntaex.es/aviso-legal: "la licencia de uso ... se limita a la descarga y el uso privado; ... reutilización sometida a (a) contenido no alterado, (b) no desnaturalizar el sentido, (c) citar la fuente, (d) mencionar la fecha de última actualización" (Ley 37/2007 art. 8). No es CC; reutilización condicionada.
- Riesgo personal: NIF de adjudicatario en menores; incluye personas físicas.
- Verdict: USABLE_INTERNAL_ONLY (condiciones de reutilización existen pero no una licencia abierta tipo; la condición "no alterado" choca con transformar a esquema común). Candidato claro para pedir confirmación de reutilización.

### 2. Secundario: Ayuntamiento de Cáceres
- https://opendata.caceres.es/ (CKAN, 200). Dataset "Licitaciones del Ayto de Cáceres año 2025" CSV 56 KB (`.../contratos_ayto_caceres_2025.csv`, actualizado 2026-12-08); "Perfil del contratante Cáceres" en RDF/Turtle + SPARQL (http://opendata.caceres.es/sparql). Licencia: `license_id` vacío en CKAN; no se vio. USABLE_INTERNAL_ONLY, municipal.

## Cantabria (CB)

Publicador A06002935: 0 datasets en datos.gob.es; no hay publicador regional con contratos. Portal https://transparencia.cantabria.es/contratacion-publica (200) solo consulta web; no se vio exportación ni licencia. `datos.cantabria.es` y `opendata.cantabria.es` no responden.
- https://contratosdecantabria.es/ (200): proyecto de terceros (Jaime Gómez-Obregón) con CSV `/downloads/contratos.csv.gz` ("conjunto definitivo, ya no se actualiza"; ~20.000 contratos). Condición: citar el sitio. El propio sitio dice que el portal oficial no permite descarga masiva. Derivado sin licencia abierta clara ni del titular de los datos: NOT_USABLE para publicación; como pista, sirve de contraste interno.
- Ningún municipio cántabro (Santander) ni universidad (Unican) con dataset de contratos hallado en datos.gob.es.

## Ceuta (CE)

Sin publicador en datos.gob.es con contratos. https://www.ceuta.es/ceuta/economica/contratos (200) lista descargas jDownloads: `CONTRATOS_2020`-`2023` y `CONTRATOS_MENORES_2020`-`2023` (sin datos 2024-2026 vistos). Formato de fichero no verificado (sistema jDownloads, probablemente PDF/XLS), sin licencia ni aviso de reutilización visibles. Datos en la PLACSP bajo órgano "Ciudad Autónoma de Ceuta". NOT_USABLE hoy; alternativa realista: PLACSP/sindicación para esta ciudad.

## Conclusiones
1. Ninguna CCAA del grupo ofrece un conjunto regional a nivel de contrato con licencia abierta verificada y descargable.
2. Lo más cercano a publicable regional: CLM (emergencia, CC BY-SA 3.0 ES, pero ficheros caídos y alcance estrecho). Lo más rico regional: Extremadura (Registro trimestral, ~11.000 filas/trimestre) y Madrid (CSV de 4,9 M filas), ambos sin licencia abierta; requieren permiso expreso.
3. Municipales con licencia CC BY clara: Ayuntamiento de Madrid (completo, el mejor) y Vigo (solo menores).
4. Pendiente si se quiere profundizar: descarga real del CSV de Madrid región con sesión, formatos de ficheros de Ceuta, licencia de Cáceres, datasets de universidades y diputaciones (no hallados por datos.gob.es).
