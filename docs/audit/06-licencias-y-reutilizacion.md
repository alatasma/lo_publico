# Informe de licencias y condiciones de reutilización

Fecha: 2026-12-08. Evidencia: copias de las páginas legales con procedencia en `data/raw/legal/legal_*/` (registradas en
`data/metadata/downloads.jsonl`). Las citas están comprobadas automáticamente contra esas copias
(`audit/verify_legal_quotes.py` → `audit/out/LIC-01.json`: 20/20 citas encontradas y 2 ausencias confirmadas).
**Este informe no es asesoramiento jurídico.** Separa lo que dice cada fuente de la interpretación del auditor,
que se marca como *[interpretación]*.

## 1. Matriz por fuente

| Fuente | Acceso público | Descarga técnica | Licencia explícita | Permiso de reutilización | Redistribución de originales | Redistribución de derivados | Estado |
|---|---|---|---|---|---|---|---|
| **PLACSP** (5 feeds + XLSX de órganos) | Sí. LCSP art. 63.1: "El acceso a la información del perfil de contratante será libre" | Sí, anónima, por HTTPS. **Pero `robots.txt` de ambos hosts = `Disallow: /`**, que incluye `/sindicacion/` | **No.** Ni la página del conjunto ni el registro de datos.gob.es tienen licencia (en el JSON de datos.gob.es no hay campo `license`) | **Sí, condicionado.** Hacienda: "modalidad básica de puesta a disposición de los datos sin sujeción a condiciones específicas" (art. 8.1 RD 1495/2011) + condiciones generales: no desnaturalizar, citar "Origen de los datos: Ministerio de Hacienda", fecha de actualización, sin sugerir patrocinio, conservar metadatos | *[interpretación]* Permitida: la reutilización incluye "copia, difusión". **Limitada por el RGPD** en lo que contenga datos personales | *[interpretación]* Permitida ("modificación, adaptación, extracción, reordenación y combinación"), con atribución y sin desnaturalizar | Verificado parcialmente: el aviso legal propio de PLACSP no se pudo leer (WAF/JavaScript) |
| **Junta CKAN**: contratación menor y licitaciones publicadas | Sí | Sí, anónima (con reescritura del host interno) | **Sí: CC BY 4.0** (`license_id = CC-BY-4.0` en `package_show` de ambos conjuntos) | Sí, según CC BY 4.0 | Sí, con atribución (CC BY 4.0), salvo datos personales (RGPD) | Sí, con atribución e indicación de cambios | Verificado |
| **Portal web de la Junta** (texto del portal) | Sí | — | CC BY 3.0 para "los textos disponibles en el presente Portal" | Sí, con la fórmula "Información obtenida del Portal de la Junta de Andalucía" | — | — | Verificado. *[interpretación]* No cubre de forma clara las aplicaciones (Registro de Contratos, SiREC) |
| **Registro de Contratos de la Junta** (`rc-front-publico`) | Sí, buscador web público | Técnicamente sí (API JSON interna). `robots.txt` de la Junta no la excluye (ausencia confirmada) | **No** | **No consta** | **No** sin autorización | **No** sin autorización | Pendiente de autorización externa |
| **SiREC / perfil de contratante de la Junta** (`pdc-front-publico`) | Sí, buscador web público | Técnicamente sí (proxy Elasticsearch interno), con límites (HTTP 500 en paginación profunda) | **No** | **No consta**. El aviso del portal prohíbe un uso que "sobrecargue los servicios" | **No** sin autorización | **No** sin autorización | Pendiente de autorización externa |
| **TED** (API y paquetes XML) | Sí | Sí. API sin clave. Política de uso justo: "3 concurrent downloads" para paquetes y límites por IP | Contenido editorial bajo CC BY 4.0. Anuncios: "can be freely reused, for commercial or non-commercial purposes" (Decisión de la Comisión de 12 de diciembre de 2011) | Sí | Sí, con reconocimiento. RGPD para personas físicas | Sí | Verificado (copia vía Wayback: la web viva responde con un desafío anti-bot) |
| **INE** (relación de municipios) | Sí | Sí (requiere el certificado intermedio FNMT, verificado) | Aviso legal del INE (no descargado en esta fase) | Reutilización citando la fuente *[según su aviso legal; no verificado aquí]* | — | — | No verificado |
| **Ayuntamiento de Málaga** | Sí | Sí | CC BY 4.0 (CKAN) | Sí | Sí | Sí | Solo muestra; fuera de alcance |

