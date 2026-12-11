# 01 — Seguridad local: comprobaciones y acciones manuales

Comprobado el 2026-12-09 en este equipo. No se muestra ningún secreto: la clave de seudonimización no se ha leído ni impreso, y no hay contraseñas en uso.

## 1. Estado comprobado

| Control | Estado | Cómo | Resultado |
|---|---|---|---|
| FileVault | **DESACTIVADO** | `fdesetup status` → "FileVault is Off." | ❌ Riesgo alto |
| `data/` | `drwx------` (700), propietario único | `stat` | ✅ |
| `data/raw`, `data/derived`, `data/metadata`, `data/pg`, `data/pg/run` | 700 | `stat` | ✅ |
| Clave de seudonimización `data/metadata/.pseudonym_key` | 600, 64 bytes, fuera de Git (`data/`, `**/.pseudonym_key`, `*.enc` en `.gitignore`) | `stat`, `.gitignore` | ✅ |
| Copia cifrada offline de la clave | **No verificable desde el equipo**; el último documento (2026-12-08) dice que no existe | — | ⚠️ Pendiente del responsable |
| Ficheros dentro de `data/` con permisos de grupo u otros | 14 (logs y PID de `data/app-run/`, `data/logs/` y sus 3 logs del IRC, en 644/755). Quedan protegidos porque `data/` es 700 y nadie más puede atravesarlo | `find -perm` | ⚠️ Defensa en profundidad |
| PostgreSQL: red | `listen_addresses = ''` (sin TCP); `pg_hba.conf` rechaza `host` en 127.0.0.1 y ::1 | `SHOW`, `pg_hba.conf` | ✅ |
| PostgreSQL: socket | `unix_socket_permissions = 0700` en `data/pg/run` (700) | `SHOW` | ✅ |
| PostgreSQL: autenticación | *peer*; 0 roles con contraseña; `password_encryption = scram-sha-256` por si se usa en el futuro | `pg_authid` | ✅ |
| PostgreSQL: registro | `log_statement = ddl`; parámetros de consultas fuera del log | `SHOW` | ✅ |
| Rol de la aplicación `lopublico_app` | Sin superusuario, `CREATEROLE`, `CREATEDB` ni `BYPASSRLS`; solo lectura; `statement_timeout` 8 s; sin `CREATE` en la base ni en `public` | `pg_roles`, `has_*_privilege` | ✅ |
| Acceso de la app a esquemas | Solo `lp_public`, `lp_public_v2` y `lp_ref` (`USAGE`). Nunca `lp_mirror_*`, `lp_r_*`, `lp_restricted`, `lp_meta` ni `lp_risk_run_*` | `has_schema_privilege` | ✅ |
| Mapeo de usuario | `pg_ident.conf`: mapa `lpapp` (usuario del sistema → `lopublico_app`) solo para la base `lopublico_v3` | `pg_hba.conf` / `pg_ident.conf` | ✅ |
| Prueba activa | Un test intenta `CREATE TABLE` y `pg_read_file` con `lopublico_app` y comprueba que fallan | `test_publication_security.py` (pasa) | ✅ |
| Exposición de red del portal | API y web solo en 127.0.0.1; CORS solo `http://127.0.0.1:3000`; `LOPUBLICO_EXTERNAL_PUBLICATION` no definida (0) | `lsof`, `/health` | ✅ |
| Secretos en el código | Búsqueda de `password/secret/api_key/token = "…"` fuera de `data/`, `.venv`, `node_modules`, `.next`: 0 coincidencias | `grep` | ✅ |
| Variables de entorno | Ninguna contiene secretos (la BD no usa contraseña); el frontend solo tiene `.env.example` con la URL de la API | lectura de código | ✅ |
| Logs de la API | Método, plantilla de ruta, estado y duración; errores sin mensaje | código | ✅ |
| Separación RAW ⇄ público | La app solo ve la capa pública; las personas físicas están en `lp_restricted` y se muestran como "dato no publicado" | privilegios, tests | ✅ |
| Git | Sin commits ni remotos; nada publicado | `git status` | ✅ (y riesgo de pérdida: ver §2) |

