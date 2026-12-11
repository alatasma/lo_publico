# 02 — PostgreSQL y datos

Todas las cifras de este documento salen de consultas de solo lectura ejecutadas el 2026-12-09 salvo que se indique **VD** (tomado de un documento del proyecto).

## 1. Instancia

| Elemento | Valor |
|---|---|
| Versión | PostgreSQL **17.12** (Homebrew, aarch64) |
| Clúster | `data/pg/cluster17` (permisos 700), checksums de página **activados** |
| Conexión | Solo socket Unix `data/pg/run` (700). `listen_addresses = ''` → **sin TCP**. Autenticación *peer*, sin contraseñas |
| Base de la aplicación | `lopublico_v3` · **263 GB** · locale *builtin* `C.UTF-8` (proveedor `b`, collate C) |
| Otras bases | `postgres`, `template0/1` (vacías). La antigua `lopublico` (locale C) se borró con autorización (bloque B4) |
| Roles | `andres` (superusuario, administración local) · `lopublico_app` (login, no superusuario; `default_transaction_read_only=on`, `statement_timeout=8s`, `search_path=lp_public_v2, lp_public`, `work_mem=64MB`) |
| Permisos del rol app | `USAGE` solo en `lp_public`, `lp_public_v2` y `lp_ref`. Un test intenta `CREATE TABLE` y `pg_read_file` con ese rol y comprueba que fallan (pasa) |
| Estado en la auditoría | **En marcha** (PID 89640) |
| Arranque/parada | `scripts/pg.sh start` · `scripts/pg.sh stop` · `scripts/pg.sh status` · `scripts/pg.sh psql` |

## 2. ¿Siguen los 27.460.165 registros?

**Sí, pero ya no son "la base".** `count(*)` exacto sobre las 17 tablas de `lp_mirror_v3` = **27.460.165** (idéntico a `docs/fase3/01-informe-fase3.md`).
Desde entonces se han añadido el espejo nacional `lp_mirror_v4` (~73 M filas estimadas), tres espejos autonómicos, releases,
ejecuciones del IRC y dos capas públicas. La base completa contiene del orden de **cientos de millones de filas** (estimación por `reltuples`; no se ha contado todo).

## 3. Esquemas (26)

