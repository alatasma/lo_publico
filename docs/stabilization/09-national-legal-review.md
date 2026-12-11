# 09 — Análisis jurídico y de reutilización de PLACSP

**Fecha:** 2026-12-09. **Esto no es asesoramiento jurídico.** Se separa lo que dicen los textos oficiales (citas literales) de la interpretación del auditor, marcada como *[interpretación]*.

**Evidencia:** copias locales con procedencia (sha256, fecha y URL en `data/metadata/downloads.jsonl`), tomadas el **2026-12-08** en `data/raw/legal/`:
- `legal_hacienda_datos_abiertos` (página "Datos abiertos" del Ministerio de Hacienda);
- `legal_hacienda_aviso_legal`;
- `legal_datosgob_placsp_643` (registro DCAT del catálogo nacional);
- `legal_datosgob_aviso_legal`;
- `legal_robots_placsp_gob` y `legal_robots_placsp_estado`;
- `legal_boe_ley_37_2007`, `legal_boe_rd_1495_2011` y `legal_boe_lcsp_9_2017`;
- `legal_ted_*` (vía Wayback).

Las citas se comprobaron automáticamente contra esas copias (`audit/out/LIC-01.json`: 20/20 encontradas). **Hoy no se ha consultado la web en vivo**, porque esta fase prohíbe descargas; si las páginas han cambiado desde el 2026-12-08, no consta.

## 1. Textos oficiales relevantes (citas literales)

1. **Página de datos abiertos de Hacienda:** «El Ministerio opta por la **modalidad básica de puesta a disposición de los datos sin sujeción a condiciones específicas** (artículo 8.1 del Real Decreto 1495/2011, de 24 de octubre). Serán de aplicación las siguientes condiciones generales para el uso de conjuntos de datos reutilizables:
   - **No debe alterarse el contenido de la información.**
   - No debe desnaturalizarse el sentido de la información.
   - **Debe citarse la fuente** de los datos y documentos reutilizados.
   - **Debe mencionarse la fecha de la última actualización** de los datos, siempre y cuando este dato esté previamente disponible en la fuente original.
   - En ningún momento podrá indicarse, insinuarse o sugerirse que el Ministerio […] participa, patrocina o apoya la reutilización».

   La misma página anuncia la «Nueva herramienta **OpenPLACSP** para facilitar el tratamiento de los datos abiertos de las licitaciones públicas».
2. **Aviso legal de Hacienda (condiciones generales de reutilización):** «permiten la reutilización de los documentos sometidos a ellas **para fines comerciales y no comerciales**». La cita de la fuente «podrá realizarse de la siguiente manera: **"Origen de los datos: Ministerio de Hacienda"**».
3. **El mismo aviso legal, en otro apartado:** «Su uso, reproducción, distribución, comunicación pública, transformación […] **queda totalmente prohibida salvo que medie expresa autorización**». *[interpretación]* El contexto se refiere a «este portal» y a sus «imágenes» y textos (propiedad intelectual del sitio web), **no** a los conjuntos de datos puestos a disposición para su reutilización, que tienen su propio apartado de condiciones. Conviene confirmarlo con la DGPE (§5).
4. **Catálogo nacional (datos.gob.es, conjunto `e05250001-licitaciones-publicadas-en-los-perfiles-del-contratante…-excluyendo-los-contratos-menores`):**
   - publicador: `E05250001` (Ministerio de Hacienda);
   - periodicidad: 1 día;
   - **dos distribuciones del mismo conjunto:** el ZIP de la página de Hacienda **y** el canal Atom `https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom`;
   - **el registro no tiene campo de licencia** (ausencia confirmada en LIC-01).
5. **`robots.txt` de `contrataciondelsectorpublico.gob.es` y de `contrataciondelestado.es`:** `User-agent: *` / `Disallow: /`.
6. **LCSP (Ley 9/2017), art. 63:** «El acceso a la información del perfil de contratante será libre» y la información se publicará en «formatos abiertos y reutilizables».
7. **Ley 37/2007 y RD 1495/2011:** marco de reutilización de la información del sector público. El RD 1495/2011 recoge como condición «No desnaturalizar el sentido de la información».

## 2. Matriz por canal o conjunto

Estado: **REUTILIZABLE CON CONDICIONES** (base documental verificada) · **PENDIENTE** (falta un documento o una confirmación) · **NO** (sin base para reutilizar).

