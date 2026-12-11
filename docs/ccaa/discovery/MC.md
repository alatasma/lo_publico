# Región de Murcia (MC): fuentes oficiales de contratación pública

Fecha de investigación: 2026-12-08. Solo metadatos y muestras de ≤2 filas; no se descargaron ficheros completos.

## Resumen

La Región de Murcia publica en datosabiertos.carm.es/odata ficheros anuales de contratos registrados (mayores) 2014-2024 y contratos menores 2014-2025 más modificaciones/prórrogas y estadísticas, en CSV/JSON/XML/XLSX sin autenticación y con patrón de URL determinista. La licencia no es CC sino el aviso legal del portal (reutilización comercial permitida con atribución y sin desnaturalizar). Incluye CPV, órgano, importes licitación/adjudicación y NIF del adjudicatario.

## Fuentes

| Dataset | Publicador | Cubre | Años | Formato | Acceso | Licencia | Clase | Actualiz. | Verif. |
|---|---|---|---|---|---|---|---|---|---|
| [Contratos CARM {año} (excluidos contratos menores) - Registro Público de Contratos](https://datos.gob.es/catalogo/a14002961-contratos-carm-2023-excluidos-contratos-menores) | Comunidad Autónoma de la Región de Murcia (portal datosabiertos.regiondemurcia.es / datosabiertos.carm.es) | contratos inscritos en el Registro Público de Contratos (mayores) | 2014-2024 (contratosOD2024 existe; 2025/2026 devuelven 404) | CSV, JSON, XML, XLSX, TXT | `https://datosabiertos.carm.es/odata/transparencia/contratosOD{AAAA}.csv (también .json/.xml/.xlsx)` | Aviso legal del portal: reutilización comercial y no comercial autorizada, con cita de fuente, sin desnaturalizar, mención de fecha de actualización | other | anual (2023 modificado 2025-02-20) | sí |
| [Contratos menores CARM {año}](https://datos.gob.es/catalogo/a14002961-contratos-menores-carm-2025) | CARM (Hacienda) | contratos menores (por pago contabilizado) | 2014-2025 | CSV, JSON, XLSX | `https://datosabiertos.carm.es/odata/Hacienda/CONTRA_ContratosMenores_{AAAA}.csv` | Aviso legal del portal (ver arriba) | other | trimestral (campo TRIMESTRE); 2025 modificado 2026-02-23 | sí |
| [Modificaciones y prórrogas de contratos](https://datos.gob.es/catalogo/a14002961-modificaciones-y-prorrogas-de-contratos) | CARM | modificaciones y prórrogas | desde 2014 | CSV, JSON, XML, TXT | `https://datosabiertos.carm.es/rest-services/services/restFile/ModificadosOD.json` | Aviso legal del portal | other | no indicada | sí |
| [Contratos de emergencia del SMS (COVID-19)](https://datos.gob.es/catalogo/a14002961-contratos-de-emergencia-del-sms-durante-el-periodo-de-alarma-por-covid-19) | CARM / Servicio Murciano de Salud | emergencia | 2020 | CSV, JSON, XLSX | `https://datosabiertos.carm.es/odata/transparencia/Coronavirus/ContratosEmergenciaSMS.csv` | Aviso legal del portal | other | congelado | no verificado |

## Licencia

Ficha datos.gob.es: licencia = https://datosabiertos.regiondemurcia.es/avisolegal. Texto (aviso legal): **"Las presentes condiciones generales permiten la reutilización de los documentos sometidos a ellas para fines comerciales y no comerciales."** Condiciones: no desnaturalizar el sentido, citar la fuente ("Origen de los datos: <propietario>"), mencionar la fecha de última actualización, no sugerir patrocinio, conservar metadatos. Marco: Ley 37/2007. Titular del sitio: Fundación Integra.

Clasificación: **otra licencia abierta explícita** (condiciones propias de reutilización, equivalente en esencia a atribución; no es CC BY formal).

## Campos

Mayores (`contratosOD{AAAA}.csv`): `ejercicio`, `codinscripcion`, `tipocontrato`, `procedimiento`, `objeto`, `importlicitacion`, `importadjudicacion`, `adjudicatariodescripcion`, `adjudicatariocodigo`, `fechaformalizacion`, `duracion`, `organo`, `cpvcodigo`, `cpvdescripcion`, `nummodificaciones`, `codigoOrgano`, `fechaInicio`. Menores (`CONTRA_ContratosMenores_{AAAA}.csv`): `CODEXPEDIENTE`, `OBJETO_CONTRATO_MENOR`, `UNIDAD*`, `CENTRO*`, `TIPOCONTRATO`, `CPV*`, `ADJUDICATARIOCODIGO` (enmascarado para personas físicas), `ADJUDICATARIODESCRIPCION` (nombre visible), `FECHACONTABPAGO`, `VALORCONTABPAGO`. Tamaños: contratosOD2023 ~0,88 MB; menores 2025 ~7,3 MB.

## Relación con PLACSP

Todos los perfiles de contratante de la CARM están alojados en PLACSP (convenio Hacienda-CARM de 2026-02-23 publicado en BOE; existe también place-agregacion.carm.es). Los datasets son el Registro Público de Contratos propio. Agregación: sí.

Agregado en PLACSP: **si**.

## Recomendación

Ingerir `contratosOD{AAAA}.csv` (2014-2024) y `CONTRA_ContratosMenores_{AAAA}.csv` (2014-2025) y `ModificadosOD`. Publicable con atribución 'Origen de los datos: Comunidad Autónoma de la Región de Murcia' y fecha de actualización; recomendable validación legal por no ser CC formal.

## Bloqueos/No verificado

- Licencia propia (no CC); validar encaje con la política de publicación.
- Menores: son pagos contabilizados, sin procedimiento ni fecha de adjudicación; nombres de personas físicas visibles.
- Servidor SharePoint sin Range; 2025+ de mayores no existe (404).
- API CKAN de datosabiertos.regiondemurcia.es no accesible (rutas /api devuelven 404); descubrimiento vía datos.gob.es.
- No verificado: completitud 2024.