| Esquema | Tablas | Vistas | V. mat. | Tamaño | Papel | ¿Vigente? |
|---|---|---|---|---|---|---|
| `lp_mirror_v3` | 17 | – | – | 16 GB | Espejo 1:1 de Parquet v3 (Andalucía: PLACSP filtrado + Junta) | Sí (base de `lp_r2026_12_v3`) |
| `lp_r2026_12_v3` | 16 | 1 | – | 4,8 GB | Release modelada Andalucía (1.564.636 procesos) | **Sí** (alimenta `lp_rel` y `lp_public`) |
| `lp_mirror_v4` | 17 | – | – | 52 GB | Espejo PLACSP **nacional** | Sí |
| `lp_r2026_12_v4` | 16 | 1 | – | 20 GB | Release nacional (5.382.161 procesos) | **Sí** (en `lp_rel`, no publicable) |
| `lp_mirror_ccaa_20261208t205902z` / `lp_r_ccaa_20261208t205902z` | 16 / 16 | – / 1 | – | 5,4 / 6,9 GB | Fuentes autonómicas, carga vigente (puntero `lp_rel.pointer`) | **Sí** |
| `lp_mirror_ccaa_20261208t170941z` / `lp_r_ccaa_…170941z` | | | | 4,8 / 6,2 GB | Carga autonómica anterior | Superada |
| `lp_mirror_ccaa_20261208t163402z` / `lp_r_ccaa_…163402z` | | | | 38 / 49 MB | Prueba solo Navarra | Superada (propuesta de borrado en `docs/ccaa/02-estado.md`) |
| `lp_rel` | 1 | 8 | – | – | Vistas vigentes que unen v3 + CCAA + v4 (sin duplicar v3) | **Sí** |
| `lp_public_v2` | – | – | 16 | 21 GB | **Capa pública que usa la API** (multirregión) | **Sí** |
| `lp_public` | 5 | – | 14 | 4,7 GB | Capa pública v1 (solo Andalucía) + tablas de política y migraciones | Política: sí. Vistas: segunda en `search_path` |
| `lp_risk` | 1 | 3 | – | – | Registro de ejecuciones del IRC y vistas `current_*` | Sí |
| `lp_risk_run_20261209t032937z` | 11 | – | – | 53 GB | Ejecución IRC vigente (irc-0.3.0, entrada `lp_rel`) | **Sí** |
| `lp_risk_run_20261208t231958z` | 10 | – | – | 52 GB | Ejecución anterior (misma versión) | Superada |
| `lp_risk_run_20261208t142036z` / `…140222z` | 7 / 6 | – | – | 8,3 / 8,2 GB | Ejecuciones sobre v3 (irc-0.2.0 / 0.1.0) | Superadas |
| `lp_risk_synth` | 8 | – | – | 50 MB | Conjunto sintético de pruebas | Pruebas |
| `lp_ext_ted_hist_ted_bulk_0_1_1` | 2 | – | – | 66 MB | TED 2016–2023: 37.991 anuncios, 16.037 enlaces | Sí |
| `lp_ext_dir3_2026_12_08` | 4 | – | – | 27 MB | DIR3: 74.048 unidades | Sí (licencia pendiente) |
| `lp_restricted` | 5 | – | – | 87 MB | Personas físicas adjudicatarias por release | Sí (nunca expuesto) |
| `lp_meta` | 9 | – | – | 8 MB | 65 fuentes, 2.939 ficheros RAW, 48 ejecuciones, 5 releases, 9 instantáneas de código | Sí |
| `lp_ref` | 3 | – | – | – | 19 CCAA, 52 provincias, resumen PLACSP por región | Sí |
| `lp_audit` | 0 | – | – | – | Funciones auxiliares | Sí |
| `public` | 0 | – | – | – | Vacío | – |

**Releases registradas** (`lp_meta.release`): `r2026-12-v3`, `r2026-12-v4`, `r-ccaa-20261208t163402z`, `r-ccaa-20261208t170941z`, `r-ccaa-20261208t205902z`. **Todas en estado `candidata`**; ninguna se ha promovido a definitiva.

**Almacenamiento:** ~140 GB de la BD pertenecen a objetos superados (ejecuciones IRC antiguas ≈ 69 GB + espejos/releases CCAA antiguos ≈ 11 GB + `lp_public` v1 ≈ 5 GB) o a tablas de trabajo del IRC. Disco: 256 GB libres de 926 GB. Cualquier borrado requiere autorización expresa (procedimiento de la fase 3: `audit/housekeeping/delete_blocks.py`).

## 4. Qué alimenta hoy la aplicación

`lopublico_app` resuelve nombres por `search_path = lp_public_v2, lp_public`:
- Contenido: **`lp_public_v2.mv_*`** (proceso, resultado, proveedor, órgano, eventos, procedencia, cubo, resumen por región, IRC).
- Política: `lp_public.policy_source/policy_field/policy_feature/policy_version` (solo existen en `lp_public`).
- Referencia: `lp_ref.province`.
- `lp_public_v2` se construye desde `lp_rel.*` (v3 Andalucía ∪ CCAA vigente ∪ v4), filtrado por fuentes `AUTORIZADO`. Por eso, aunque `lp_rel` incluye PLACSP nacional, **ningún proceso PLACSP aparece en la capa pública** (V: las 25 fuentes publicadas son Junta y autonómicas).

Integridad: no se ha repetido hoy una comprobación de integridad completa. Lo último documentado: 0 huérfanos, PK/FK validadas y 49/49 comprobaciones idénticas DuckDB ⇄ PostgreSQL **para v3** (VD, 2026-12-08). Para v4 y CCAA no hay una auditoría equivalente documentada (NV).