**Cambio aplicado en esta fase:** `scripts/app.sh` fija `umask 077`, así que los logs y PID que se **creen** a partir de ahora serán 600. Los ficheros que ya existían conservan su modo (al reescribirse no cambia): ver la acción 4 del §3.

## 2. Riesgos

| Riesgo | Gravedad | Comentario |
|---|---|---|
| Disco sin cifrar con RAW, derivados y una base de 263 GB con datos personales seudonimizados y nombres | **Alta** | Pérdida o robo del equipo = exposición completa |
| Clave de seudonimización sin copia | **Alta** | Si se pierde, los seudónimos dejan de ser reproducibles en nuevas cargas |
| Sin control de versiones | **Alta** | Un borrado accidental o un fallo de disco pierde el código (respaldo parcial en `.stabilization-backup-20261209/`, en el mismo disco) |
| Logs con permisos 644 dentro de `data/` | Baja | No contienen datos personales por diseño y `data/` es 700 |
| Peer map: cualquier proceso del usuario del sistema puede conectar como administrador de PostgreSQL | Media (aceptada) | Es el diseño de ADR-010: un único usuario local, sin contraseñas |

## 3. Acciones que debe realizar personalmente

El asistente **no** ejecuta estas acciones: requieren tu contraseña, tu frase de paso o un soporte físico.

### 1) Activar FileVault
1. Ajustes del Sistema → Privacidad y seguridad → FileVault → **Activar**.
2. Guarda la clave de recuperación en iCloud o fuera del equipo (gestor de contraseñas o papel). **No** la pegues en el proyecto, en el chat ni en ningún fichero.
3. El cifrado se hace en segundo plano y puede tardar horas (unos 340 GB ocupados por el proyecto); se puede seguir trabajando.
4. Comprueba que se ha activado: `fdesetup status` → `FileVault is On.`

(Alternativa: `sudo fdesetup enable` en una terminal tuya sin registro, porque imprime la clave de recuperación en pantalla.)

### 2) Copia cifrada offline de la clave de seudonimización
Necesitas un soporte externo que guardarás desconectado y una frase de paso larga guardada **aparte**, en tu gestor de contraseñas.
```bash
cd "/Users/andres/Documents/lo publico"
scripts/pseudonym_key_backup.sh fingerprint                                   # huella (no es la clave); anótala junto a la copia
scripts/pseudonym_key_backup.sh export "/Volumes/<SOPORTE>/lopublico-pseudonym-key-2026-12.enc"          # pide la frase dos veces
scripts/pseudonym_key_backup.sh verify-backup "/Volumes/<SOPORTE>/lopublico-pseudonym-key-2026-12.enc"   # debe decir OK
```
Después expulsa el soporte y guárdalo desconectado. El script no sobrescribe copias existentes ni guarda la frase.

### 3) Control de versiones local
Cuando lo decidas (en esta fase no se ha hecho, por instrucción expresa): primer commit local. Antes, revisa `.gitignore`: el patrón `data/` también excluye `app/backend/data/` (GeoJSON y `methodology.json`, que la API necesita). Decide además qué hacer con `.stabilization-backup-20261209/` y con los `*.orig-20261209`.

### 4) Permisos de los logs existentes (opcional)
```bash
cd "/Users/andres/Documents/lo publico" && chmod 600 data/app-run/*.log data/app-run/*.pid data/logs/*.log && chmod 700 data/logs
```
Solo cambia permisos, no contenido. No se ha ejecutado porque modifica ficheros de `data/`.

## 4. Procedimiento de verificación después de actuar
```bash
fdesetup status                                                              # FileVault is On.
scripts/pseudonym_key_backup.sh verify-backup "/Volumes/<SOPORTE>/….enc"     # OK
find "/Users/andres/Documents/lo publico/data" \( -perm -o+r -o -perm -g+r \) | wc -l   # 0 tras la acción 4
scripts/app.sh status                                                        # código 0
curl -s http://127.0.0.1:8765/api/v1/health                                  # "db_role":"lopublico_app","read_only":true,"external_publication_enabled":false
```
