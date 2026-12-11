# 04 — Seguridad, privacidad y licencias

No se reproduce aquí ningún secreto. La clave de seudonimización no se ha leído ni impreso.

## 1. Estado verificado hoy

| Control | Estado | Cómo se comprobó |
|---|---|---|
| FileVault | **DESACTIVADO** ("FileVault is Off.") | `fdesetup status` (V) |
| Clave de seudonimización | `data/metadata/.pseudonym_key`, 64 bytes, permisos **600**, fuera de Git (`.gitignore`: `data/`, `**/.pseudonym_key`, `*.enc`) | `ls -la`, `git status --ignored` (V) |
| Copia cifrada offline de la clave | **No verificable** desde el equipo. El último documento (2026-12-08) dice que **no existe**. El procedimiento está listo: `scripts/pseudonym_key_backup.sh export|verify-backup|fingerprint` (AES-256-CBC + PBKDF2 600.000 iteraciones) | NV |
| Permisos de datos | `data/`, `data/pg`, `data/pg/run`, `data/raw/*`, `data/derived/*` en 700; scripts con `umask 077` | `stat` (V) |
| PostgreSQL | Sin TCP, socket 700, *peer*, sin contraseñas, checksums activos; `log_statement = ddl`, parámetros de consultas fuera del log | `SHOW`, `scripts/pg.sh` (V) |
| Rol de la aplicación | `lopublico_app`: solo lectura, sin superusuario, 8 s de límite, acceso solo a `lp_public`, `lp_public_v2`, `lp_ref` | `pg_roles`, `has_schema_privilege`, test de seguridad (V) |
| Separación RAW ⇄ público | RAW y capas internas en `data/` y esquemas internos; la aplicación nunca ve `lp_mirror_*`, `lp_r_*`, `lp_restricted`, `lp_meta` | privilegios (V) |
| Exposición de red | API y web escuchan solo en 127.0.0.1 | `lsof` (V) |
| Secretos en el código | Búsqueda de patrones `password/secret/api_key/token = "…"` fuera de `data/`, `.venv`, `node_modules`: **0 coincidencias** | `grep` (V) |
| Git | 0 commits; no se ha publicado nada | V |
| Logs de la API | Solo método, plantilla de ruta, estado y duración; errores sin mensaje | código (V) |
| AWS / nube | No se usa en ningún script inspeccionado | código (V) |

## 2. Privacidad

- **DNI/NIE:** sustituidos por seudónimo HMAC-SHA256 en staging (`scrub_record`, `sanitize_text`, `sanitize_code`); la v1 que los contenía fuera de RAW fue borrada con autorización (B1). Las personas físicas adjudicatarias están en `lp_restricted.natural_person_supplier_*` (v3: 52.768; v4: 206.883; CCAA vigente: 48.274 filas estimadas) y la capa pública las muestra como "dato no publicado".
- **Residuos conocidos:** coincidencias con patrón DNI dentro de **campos de código** (nº de expediente, nº de contrato, referencias). Política de v3: solo se enmascara si el valor completo es un DNI/NIE (PRV-02/03). No se puede excluir al 100 % que algún código contenga un DNI real (L-22).
- **Escaneo de la capa pública CCAA:** 0 DNI/NIE, 0 nombres de persona física, 0 NIF no-CIF publicados (VD, `docs/ccaa/02-estado.md`). No repetido hoy.
- **Política de campos:** `config/publication-policy.yaml` → `fields` (AUTORIZADO / PENDIENTE / RESTRINGIDO / NO_PUBLICABLE por entidad). Las rutas locales, `run_id`, host y usuario son NO_PUBLICABLE.
- **IRC y terceros:** las señales recaen indirectamente en proveedores y órganos identificables; la revisión de protección de datos y honor está **pendiente** (`docs/risk/06-estado-y-publicacion.md`).

## 3. Política de publicación vigente (`config/publication-policy.yaml`, versión 2026-12-08.13)