## 5. Contenido publicado (V, `lp_public_v2.mv_process`)

| Territorio | Procesos | | Fuente | Procesos | Años de referencia (mín–máx) |
|---|---|---|---|---|---|
| Cataluña (CT) | 1.496.342 | | ct_pscp_publicacions | 1.381.711 | 2023–2025 |
| Andalucía (AN) | 825.243 | | junta_menores | 797.604 | **201–5384** (errores de origen) |
| Asturias (AS) | 357.226 | | as_contratacion | 357.226 | **19**–2024 |
| C. Valenciana (VC) | 303.259 | | vc_roc_contratos | 303.259 | **202**–2026 |
| Murcia (MC) | 212.520 | | mc_contratos_menores_2014_2022 | 159.045 | 2014–2022 |
| Castilla y León (CL) | 143.460 | | cl_menores | 131.197 | 2019–2026 |
| Canarias (CN) | 94.556 | | ct_pscp_publicacions_2019_2022 | 114.631 | 2019–2022 |
| Madrid — Ayuntamiento (MD) | 42.760 | | cn_contratos_gobcan | 94.556 | 2020–2026 |
| Illes Balears (IB) | 31.954 | | mc_contratos_menores_2023_2025 | 38.639 | 2023–2025 |
| Aragón (AR) | 26.602 | | ib_contratos_caib | 31.954 | 1996–**2028** |
| Melilla (ML) | 13.245 | | junta_licitaciones | 27.639 | 2016–2023 |
| Navarra (NC) | 11.138 | | md_ayto_madrid_menores | 27.123 | 2020–2026 |
| La Rioja (RI) | 6.553 | | ar_registro_menores | 15.663 | 2022–2026 |
| **Total** | **3.564.858** | | (+12 fuentes menores; ver consulta en `05-tests-and-validation.md`) | | mc_registro_contratos 1936–**2042**, ri_… 2009–**2029** |

Los años imposibles (19, 201, 202, 5384, 2028–2042…) son fechas erróneas en origen que llegan a la capa pública. El portal excluye de las series algunas (P-14 en `docs/frontend/limitations.md`, documentado solo para Andalucía); para las autonómicas **no consta tratamiento** (NV).

## 6. Fuentes de datos

| Fuente | Identificada | Descargada | Procesada | En PostgreSQL | Periodo | Formato | Licencia / reutilización | Publicación |
|---|---|---|---|---|---|---|---|---|
| **PLACSP** (licitaciones, agregación, menores, encargos, CPM, órganos, códigos) | Sí | Sí, 12 GB, nacional | Sí (v3 Andalucía, v4 nacional) | Sí: `lp_r2026_12_v3`, `lp_r2026_12_v4` | 2012→2026 (según conjunto) | ZIP Atom/CODICE | Sin licencia explícita; `robots.txt` `Disallow: /`; consulta a la DGPE redactada, **no enviada** (VD) | **PENDIENTE** — no publicado |
| **Junta de Andalucía** (menores; licitaciones) | Sí | Sí, 0,8 GB | Sí | Sí | menores 2018→sept. 2026; licitaciones 2018→abr. 2023 (discontinuado) | CSV latin-1, ZIP XML CODICE | CC BY 4.0 (verificada) | **AUTORIZADO** — publicado (825.243 procesos) |
| **Registro de Contratos de la Junta** | Sí | No (solo pruebas exploratorias, 16 KB) | No | No | inscritos desde 2023 (VD) | API JSON interna | Sin permiso; carta 01 redactada, no enviada | **NO_PUBLICABLE** |
| **Perfiles de contratante / SiREC** | Sí | No (muestra exploratoria 240 KB) | No | No | — | proxy Elasticsearch interno | Sin permiso (ADR-009: no se raspa en masa) | **NO_PUBLICABLE** |
| **TED** | Sí | Sí: API 2016→2026 (71.211 anuncios) + 96 paquetes mensuales 2016–2023 (16 GB) | Sí | Sí: `ted_notice`, `ted_link` (v3), `lp_ext_ted_hist_*` | 2016→2026 | JSON, XML tar.gz | Reutilización libre con cita (Decisión 2011/833/UE) | **PENDIENTE** (los enlaces apuntan a procesos PLACSP no publicables) |
| **DIR3** | Sí | Sí (instantánea 2026-12-08) | Sí | Sí: `lp_ext_dir3_2026_12_08` | foto actual | listados | Licencia no verificada | **PENDIENTE** |
| **Fuentes autonómicas** (29 YAML) | Sí | Sí, 1,9 GB | Sí | Sí: `lp_r_ccaa_20261208t205902z` | por fuente | CSV/XLSX/JSON/CKAN/API | 23 AUTORIZADO · 6 PENDIENTE (Extremadura ×2, Vigo, País Vasco ×2, La Rioja menores) | 13 territorios publicados |
| INE municipios · IGN provincias | Sí | Sí | Sí | `lp_ref` / GeoJSON | — | — | Reutilización con cita / CC BY 4.0 | AUTORIZADO |
| Ayto. Málaga, Ayto. Sevilla, Cámara de Cuentas | Identificadas | No | No | No | — | XLSX / PDF / — | — | No incorporadas |
| Cantabria, Castilla-La Mancha, Ceuta | Buscadas | — | — | Solo vía PLACSP interno | — | — | — | Sin fuente autonómica |

