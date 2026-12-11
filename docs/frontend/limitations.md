# Informe de limitaciones del portal (actualizado 2026-12-09)

> **Estado vigente (2026-12-09, fase de estabilización):** el portal funciona **solo en local** y lee la capa pública multiterritorio **`lp_public_v2`** (3.564.858 procesos de 25 fuentes y 13 territorios; las tablas de política siguen en `lp_public`). PLACSP está cargado internamente para toda España, pero **no está autorizado** para publicación. El IRC es **experimental** y está en **VISTA_PREVIA_INTERNA**. **No se pueden sumar importes como gasto público.** La publicación externa sigue **desactivada**. Detalle: `docs/stabilization/00-stabilization-report.md`.

| # | Limitación | Causa | Qué haría falta |
|---|---|---|---|
| P-01 | Se publican **3.564.858 procesos de 13 territorios** (fuentes autonómicas y municipales autorizadas). PLACSP (ayuntamientos, diputaciones, universidades, Estado), cargado internamente para toda España, **no se publica** | PLACSP sin licencia explícita (política: PENDIENTE) | Respuesta de la DGPE (carta 02), decisión documentada y cambio de estado en la política |
| P-02 | Sin totales de importes ni rankings por importe | Acuerdos marco, lotes, importes repetidos e IVA distinto por fuente sin resolver | Validar la semántica de los importes |
| P-03 | Nivel de entidad pública (DIR3) no publicado; los órganos se identifican como los nombra cada fuente | Licencia DIR3 sin verificar | Verificar la licencia |
| P-04 | Mapa solo provincial, por lugar de ejecución; en comunidades uniprovinciales no se deduce la provincia | No hay datos municipales fiables | Directorio territorial municipal |
| P-05 | Junta de Andalucía: en 2022–2023 los contratos menores casi nunca informan la provincia (6–9 %) | La fuente | Ninguna: se avisa en el mapa y en Metodología |
| P-06 | La fecha de referencia es la primera adjudicación, si no la formalización, si no el primer anuncio; varias fuentes no informan la adjudicación | Las fuentes | — |
| P-07 | Sin modificaciones, prórrogas ni documentos en la mayoría de fuentes publicadas | Las fuentes | Fuentes PLACSP (P-01) |
| P-08 | Las personas físicas adjudicatarias aparecen como "dato no publicado" | Protección de datos personales | — (decisión permanente) |
| P-09 | Los proveedores sin NIF válido aparecen como claves separadas por nombre | No se fusiona por parecido | Revisión humana |
| P-10 | CPV solo en las fuentes que lo informan, y solo el código | No se ha incorporado el diccionario CPV | CPV 2008 oficial con su licencia |
| P-11 | Enlaces TED no visibles | Apuntan a procesos PLACSP | P-01 |
| P-12 | La búsqueda aproximada solo actúa si la exacta no da resultados | Rendimiento | Ranking híbrido si se necesita |
| P-13 | Descargas masivas deshabilitadas; exportación ≤ 1.000 filas, con atribución por fuente | Condiciones legales por confirmar | Decisión de publicación externa |
| P-14 | 17 procesos con fecha de referencia no verificable (p. ej. años 19, 201, 202, 1936, 2028, 2042, 5384) y 302.727 sin fecha | Errores de la fuente | Se muestran marcados, sin corregir, y se excluyen de órdenes, filtros y gráficos por fecha (`docs/stabilization/04-date-quality.md`) |
| P-15 | El portal solo escucha en 127.0.0.1 | Publicación externa no autorizada | Autorización, despliegue y revisión de seguridad |
| P-16 | Procedimientos y estados sin normalizar entre fuentes (castellano/catalán, grafías distintas); algunos órganos de Murcia tienen un NIF como nombre | Las fuentes | Normalización en una nueva release (requiere recarga) |
| P-17 | Seis fuentes AUTORIZADO no tienen una licencia estándar legible en la política (Cataluña ×2, Illes Balears, Región de Murcia ×4, C. Valenciana): se muestran como "condiciones propias del publicador" | Campo `license` de la política con texto truncado | Decisión del responsable: corregir la política (`docs/stabilization/03-data-attribution.md`) |
