# Decisiones de arquitectura (ADR) — Fase 1

Formato breve: contexto → decisión → consecuencias. Fecha de todas: 2026-12-08.

## ADR-001 · Stack mínimo: Python + Parquet + DuckDB, sin servicios

**Contexto.** La prioridad es adquirir, conservar, entender y normalizar datos. El volumen total de RAW es de
unos 13 GB, de los que PLACSP es la mayor parte.
**Decisión.** Python 3.12, `requests` (con certifi), `lxml` (streaming `iterparse`), `pyarrow` (Parquet zstd), `duckdb` para
el SQL analítico y el perfilado, `pydantic` para validar el modelo común y `pytest`. Polars se instala, pero no hace falta en esta fase.
No hay base de datos ni Docker: todo funciona con un `venv` y ficheros.
**Consecuencias.** Se reproduce en cualquier portátil. PostgreSQL entra en la fase 2 como destino del modelo
relacional, cargado desde `data/processed/` (los Parquet ya tienen las claves).

## ADR-002 · Capas RAW / STAGING / PROCESSED / METADATA

- **RAW** (`data/raw/<grupo>/<source_id>/<periodo>/<UTC-stamp>/<fichero original>`) guarda los bytes tal cual se descargaron.
  Nunca se modifican ni se sobrescriben. Si dos descargas caen en el mismo segundo se crea `<stamp>-1`.
- **STAGING** (`data/staging/codice|junta_menores|ted/…`): un Parquet por fichero RAW y versión del parser. Conserva el
  registro completo parseado (JSON) y el localizador exacto del original: `raw_path`, `raw_sha256`, `member` y `position`/`record_number`.
- **PROCESSED** (`data/processed/andalucia/<tabla>/part-*.parquet`): el modelo común (ADR-004).
- **METADATA**: `downloads.jsonl` (append-only, un registro por intento), `runs/<run_id>.json`, `logs/`, `profile/`
  y `raw_inventory.csv`.

## ADR-003 · Adquisición incremental basada en validadores HTTP

**Contexto.** PLACSP republica los ficheros del mes y del año en curso. Los ficheros cerrados no cambian.
**Decisión.** Antes de descargar se envían `If-None-Match`/`If-Modified-Since` con el ETag/Last-Modified de la última
descarga correcta de esa URL. Si la respuesta es 304 o trae los mismos validadores, el fichero se omite y queda registrado como
`skipped_unchanged`. Si los validadores cambian, la versión nueva se guarda junto a la anterior. Si el contenido resulta
idéntico, se anota en `note`. La lista de ficheros **no está codificada**: se descubre en cada ejecución leyendo la
página oficial del conjunto. Para los años cerrados se elige el ZIP anual y para el año en curso los mensuales, de modo
que no haya solapamiento (`select_periods`).
**Consecuencias.** Lanzar la adquisición cada día solo descarga los ficheros que han cambiado. Si el editor añade o retira
ficheros, el cambio se refleja sin tocar el código.

## ADR-004 · Modelo común inspirado en OCDS, sin forzar los datos

Tablas: `processes` (≈ OCDS contracting process + tender), `lots`, `awards`, `award_suppliers`, `contracts`,
`contract_events`, `documents`, `organizations`, `suppliers`, `entity_identifiers`, `entry_versions`
(linaje), `ted_notices` y `validation_errors`.
- Los códigos se guardan **tal cual** los publica cada fuente (listas CODICE: `TypeCode`, `ProcedureCode`, `ResultCode`…).
  Las etiquetas legibles serán una tabla de correspondencia aparte, nunca una reescritura con pérdida.
- Los importes se guardan como `float` y el literal original sigue disponible en STAGING. Moneda ISO-4217.
- Un expediente PLACSP = un `process`. Cada `TenderResult` = un `award` (a nivel de lote, si existe).
  `Contract/IssueDate` es la formalización.
- TED se conserva como `ted_notices` (anuncios, no expedientes) y se vincula a los procesos mediante reglas de cruce, sin
  convertir un anuncio en un proceso.
- Cada fila de `processes` lleva `prov_raw_path`, `prov_raw_sha256`, `prov_member` y `prov_position`, y
  `python -m connector_es_andalucia.locate --process-id …` devuelve el XML original exacto.

## ADR-005 · Qué es "Andalucía": cuatro señales independientes, todas conservadas

| Señal | Regla | Qué captura |
|---|---|---|
| `and_hierarchy` | algún nodo de `ParentLocatedParty` se llama "Andalucía" o "Junta de Andalucía" | administración autonómica y local andaluza alojada en PLACSP; la plataforma de la Junta agregada |
| `and_buyer_postal` | código postal del órgano con prefijo 04, 11, 14, 18, 21, 23, 29 o 41 | además, órganos estatales con sede en Andalucía |
| `and_execution_nuts` | NUTS de ejecución (proyecto o lote) empieza por `ES61` | contratos ejecutados en Andalucía por compradores de fuera |
| `and_source_platform` | enlace del anuncio en `juntadeandalucia.es`, o fuente de la propia Junta | todo lo publicado en la plataforma autonómica |