Detalle por fuente: `docs/source-inventory.md`, `docs/ccaa/sources/*.md`, `docs/ccaa/03-verificacion-licencias.md`.

## 7. Calidad: limitaciones importantes

| Tema | Situación (resumen; fuentes entre paréntesis) |
|---|---|
| **Importes agregados** | **No validados. No sumar.** Importes repetidos por lote inflaban las sumas de la fase 1 (p. ej. agregación 212.573 → 93.556 M€); 2.961 procesos con `amounts_additive=false`, 14.342 resultados `total_repetido`, 12.782 adjudicaciones con importe ≤ 0 (acuerdos marco probables). En CCAA, CyL y Asturias publican con IVA; Navarra y Canarias desconocido (`docs/audit/01-integridad.md`, `docs/ccaa/02-estado.md`) |
| Contratos menores | Junta: sin CPV, provincia casi ausente en 2022–2023 (6–9 %), fechas imposibles; Murcia: pagos contabilizados, no contratos (`docs/frontend/limitations.md`, política) |
| Acuerdos marco | Importes 0/0,01 €; sin resolver la relación acuerdo ↔ contratos basados |
| Duplicidades | 6.534 resultados duplicados exactos marcados; feeds PLACSP casi disjuntos; v4 excluye procesos ya en v3. Duplicidad PLACSP ⇄ fuentes autonómicas: **no evaluada** (NV) |
| Proveedores | Solo por NIF; sin fusión por nombre (ADR-006); 23,2 % de NIF con varias denominaciones son candidatos a error/cambio; precisión estimada en 60 casos revisados por IA |
| Organismos | Junta sin identificador de órgano hasta 2024; DIR3 asignado por código a 4.151 órganos; sin vincular por nombre |
| Histórico | Plataforma Junta sin datos antes de 2018; TED 2016–2017 casi no enlazable (sin NIF) |
| Enlaces TED | 98 % reproducidos para procesos con UUID; histórico: 16.037 pares, ~0,3 % falsos positivos estimados, 124 de baja similitud sin revisar |
| Información personal | Personas físicas en `lp_restricted`; DNI/NIE seudonimizados (HMAC). Quedan coincidencias en campos de código (expediente, nº contrato) por diseño (`docs/audit/05-privacidad.md`) |
| Reutilización | PLACSP y Registro de Contratos sin autorización de redistribución; varias licencias autonómicas con dudas (ver `04-security-and-legal.md`) |