## 2. Hallazgos que requieren decisión

1. **PLACSP: contradicción entre `robots.txt` y la publicación como datos abiertos.** `User-agent: * / Disallow: /` en
   `contrataciondelsectorpublico.gob.es` y `contrataciondelestado.es`. Sin embargo, el catálogo nacional (datos.gob.es) enumera como
   distribución del conjunto la URL `…/sindicacion/sindicacion_643/…atom`, y la página del conjunto dice que se actualiza
   diariamente para su reutilización. `robots.txt` no es una licencia ni una prohibición legal, pero expresa la voluntad del
   operador. **Recomendación:** mantener la frecuencia baja y secuencial (≤1 descarga diaria por fichero cambiado, nunca en
   paralelo) y **pedir confirmación escrita a la DGPE** (carta 2). Hasta entonces, el riesgo queda documentado.
2. **PLACSP no tiene licencia tipo CC.** El régimen es el de la Ley 37/2007 y el RD 1495/2011 (condiciones generales). Una
   redistribución pública debe incluir la atribución exacta ("Origen de los datos: Ministerio de Hacienda" y la fecha de última
   actualización), no sugerir patrocinio y no alterar el sentido de los datos.
3. **Registro de Contratos y SiREC: sin permiso.** Que el buscador sea público no implica permiso para extracción masiva ni
   para redistribución. No se han descargado más que muestras mínimas (7 ficheros). Hace falta la autorización solicitada en la carta 1.
4. **Datos personales en todas las fuentes.** Personas físicas adjudicatarias (DNI/NIE y nombre), contactos de los órganos y
   nombres en títulos y ficheros. El permiso de reutilización **no** exime del RGPD. Toda redistribución exige minimización
   (ver `05-privacidad.md`).
5. **La licencia Apache-2.0 del código no se extiende a los datos.** Cada conjunto derivado que se publique debe llevar
   su propio fichero de atribución y condiciones por fuente.

## 3. Condiciones mínimas para un conjunto derivado redistribuible (propuesta)

- Solo datos derivados (`processed`), nunca RAW ni documentos adjuntos.
- Sin DNI/NIE ni seudónimos de personas físicas (los seudónimos siguen siendo datos personales).
- Nombres de personas físicas adjudicatarias: excluir o agregar. La publicación por obligación legal en el perfil de contratante no
  equivale automáticamente a una base de reutilización masiva.
- Atribución por fuente y fecha de extracción. Para la Junta: CC BY 4.0 con indicación de cambios. Para PLACSP: condiciones
  generales RD 1495/2011. Para TED: reconocimiento de la Oficina de Publicaciones.
- Sin Registro de Contratos ni SiREC mientras no haya autorización.

## 4. Documentos preparados

- `cartas/01-solicitud-junta-registro-contratos-sirec.md`: solicitud formal de acceso autorizado.
- `cartas/02-consulta-dgpe-reutilizacion-placsp.md`: consulta sobre las condiciones de reutilización y `robots.txt`.

## 5. No verificado
- El texto del aviso legal y de protección de datos **propio de PLACSP**: las páginas no se pudieron leer de forma automatizada (WAF y JavaScript).
- Si el Registro de Contratos y SiREC tienen condiciones de uso propias.
- El canal de contacto específico del Registro de Contratos de la Junta. Ver la carta 1: se dirige a la Dirección General de
  Contratación, citada en la Instrucción 3/2023 como órgano responsable según el Decreto 153/2022 (fuente secundaria, no leída).
- El aviso legal del INE.