| Canal / conjunto | Publicador | Referencia | Condiciones | Licencia tipo | Atribución | Redistribución | Conservación histórica | Transformación / normalización | API o buscador con datos derivados | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| **Conjuntos oficiales de datos abiertos** (ZIP anuales y mensuales de 643, 1044, 1143, 1383 y 1403), enlazados desde las páginas de Hacienda | Ministerio de Hacienda (DGPE gestiona PLACSP) | Páginas de Hacienda + datos.gob.es | Modalidad básica, art. 8.1 RD 1495/2011 + condiciones generales (cita 1) | **No hay** (ni CC ni otra) | "Origen de los datos: Ministerio de Hacienda" + fecha de última actualización | Permitida *[interpretación: "reutilización" incluye copia y difusión]*. Sujeta al RGPD | Sí *[interpretación]*: nada lo prohíbe | **Dudosa en un punto:** "No debe alterarse el contenido". *[interpretación]* Reestructurar el formato sin cambiar valores, y marcar como derivados los campos calculados, no altera el contenido; recalcular, corregir o fusionar valores sí podría | Permitida con atribución *[interpretación]* | **REUTILIZABLE CON CONDICIONES**; el alcance de "no alterar" y la extensión del aviso del portal (cita 3) están **PENDIENTES** de confirmar |
| **Canales Atom** (`sindicacion_643/…atom` y equivalentes) | Ídem | datos.gob.es los declara **distribución del mismo conjunto** (cita 4) | **Las mismas que el conjunto** (evidencia: registro DCAT) | No hay | Ídem | Ídem | Ídem | Ídem | Ídem | **REUTILIZABLE CON CONDICIONES**. Riesgo operativo: `robots.txt` `Disallow: /` (cita 5) cubre también `/sindicacion/`, de donde salen los ZIP que tenemos |
| **CODICE** (listas de códigos y esquemas) | DGPE | `contrataciondelestado.es/codice/…` | Documentación técnica pública; sin condiciones específicas localizadas | No | Citar la fuente | Necesaria para interpretar los datos; no se redistribuiría como producto | Sí | No aplica | Solo para traducir códigos a etiquetas | **PENDIENTE** (bajo riesgo): no hay aviso específico verificado |
| **XLSX de órganos de contratación** | Hacienda/DGPE | Enlazado desde la página de datos abiertos | Las del conjunto (enlazado en la misma página) *[interpretación]* | No | Ídem | Ídem | Foto actual | Ídem | Sí, como catálogo de órganos | **REUTILIZABLE CON CONDICIONES** *[interpretación; no hay registro DCAT propio verificado]* |
| **Documentación oficial** (PDF del formato de sindicación y resumen) | Hacienda | Página de datos abiertos | Contenido del portal | No | — | **No** (cita 3: contenido del portal) | Uso interno | — | No | Solo uso interno |
| **Servicios de consulta** (buscador web de PLACSP, servicios web, interfaces no publicadas como datos abiertos) | DGPE | `contrataciondelestado.es` | Aviso legal propio de PLACSP **no leído** (WAF/JavaScript) | — | — | **No** sin autorización | — | — | No | **NO** sin autorización (ADR-009: no se raspan interfaces) |
| **Documentos adjuntos a los expedientes** (pliegos, actas, informes, resoluciones) | **Cada órgano de contratación** (PLACSP solo los aloja) | URI en `document_ref` | No están en los conjuntos de datos abiertos; la autoría y los derechos son de cada órgano; pueden contener datos personales | No | — | **No** redistribuir copias | Solo el enlace | — | **Solo enlazar** a la URL oficial | **PENDIENTE**: enlazar sí; copiar o publicar, no |
| **Otros mecanismos** (rastreo masivo de fichas HTML, extracción de la web) | — | — | Contrario a `robots.txt` y al ADR-009 | — | — | No | — | — | No | **NO** |
| **TED** (para enlazar anuncios europeos) | Oficina de Publicaciones de la UE | `ted.europa.eu/en/legal` | Decisión de la Comisión de 12/12/2011: «can be freely reused, for commercial or non-commercial purposes» | Reutilización libre con reconocimiento | Reconocimiento | Sí (RGPD aparte) | Sí | Sí | Sí | **REUTILIZABLE**. Hoy está PENDIENTE en la política solo porque enlaza con procesos PLACSP |

### ¿Son iguales las condiciones de los conjuntos oficiales, los canales Atom y los documentos?