`scope_class` deriva de las señales: `andalusian_buyer` (jerarquía o CP), `junta_platform` o `execution_only`.
Los análisis "contratación de las administraciones andaluzas" deben excluir `execution_only`. Ninguna regla se
extrapola: lo que no capta ninguna señal queda fuera y se documenta.

## ADR-006 · Resolución de entidades conservadora

- **Órganos**: clave `org:dir3:<DIR3>`, si no `org:nif:<NIF válido>`, si no `org:placsp:<ID_PLATAFORMA>`, y como último recurso
  `org:name:<source_id>:<hash(nombre + jerarquía)>`. Una clave por nombre **solo vale dentro de su fuente**: no se fusiona
  entre fuentes.
- **Adjudicatarios**: `sup:nif:<CIF válido>` cuando el NIF supera la validación del dígito de control. Los DNI/NIE
  (personas físicas) se seudonimizan como `sup:person:<sha256>` y el NIF no se guarda en claro en PROCESSED. Sin NIF
  válido la clave queda `sup:name:<source_id>:<hash>` y `key_basis = name_in_source_unresolved`.
- **Niveles de confianza para vincular** (fase 2, nada se fusiona automáticamente):
  1. *alta*: mismo identificador oficial válido (DIR3, CIF), o el mismo `entry_id` publicado en dos canales (caso Junta ⇄ agregación);
  2. *media*: mismo nº de expediente y mismo órgano (con un identificador fuerte en al menos un lado);
  3. *baja*: solo coincidencia de nombre normalizado. Únicamente sirve para proponer candidatos a revisión humana.
- Un CIF válido no prueba identidad: puede estar mal tecleado y coincidir con el de otra empresa.

## ADR-007 · Minimización de datos personales

En STAGING y PROCESSED no se extraen los nombres, emails y teléfonos de contacto de los órganos, que solo quedan en RAW.
Los DNI/NIE de adjudicatarios personas físicas no se copian en claro fuera de RAW. El nombre del adjudicatario se
conserva porque es información que la LCSP obliga a publicar, pero cualquier conjunto redistribuible
deberá revisarse (ver `source-inventory.md` § Licencias). RAW no se redistribuye tal cual.

## ADR-008 · TLS siempre verificado

El bundle del sistema de macOS no incluye la raíz "AC RAIZ FNMT-RCM SERVIDORES SEGUROS", que usan
contrataciondelestado.es y contrataciondelsectorpublico.gob.es (curl falla con *self signed certificate in chain*). Se usa el bundle
`certifi` (Mozilla), que sí la incluye. **Nunca** se desactiva la verificación.

## ADR-009 · Fuentes con backend no documentado: no se raspan en masa

El Registro de Contratos (`rc-front-publico`) y el buscador SiREC (`pdc-front-publico/elastic/...`) exponen APIs internas de
aplicaciones web sin licencia ni condiciones de uso publicadas. Se probaron y se documentan con muestras mínimas, pero
**no se automatiza su descarga masiva** hasta obtener autorización o una licencia explícita de la Junta (ver
`acquisition-report.md` § Pendiente).

## ADR-010 — Base de datos PostgreSQL local (fase 3, 2026-12-08)

**Decisión.** Usar PostgreSQL 17 local como base consultable, sin TCP (solo socket Unix dentro de `data/pg/run`) y con
autenticación peer, sin contraseñas. Las bases remotas están prohibidas.
- Base `lopublico_v3` con locale builtin `C.UTF-8`.
- Esquemas:
  - espejo 1:1 de la versión Parquet (`lp_mirror_<v>`);
  - release modelada inmutable (`lp_r<fecha>_<v>`);
  - extensiones versionadas (`lp_ext_*`);
  - `lp_restricted` para personas físicas;
  - `lp_meta` para procedencia y releases.

**Motivo.** Los Parquet siguen siendo la versión derivada canónica. PostgreSQL añade restricciones (PK, FK, CHECK), consultas
concurrentes y una base para incorporar más fuentes y comunidades. La equivalencia se demuestra en dos niveles: fila a fila
(PG-CMP-02) y repitiendo la auditoría con el otro motor (PG-CMP-01).

**Consecuencias.** Cada constructor se detiene si su esquema existe; las correcciones crean esquemas nuevos. Borrar un
esquema o una base requiere autorización expresa. Ver `docs/fase3/01-informe-fase3.md`.
