# BORRADOR — Consulta sobre las condiciones de reutilización de los datos abiertos de la PLACSP

> Borrador para revisión antes del envío. Destinatario verificado en el catálogo de datos.gob.es:
> `datos.abiertos@hacienda.gob.es` (contacto del conjunto en el catálogo; no confirmado como canal específico de PLACSP).
> Copia sugerida: Dirección General del Patrimonio del Estado — Subdirección General de Coordinación de la Contratación Electrónica.

**Asunto:** Condiciones de reutilización y acceso automatizado a los conjuntos de datos abiertos de la Plataforma de
Contratación del Sector Público (sindicación 643, 1044, 1143, 1383 y 1403)

Estimados señores:

[Nombre de la entidad] desarrolla **LO PÚBLICO**, un proyecto de código abierto de transparencia sobre contratación pública que
reutiliza los conjuntos de datos publicados en
`https://www.hacienda.gob.es/es-es/gobiernoabierto/datos%20abiertos/paginas/licitaciones_plataforma_contratacion.aspx`.

Antes de publicar conjuntos de datos derivados querríamos confirmar con ustedes:

1. **Régimen aplicable.** Entendemos que estos conjuntos se ponen a disposición en la modalidad básica sin sujeción a condiciones
   específicas (art. 8.1 del RD 1495/2011), con las condiciones generales del aviso legal del Ministerio: no desnaturalizar,
   citar "Origen de los datos: Ministerio de Hacienda", indicar la fecha de última actualización y no sugerir patrocinio.
   ¿Es correcto? ¿Debe citarse además la Plataforma de Contratación del Sector Público / DGPE? ¿Hay alguna fórmula preferida?
   (El registro del conjunto en datos.gob.es no tiene campo de licencia.)
2. **Acceso automatizado y `robots.txt`.** Los ficheros de sindicación (`/sindicacion/…`) se enlazan como distribución oficial
   del conjunto, pero el `robots.txt` de `contrataciondelsectorpublico.gob.es` y de `contrataciondelestado.es` contiene
   `User-agent: * / Disallow: /`. Nuestro proceso descarga de forma secuencial, sin paralelismo, y solo los ficheros que han cambiado
   (validación por ETag/Last-Modified, con identificación del cliente en User-Agent). ¿Es aceptable este uso? ¿Recomiendan alguna
   frecuencia, horario o canal alternativo (p. ej. un espejo para descargas masivas)?
3. **Redistribución.** ¿Pueden redistribuirse (a) los ficheros originales sin modificar y (b) conjuntos derivados (normalizados,
   combinados con otras fuentes)? ¿Con qué condiciones?
4. **Datos personales.** Los ficheros incluyen datos de personas físicas (adjudicatarios autónomos con NIF, datos de contacto
   de los órganos, nombres en títulos y documentos). ¿Hay indicaciones del responsable sobre su reutilización? Por nuestra parte
   excluimos los DNI/NIE de cualquier capa derivada y no redistribuimos documentos adjuntos.
5. **Calidad de datos.** Hemos detectado incidencias que podemos compartir con ustedes:
   - importes repetidos en todos los lotes de un acuerdo marco;
   - fechas con años de dos dígitos;
   - NIF con dígito de control erróneo;
   - resultados duplicados.

Agradeciendo de antemano su atención, quedamos a su disposición.

[Nombre, cargo, entidad, contacto] — [fecha]