| Estado | Fuentes |
|---|---|
| **AUTORIZADO** (27) | junta_licitaciones, junta_menores, nc_registro_contratos, ar_registro_{encargos,mayores,menores}, as_contratacion, cl_{acuerdo_marco,menores,ordinarios}, cn_contratos_gobcan, ct_pscp_publicacions(+_2019_2022), ib_contratos_caib, mc_contratos_menores_{2014_2022,2023_2025}, mc_registro_contratos(+_2014_2018), md_ayto_madrid_{contratos,menores}(+_2023), ml_contratacion_menor, ri_contratacion_electronica, vc_roc_contratos, ine_municipios, geo_ign_provincias |
| **PENDIENTE** (13) | placsp_{licitaciones,agregacion,menores,encargos,cpm}, ted, dir3, ex_registro_contratos_{mayores,menores}, ga_concello_vigo_menores, pv_contratos_api, pv_contratos_menores_api, ri_contratos_menores |
| **NO_PUBLICABLE** (2) | registro_contratos, sirec |
| Funcionalidad `irc` | **VISTA_PREVIA_INTERNA** |

La tabla `lp_public.policy_source` de la BD coincide en estados con el YAML (V). La última fila de `lp_public.policy_version` es `2026-12-08.9` mientras el YAML es `.13`: la etiqueta de versión sincronizada en la BD no coincide con la del fichero (la API lee la del fichero). No se ha comprobado campo a campo que `policy_field` esté sincronizado (NV).

## 4. Licencias: puntos que requieren atención jurídica

| Fuente | Estado en la política | Duda documentada por el propio proyecto |
|---|---|---|
| PLACSP | PENDIENTE | Sin licencia explícita; `robots.txt` `Disallow: /`; carta a la DGPE (`docs/audit/cartas/02-…`) **no enviada** (VD) |
| Registro de Contratos / SiREC | NO_PUBLICABLE | Requiere autorización expresa; carta 01 **no enviada** (VD) |
| Cataluña (PSCP) | AUTORIZADO | "Llicència oberta d'ús d'informació – Catalunya": prohíbe sublicenciar y exige no alterar el contenido; "pendiente confirmación de abogado sobre derivados" (texto en la propia política) |
| Región de Murcia | AUTORIZADO | Aviso legal propio, no licencia estándar; `docs/ccaa/02-estado.md` dice "requiere revisión jurídica" |
| C. Valenciana / Illes Balears | AUTORIZADO | "CC BY" sin versión en la ficha; la evidencia se apoya en avisos legales del portal (CC BY 4.0 / CC BY 3.0 ES) |
| La Rioja (contratación electrónica) | AUTORIZADO | CC BY 4.0 verificada solo en datos.gob.es para la ficha hermana de menores (que sigue PENDIENTE) |
| Extremadura | PENDIENTE | Aviso legal "uso privado", sin redistribución |
| Vigo | PENDIENTE | Posible CC BY-NC-ND |
| País Vasco | PENDIENTE | La API no declara licencia |
| TED | PENDIENTE | Licencia compatible, pero enlaza a procesos PLACSP |
| DIR3 | PENDIENTE | Licencia no verificada |
| Código del proyecto | — | Apache-2.0 declarada en el README; **no hay fichero `LICENSE`** |

`docs/ccaa/02-estado.md` se contradice: su tabla marca Cataluña, Murcia, Valencia, Baleares y La Rioja como publicadas y, más abajo, explica "por qué siguen pendientes". La política del 2026-12-08 (`decided_by`) dice que el responsable pidió ampliar cobertura y se autorizaron las fuentes "con licencia explícita verificada" (`docs/ccaa/03-verificacion-licencias.md`). **Antes de cualquier publicación externa conviene una revisión jurídica de las cinco fuentes de la tabla anterior marcadas AUTORIZADO con dudas.**

Atribución CC BY: el CSV exportado lleva siempre "Fuente: Junta de Andalucía, CC BY 4.0" aunque contenga datos de otras comunidades (`app/backend/lopublico_api/main.py`, función `export_processes`). Es un incumplimiento potencial de la atribución si se publicara.

## 5. Acciones que solo puede hacer el responsable

1. Activar FileVault (`docs/fase3/02-filevault-y-copia-de-clave.md` §1).
2. Exportar y verificar la copia cifrada offline de la clave (§2 del mismo documento).
3. Revisión jurídica y envío (o no) de las cartas de `docs/audit/cartas/`.
4. Decidir sobre las licencias dudosas de la tabla del §4.
5. Autorizar los borrados de objetos superados (ver `02-database-and-data.md` §3).