- **Conjuntos ZIP y canales Atom: sí.** El catálogo nacional los describe como dos distribuciones del mismo conjunto (V, cita 4). El ZIP es, de hecho, el empaquetado de los mismos ficheros Atom. Lo que tenemos en RAW son esos ZIP.
- **CODICE:** es la especificación del formato; no hay condiciones propias verificadas.
- **Documentos adjuntos: no.** No forman parte de los conjuntos de datos abiertos, son de cada órgano y no tienen ninguna condición de reutilización publicada. **Solo se pueden enlazar.**
- **Servicios de consulta: no.** La disponibilidad técnica no es autorización (ADR-009).

## 3. Datos personales

| Dato | Presencia en los datos nacionales (V) | Tratamiento actual | Propuesta |
|---|---|---|---|
| Personas físicas adjudicatarias | **874.935** filas de adjudicatario (15,2 %): menores 743.427 · licitaciones 99.422 · agregación 32.070 · encargos 16 | Fuera de la release, en `lp_restricted.natural_person_supplier_v4` (206.883 personas, seudónimo HMAC) | **No publicar** nombre ni NIF/DNI. Indicar solo "persona física (dato no publicado)", la decisión permanente P-08 |
| DNI/NIE dentro de textos y códigos | Minimizado en staging (política v3) | `sanitize_text`/`sanitize_code` | Mantener y repetir el escaneo de privacidad (PRV-03) **sobre v4** antes de publicar (no hecho para v4: NV) |
| Representantes, firmantes, contactos de los órganos | Los contactos quedan solo en RAW (ADR-007) | No pasan a la release | No publicar |
| NIF de personas jurídicas | 4.774.815 filas con CIF válido | En `supplier` | Publicable (dato de empresa), con la política vigente (`tax_id` AUTORIZADO) |
| Documentos adjuntos | Pueden contener datos personales | No descargados | Solo enlazar |

*[interpretación]* La obligación legal de publicar en el perfil de contratante (LCSP art. 63) no es por sí sola una base suficiente para reutilizar masivamente datos de personas físicas. El RGPD se aplica con independencia de la licencia.

## 4. Situación en el proyecto

- `config/publication-policy.yaml`: las 5 fuentes `placsp_*` están en **PENDIENTE** («Sin licencia explícita; consulta a la DGPE pendiente»). No se ha cambiado.
- `lp_meta.source`: `reuse_status = sin_licencia_explicita`, `redistribution_allowed = false` para todas las fuentes PLACSP.
- Carta a la DGPE: redactada en `docs/audit/cartas/02-consulta-dgpe-reutilizacion-placsp.md`, **sin enviar** (VD).

## 5. Qué falta para cerrar el análisis (PENDIENTE)

| # | Cuestión | Documento o confirmación que falta |
|---|---|---|
| L-1 | Si la normalización (cambio de estructura, códigos a etiquetas, separación por lotes, campos derivados marcados) es compatible con «No debe alterarse el contenido» | Respuesta escrita de la DGPE / Hacienda (carta 02) o informe jurídico |
| L-2 | Si el apartado «queda totalmente prohibida salvo expresa autorización» del aviso de Hacienda afecta a los conjuntos de datos | Ídem |
| L-3 | Cómo encaja `robots.txt` (`Disallow: /`) con la descarga de los ZIP y Atom declarados como distribuciones oficiales | Ídem; mientras tanto, descargas mínimas y secuenciales (ya es la práctica) |
| L-4 | Aviso legal y política de privacidad **propios** de PLACSP | Leerlos manualmente en un navegador (la lectura automática falló por WAF) |
| L-5 | Si ha cambiado algo en las páginas oficiales desde el 2026-12-08 | Nueva lectura de las páginas legales (`audit/fetch_legal.py`, con `NET=1`), que en esta fase está prohibida |
| L-6 | Base jurídica para publicar el IRC sobre datos de PLACSP | Revisión jurídica del IRC (ya pendiente) |

## 6. Conclusión jurídica

- **Hay base documental oficial para reutilizar los conjuntos de datos abiertos de PLACSP**, incluidos sus canales Atom: modalidad básica del RD 1495/2011, uso comercial y no comercial, con condiciones. Son datos con atribución obligatoria («Origen de los datos: Ministerio de Hacienda» y fecha de actualización), sin desnaturalizar, sin alterar el contenido y sin sugerir patrocinio.
- **No hay licencia tipo** (CC u otra) y hay dos puntos ambiguos (L-1 y L-2) que afectan precisamente a lo que haría LO PÚBLICO: normalizar y servir datos derivados.
- **Quedan fuera:** documentos adjuntos (solo enlace), servicios de consulta, rastreo web y cualquier dato de personas físicas.
- **La decisión de publicar es del responsable** y exige cambiar el estado en la política. Este informe no la toma.
